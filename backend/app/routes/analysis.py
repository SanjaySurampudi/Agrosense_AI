import json
from datetime import timezone
from typing import Optional
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.database.connection import get_db
from app.models.sensor_model import AnalysisRecord
from app.models.user_model import User
from app.schemas.analysis_schema import AnalysisOut, AnalysisPredictRequest
from app.services.ai_service import (
    get_all_models_info,
    predict_fertilizer,
    predict_recommended_crop,
    retrain_with_feedback,
)
from app.services.audit_service import record_audit_log
from app.services.recommendation_service import (
    apply_safety_and_convert,
    build_dose_explanations,
    build_farmer_report,
    calculate_stcr_doses,
    get_crop_profile,
    get_required_ph_range,
)
from app.services.sensor_service import _collect_missing_sensors, save_sensor_and_analyze

router = APIRouter(prefix="/api/analysis", tags=["AI Analysis"])


def serialize_analysis_record(
    rec: AnalysisRecord, breakdown: Optional[dict] = None, db: Optional[Session] = None
) -> dict:
    alerts = json.loads(rec.safety_alerts_json or "[]")
    splits = json.loads(rec.split_schedule_json or "[]")
    top_preds = json.loads(rec.top_predictions_json or "[]")
    top_crops = json.loads(rec.top_crops_json or "[]")
    missing = json.loads(rec.missing_sensors_json or "[]")
    profile = get_crop_profile(rec.crop_name, db)
    req_ph_min, req_ph_max, _, _, _ = get_required_ph_range(profile, rec.soil_type)
    stcr = calculate_stcr_doses(profile, rec.soil_n, rec.soil_p, rec.soil_k)
    stcr["final_kg_ha"] = {
        "N": rec.recommended_n_kg_ha,
        "P2O5": rec.recommended_p2o5_kg_ha,
        "K2O": rec.recommended_k2o_kg_ha,
    }
    stcr["caps_kg_ha"] = {
        "max_N": profile["max_n"],
        "max_P2O5": profile["max_p2o5"],
        "max_K2O": profile["max_k2o"],
    }
    stcr["rain_adjusted"] = bool(rec.rainfall is not None and rec.rainfall >= 50.0)
    dose_explanations = build_dose_explanations(
        crop_name=profile["name"],
        target_yield_q_ha=stcr["target_yield_q_ha"],
        rec_n=rec.recommended_n_kg_ha,
        rec_p=rec.recommended_p2o5_kg_ha,
        rec_k=rec.recommended_k2o_kg_ha,
        urea_per_acre=rec.urea_per_acre,
        dap_per_acre=rec.dap_per_acre,
        mop_per_acre=rec.mop_per_acre,
        s_n=stcr["soil_test_kg_ha"]["S_N"],
        s_p=stcr["soil_test_kg_ha"]["S_P"],
        s_k=stcr["soil_test_kg_ha"]["S_K"],
        rain_adjusted=stcr["rain_adjusted"],
    )
    farmer_report = build_farmer_report(
        crop_name=profile["name"],
        soil_type=rec.soil_type,
        area_ha=rec.area_ha,
        predicted_fertilizer=rec.predicted_fertilizer,
        urea_kg=rec.urea_kg,
        dap_kg=rec.dap_kg,
        mop_kg=rec.mop_kg,
        food_safety_score=rec.food_safety_score,
    )
    if breakdown is None:
        breakdown = {
            "nitrate_risk": (
                f"Nitrate Control: N dose ({rec.recommended_n_kg_ha:.1f} kg/ha) matched to {rec.crop_name} need "
                f"and split across {len(splits)} stages."
            ),
            "heavy_metal_risk": (
                f"Cadmium Limit: P2O5 sized to {rec.p_class} soil phosphorus ({rec.recommended_p2o5_kg_ha:.1f} kg/ha) "
                "to avoid phosphate-borne cadmium surplus."
            ),
            "pesticide_dependence": "Pest Resilience: Balanced NPK avoids lush over-fed foliage that attracts pests.",
            "groundwater_protection": "Groundwater Protection: Precision rate + rainfall rules minimize leached nitrogen.",
            "disclaimer": "Precision dosing reduces chemical-residue risk factors; produce safety certification requires FSSAI/Codex lab testing.",
        }

    return {
        "id": rec.id,
        "device_id": rec.device_id,
        "crop_name": rec.crop_name,
        "soil_type": rec.soil_type,
        "growth_stage": rec.growth_stage,
        "area_ha": rec.area_ha,
        "source": rec.source,
        "soil_n": rec.soil_n,
        "soil_p": rec.soil_p,
        "soil_k": rec.soil_k,
        "ph": rec.ph,
        "moisture": rec.moisture,
        "soil_temp": rec.soil_temp,
        "air_temp": rec.air_temp,
        "humidity": rec.humidity,
        "rainfall": rec.rainfall,
        "missing_sensors": missing,
        "required_ph_min": req_ph_min,
        "required_ph_max": req_ph_max,
        "n_class": rec.n_class,
        "p_class": rec.p_class,
        "k_class": rec.k_class,
        "predicted_fertilizer": rec.predicted_fertilizer,
        "confidence_pct": rec.confidence_pct,
        "top_predictions": top_preds,
        "recommended_product_kg": rec.recommended_product_kg,
        "recommended_crop": rec.recommended_crop,
        "crop_confidence_pct": rec.crop_confidence_pct,
        "top_crops": top_crops,
        "ml_n_kg_ha": rec.ml_n_kg_ha,
        "ml_p2o5_kg_ha": rec.ml_p2o5_kg_ha,
        "ml_k2o_kg_ha": rec.ml_k2o_kg_ha,
        "recommended_n_kg_ha": rec.recommended_n_kg_ha,
        "recommended_p2o5_kg_ha": rec.recommended_p2o5_kg_ha,
        "recommended_k2o_kg_ha": rec.recommended_k2o_kg_ha,
        "dap_kg": rec.dap_kg,
        "urea_kg": rec.urea_kg,
        "mop_kg": rec.mop_kg,
        "dap_per_acre": rec.dap_per_acre,
        "urea_per_acre": rec.urea_per_acre,
        "mop_per_acre": rec.mop_per_acre,
        "safety_alerts": alerts,
        "split_schedule": splits,
        "food_safety_score": rec.food_safety_score,
        "estimated_savings_pct": rec.estimated_savings_pct,
        "food_safety_breakdown": breakdown,
        "stcr_hand_check": stcr,
        "dose_explanations": dose_explanations,
        "farmer_report": farmer_report,
        "actual_yield_kg_ha": rec.actual_yield_kg_ha,
        "lab_n": rec.lab_n,
        "lab_p": rec.lab_p,
        "lab_k": rec.lab_k,
        "verified_fertilizer": rec.verified_fertilizer,
        "feedback_notes": rec.feedback_notes,
        "feedback_submitted": rec.feedback_submitted,
        "created_at": (
            rec.created_at.replace(tzinfo=timezone.utc).isoformat()
            if rec.created_at and rec.created_at.tzinfo is None
            else (rec.created_at.isoformat() if rec.created_at else None)
        ),
    }


