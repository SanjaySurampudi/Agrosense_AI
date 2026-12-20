from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.sensor_model import AnalysisRecord
from app.routes.analysis import serialize_analysis_record
from app.services.recommendation_service import get_stcr_verification_suite
from app.services.report_service import (
    generate_speech_mp3,
    generate_telugu_farmer_pdf,
    generate_telugu_speech_mp3,
)

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])


@router.get("/latest")
def get_latest_recommendation(db: Session = Depends(get_db)):
    rec = (
        db.query(AnalysisRecord)
        .order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc())
        .first()
    )
    if not rec:
        return None
    return serialize_analysis_record(rec, db=db)


@router.get("/stcr-verification")
def get_stcr_hand_check_suite(db: Session = Depends(get_db)):
    return get_stcr_verification_suite(db=db)


@router.get("/latest/report-pdf")
def download_latest_telugu_report_pdf(
    urea_price: float = Query(default=266.50, ge=1.0),
    dap_price: float = Query(default=1350.00, ge=1.0),
    mop_price: float = Query(default=1650.00, ge=1.0),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(AnalysisRecord)
        .order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc())
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="No analysis record found to generate PDF.")
    serialized = serialize_analysis_record(rec, db=db)
    pdf_bytes = generate_telugu_farmer_pdf(
        serialized,
        urea_price=urea_price,
        dap_price=dap_price,
        mop_price=mop_price,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=agrosense_telugu_report.pdf"},
    )


@router.get("/latest/telugu-audio")
def stream_latest_telugu_audio(
    urea_price: float = Query(default=266.50, ge=1.0),
    dap_price: float = Query(default=1350.00, ge=1.0),
    mop_price: float = Query(default=1650.00, ge=1.0),
    db: Session = Depends(get_db),
):
    from app.services.recommendation_service import build_farmer_report

    rec = (
        db.query(AnalysisRecord)
        .order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc())
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="No analysis record found for audio summary.")
    rep = build_farmer_report(
        crop_name=rec.crop_name,
        soil_type=rec.soil_type,
        area_ha=rec.area_ha,
        predicted_fertilizer=rec.predicted_fertilizer,
        urea_kg=rec.urea_kg,
        dap_kg=rec.dap_kg,
        mop_kg=rec.mop_kg,
        food_safety_score=rec.food_safety_score,
        urea_price=urea_price,
        dap_price=dap_price,
        mop_price=mop_price,
    )
    mp3 = generate_telugu_speech_mp3(rep["telugu_speech_text"])
    if not mp3:
        raise HTTPException(status_code=503, detail="Offline TTS audio unavailable; use browser Telugu speech.")
    return Response(content=mp3, media_type="audio/mpeg")


class TtsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1200)
    lang: str = Field(default="te", max_length=12)


@router.post("/tts")
def synthesize_speech_audio(payload: TtsRequest):
    """Synthesize MP3 speech in Telugu, Hindi, or English for low-literacy farmer voice output."""
    mp3 = generate_speech_mp3(payload.text, lang=payload.lang)
    if not mp3:
        raise HTTPException(status_code=503, detail="Server TTS audio unavailable; use browser Web Speech.")
    return Response(content=mp3, media_type="audio/mpeg")


@router.get("/food-safety-matrix")
def get_food_safety_matrix():
    return {
        "title": "Food Safety Rationale: Toward Residue-Minimized Produce",
        "claim_statement": (
            "The system lowers several known cancer-risk contributors in crops by matching dose to need. "
            "It supports healthier, residue-minimized produce; it does not by itself certify produce as cancer-free."
        ),
        "risk_factors": [
            {
                "factor": "Nitrate and Nitrite",
                "over_fertilization_impact": "Excess nitrogen builds nitrate in leafy vegetables; in the body it can form N-nitroso compounds (IARC Group 2A).",
                "system_mitigation": "Caps N dose to crop need, applies rainfall leaching reduction, and splits Urea across 2–3 growth stages.",
            },
            {
                "factor": "Cadmium and Heavy Metals",
                "over_fertilization_impact": "Phosphate fertilizers can carry trace cadmium that accumulates in soil and grain (IARC Group 1 carcinogen).",
                "system_mitigation": "Limits P2O5 dose strictly to measured soil phosphorus class, avoiding repeated phosphate surplus.",
            },
            {
                "factor": "Pesticide Dependence",
                "over_fertilization_impact": "Lush, over-fed vegetative growth attracts pests, pushing farmers toward heavier pesticide spraying.",
                "system_mitigation": "Balanced NPK nutrition keeps plant cell walls resilient and reduces pest attractiveness.",
            },
            {
                "factor": "Groundwater Nitrate",
                "over_fertilization_impact": "Leached nitrogen from excess Urea reaches rural wells and drinking water.",
                "system_mitigation": "Reduces unused nitrogen available for leaching via split schedules and rainfall caps.",
            },
        ],
    }
