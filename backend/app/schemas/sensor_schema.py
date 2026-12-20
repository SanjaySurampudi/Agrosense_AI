from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class SensorReadingCreate(BaseModel):
    device_id: str = "ARDUINO-UNO-USB"
    crop_name: str = Field(default="Maize", alias="crop")
    soil_type: str = "Sandy"
    growth_stage: str = "Vegetative"
    area_ha: float = Field(default=1.0, gt=0.01, le=500.0)

    # Optional so any disconnected / failed individual sensor stays None ('No data')
    N: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    P: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    K: Optional[float] = Field(default=None, ge=0.0, le=1200.0)
    ph: Optional[float] = Field(default=None, ge=3.0, le=10.0)
    moisture: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    soil_temp: Optional[float] = Field(default=None, ge=-5.0, le=65.0)
    temp: Optional[float] = Field(default=None, ge=-10.0, le=65.0)
    humidity: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rainfall: Optional[float] = Field(default=None, ge=0.0, le=500.0)

    source: str = "usb_serial"
    wifi_rssi: Optional[int] = None

    model_config = {"populate_by_name": True}


class SensorReadingOut(BaseModel):
    id: int
    device_id: str
    crop_name: str
    soil_type: str
    growth_stage: str
    area_ha: float
    soil_n: Optional[float] = None
    soil_p: Optional[float] = None
    soil_k: Optional[float] = None
    ph: Optional[float] = None
    moisture: Optional[float] = None
    soil_temp: Optional[float] = None
    air_temp: Optional[float] = None
    humidity: Optional[float] = None
    rainfall: Optional[float] = None
    source: str
    wifi_rssi: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}
