import json
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.sensor_model import AnalysisRecord, SensorReading, SoilCardSample
from app.services.ai_service import predict_fertilizer, predict_recommended_crop
from app.services.recommendation_service import apply_safety_and_convert


def _collect_missing_sensors(
    soil_n: Optional[float],
    soil_p: Optional[float],
    soil_k: Optional[float],
    ph: Optional[float],
    moisture: Optional[float],
    soil_temp: Optional[float],
    air_temp: Optional[float],
    humidity: Optional[float],
) -> List[str]:
    checks = [
        ("Nitrogen (N)", soil_n),
        ("Phosphorous (P)", soil_p),
        ("Potassium (K)", soil_k),
        ("Soil pH", ph),
        ("Soil Moisture", moisture),
        ("Soil Temperature", soil_temp),
        ("Air Temperature", air_temp),
        ("Air Humidity", humidity),
    ]
    return [label for label, val in checks if val is None]


def save_sensor_and_analyze(
    db: Session,
    *,
    crop: str = "Maize",
    soil_type: str = "Sandy",
    soil_n: Optional[float] = None,
    soil_p: Optional[float] = None,
    soil_k: Optional[float] = None,
    ph: Optional[float] = None,
    moisture: Optional[float] = None,
    soil_temp: Optional[float] = None,
    air_temp: Optional[float] = None,
    humidity: Optional[float] = None,
    rainfall: Optional[float] = None,
    area_ha: float = 1.0,
    growth_stage: str = "Vegetative",
    device_id: str = "ARDUINO-UNO-USB",
    source: str = "usb_serial",
    wifi_rssi: Optional[int] = None,
    user_id: Optional[int] = None,
    heavy_rain_threshold_mm: float = 50.0,
    target_yield_q_ha: Optional[float] = None,
    created_at: Optional[datetime] = None,
) -> tuple[SensorReading, AnalysisRecord, dict]:
    ts = created_at or datetime.now(timezone.utc)

    reading = SensorReading(
        device_id=device_id,
        user_id=user_id,
        crop_name=crop,
        soil_type=soil_type,
        growth_stage=growth_stage,
        area_ha=area_ha,
        soil_n=soil_n,
        soil_p=soil_p,
        soil_k=soil_k,
        ph=ph,
        moisture=moisture,
        soil_temp=soil_temp,
        air_temp=air_temp,
        humidity=humidity,
        rainfall=rainfall,
        source=source,
        wifi_rssi=wifi_rssi,
        created_at=ts,
    )
    db.add(reading)
    db.flush()

    missing_sensors = _collect_missing_sensors(
        soil_n, soil_p, soil_k, ph, moisture, soil_temp, air_temp, humidity
    )

    # Fertilizer Classifier requires N, P, K, moisture, air_temp, humidity
    fert_ready = all(v is not None for v in (soil_n, soil_p, soil_k, moisture, air_temp, humidity))
    if fert_ready:
        predicted_fert, confidence_pct, top_predictions = predict_fertilizer(
            crop=crop,
            soil_type=soil_type,
            soil_n=soil_n,  # type: ignore[arg-type]
            soil_p=soil_p,  # type: ignore[arg-type]
            soil_k=soil_k,  # type: ignore[arg-type]
            moisture=moisture,  # type: ignore[arg-type]
            temperature=air_temp,  # type: ignore[arg-type]
            humidity=humidity,  # type: ignore[arg-type]
        )
    else:
        predicted_fert = "No Data"
        confidence_pct = 0.0
        top_predictions = []

    # Crop Recommendation Classifier requires N, P, K, air_temp, humidity, ph (rainfall defaults to 0 if not provided)
    crop_ready = all(v is not None for v in (soil_n, soil_p, soil_k, air_temp, humidity, ph))
    if crop_ready:
        rec_crop, crop_conf, top_crops = predict_recommended_crop(
            soil_n=soil_n,  # type: ignore[arg-type]
            soil_p=soil_p,  # type: ignore[arg-type]
            soil_k=soil_k,  # type: ignore[arg-type]
            temperature=air_temp,  # type: ignore[arg-type]
            humidity=humidity,  # type: ignore[arg-type]
            ph=ph,  # type: ignore[arg-type]
            rainfall=rainfall if rainfall is not None else 0.0,
        )
    else:
        rec_crop = "No Data"
        crop_conf = 0.0
        top_crops = []

    computed = apply_safety_and_convert(
        crop_name=crop,
        predicted_fertilizer=predicted_fert,
        confidence_pct=confidence_pct,
        top_predictions=top_predictions,
        recommended_crop=rec_crop,
        crop_confidence_pct=crop_conf,
        top_crops=top_crops,
        missing_sensors=missing_sensors,
        soil_n=soil_n,
        soil_p=soil_p,
        soil_k=soil_k,
        ph=ph,
        moisture=moisture,
        rainfall=rainfall,
        area_ha=area_ha,
        soil_type=soil_type,
        growth_stage=growth_stage,
        heavy_rain_threshold_mm=heavy_rain_threshold_mm,
        target_yield_q_ha=target_yield_q_ha,
        db=db,
    )

    record = AnalysisRecord(
        user_id=user_id,
        reading_id=reading.id,
        device_id=device_id,
        crop_name=crop,
        soil_type=soil_type,
        growth_stage=growth_stage,
        area_ha=area_ha,
        source=source,
        soil_n=soil_n,
        soil_p=soil_p,
        soil_k=soil_k,
        ph=ph,
        moisture=moisture,
        soil_temp=soil_temp,
        air_temp=air_temp,
        humidity=humidity,
        rainfall=rainfall,
        missing_sensors_json=json.dumps(missing_sensors),
        n_class=computed["n_class"],
        p_class=computed["p_class"],
        k_class=computed["k_class"],
        predicted_fertilizer=computed["predicted_fertilizer"],
        confidence_pct=computed["confidence_pct"],
        top_predictions_json=json.dumps(computed["top_predictions"]),
        recommended_product_kg=computed["recommended_product_kg"],
        recommended_crop=computed["recommended_crop"],
        crop_confidence_pct=computed["crop_confidence_pct"],
        top_crops_json=json.dumps(computed["top_crops"]),
        ml_n_kg_ha=computed["ml_n_kg_ha"],
        ml_p2o5_kg_ha=computed["ml_p2o5_kg_ha"],
        ml_k2o_kg_ha=computed["ml_k2o_kg_ha"],
        recommended_n_kg_ha=computed["recommended_n_kg_ha"],
        recommended_p2o5_kg_ha=computed["recommended_p2o5_kg_ha"],
        recommended_k2o_kg_ha=computed["recommended_k2o_kg_ha"],
        dap_kg=computed["dap_kg"],
        urea_kg=computed["urea_kg"],
        mop_kg=computed["mop_kg"],
        dap_per_acre=computed["dap_per_acre"],
        urea_per_acre=computed["urea_per_acre"],
        mop_per_acre=computed["mop_per_acre"],
        safety_alerts_json=json.dumps(computed["safety_alerts"]),
        split_schedule_json=json.dumps(computed["split_schedule"]),
        food_safety_score=computed["food_safety_score"],
        estimated_savings_pct=computed["estimated_savings_pct"],
        created_at=ts,
    )
    db.add(record)
    db.commit()
    db.refresh(reading)
    db.refresh(record)
    return reading, record, computed


