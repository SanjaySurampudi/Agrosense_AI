from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AnalysisPredictRequest(BaseModel):
    crop: str = "Maize"
    soil_type: str = "Sandy"
    growth_stage: str = "Vegetative"
    area_ha: float = Field(default=1.0, gt=0.01, le=500.0)
    N: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    P: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    K: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    ph: Optional[float] = Field(default=None, ge=3.0, le=10.0)
    moisture: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    soil_temp: Optional[float] = Field(default=None, ge=-5.0, le=65.0)
    temp: Optional[float] = Field(default=None, ge=-10.0, le=65.0)
    humidity: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rainfall: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    target_yield_q_ha: Optional[float] = Field(default=None, gt=1.0, le=2000.0)
    device_id: str = "MANUAL-WEB"
    source: str = "manual"
    save_record: bool = True


class AnalysisOut(BaseModel):
    id: Optional[int] = None
    device_id: str
    crop_name: str
    soil_type: str
    growth_stage: str
    area_ha: float
    source: str
    soil_n: Optional[float] = None
    soil_p: Optional[float] = None
    soil_k: Optional[float] = None
    ph: Optional[float] = None
    moisture: Optional[float] = None
    soil_temp: Optional[float] = None
    air_temp: Optional[float] = None
    humidity: Optional[float] = None
    rainfall: Optional[float] = None
    missing_sensors: List[str] = []
    required_ph_min: Optional[float] = None
    required_ph_max: Optional[float] = None
    n_class: str
    p_class: str
    k_class: str
    predicted_fertilizer: str
    confidence_pct: float
    top_predictions: List[Dict[str, Any]]
    recommended_product_kg: float
    recommended_crop: str
    crop_confidence_pct: float
    top_crops: List[Dict[str, Any]]
    ml_n_kg_ha: float
    ml_p2o5_kg_ha: float
    ml_k2o_kg_ha: float
    recommended_n_kg_ha: float
    recommended_p2o5_kg_ha: float
    recommended_k2o_kg_ha: float
    dap_kg: float
    urea_kg: float
    mop_kg: float
    dap_per_acre: float
    urea_per_acre: float
    mop_per_acre: float
    safety_alerts: List[Dict[str, Any]]
    split_schedule: List[Dict[str, Any]]
    food_safety_score: float
    estimated_savings_pct: float
    food_safety_breakdown: Dict[str, str]
    stcr_hand_check: Optional[Dict[str, Any]] = None
    dose_explanations: Optional[Dict[str, str]] = None
    farmer_report: Optional[Dict[str, Any]] = None
    actual_yield_kg_ha: Optional[float] = None
    lab_n: Optional[float] = None
    lab_p: Optional[float] = None
    lab_k: Optional[float] = None
    verified_fertilizer: Optional[str] = None
    feedback_notes: Optional[str] = None
    feedback_submitted: bool = False
    created_at: Optional[datetime] = None


class FeedbackCreate(BaseModel):
    actual_yield_kg_ha: Optional[float] = Field(default=None, ge=0.0, le=50000.0)
    lab_n: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    lab_p: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    lab_k: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    verified_fertilizer: Optional[str] = None
    feedback_notes: Optional[str] = None
