from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from app.database.connection import Base


class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, index=True, nullable=False)
    category = Column(String(60), default="Field Crop")
    base_n = Column(Float, nullable=False)       # kg/ha
    base_p2o5 = Column(Float, nullable=False)    # kg/ha
    base_k2o = Column(Float, nullable=False)     # kg/ha
    max_n = Column(Float, nullable=False)        # state cap kg/ha
    max_p2o5 = Column(Float, nullable=False)
    max_k2o = Column(Float, nullable=False)
    optimal_ph_min = Column(Float, default=5.8)
    optimal_ph_max = Column(Float, default=7.5)
    optimal_moisture_min = Column(Float, default=35.0)
    optimal_moisture_max = Column(Float, default=75.0)
    active_area_ha = Column(Float, default=1.0)
    current_stage = Column(String(60), default="Vegetative")
    is_core_crop = Column(Boolean, default=True)
    split_stages = Column(Text, default="Basal (40%), Tillering/Vegetative (35%), Flowering (25%)")
    food_safety_note = Column(Text, default="Balanced NPK reduces nitrate accumulation and heavy metal surplus.")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