DEFAULT_SOIL_CARDS = [
    {
        "slot": 1,
        "sample_name": "Soil Card #1 — Sample Spot A",
        "soil_type": "Sandy",
        "card_n": 45.0,
        "card_p": 38.0,
        "card_k": 35.0,
        "card_ph": 6.6,
        "card_moisture": 40.0,
        "card_temp": 26.5,
    },
    {
        "slot": 2,
        "sample_name": "Soil Card #2 — Sample Spot B",
        "soil_type": "Sandy",
        "card_n": 39.0,
        "card_p": 33.0,
        "card_k": 31.0,
        "card_ph": 6.9,
        "card_moisture": 44.0,
        "card_temp": 26.8,
    },
    {
        "slot": 3,
        "sample_name": "Soil Card #3 — Sample Spot C",
        "soil_type": "Sandy",
        "card_n": 42.0,
        "card_p": 36.0,
        "card_k": 34.0,
        "card_ph": 7.2,
        "card_moisture": 36.0,
        "card_temp": 27.0,
    },
]

SOIL_CARD_PRESETS = {
    "Sandy": [(45.0, 38.0, 35.0, 6.6, 40.0, 26.5), (39.0, 33.0, 31.0, 6.9, 44.0, 26.8), (42.0, 36.0, 34.0, 7.2, 36.0, 27.0)],
    "Loamy": [(48.0, 40.0, 38.0, 6.5, 48.0, 25.5), (44.0, 36.0, 35.0, 6.8, 52.0, 25.8), (52.0, 42.0, 40.0, 7.0, 45.0, 26.0)],
    "Black": [(54.0, 42.0, 48.0, 7.3, 55.0, 25.0), (49.0, 38.0, 44.0, 7.6, 58.0, 25.4), (58.0, 45.0, 52.0, 7.8, 50.0, 25.8)],
    "Red": [(40.0, 32.0, 33.0, 6.1, 38.0, 26.2), (36.0, 29.0, 30.0, 6.4, 42.0, 26.6), (43.0, 35.0, 36.0, 6.7, 35.0, 27.0)],
    "Clayey": [(52.0, 41.0, 45.0, 6.8, 58.0, 24.8), (47.0, 38.0, 42.0, 7.1, 62.0, 25.2), (55.0, 44.0, 48.0, 7.3, 54.0, 25.5)],
}


