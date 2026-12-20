from datetime import datetime, timezone
import hmac
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_optional_user, require_roles
from app.database.connection import get_db
from app.models.sensor_model import SensorReading
from app.models.user_model import User
from app.schemas.sensor_schema import SensorReadingCreate, SensorReadingOut
from app.services.audit_service import record_audit_log
from app.services.sensor_service import (
    apply_single_soil_type_to_cards,
    capture_soil_card_sample,
    get_averaged_sensor_sample,
    list_soil_card_comparisons,
    refresh_soil_cards_with_latest,
    reload_random_npk_when_missing,
    save_sensor_and_analyze,
    update_soil_card_reference,
)
from app.services.serial_service import serial_manager

router = APIRouter(prefix="/api/sensors", tags=["IoT & USB Sensors"])


def verify_device_or_user(
    request: Request,
    x_device_key: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
) -> Optional[User]:
    """Allow authenticated user roles or hardware nodes carrying valid .env X-Device-Key."""
    if current_user is not None:
        return current_user
    expected = get_settings().ESP32_API_KEY
    if expected and x_device_key and hmac.compare_digest(x_device_key, expected):
        return None
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication or valid X-Device-Key required to ingest telemetry.",
    )


class SerialConnectRequest(BaseModel):
    port: str
    baudrate: int = Field(default=9600, ge=1200, le=115200)
    crop: str = "Maize"
    soil_type: str = "Sandy"
    area_ha: float = Field(default=1.0, gt=0.01, le=500.0)


class SoilCardUpdateRequest(BaseModel):
    sample_name: Optional[str] = None
    soil_type: Optional[str] = None
    card_n: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    card_p: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    card_k: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    card_ph: Optional[float] = Field(default=None, ge=3.0, le=10.5)
    card_moisture: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    card_temp: Optional[float] = Field(default=None, ge=-5.0, le=65.0)


@router.get("/latest", response_model=Optional[SensorReadingOut])
def get_latest_sensor_reading(
    device_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(SensorReading)
    if device_id:
        query = query.filter(SensorReading.device_id == device_id)
    return query.order_by(SensorReading.created_at.desc(), SensorReading.id.desc()).first()


@router.get("/stream", response_model=List[SensorReadingOut])
def get_sensor_stream(
    limit: int = Query(default=24, ge=1, le=200),
    device_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(SensorReading)
    if device_id:
        query = query.filter(SensorReading.device_id == device_id)
    rows = query.order_by(SensorReading.created_at.desc(), SensorReading.id.desc()).limit(limit).all()
    return list(reversed(rows))


@router.post("/ingest")
def ingest_sensor_reading(
    payload: SensorReadingCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(verify_device_or_user),
):
    threshold = current_user.heavy_rain_threshold_mm if current_user else 50.0
    reading, record, computed = save_sensor_and_analyze(
        db,
        crop=payload.crop_name,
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
        wifi_rssi=payload.wifi_rssi,
        user_id=current_user.id if current_user else None,
        heavy_rain_threshold_mm=threshold,
    )
    return {
        "status": "ok",
        "reading_id": reading.id,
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
        "lcd_line1": f"{payload.crop_name[:6]} {computed['predicted_fertilizer'][:9]}",
        "lcd_line2": f"Qty:{computed['recommended_product_kg']:.0f}kg ({computed['confidence_pct']:.0f}%)",
    }


@router.get("/serial/ports")
def list_usb_serial_ports():
    return {"ports": serial_manager.list_ports()}


@router.get("/serial/status")
def get_usb_serial_status(db: Session = Depends(get_db)):
    status = serial_manager.status()
    latest = (
        db.query(SensorReading)
        .order_by(SensorReading.created_at.desc(), SensorReading.id.desc())
        .first()
    )
    age_seconds: Optional[float] = None
    last_recorded_at: Optional[str] = None
    if latest and latest.created_at:
        ts = latest.created_at if latest.created_at.tzinfo else latest.created_at.replace(tzinfo=timezone.utc)
        age_seconds = round(max(0.0, (datetime.now(timezone.utc) - ts).total_seconds()), 1)
        last_recorded_at = ts.isoformat()

    pkt_age = status.get("last_packet_age_seconds")
    usb_live = bool(status.get("connected")) and (pkt_age is not None and pkt_age <= 15.0)
    esp32_live = bool(
        latest
        and (latest.source or "").startswith("esp32")
        and age_seconds is not None
        and age_seconds <= 20.0
    )
    is_live_streaming = usb_live or esp32_live
    return {
        **status,
        "last_reading_age_seconds": age_seconds,
        "last_recorded_at": last_recorded_at,
        "is_live_streaming": is_live_streaming,
    }


@router.post("/serial/connect")
def connect_usb_serial(
    payload: SerialConnectRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "agri_officer", "admin")),
):
    try:
        res = serial_manager.start(
            port=payload.port,
            baudrate=payload.baudrate,
            crop=payload.crop,
            soil_type=payload.soil_type,
            area_ha=payload.area_ha,
        )
        record_audit_log(
            db,
            user=current_user,
            action="USB_SERIAL_CONNECT",
            resource="/api/sensors/serial/connect",
            status_code=200,
            detail=f"Connected USB COM port {payload.port} for {payload.crop}",
            request=request,
        )
        return res
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/serial/disconnect")
def disconnect_usb_serial(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "agri_officer", "admin")),
):
    res = serial_manager.stop()
    record_audit_log(
        db,
        user=current_user,
        action="USB_SERIAL_DISCONNECT",
        resource="/api/sensors/serial/disconnect",
        status_code=200,
        detail="Disconnected USB serial listener",
        request=request,
    )
    return res


