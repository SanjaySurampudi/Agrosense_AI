from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String

from app.database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="farmer", index=True)
    farm_name = Column(String(150), default="Green Valley Precision Farm")
    location = Column(String(150), default="Telangana, India")
    default_area_ha = Column(Float, default=1.0)
    unit_preference = Column(String(20), default="ha")  # 'ha' or 'acre'
    esp32_device_id = Column(String(80), default="ESP32-FIELD-01")
    heavy_rain_threshold_mm = Column(Float, default=50.0)
    auto_safety_caps = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