@router.post("/predict", response_model=AnalysisOut)
def run_ai_prediction(
    payload: AnalysisPredictRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "agri_officer", "admin")),
):
    threshold = current_user.heavy_rain_threshold_mm if current_user else 50.0
    if payload.save_record:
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
            user_id=current_user.id,
            heavy_rain_threshold_mm=threshold,
            target_yield_q_ha=payload.target_yield_q_ha,
        )
        record_audit_log(
            db,
            user=current_user,
            action="RUN_AI_ANALYSIS",
            resource=f"/api/analysis/predict#{record.id}",
            status_code=200,
            detail=f"Analyzed {payload.crop} ({payload.soil_type}) -> {record.predicted_fertilizer}",
            request=request,
        )
        return serialize_analysis_record(record, computed["food_safety_breakdown"], db=db)

    missing_sensors = _collect_missing_sensors(
        payload.N, payload.P, payload.K, payload.ph,
        payload.moisture, payload.soil_temp, payload.temp, payload.humidity
    )

    fert_ready = all(v is not None for v in (payload.N, payload.P, payload.K, payload.moisture, payload.temp, payload.humidity))
    if fert_ready:
        predicted_fert, confidence_pct, top_predictions = predict_fertilizer(
            crop=payload.crop,
            soil_type=payload.soil_type,
            soil_n=payload.N,  # type: ignore[arg-type]
            soil_p=payload.P,  # type: ignore[arg-type]
            soil_k=payload.K,  # type: ignore[arg-type]
            moisture=payload.moisture,  # type: ignore[arg-type]
            temperature=payload.temp,  # type: ignore[arg-type]
            humidity=payload.humidity,  # type: ignore[arg-type]
        )
    else:
        predicted_fert, confidence_pct, top_predictions = "No Data", 0.0, []

    crop_ready = all(v is not None for v in (payload.N, payload.P, payload.K, payload.temp, payload.humidity, payload.ph))
    if crop_ready:
        rec_crop, crop_conf, top_crops = predict_recommended_crop(
            soil_n=payload.N,  # type: ignore[arg-type]
            soil_p=payload.P,  # type: ignore[arg-type]
            soil_k=payload.K,  # type: ignore[arg-type]
            temperature=payload.temp,  # type: ignore[arg-type]
            humidity=payload.humidity,  # type: ignore[arg-type]
            ph=payload.ph,  # type: ignore[arg-type]
            rainfall=payload.rainfall if payload.rainfall is not None else 0.0,
        )
    else:
        rec_crop, crop_conf, top_crops = "No Data", 0.0, []

    computed = apply_safety_and_convert(
        crop_name=payload.crop,
        predicted_fertilizer=predicted_fert,
        confidence_pct=confidence_pct,
        top_predictions=top_predictions,
        recommended_crop=rec_crop,
        crop_confidence_pct=crop_conf,
        top_crops=top_crops,
        missing_sensors=missing_sensors,
        soil_n=payload.N,
        soil_p=payload.P,
        soil_k=payload.K,
        ph=payload.ph,
        moisture=payload.moisture,
        rainfall=payload.rainfall,
        area_ha=payload.area_ha,
        soil_type=payload.soil_type,
        growth_stage=payload.growth_stage,
        heavy_rain_threshold_mm=threshold,
        target_yield_q_ha=payload.target_yield_q_ha,
        db=db,
    )
    return {
        "id": None,
        "device_id": payload.device_id,
        "crop_name": payload.crop,
        "soil_type": payload.soil_type,
        "growth_stage": payload.growth_stage,
        "area_ha": payload.area_ha,
        "source": payload.source,
        "soil_n": payload.N,
        "soil_p": payload.P,
        "soil_k": payload.K,
        "ph": payload.ph,
        "moisture": payload.moisture,
        "soil_temp": payload.soil_temp,
        "air_temp": payload.temp,
        "humidity": payload.humidity,
        "rainfall": payload.rainfall,
        **computed,
    }


@router.get("/model-info")
def get_model_info():
    return get_all_models_info()


@router.post("/retrain")
def trigger_retrain(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agri_officer", "admin")),
):
    metrics = retrain_with_feedback(db)
    record_audit_log(
        db,
        user=current_user,
        action="RETRAIN_ML_MODEL",
        resource="/api/analysis/retrain",
        status_code=200,
        detail=f"Retrained model using verified feedback samples (accuracy={metrics.get('accuracy_pct', 'n/a')}%)",
        request=request,
    )
    return {"status": "retrained", "metrics": metrics}
