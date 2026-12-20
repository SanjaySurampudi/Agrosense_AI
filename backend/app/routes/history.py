import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.database.connection import get_db
from app.models.sensor_model import AnalysisRecord, SensorReading
from app.models.user_model import User
from app.routes.analysis import serialize_analysis_record
from app.schemas.analysis_schema import FeedbackCreate
from app.services.audit_service import record_audit_log
from app.services.recommendation_service import compute_food_safety_score

router = APIRouter(prefix="/api/history", tags=["History & Feedback"])


@router.get("/")
def list_history(
    crop: Optional[str] = None,
    source: Optional[str] = None,
    field: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(AnalysisRecord)
    if crop and crop.lower() != "all":
        query = query.filter(AnalysisRecord.crop_name.ilike(crop))
    if source and source.lower() != "all":
        query = query.filter(AnalysisRecord.source == source)
    if field and field.lower() != "all":
        query = query.filter(AnalysisRecord.device_id == field)

    rows = query.order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc()).limit(limit).all()
    return [serialize_analysis_record(r, db=db) for r in rows]


@router.get("/fields")
def list_per_field_history(db: Session = Depends(get_db)):
    """Group readings & recommendations per field (device_id) across sampling dates."""
    rows = (
        db.query(AnalysisRecord)
        .order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc())
        .all()
    )
    fields: dict = {}
    for r in rows:
        fid = r.device_id or "FIELD-01"
        date_key = r.created_at.date().isoformat() if r.created_at else "unknown"
        bucket = fields.setdefault(
            fid,
            {
                "field_id": fid,
                "crop_name": r.crop_name,
                "soil_type": r.soil_type,
                "total_records": 0,
                "dates_map": {},
            },
        )
        bucket["total_records"] += 1
        if date_key not in bucket["dates_map"]:
            bucket["dates_map"][date_key] = {
                "date": date_key,
                "crop_name": r.crop_name,
                "soil_n": r.soil_n,
                "soil_p": r.soil_p,
                "soil_k": r.soil_k,
                "ph": r.ph,
                "predicted_fertilizer": r.predicted_fertilizer,
                "urea_kg": r.urea_kg,
                "dap_kg": r.dap_kg,
                "mop_kg": r.mop_kg,
                "food_safety_score": r.food_safety_score,
            }

    result = []
    for fid, data in fields.items():
        dates_list = list(data["dates_map"].values())
        result.append({
            "field_id": fid,
            "crop_name": data["crop_name"],
            "soil_type": data["soil_type"],
            "total_records": data["total_records"],
            "sampling_dates_count": len(dates_list),
            "sampling_dates": dates_list[:10],
        })
    return {"fields": result}


@router.post("/{record_id}/feedback")
def submit_feedback(
    record_id: int,
    payload: FeedbackCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agri_officer", "admin")),
):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found")

    if payload.actual_yield_kg_ha is not None:
        rec.actual_yield_kg_ha = payload.actual_yield_kg_ha
    if payload.lab_n is not None:
        rec.lab_n = payload.lab_n
    if payload.lab_p is not None:
        rec.lab_p = payload.lab_p
    if payload.lab_k is not None:
        rec.lab_k = payload.lab_k
    if payload.verified_fertilizer is not None:
        rec.verified_fertilizer = payload.verified_fertilizer
    if payload.feedback_notes is not None:
        rec.feedback_notes = payload.feedback_notes
    rec.feedback_submitted = True
    rec.food_safety_score = compute_food_safety_score(
        crop_name=rec.crop_name,
        soil_type=rec.soil_type,
        soil_n=rec.lab_n if rec.lab_n is not None else rec.soil_n,
        soil_p=rec.lab_p if rec.lab_p is not None else rec.soil_p,
        soil_k=rec.lab_k if rec.lab_k is not None else rec.soil_k,
        ph=rec.ph,
        moisture=rec.moisture,
        rainfall=rec.rainfall,
        db=db,
    )

    db.commit()
    db.refresh(rec)
    record_audit_log(
        db,
        user=current_user,
        action="VERIFY_LAB_FEEDBACK",
        resource=f"/api/history/{record_id}/feedback",
        status_code=200,
        detail=f"Verified record #{record_id} ({rec.crop_name}); yield={rec.actual_yield_kg_ha}",
        request=request,
    )
    return serialize_analysis_record(rec)


@router.get("/export")
def export_history_csv(db: Session = Depends(get_db)):
    rows = (
        db.query(AnalysisRecord)
        .order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc())
        .all()
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Timestamp", "Crop", "Soil_Type", "Stage", "Area_ha", "Source",
        "Soil_N", "Soil_P", "Soil_K", "pH", "Moisture_%", "Temp_C", "Humidity_%", "Rainfall_mm",
        "Predicted_Fertilizer", "Confidence_%", "Product_kg",
        "Rec_N_kg_ha", "Rec_P2O5_kg_ha", "Rec_K2O_kg_ha",
        "DAP_kg", "Urea_kg", "MOP_kg", "Food_Safety_Score",
        "Actual_Yield_kg_ha", "Lab_N", "Lab_P", "Lab_K", "Verified_Fertilizer",
    ])
    for r in rows:
        writer.writerow([
            r.id,
            r.created_at.isoformat() if r.created_at else "",
            r.crop_name, r.soil_type, r.growth_stage, r.area_ha, r.source,
            r.soil_n, r.soil_p, r.soil_k, r.ph, r.moisture, r.air_temp, r.humidity, r.rainfall,
            r.predicted_fertilizer, r.confidence_pct, r.recommended_product_kg,
            r.recommended_n_kg_ha, r.recommended_p2o5_kg_ha, r.recommended_k2o_kg_ha,
            r.dap_kg, r.urea_kg, r.mop_kg, r.food_safety_score,
            r.actual_yield_kg_ha or "", r.lab_n or "", r.lab_p or "", r.lab_k or "",
            r.verified_fertilizer or "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=agrosense_history.csv"},
    )


@router.delete("/clear")
def clear_history(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    deleted_records = db.query(AnalysisRecord).delete()
    deleted_readings = db.query(SensorReading).delete()
    db.commit()
    record_audit_log(
        db,
        user=current_user,
        action="CLEAR_FARM_HISTORY",
        resource="/api/history/clear",
        status_code=200,
        detail=f"Deleted {deleted_records} analysis records and {deleted_readings} sensor readings",
        request=request,
    )
    return {
        "status": "cleared",
        "deleted_records": deleted_records,
        "deleted_readings": deleted_readings,
    }