@router.post("/reload-npk")
def reload_missing_npk_sensor(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "agri_officer", "admin")),
):
    return reload_random_npk_when_missing(db, is_serial_connected=serial_manager.connected)


@router.get("/hardware-spec")
def get_hardware_spec(request: Request):
    base_url = str(request.base_url).rstrip("/")
    return {
        "microcontroller": "ESP32 (10s Wi-Fi Cloud Node) / Arduino Uno R3 (USB Serial)",
        "sampling_interval_seconds": 10,
        "readings_averaged_per_sample": 5,
        "pin_mapping": [
            {"pin": "GPIO16 / GPIO17 (or D2/D3 Uno)", "connects_to": "MAX485 RO / DI", "note": "RS485 Soil NPK probe (5 readings averaged per sample)"},
            {"pin": "GPIO4 (or D4 Uno)", "connects_to": "MAX485 DE & RE", "note": "RS485 transmit/receive direction control"},
            {"pin": "GPIO34 (or A0 Uno)", "connects_to": "Analog pH Sensor", "note": "pH probe averaged across 5 sample bursts every 10s"},
            {"pin": "GPIO35 (or A1 Uno)", "connects_to": "Capacitive Soil Moisture", "note": "Moisture % calibrated in dry air vs water"},
            {"pin": "GPIO5 / GPIO18 (or D5/D6 Uno)", "connects_to": "DHT22/DHT11 & DS18B20 Temp", "note": "Soil & air temperature + humidity every 10 seconds"},
            {"pin": "Wi-Fi HTTPS/HTTP / USB COM", "connects_to": "Cloud Endpoint / Localhost", "note": f"POST {base_url}/api/sensors/ingest every 10s"},
        ],
        "endpoint_url": f"{base_url}/api/sensors/ingest",
        "legacy_predict_url": f"{base_url}/predict",
        "sample_payload": {
            "device_id": "ESP32-SOIL-NODE-01",
            "nitrogen": 37,
            "phosphorus": 28,
            "potassium": 24,
            "ph": 6.50,
            "moisture": 42,
            "airTemp": 26.8,
            "humidity": 60.0,
            "soilTemp": 25.2,
            "sample_avg_count": 5,
        },
    }


@router.get("/averaged-sample")
def get_five_reading_average(
    window: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    return get_averaged_sensor_sample(db, window=window)


@router.get("/soil-cards")
def get_soil_card_comparison_table(db: Session = Depends(get_db)):
    return {"samples": list_soil_card_comparisons(db)}


@router.put("/soil-cards/{slot}")
def update_soil_card_slot(
    slot: int,
    payload: SoilCardUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agri_officer", "admin")),
):
    updated = update_soil_card_reference(db, slot=slot, updates=payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail=f"Soil card slot {slot} not found")
    record_audit_log(
        db,
        user=current_user,
        action="UPDATE_SOIL_CARD_LAB",
        resource=f"/api/sensors/soil-cards/{slot}",
        status_code=200,
        detail=f"Updated Soil Health Card slot {slot} lab baseline",
        request=request,
    )
    return updated


@router.post("/soil-cards/{slot}/capture")
def capture_five_reading_sample_to_card(
    slot: int,
    request: Request,
    window: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "agri_officer", "admin")),
):
    sample, err = capture_soil_card_sample(db, slot=slot, window=window)
    if err:
        raise HTTPException(status_code=400, detail=err)
    record_audit_log(
        db,
        user=current_user,
        action="CAPTURE_SOIL_SAMPLE",
        resource=f"/api/sensors/soil-cards/{slot}/capture",
        status_code=200,
        detail=f"Captured 5-reading average to sample slot {slot}",
        request=request,
    )
    return sample


@router.post("/soil-cards/soil-type")
def set_all_soil_cards_soil_type(
    request: Request,
    soil_type: str = Query(default="Sandy"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agri_officer", "admin")),
):
    samples = apply_single_soil_type_to_cards(db, soil_type=soil_type)
    record_audit_log(
        db,
        user=current_user,
        action="UPDATE_SOIL_CARD_TYPE",
        resource="/api/sensors/soil-cards/soil-type",
        status_code=200,
        detail=f"Set soil card baseline type to {soil_type}",
        request=request,
    )
    return {"samples": samples}


@router.post("/soil-cards/update-all")
def update_all_soil_cards_table(
    window: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "agri_officer", "admin")),
):
    samples, err = refresh_soil_cards_with_latest(db, window=window)
    if err:
        raise HTTPException(status_code=400, detail=err)
    return {"samples": samples}
