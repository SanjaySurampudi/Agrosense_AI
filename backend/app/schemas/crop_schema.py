from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CropBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    category: str = "Field Crop"
    base_n: float = Field(..., ge=0.0, le=400.0)
    base_p2o5: float = Field(..., ge=0.0, le=300.0)
    base_k2o: float = Field(..., ge=0.0, le=300.0)
    max_n: float = Field(default=180.0, ge=0.0, le=500.0)
    max_p2o5: float = Field(default=90.0, ge=0.0, le=400.0)
    max_k2o: float = Field(default=90.0, ge=0.0, le=400.0)
    optimal_ph_min: float = Field(default=5.8, ge=3.5, le=9.5)
    optimal_ph_max: float = Field(default=7.5, ge=3.5, le=9.5)
    optimal_moisture_min: float = Field(default=35.0, ge=0.0, le=100.0)
    optimal_moisture_max: float = Field(default=75.0, ge=0.0, le=100.0)
    active_area_ha: float = Field(default=1.0, gt=0.01, le=500.0)
    current_stage: str = "Vegetative"
    split_stages: str = "Basal (40%), Tillering/Vegetative (35%), Flowering (25%)"
    food_safety_note: str = "Balanced NPK reduces nitrate accumulation and heavy metal surplus."


class CropCreate(CropBase):
    pass


class CropUpdate(BaseModel):
    category: Optional[str] = None
    base_n: Optional[float] = Field(default=None, ge=0.0, le=400.0)
    base_p2o5: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    base_k2o: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    max_n: Optional[float] = None
    max_p2o5: Optional[float] = None
    max_k2o: Optional[float] = None
    active_area_ha: Optional[float] = Field(default=None, gt=0.01, le=500.0)
    current_stage: Optional[str] = None
    split_stages: Optional[str] = None
    food_safety_note: Optional[str] = None


class CropOut(CropBase):
    id: int
    is_core_crop: bool
    created_at: datetime

    model_config = {"from_attributes": True}
