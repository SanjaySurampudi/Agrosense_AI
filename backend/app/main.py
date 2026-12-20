from contextlib import asynccontextmanager
import logging
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.core.rate_limiter import RateLimitMiddleware
from app.database.connection import Base, SessionLocal, engine, get_db
from app.models import audit_model as _audit_model  # noqa: F401 ensure table registered
from app.routes import analysis, assistant, audit, auth, crops, history, recommendations, sensors
from app.routes.auth import seed_demo_user
from app.routes.sensors import verify_device_or_user
from app.services.ai_service import get_crop_model_bundle, get_model_bundle
from app.services.recommendation_service import seed_default_crops
from app.services.sensor_service import save_sensor_and_analyze, seed_soil_card_samples
from app.services.serial_service import serial_manager

settings = get_settings()
logger = logging.getLogger("agrosense")


def ensure_sqlite_schema() -> None:
    """Safely migrate existing SQLite tables (e.g. add users.role) before seeding."""
    with engine.begin() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
        if cols and "role" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(30) NOT NULL DEFAULT 'farmer'"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    db = SessionLocal()
    try:
        seed_demo_user(db)
        seed_default_crops(db)
        seed_soil_card_samples(db)
        get_model_bundle()
        get_crop_model_bundle()
    finally:
        db.close()
    yield
    serial_manager.stop()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.4.0",
    description="AI-Based Fertilizer Optimization & Crop Advisory System with RBAC, Rate Limiting & Audit Log",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    fields = []
    for err in exc.errors()[:5]:
        loc = ".".join(str(p) for p in err.get("loc", []) if p != "body")
        fields.append(f"{loc}: {err.get('msg', 'invalid value')}")
    return JSONResponse(
        status_code=422,
        content={"detail": "Input validation failed.", "errors": fields},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Farm data remains protected."},
    )


app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(sensors.router)
app.include_router(analysis.router)
app.include_router(crops.router)
app.include_router(recommendations.router)
app.include_router(history.router)
app.include_router(assistant.router)
app.include_router(audit.router)


class HardwarePredictPayload(BaseModel):
    crop: str = "Maize"
    soil_type: str = "Sandy"
    N: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    P: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    K: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    ph: Optional[float] = Field(default=None, ge=3.0, le=10.0)
    moisture: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    temp: Optional[float] = None
    humidity: Optional[float] = None
    rainfall: Optional[float] = None
    soil_temp: Optional[float] = None
    area_ha: float = 1.0
    growth_stage: str = "Vegetative"
    device_id: str = "ARDUINO-UNO-USB"
    source: str = "usb_serial"


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}


@app.post("/predict")
def hardware_predict(
    payload: HardwarePredictPayload,
    db: Session = Depends(get_db),
    _caller=Depends(verify_device_or_user),
):
    _, record, computed = save_sensor_and_analyze(
        db,
        crop=payload.crop,
        soil_type=payload.soil_type,
        soil_n=payload.N,
        soil_p=payload.P,
        soil_k=payload.K,
        ph=payload.ph,
        moisture=payload.moisture,
        soil_temp=payload.soil_temp,
        air_temp=payload.temp,
        humidity=payload.humidity,
        rainfall=payload.rainfall,
        area_ha=payload.area_ha,
        growth_stage=payload.growth_stage,
        device_id=payload.device_id,
        source=payload.source,
    )
    return {
        "analysis_id": record.id,
        "missing_sensors": computed["missing_sensors"],
        "required_ph_min": computed["required_ph_min"],
        "required_ph_max": computed["required_ph_max"],
        "safety_alerts": computed["safety_alerts"],
        "predicted_fertilizer": computed["predicted_fertilizer"],
        "confidence_pct": computed["confidence_pct"],
        "recommended_product_kg": computed["recommended_product_kg"],
        "recommended_crop": computed["recommended_crop"],
        "crop_confidence_pct": computed["crop_confidence_pct"],
        "N": computed["recommended_n_kg_ha"],
        "P2O5": computed["recommended_p2o5_kg_ha"],
        "K2O": computed["recommended_k2o_kg_ha"],
        "DAP_kg": computed["dap_kg"],
        "Urea_kg": computed["urea_kg"],
        "MOP_kg": computed["mop_kg"],
    }


FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")
    if (FRONTEND_DIST / "images").exists():
        app.mount("/images", StaticFiles(directory=str(FRONTEND_DIST / "images")), name="images")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
