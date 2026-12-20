from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text

from app.database.connection import Base


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(80), index=True, default="ARDUINO-UNO-USB")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    crop_name = Column(String(80), default="Maize")
    soil_type = Column(String(40), default="Sandy")
    growth_stage = Column(String(60), default="Vegetative")
    area_ha = Column(Float, default=1.0)

    # Nullable: None means the individual sensor is disconnected or returned no data
    soil_n = Column(Float, nullable=True)
    soil_p = Column(Float, nullable=True)
    soil_k = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)
    moisture = Column(Float, nullable=True)
    soil_temp = Column(Float, nullable=True)
    air_temp = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    rainfall = Column(Float, nullable=True)

    source = Column(String(30), default="usb_serial")  # usb_serial | esp32 | manual
    wifi_rssi = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reading_id = Column(Integer, ForeignKey("sensor_readings.id"), nullable=True)
    device_id = Column(String(80), default="ARDUINO-UNO-USB")
    crop_name = Column(String(80), index=True, nullable=False)
    soil_type = Column(String(40), default="Sandy")
    growth_stage = Column(String(60), default="Vegetative")
    area_ha = Column(Float, default=1.0)
    source = Column(String(30), default="usb_serial")

    # Nullable sensor snapshots
    soil_n = Column(Float, nullable=True)
    soil_p = Column(Float, nullable=True)
    soil_k = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)
    moisture = Column(Float, nullable=True)
    soil_temp = Column(Float, nullable=True)
    air_temp = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    rainfall = Column(Float, nullable=True)

    missing_sensors_json = Column(Text, default="[]")

    # Fertility classes ('Low' | 'Medium' | 'High' | 'No Data')
    n_class = Column(String(20), nullable=False, default="No Data")
    p_class = Column(String(20), nullable=False, default="No Data")
    k_class = Column(String(20), nullable=False, default="No Data")

    # Fertilizer Classifier Output
    predicted_fertilizer = Column(String(60), default="No Data")
    confidence_pct = Column(Float, default=0.0)
    top_predictions_json = Column(Text, default="[]")
    recommended_product_kg = Column(Float, default=0.0)

    # Crop Recommendation Classifier Output
    recommended_crop = Column(String(60), default="No Data")
    crop_confidence_pct = Column(Float, default=0.0)
    top_crops_json = Column(Text, default="[]")

    # Nutrient Dose (kg/ha)
    ml_n_kg_ha = Column(Float, default=0.0)
    ml_p2o5_kg_ha = Column(Float, default=0.0)
    ml_k2o_kg_ha = Column(Float, default=0.0)
    recommended_n_kg_ha = Column(Float, default=0.0)
    recommended_p2o5_kg_ha = Column(Float, default=0.0)
    recommended_k2o_kg_ha = Column(Float, default=0.0)

    # Practical Fertilizer Product Quantities (for area_ha)
    dap_kg = Column(Float, default=0.0)
    urea_kg = Column(Float, default=0.0)
    mop_kg = Column(Float, default=0.0)
    dap_per_acre = Column(Float, default=0.0)
    urea_per_acre = Column(Float, default=0.0)
    mop_per_acre = Column(Float, default=0.0)

    safety_alerts_json = Column(Text, default="[]")
    split_schedule_json = Column(Text, default="[]")
    food_safety_score = Column(Float, default=0.0)
    estimated_savings_pct = Column(Float, default=0.0)

    # Farmer Feedback Loop
    actual_yield_kg_ha = Column(Float, nullable=True)
    lab_n = Column(Float, nullable=True)
    lab_p = Column(Float, nullable=True)
    lab_k = Column(Float, nullable=True)
    verified_fertilizer = Column(String(60), nullable=True)
    feedback_notes = Column(Text, nullable=True)
    feedback_submitted = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)


class SoilCardSample(Base):
    """Stores 3 Soil-Card Lab Reference Samples and captured 5-reading sensor averages for R1 comparison."""
    __tablename__ = "soil_card_samples"

    id = Column(Integer, primary_key=True, index=True)
    slot = Column(Integer, unique=True, index=True, nullable=False)  # 1, 2, 3
    sample_name = Column(String(120), nullable=False)
    soil_type = Column(String(40), default="Loamy")

    # Soil-Card (Lab Reference) values
    card_n = Column(Float, nullable=False)
    card_p = Column(Float, nullable=False)
    card_k = Column(Float, nullable=False)
    card_ph = Column(Float, nullable=False)
    card_moisture = Column(Float, nullable=False)
    card_temp = Column(Float, nullable=False)

    # Captured 5-reading averaged sensor values (None until captured in demo)
    sensor_n = Column(Float, nullable=True)
    sensor_p = Column(Float, nullable=True)
    sensor_k = Column(Float, nullable=True)
    sensor_ph = Column(Float, nullable=True)
    sensor_moisture = Column(Float, nullable=True)
    sensor_temp = Column(Float, nullable=True)
    readings_averaged = Column(Integer, default=0)
    captured_at = Column(DateTime(timezone=True), nullable=True)