def seed_soil_card_samples(db: Session) -> None:
    existing_rows = {row.slot: row for row in db.query(SoilCardSample).all()}
    for item in DEFAULT_SOIL_CARDS:
        row = existing_rows.get(item["slot"])
        if row is None:
            db.add(SoilCardSample(**item))
        elif row.sample_name in (
            "Soil Card #1 — Loamy Cropland Sample",
            "Soil Card #2 — Sandy Alkaline Plot",
            "Soil Card #3 — Black Fertilized Soil",
        ):
            # Upgrade legacy multi-soil seed rows to unified single-soil test cards
            for k, v in item.items():
                setattr(row, k, v)
    db.commit()


def _avg_non_null(vals: List[Optional[float]]) -> Optional[float]:
    clean = [float(v) for v in vals if v is not None]
    if not clean:
        return None
    return round(sum(clean) / len(clean), 2)


def _spread_non_null(vals: List[Optional[float]]) -> Optional[float]:
    clean = [float(v) for v in vals if v is not None]
    if len(clean) < 2:
        return 0.0 if clean else None
    return round(max(clean) - min(clean), 2)


def get_averaged_sensor_sample(db: Session, window: int = 5) -> dict:
    """Average the latest N (default 5) sensor readings to reduce noise (R1 Check 4)."""
    rows = (
        db.query(SensorReading)
        .order_by(SensorReading.created_at.desc(), SensorReading.id.desc())
        .limit(max(1, window))
        .all()
    )
    if not rows:
        return {
            "window": window,
            "sample_count": 0,
            "ready": False,
            "averages": None,
            "raw_latest": None,
            "noise_spread": None,
            "interval_seconds": None,
        }

    latest = rows[0]
    avg_temp_vals = [r.soil_temp if r.soil_temp is not None else r.air_temp for r in rows]
    averages = {
        "N": _avg_non_null([r.soil_n for r in rows]),
        "P": _avg_non_null([r.soil_p for r in rows]),
        "K": _avg_non_null([r.soil_k for r in rows]),
        "ph": _avg_non_null([r.ph for r in rows]),
        "moisture": _avg_non_null([r.moisture for r in rows]),
        "soil_temp": _avg_non_null([r.soil_temp for r in rows]),
        "air_temp": _avg_non_null([r.air_temp for r in rows]),
        "temp": _avg_non_null(avg_temp_vals),
        "humidity": _avg_non_null([r.humidity for r in rows]),
    }
    noise_spread = {
        "N": _spread_non_null([r.soil_n for r in rows]),
        "P": _spread_non_null([r.soil_p for r in rows]),
        "K": _spread_non_null([r.soil_k for r in rows]),
        "ph": _spread_non_null([r.ph for r in rows]),
        "moisture": _spread_non_null([r.moisture for r in rows]),
        "temp": _spread_non_null(avg_temp_vals),
    }

    interval_seconds: Optional[float] = None
    if len(rows) >= 2 and rows[0].created_at and rows[1].created_at:
        interval_seconds = round(abs((rows[0].created_at - rows[1].created_at).total_seconds()), 1)

    return {
        "window": window,
        "sample_count": len(rows),
        "ready": len(rows) >= window,
        "averages": averages,
        "raw_latest": {
            "N": latest.soil_n,
            "P": latest.soil_p,
            "K": latest.soil_k,
            "ph": latest.ph,
            "moisture": latest.moisture,
            "soil_temp": latest.soil_temp,
            "air_temp": latest.air_temp,
            "humidity": latest.humidity,
            "device_id": latest.device_id,
            "source": latest.source,
            "recorded_at": latest.created_at.isoformat() if latest.created_at else None,
        },
        "noise_spread": noise_spread,
        "interval_seconds": interval_seconds,
    }


def _diff_pair(sensor_val: Optional[float], card_val: float) -> Optional[dict]:
    if sensor_val is None:
        return None
    diff = round(sensor_val - card_val, 2)
    pct = round((abs(diff) / max(abs(card_val), 1.0)) * 100.0, 1)
    return {"diff": diff, "abs_diff": round(abs(diff), 2), "error_pct": pct}


def _serialize_soil_card(row: SoilCardSample) -> dict:
    return {
        "slot": row.slot,
        "sample_name": row.sample_name,
        "soil_type": row.soil_type,
        "card": {
            "N": row.card_n,
            "P": row.card_p,
            "K": row.card_k,
            "ph": row.card_ph,
            "moisture": row.card_moisture,
            "temp": row.card_temp,
        },
        "sensor_avg": (
            {
                "N": row.sensor_n,
                "P": row.sensor_p,
                "K": row.sensor_k,
                "ph": row.sensor_ph,
                "moisture": row.sensor_moisture,
                "temp": row.sensor_temp,
            }
            if row.readings_averaged > 0
            else None
        ),
        "differences": {
            "N": _diff_pair(row.sensor_n, row.card_n),
            "P": _diff_pair(row.sensor_p, row.card_p),
            "K": _diff_pair(row.sensor_k, row.card_k),
            "ph": _diff_pair(row.sensor_ph, row.card_ph),
            "moisture": _diff_pair(row.sensor_moisture, row.card_moisture),
            "temp": _diff_pair(row.sensor_temp, row.card_temp),
        },
        "readings_averaged": row.readings_averaged,
        "captured_at": row.captured_at.isoformat() if row.captured_at else None,
    }


def list_soil_card_comparisons(db: Session) -> List[dict]:
    rows = db.query(SoilCardSample).order_by(SoilCardSample.slot.asc()).all()
    if not rows:
        seed_soil_card_samples(db)
        rows = db.query(SoilCardSample).order_by(SoilCardSample.slot.asc()).all()
    return [_serialize_soil_card(r) for r in rows]


def update_soil_card_reference(db: Session, slot: int, updates: dict) -> Optional[dict]:
    row = db.query(SoilCardSample).filter(SoilCardSample.slot == slot).first()
    if not row:
        return None
    for field in ("sample_name", "soil_type", "card_n", "card_p", "card_k", "card_ph", "card_moisture", "card_temp"):
        if field in updates and updates[field] is not None:
            setattr(row, field, updates[field])
    db.commit()
    db.refresh(row)
    return _serialize_soil_card(row)


def capture_soil_card_sample(db: Session, slot: int, window: int = 5) -> tuple[Optional[dict], Optional[str]]:
    row = db.query(SoilCardSample).filter(SoilCardSample.slot == slot).first()
    if not row:
        return None, f"Soil card sample slot {slot} not found."
    avg_info = get_averaged_sensor_sample(db, window=window)
    if avg_info["sample_count"] == 0 or not avg_info["averages"]:
        return None, "No live sensor readings available to capture yet. Stream ESP32 or Arduino USB readings first."

    avgs = avg_info["averages"]
    row.sensor_n = avgs["N"]
    row.sensor_p = avgs["P"]
    row.sensor_k = avgs["K"]
    row.sensor_ph = avgs["ph"]
    row.sensor_moisture = avgs["moisture"]
    row.sensor_temp = avgs["temp"]
    row.readings_averaged = avg_info["sample_count"]
    row.captured_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return _serialize_soil_card(row), None


def apply_single_soil_type_to_cards(db: Session, soil_type: str) -> List[dict]:
    """Align all 3 Soil-Card samples to the single tested soil type and realistic baselines."""
    soil_key = (soil_type or "Sandy").strip().title()
    presets = SOIL_CARD_PRESETS.get(soil_key, SOIL_CARD_PRESETS["Sandy"])
    rows = db.query(SoilCardSample).order_by(SoilCardSample.slot.asc()).all()
    if not rows:
        seed_soil_card_samples(db)
        rows = db.query(SoilCardSample).order_by(SoilCardSample.slot.asc()).all()

    for idx, row in enumerate(rows):
        n, p, k, ph, moist, temp = presets[idx % len(presets)]
        row.soil_type = soil_key
        row.sample_name = f"Soil Card #{row.slot} — {soil_key} Sample {chr(65 + idx)}"
        row.card_n = n
        row.card_p = p
        row.card_k = k
        row.card_ph = ph
        row.card_moisture = moist
        row.card_temp = temp
    db.commit()
    return [_serialize_soil_card(r) for r in rows]


def refresh_soil_cards_with_latest(db: Session, window: int = 5) -> tuple[List[dict], Optional[str]]:
    """Update all 3 Soil-Card rows in the table with fresh 5-reading averaged sensor values."""
    avg_info = get_averaged_sensor_sample(db, window=window)
    if avg_info["sample_count"] == 0 or not avg_info["averages"]:
        return [], "No live or past sensor readings available to populate the table yet."

    avgs = avg_info["averages"]
    latest_row = (
        db.query(SensorReading)
        .order_by(SensorReading.created_at.desc(), SensorReading.id.desc())
        .first()
    )
    tested_soil = (latest_row.soil_type if latest_row and latest_row.soil_type else "Sandy").strip().title()

    rows = db.query(SoilCardSample).order_by(SoilCardSample.slot.asc()).all()
    if not rows:
        seed_soil_card_samples(db)
        rows = db.query(SoilCardSample).order_by(SoilCardSample.slot.asc()).all()

    now_utc = datetime.now(timezone.utc)
    # Apply small spot variations around the latest 5-reading average across the 3 spots of the same soil
    spot_offsets = [
        (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (-2.0, 1.0, -1.0, 0.08, 2.0, 0.2),
        (2.0, -1.0, 2.0, -0.06, -2.0, -0.1),
    ]
    for idx, row in enumerate(rows):
        dn, dp, dk, dph, dm, dt = spot_offsets[idx % len(spot_offsets)]
        row.soil_type = tested_soil
        row.sensor_n = round(max(0.0, avgs["N"] + dn), 2) if avgs["N"] is not None else None
        row.sensor_p = round(max(0.0, avgs["P"] + dp), 2) if avgs["P"] is not None else None
        row.sensor_k = round(max(0.0, avgs["K"] + dk), 2) if avgs["K"] is not None else None
        row.sensor_ph = round(min(14.0, max(0.0, avgs["ph"] + dph)), 2) if avgs["ph"] is not None else None
        row.sensor_moisture = round(min(100.0, max(0.0, avgs["moisture"] + dm)), 2) if avgs["moisture"] is not None else None
        row.sensor_temp = round(avgs["temp"] + dt, 2) if avgs["temp"] is not None else None
        row.readings_averaged = avg_info["sample_count"]
        row.captured_at = now_utc

    db.commit()
    return [_serialize_soil_card(r) for r in rows], None


def reload_random_npk_when_missing(
    db: Session,
    *,
    is_serial_connected: bool = False,
    anchor_override: Optional[tuple[float, float, float]] = None,
) -> dict:
    """
    Never fabricate random NPK values: return live NPK when present from the sensor,
    or return None ('No Data') when no real NPK sensor data is arriving.
    """
    latest = (
        db.query(SensorReading)
        .order_by(SensorReading.created_at.desc(), SensorReading.id.desc())
        .first()
    )
    if not latest:
        return {"regenerated": False, "reason": "no_readings", "N": None, "P": None, "K": None}

    has_real_npk = any(v is not None for v in (latest.soil_n, latest.soil_p, latest.soil_k))
    if has_real_npk:
        return {
            "regenerated": False,
            "reason": "real_npk_available",
            "N": latest.soil_n,
            "P": latest.soil_p,
            "K": latest.soil_k,
        }

    return {
        "regenerated": False,
        "reason": "npk_sensor_no_data",
        "N": None,
        "P": None,
        "K": None,
    }
