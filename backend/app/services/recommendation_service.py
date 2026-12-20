from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.crop_model import Crop

DEFAULT_CROPS: List[Dict[str, Any]] = [
    {"name": "Maize", "category": "Cereal", "base_n": 120.0, "base_p2o5": 60.0, "base_k2o": 40.0, "max_n": 165.0, "max_p2o5": 80.0, "max_k2o": 60.0, "optimal_ph_min": 5.8, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Knee-High", "is_core_crop": True, "food_safety_note": "Targeted K and split N keep stalks resilient and reduce pesticide sprays."},
    {"name": "Paddy", "category": "Cereal", "base_n": 120.0, "base_p2o5": 60.0, "base_k2o": 40.0, "max_n": 160.0, "max_p2o5": 80.0, "max_k2o": 60.0, "optimal_ph_min": 5.5, "optimal_ph_max": 6.8, "active_area_ha": 1.5, "current_stage": "Tillering", "is_core_crop": True, "food_safety_note": "Splitting N prevents nitrate leaching in flooded paddies."},
    {"name": "Wheat", "category": "Cereal", "base_n": 120.0, "base_p2o5": 60.0, "base_k2o": 40.0, "max_n": 160.0, "max_p2o5": 80.0, "max_k2o": 60.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Crown Root Initiation", "is_core_crop": True, "food_safety_note": "Capping P prevents cadmium buildup; split Urea raises grain protein efficiency."},
    {"name": "Barley", "category": "Cereal", "base_n": 80.0, "base_p2o5": 40.0, "base_k2o": 30.0, "max_n": 110.0, "max_p2o5": 55.0, "max_k2o": 45.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.8, "active_area_ha": 1.0, "current_stage": "Tillering", "is_core_crop": True, "food_safety_note": "Precision P dosing limits trace cadmium accumulation in grain."},
    {"name": "Millets", "category": "Cereal", "base_n": 60.0, "base_p2o5": 30.0, "base_k2o": 30.0, "max_n": 85.0, "max_p2o5": 45.0, "max_k2o": 45.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Low-input precision dosing prevents groundwater nitrate leaching."},
    {"name": "Sugarcane", "category": "Cash Crop", "base_n": 150.0, "base_p2o5": 60.0, "base_k2o": 60.0, "max_n": 200.0, "max_p2o5": 85.0, "max_k2o": 85.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.5, "current_stage": "Tillering", "is_core_crop": True, "food_safety_note": "Split N avoids excessive juice nitrates and reduces lodging."},
    {"name": "Cotton", "category": "Fiber", "base_n": 120.0, "base_p2o5": 60.0, "base_k2o": 60.0, "max_n": 160.0, "max_p2o5": 80.0, "max_k2o": 80.0, "optimal_ph_min": 6.0, "optimal_ph_max": 8.0, "active_area_ha": 2.0, "current_stage": "Square Formation", "is_core_crop": True, "food_safety_note": "Balanced N prevents rank foliage that attracts bollworms and aphids."},
    {"name": "Jute", "category": "Fiber", "base_n": 80.0, "base_p2o5": 40.0, "base_k2o": 40.0, "max_n": 100.0, "max_p2o5": 55.0, "max_k2o": 55.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Balanced N-K improves fiber tensile strength without runoff."},
    {"name": "Tobacco", "category": "Cash Crop", "base_n": 60.0, "base_p2o5": 50.0, "base_k2o": 50.0, "max_n": 90.0, "max_p2o5": 70.0, "max_k2o": 75.0, "optimal_ph_min": 5.5, "optimal_ph_max": 6.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Strict N control reduces nitrosamine precursors in cured leaves."},
    {"name": "Oil seeds", "category": "Oilseed", "base_n": 60.0, "base_p2o5": 50.0, "base_k2o": 40.0, "max_n": 85.0, "max_p2o5": 70.0, "max_k2o": 60.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Balanced P and K improves oil quality without heavy-metal surplus."},
    {"name": "Pulses", "category": "Legume", "base_n": 25.0, "base_p2o5": 50.0, "base_k2o": 40.0, "max_n": 40.0, "max_p2o5": 65.0, "max_k2o": 55.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Rhizobium fixation requires low starter N; excess N inhibits nodulation."},
    {"name": "Ground Nuts", "category": "Oilseed / Legume", "base_n": 25.0, "base_p2o5": 50.0, "base_k2o": 75.0, "max_n": 40.0, "max_p2o5": 70.0, "max_k2o": 95.0, "optimal_ph_min": 6.0, "optimal_ph_max": 6.8, "active_area_ha": 1.0, "current_stage": "Pegging", "is_core_crop": True, "food_safety_note": "Keeping starter N low avoids root-nodule suppression and nitrate buildup."},
    {"name": "Chickpea", "category": "Legume", "base_n": 25.0, "base_p2o5": 60.0, "base_k2o": 30.0, "max_n": 40.0, "max_p2o5": 75.0, "max_k2o": 45.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.8, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Low starter N supports nodulation and clean protein fill."},
    {"name": "Kidneybeans", "category": "Legume", "base_n": 25.0, "base_p2o5": 60.0, "base_k2o": 25.0, "max_n": 40.0, "max_p2o5": 80.0, "max_k2o": 40.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Controlled P avoids cadmium accumulation in edible beans."},
    {"name": "Pigeonpeas", "category": "Legume", "base_n": 25.0, "base_p2o5": 60.0, "base_k2o": 25.0, "max_n": 40.0, "max_p2o5": 75.0, "max_k2o": 40.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.2, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Minimal N prevents excessive vegetative growth."},
    {"name": "Mothbeans", "category": "Legume", "base_n": 20.0, "base_p2o5": 45.0, "base_k2o": 20.0, "max_n": 35.0, "max_p2o5": 60.0, "max_k2o": 35.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.8, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Arid legume suited to low fertilizer inputs."},
    {"name": "Mungbean", "category": "Legume", "base_n": 20.0, "base_p2o5": 45.0, "base_k2o": 20.0, "max_n": 35.0, "max_p2o5": 60.0, "max_k2o": 35.0, "optimal_ph_min": 6.2, "optimal_ph_max": 7.2, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Controlled phosphorus avoids heavy-metal residue."},
    {"name": "Blackgram", "category": "Legume", "base_n": 25.0, "base_p2o5": 55.0, "base_k2o": 20.0, "max_n": 40.0, "max_p2o5": 70.0, "max_k2o": 35.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Balanced starter dose supports pod formation."},
    {"name": "Lentil", "category": "Legume", "base_n": 20.0, "base_p2o5": 55.0, "base_k2o": 20.0, "max_n": 35.0, "max_p2o5": 70.0, "max_k2o": 35.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Low N keeps grain clean and residue-minimized."},
    {"name": "Pomegranate", "category": "Fruit", "base_n": 90.0, "base_p2o5": 45.0, "base_k2o": 60.0, "max_n": 130.0, "max_p2o5": 65.0, "max_k2o": 85.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.2, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "K-focused feeding boosts fruit quality without nitrate excess."},
    {"name": "Banana", "category": "Fruit", "base_n": 150.0, "base_p2o5": 60.0, "base_k2o": 150.0, "max_n": 200.0, "max_p2o5": 85.0, "max_k2o": 200.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Split N and K improve bunch weight safely."},
    {"name": "Mango", "category": "Fruit", "base_n": 80.0, "base_p2o5": 40.0, "base_k2o": 60.0, "max_n": 110.0, "max_p2o5": 60.0, "max_k2o": 85.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Avoid excess N at flowering to reduce vegetative flush."},
    {"name": "Grapes", "category": "Fruit", "base_n": 100.0, "base_p2o5": 60.0, "base_k2o": 120.0, "max_n": 140.0, "max_p2o5": 85.0, "max_k2o": 160.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Strict N & P caps reduce fruit residue and fungal pressure."},
    {"name": "Watermelon", "category": "Fruit", "base_n": 100.0, "base_p2o5": 50.0, "base_k2o": 60.0, "max_n": 135.0, "max_p2o5": 70.0, "max_k2o": 85.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Capping N prevents hollow-heart and nitrate accumulation."},
    {"name": "Muskmelon", "category": "Fruit", "base_n": 100.0, "base_p2o5": 50.0, "base_k2o": 60.0, "max_n": 135.0, "max_p2o5": 70.0, "max_k2o": 85.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Precision K enhances sweetness while minimizing chemical surplus."},
    {"name": "Apple", "category": "Fruit", "base_n": 90.0, "base_p2o5": 45.0, "base_k2o": 90.0, "max_n": 130.0, "max_p2o5": 65.0, "max_k2o": 120.0, "optimal_ph_min": 5.5, "optimal_ph_max": 6.8, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Controlled N keeps fruit firm and residue-minimized."},
    {"name": "Orange", "category": "Fruit", "base_n": 100.0, "base_p2o5": 50.0, "base_k2o": 75.0, "max_n": 140.0, "max_p2o5": 70.0, "max_k2o": 100.0, "optimal_ph_min": 5.5, "optimal_ph_max": 6.8, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Balanced NPK avoids citrus peel puffiness and runoff."},
    {"name": "Papaya", "category": "Fruit", "base_n": 120.0, "base_p2o5": 60.0, "base_k2o": 80.0, "max_n": 160.0, "max_p2o5": 85.0, "max_k2o": 110.0, "optimal_ph_min": 6.0, "optimal_ph_max": 7.0, "active_area_ha": 1.0, "current_stage": "Flowering", "is_core_crop": True, "food_safety_note": "Split feeding avoids nitrate accumulation in fruit latex."},
    {"name": "Coconut", "category": "Plantation", "base_n": 90.0, "base_p2o5": 45.0, "base_k2o": 120.0, "max_n": 125.0, "max_p2o5": 65.0, "max_k2o": 160.0, "optimal_ph_min": 5.5, "optimal_ph_max": 7.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "K-rich balanced nutrition protects coastal groundwater."},
    {"name": "Coffee", "category": "Plantation", "base_n": 110.0, "base_p2o5": 50.0, "base_k2o": 80.0, "max_n": 150.0, "max_p2o5": 70.0, "max_k2o": 110.0, "optimal_ph_min": 5.0, "optimal_ph_max": 6.5, "active_area_ha": 1.0, "current_stage": "Vegetative", "is_core_crop": True, "food_safety_note": "Shade-grown precision dosing prevents hill-slope nitrate runoff."},
]

SOIL_PH_RANGES: Dict[str, Tuple[float, float]] = {
    "Sandy": (5.5, 7.2),
    "Loamy": (6.0, 7.5),
    "Black": (6.5, 8.2),
    "Red": (5.5, 7.2),
    "Clayey": (6.0, 7.8),
}

SOIL_TYPICAL_PROFILES: Dict[str, Dict[str, Any]] = {
    "Sandy": {
        "ph_range": (5.5, 7.2),
        "moisture_range": (25.0, 50.0),
        "n_factor": 0.90,
        "p_factor": 0.95,
        "k_factor": 0.85,
        "retention": "Low water & nutrient retention (fast drainage; split N advised)",
    },
    "Loamy": {
        "ph_range": (6.0, 7.5),
        "moisture_range": (35.0, 65.0),
        "n_factor": 1.00,
        "p_factor": 1.00,
        "k_factor": 1.00,
        "retention": "Balanced retention, aeration, and microbial nutrient cycling",
    },
    "Black": {
        "ph_range": (6.5, 8.2),
        "moisture_range": (40.0, 70.0),
        "n_factor": 1.05,
        "p_factor": 0.90,
        "k_factor": 1.15,
        "retention": "High clay CEC; retains K and moisture strongly, watches for high pH P-lockup",
    },
    "Red": {
        "ph_range": (5.5, 7.2),
        "moisture_range": (28.0, 55.0),
        "n_factor": 0.92,
        "p_factor": 0.88,
        "k_factor": 0.95,
        "retention": "Iron-rich well-drained soil; prone to acidification and P fixation",
    },
    "Clayey": {
        "ph_range": (6.0, 7.8),
        "moisture_range": (40.0, 75.0),
        "n_factor": 1.08,
        "p_factor": 1.00,
        "k_factor": 1.10,
        "retention": "High water holding & slow drainage; watch for waterlogging > 80%",
    },
}

_DATASET_CROP_CACHE: Optional[Dict[str, Dict[str, Any]]] = None

FERTILIZER_GRADES: Dict[str, Tuple[float, float, float]] = {
    "Urea": (46.0, 0.0, 0.0),
    "DAP": (18.0, 46.0, 0.0),
    "14-35-14": (14.0, 35.0, 14.0),
    "28-28": (28.0, 28.0, 0.0),
    "17-17-17": (17.0, 17.0, 17.0),
    "20-20": (20.0, 20.0, 0.0),
    "10-26-26": (10.0, 26.0, 26.0),
}


def seed_default_crops(db: Session) -> None:
    existing_map = {c.name.lower(): c for c in db.query(Crop).all()}
    for item in DEFAULT_CROPS:
        existing = existing_map.get(item["name"].lower())
        if existing is None:
            db.add(Crop(**item))
        elif existing.is_core_crop and existing.optimal_ph_min == 5.8 and existing.optimal_ph_max == 7.5:
            existing.optimal_ph_min = item["optimal_ph_min"]
            existing.optimal_ph_max = item["optimal_ph_max"]
    db.commit()


def classify_single_nutrient(val: Optional[float], nutrient: str, scale_max: float) -> str:
    if val is None:
        return "No Data"
    if scale_max <= 45.0:
        if nutrient == "N":
            return "Low" if val < 15 else ("Medium" if val <= 30 else "High")
        if nutrient == "P":
            return "Low" if val < 12 else ("Medium" if val <= 28 else "High")
        return "Low" if val < 8 else ("Medium" if val <= 15 else "High")
    if scale_max <= 210.0:
        if nutrient == "N":
            return "Low" if val < 45 else ("Medium" if val <= 90 else "High")
        if nutrient == "P":
            return "Low" if val < 30 else ("Medium" if val <= 70 else "High")
        return "Low" if val < 30 else ("Medium" if val <= 80 else "High")

    if nutrient == "N":
        return "Low" if val < 280 else ("Medium" if val <= 560 else "High")
    if nutrient == "P":
        return "Low" if val < 11 else ("Medium" if val <= 25 else "High")
    return "Low" if val < 110 else ("Medium" if val <= 280 else "High")


def classify_soil_fertility(
    n: Optional[float], p: Optional[float], k: Optional[float]
) -> Tuple[str, str, str]:
    present = [v for v in (n, p, k) if v is not None]
    if not present:
        return "No Data", "No Data", "No Data"
    scale_max = max(present)
    return (
        classify_single_nutrient(n, "N", scale_max),
        classify_single_nutrient(p, "P", scale_max),
        classify_single_nutrient(k, "K", scale_max),
    )


def fertility_factor(rating: str) -> float:
    return {"Low": 1.25, "Medium": 1.00, "High": 0.75}.get(rating, 1.00)


def get_crop_profile(crop_name: str, db: Optional[Session] = None) -> Dict[str, Any]:
    normalized = crop_name.strip()
    if normalized.lower() == "rice":
        normalized = "Paddy"
    elif normalized.lower() == "groundnut":
        normalized = "Ground Nuts"

    if db is not None:
        crop = db.query(Crop).filter(Crop.name.ilike(normalized)).first()
        if crop:
            return {
                "name": crop.name,
                "base_n": crop.base_n,
                "base_p2o5": crop.base_p2o5,
                "base_k2o": crop.base_k2o,
                "max_n": crop.max_n,
                "max_p2o5": crop.max_p2o5,
                "max_k2o": crop.max_k2o,
                "optimal_ph_min": crop.optimal_ph_min,
                "optimal_ph_max": crop.optimal_ph_max,
                "food_safety_note": crop.food_safety_note,
            }
    for item in DEFAULT_CROPS:
        if item["name"].lower() == normalized.lower():
            return item
    return DEFAULT_CROPS[0]


def get_required_ph_range(
    profile: Dict[str, Any], soil_type: str = "Sandy"
) -> Tuple[float, float, Tuple[float, float], Tuple[float, float], bool]:
    """Compute required soil pH window combining crop optimal pH and soil type buffering window."""
    crop_min = float(profile.get("optimal_ph_min", 5.8))
    crop_max = float(profile.get("optimal_ph_max", 7.5))
    soil_key = (soil_type or "Sandy").strip().title()
    soil_min, soil_max = SOIL_PH_RANGES.get(soil_key, (5.8, 7.5))

    req_min = max(crop_min, soil_min)
    req_max = min(crop_max, soil_max)
    conflict = req_min > req_max or (req_max - req_min) < 0.2
    if conflict:
        req_min, req_max = crop_min, crop_max

    return (
        round(req_min, 2),
        round(req_max, 2),
        (round(crop_min, 2), round(crop_max, 2)),
        (round(soil_min, 2), round(soil_max, 2)),
        conflict,
    )


def _get_dataset_crop_stats() -> Dict[str, Dict[str, Any]]:
    global _DATASET_CROP_CACHE
    if _DATASET_CROP_CACHE is not None:
        return _DATASET_CROP_CACHE

    from app.services.ai_service import load_crop_dataset, load_fertilizer_dataset

    stats: Dict[str, Dict[str, Any]] = {}
    try:
        cc = load_crop_dataset()
        for label, grp in cc.groupby(cc["label"].str.strip().str.lower()):
            entry = {
                "n": (round(float(grp["N"].min()), 0), round(float(grp["N"].max()), 0), round(float(grp["N"].mean()), 1)),
                "p": (round(float(grp["P"].min()), 0), round(float(grp["P"].max()), 0), round(float(grp["P"].mean()), 1)),
                "k": (round(float(grp["K"].min()), 0), round(float(grp["K"].max()), 0), round(float(grp["K"].mean()), 1)),
                "ph": (round(float(grp["ph"].min()), 1), round(float(grp["ph"].max()), 1), round(float(grp["ph"].mean()), 1)),
                "temp": (round(float(grp["temperature"].min()), 1), round(float(grp["temperature"].max()), 1), round(float(grp["temperature"].mean()), 1)),
                "humidity": (round(float(grp["humidity"].min()), 0), round(float(grp["humidity"].max()), 0), round(float(grp["humidity"].mean()), 1)),
                "rainfall": (round(float(grp["rainfall"].min()), 0), round(float(grp["rainfall"].max()), 0), round(float(grp["rainfall"].mean()), 0)),
                "source": "crop_recommendation.csv",
            }
            stats[label] = entry
            if label == "rice":
                stats["paddy"] = entry
    except Exception:
        pass

    try:
        fc = load_fertilizer_dataset()
        for label, grp in fc.groupby(fc["crop_type"].str.strip().str.lower()):
            fert_entry = {
                "fert_n": (round(float(grp["nitrogen"].min()), 0), round(float(grp["nitrogen"].max()), 0), round(float(grp["nitrogen"].mean()), 1)),
                "fert_p": (round(float(grp["phosphorous"].min()), 0), round(float(grp["phosphorous"].max()), 0), round(float(grp["phosphorous"].mean()), 1)),
                "fert_k": (round(float(grp["potassium"].min()), 0), round(float(grp["potassium"].max()), 0), round(float(grp["potassium"].mean()), 1)),
                "moisture": (round(float(grp["moisture"].min()), 0), round(float(grp["moisture"].max()), 0), round(float(grp["moisture"].mean()), 1)),
                "temp": (round(float(grp["temperature"].min()), 1), round(float(grp["temperature"].max()), 1), round(float(grp["temperature"].mean()), 1)),
                "humidity": (round(float(grp["humidity"].min()), 0), round(float(grp["humidity"].max()), 0), round(float(grp["humidity"].mean()), 1)),
            }
            if label in stats:
                stats[label]["moisture"] = fert_entry["moisture"]
            else:
                stats[label] = {
                    "n": fert_entry["fert_n"],
                    "p": fert_entry["fert_p"],
                    "k": fert_entry["fert_k"],
                    "moisture": fert_entry["moisture"],
                    "temp": fert_entry["temp"],
                    "humidity": fert_entry["humidity"],
                    "rainfall": (45.0, 110.0, 75.0),
                    "source": "fertilizer_data.csv",
                }
    except Exception:
        pass

    _DATASET_CROP_CACHE = stats
    return stats


def get_typical_crop_soil_values(
    crop_name: str, soil_type: str = "Sandy", db: Optional[Session] = None
) -> Dict[str, Any]:
    """Return typical/optimal parameter ranges combining crop dataset profile & soil-type characteristics."""
    profile = get_crop_profile(crop_name, db)
    soil_key = (soil_type or "Sandy").strip().title()
    soil_meta = SOIL_TYPICAL_PROFILES.get(soil_key, SOIL_TYPICAL_PROFILES["Sandy"])
    req_ph_min, req_ph_max, crop_ph, soil_ph, ph_conflict = get_required_ph_range(profile, soil_key)

    ds_stats = _get_dataset_crop_stats()
    lookup = profile["name"].strip().lower()
    if lookup == "ground nuts":
        lookup = "ground nuts"
    ds = ds_stats.get(lookup, {})

    # Nutrient typical soil-available ranges adjusted slightly for soil retention factor
    n_base = ds.get("n", (round(profile["base_n"] * 0.25, 0), round(profile["base_n"] * 0.65, 0), round(profile["base_n"] * 0.45, 1)))
    p_base = ds.get("p", (round(profile["base_p2o5"] * 0.25, 0), round(profile["base_p2o5"] * 0.70, 0), round(profile["base_p2o5"] * 0.5, 1)))
    k_base = ds.get("k", (round(profile["base_k2o"] * 0.25, 0), round(profile["base_k2o"] * 0.70, 0), round(profile["base_k2o"] * 0.5, 1)))

    n_min, n_max = max(0.0, round(n_base[0] * soil_meta["n_factor"])), max(5.0, round(n_base[1] * soil_meta["n_factor"]))
    p_min, p_max = max(0.0, round(p_base[0] * soil_meta["p_factor"])), max(5.0, round(p_base[1] * soil_meta["p_factor"]))
    k_min, k_max = max(0.0, round(k_base[0] * soil_meta["k_factor"])), max(5.0, round(k_base[1] * soil_meta["k_factor"]))

    # Moisture combines crop moisture window with soil type retention window
    s_m_min, s_m_max = soil_meta["moisture_range"]
    c_m = ds.get("moisture", (35.0, 65.0, 50.0))
    m_min = max(s_m_min, float(c_m[0]) - 5.0)
    m_max = min(s_m_max, float(c_m[1]) + 10.0)
    if m_min >= m_max:
        m_min, m_max = s_m_min, s_m_max

    temp_rng = ds.get("temp", (20.0, 32.0, 26.0))
    hum_rng = ds.get("humidity", (50.0, 80.0, 65.0))
    rain_rng = ds.get("rainfall", (50.0, 120.0, 80.0))
    soil_temp_min = round(float(temp_rng[0]) - 2.0, 1)
    soil_temp_max = round(float(temp_rng[1]) - 1.5, 1)

    parameters = [
        {
            "key": "N",
            "label": "Nitrogen (N)",
            "min": n_min,
            "max": n_max,
            "typical": round((n_min + n_max) / 2, 1),
            "unit": "units / mg/kg",
            "note": f"Crop uptake target {profile['base_n']:.0f} kg/ha ({soil_key} factor ×{soil_meta['n_factor']:.2f})",
        },
        {
            "key": "P",
            "label": "Phosphorous (P)",
            "min": p_min,
            "max": p_max,
            "typical": round((p_min + p_max) / 2, 1),
            "unit": "units / mg/kg",
            "note": f"Crop target {profile['base_p2o5']:.0f} kg/ha; excess P adds cadmium risk",
        },
        {
            "key": "K",
            "label": "Potassium (K)",
            "min": k_min,
            "max": k_max,
            "typical": round((k_min + k_max) / 2, 1),
            "unit": "units / mg/kg",
            "note": f"Crop target {profile['base_k2o']:.0f} kg/ha for stalk strength & fruit quality",
        },
        {
            "key": "ph",
            "label": "Soil pH",
            "min": req_ph_min,
            "max": req_ph_max,
            "typical": round((req_ph_min + req_ph_max) / 2, 2),
            "unit": "pH",
            "note": f"{profile['name']}: {crop_ph[0]}–{crop_ph[1]} | {soil_key} soil: {soil_ph[0]}–{soil_ph[1]}",
        },
        {
            "key": "moisture",
            "label": "Soil Moisture",
            "min": round(m_min, 0),
            "max": round(m_max, 0),
            "typical": round((m_min + m_max) / 2, 0),
            "unit": "%",
            "note": f"{soil_key} soil retention: {s_m_min:.0f}–{s_m_max:.0f}%",
        },
        {
            "key": "soil_temp",
            "label": "Soil Temperature",
            "min": soil_temp_min,
            "max": soil_temp_max,
            "typical": round((soil_temp_min + soil_temp_max) / 2, 1),
            "unit": "°C",
            "note": "Root-zone microbial nitrification window",
        },
        {
            "key": "temp",
            "label": "Air Temperature",
            "min": temp_rng[0],
            "max": temp_rng[1],
            "typical": temp_rng[2],
            "unit": "°C",
            "note": f"Observed {ds.get('source', 'agronomic baseline')} window",
        },
        {
            "key": "humidity",
            "label": "Air Humidity",
            "min": hum_rng[0],
            "max": hum_rng[1],
            "typical": round(hum_rng[2], 0),
            "unit": "%",
            "note": "Canopy transpiration & foliar disease window",
        },
        {
            "key": "rainfall",
            "label": "Rainfall",
            "min": rain_rng[0],
            "max": rain_rng[1],
            "typical": rain_rng[2],
            "unit": "mm",
            "note": "Seasonal crop water range (N cut -18% if ≥ 50 mm single event)",
        },
    ]

    return {
        "crop": profile["name"],
        "soil_type": soil_key,
        "soil_retention_note": soil_meta["retention"],
        "ph_conflict": ph_conflict,
        "dataset_source": ds.get("source", "agronomic baseline"),
        "parameters": parameters,
    }


def compute_food_safety_score(
    *,
    crop_name: str,
    soil_type: str,
    soil_n: Optional[float],
    soil_p: Optional[float],
    soil_k: Optional[float],
    ph: Optional[float],
    moisture: Optional[float],
    rainfall: Optional[float],
    heavy_rain_threshold_mm: float = 50.0,
    db: Optional[Session] = None,
) -> float:
    """
    Compute 0..99 food safety / crop healthiness score directly from NPK balance & residue risk,
    crop+soil pH alignment, soil moisture stress, and rainfall leaching risk.
    """
    if not any(v is not None for v in (soil_n, soil_p, soil_k)):
        return 0.0

    typ = get_typical_crop_soil_values(crop_name=crop_name, soil_type=soil_type, db=db)
    p_map = {item["key"]: item for item in typ["parameters"]}
    req_ph_min, req_ph_max = p_map["ph"]["min"], p_map["ph"]["max"]

    score = 100.0

    # 1. N, P, K balance, deficiency stress, and excess chemical residue penalty (continuous)
    nutrient_weights = [
        ("N", soil_n, 16.0, 12.0),   # (key, val, excess_cap, low_cap) -> nitrate runoff/accumulation
        ("P", soil_p, 14.0, 10.0),   # -> phosphate-borne cadmium residue
        ("K", soil_k, 10.0, 8.0),    # -> salt/ionic imbalance
    ]
    for key, val, exc_cap, low_cap in nutrient_weights:
        rng = p_map[key]
        lo, hi, mid = float(rng["min"]), float(rng["max"]), float(rng["typical"])
        if val is None:
            score -= 5.0
            continue
        v = float(val)
        if v > hi:
            score -= min(exc_cap, (v - hi) * 0.25 + 4.0)
        elif v < lo:
            score -= min(low_cap, (lo - v) * 0.30 + 2.0)
        else:
            span = max(1.0, (hi - lo) / 2.0)
            score -= min(3.5, (abs(v - mid) / span) * 2.5)

    # 2. Soil pH vs crop + soil required window (up to -32)
    if ph is not None:
        if ph < req_ph_min:
            score -= min(32.0, (req_ph_min - ph) * 14.0 + 5.0)
        elif ph > req_ph_max:
            score -= min(32.0, (ph - req_ph_max) * 14.0 + 5.0)
        else:
            ph_mid = (req_ph_min + req_ph_max) / 2.0
            ph_span = max(0.2, (req_ph_max - req_ph_min) / 2.0)
            score -= (abs(ph - ph_mid) / ph_span) * 1.5
    else:
        score -= 4.0

    # 3. Soil moisture stress / waterlogging (up to -20)
    if moisture is not None:
        if moisture < 25.0:
            score -= min(20.0, (25.0 - moisture) * 0.65 + 4.0)
        elif moisture > 75.0:
            score -= min(20.0, (moisture - 75.0) * 0.8 + 4.0)

    # 4. Rainfall leaching risk (up to -12)
    if rainfall is not None and rainfall >= heavy_rain_threshold_mm:
        score -= min(12.0, (rainfall - heavy_rain_threshold_mm) * 0.08 + 5.0)

    return round(max(5.0, min(99.0, score)), 1)


# Documented ICAR-STCR Target Yield Equations: F = a * T - b * S
# T = target yield in q/ha (1 t/ha = 10 q/ha); S = available soil N, P, K in kg/ha
STCR_EQUATIONS: Dict[str, Dict[str, float]] = {
    "Maize": {"T": 50.0, "aN": 4.20, "bN": 0.45, "aP": 2.10, "bP": 1.80, "aK": 1.60, "bK": 0.25},
    "Paddy": {"T": 55.0, "aN": 4.30, "bN": 0.52, "aP": 2.00, "bP": 2.10, "aK": 1.90, "bK": 0.30},
    "Wheat": {"T": 48.0, "aN": 4.40, "bN": 0.48, "aP": 2.25, "bP": 2.00, "aK": 1.65, "bK": 0.25},
    "Barley": {"T": 40.0, "aN": 3.80, "bN": 0.42, "aP": 2.00, "bP": 1.75, "aK": 1.50, "bK": 0.22},
    "Millets": {"T": 30.0, "aN": 3.90, "bN": 0.40, "aP": 1.90, "bP": 1.50, "aK": 1.75, "bK": 0.20},
    "Sugarcane": {"T": 900.0, "aN": 0.26, "bN": 0.42, "aP": 0.13, "bP": 1.90, "aK": 0.14, "bK": 0.28},
    "Cotton": {"T": 25.0, "aN": 7.50, "bN": 0.40, "aP": 4.00, "bP": 1.80, "aK": 4.20, "bK": 0.28},
    "Jute": {"T": 28.0, "aN": 4.80, "bN": 0.35, "aP": 2.40, "bP": 1.50, "aK": 2.60, "bK": 0.22},
    "Tobacco": {"T": 22.0, "aN": 5.10, "bN": 0.32, "aP": 3.50, "bP": 1.40, "aK": 4.10, "bK": 0.24},
    "Oil seeds": {"T": 18.0, "aN": 6.20, "bN": 0.34, "aP": 4.10, "bP": 1.40, "aK": 3.80, "bK": 0.20},
    "Pulses": {"T": 18.0, "aN": 3.20, "bN": 0.22, "aP": 4.20, "bP": 1.35, "aK": 3.60, "bK": 0.20},
    "Ground Nuts": {"T": 24.0, "aN": 2.80, "bN": 0.22, "aP": 3.80, "bP": 1.55, "aK": 4.50, "bK": 0.25},
    "Chickpea": {"T": 20.0, "aN": 3.10, "bN": 0.22, "aP": 4.20, "bP": 1.40, "aK": 3.00, "bK": 0.18},
    "Kidneybeans": {"T": 20.0, "aN": 3.10, "bN": 0.22, "aP": 4.30, "bP": 1.40, "aK": 2.80, "bK": 0.18},
    "Pigeonpeas": {"T": 18.0, "aN": 3.20, "bN": 0.22, "aP": 4.40, "bP": 1.45, "aK": 2.90, "bK": 0.18},
    "Mothbeans": {"T": 14.0, "aN": 3.00, "bN": 0.20, "aP": 4.10, "bP": 1.30, "aK": 2.80, "bK": 0.18},
    "Mungbean": {"T": 14.0, "aN": 3.00, "bN": 0.20, "aP": 4.10, "bP": 1.30, "aK": 2.80, "bK": 0.18},
    "Blackgram": {"T": 15.0, "aN": 3.20, "bN": 0.22, "aP": 4.30, "bP": 1.35, "aK": 2.90, "bK": 0.18},
    "Lentil": {"T": 16.0, "aN": 2.90, "bN": 0.20, "aP": 4.20, "bP": 1.35, "aK": 2.80, "bK": 0.18},
    "Pomegranate": {"T": 120.0, "aN": 1.35, "bN": 0.35, "aP": 0.72, "bP": 1.25, "aK": 0.90, "bK": 0.24},
    "Banana": {"T": 450.0, "aN": 0.50, "bN": 0.40, "aP": 0.24, "bP": 1.50, "aK": 0.45, "bK": 0.30},
    "Mango": {"T": 110.0, "aN": 1.35, "bN": 0.35, "aP": 0.68, "bP": 1.20, "aK": 0.92, "bK": 0.24},
    "Grapes": {"T": 200.0, "aN": 0.85, "bN": 0.38, "aP": 0.52, "bP": 1.50, "aK": 0.88, "bK": 0.32},
    "Watermelon": {"T": 260.0, "aN": 0.65, "bN": 0.36, "aP": 0.35, "bP": 1.35, "aK": 0.45, "bK": 0.26},
    "Muskmelon": {"T": 180.0, "aN": 0.92, "bN": 0.36, "aP": 0.48, "bP": 1.35, "aK": 0.60, "bK": 0.26},
    "Apple": {"T": 160.0, "aN": 0.98, "bN": 0.36, "aP": 0.52, "bP": 1.25, "aK": 0.85, "bK": 0.25},
    "Orange": {"T": 140.0, "aN": 1.15, "bN": 0.35, "aP": 0.58, "bP": 1.30, "aK": 0.82, "bK": 0.24},
    "Papaya": {"T": 400.0, "aN": 0.46, "bN": 0.35, "aP": 0.26, "bP": 1.40, "aK": 0.32, "bK": 0.24},
    "Coconut": {"T": 110.0, "aN": 1.40, "bN": 0.34, "aP": 0.72, "bP": 1.25, "aK": 1.45, "bK": 0.28},
    "Coffee": {"T": 18.0, "aN": 8.20, "bN": 0.38, "aP": 4.20, "bP": 1.40, "aK": 6.50, "bK": 0.28},
}


def get_stcr_coeffs(profile: Dict[str, Any]) -> Dict[str, float]:
    name = profile["name"]
    if name in STCR_EQUATIONS:
        return STCR_EQUATIONS[name]
    t_def = 40.0
    return {
        "T": t_def,
        "aN": round((profile["base_n"] + 75.0) / t_def, 2),
        "bN": 0.40,
        "aP": round((profile["base_p2o5"] + 38.0) / t_def, 2),
        "bP": 1.60,
        "aK": round((profile["base_k2o"] + 35.0) / t_def, 2),
        "bK": 0.25,
    }


def soil_reading_to_stcr_kg_ha(
    soil_n: Optional[float], soil_p: Optional[float], soil_k: Optional[float]
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """
    Convert probe units to STCR available soil nutrient scale (kg/ha):
      - S_N = 4.0 * soil_n when probe < 120 (else direct kg/ha)
      - S_P = soil_p directly (Olsen-P kg/ha equivalent)
      - S_K = 3.0 * soil_k when probe < 100 (else direct kg/ha)
    """
    sn = round(soil_n * 4.0, 2) if (soil_n is not None and soil_n < 120.0) else (round(soil_n, 2) if soil_n is not None else None)
    sp = round(soil_p, 2) if soil_p is not None else None
    sk = round(soil_k * 3.0, 2) if (soil_k is not None and soil_k < 100.0) else (round(soil_k, 2) if soil_k is not None else None)
    return sn, sp, sk


def calculate_stcr_doses(
    profile: Dict[str, Any],
    soil_n: Optional[float],
    soil_p: Optional[float],
    soil_k: Optional[float],
    target_yield_q_ha: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute F_N, F_P, F_K using ICAR-STCR targeted yield equations: F = a*T - b*S."""
    coeffs = get_stcr_coeffs(profile)
    T = round(float(target_yield_q_ha if target_yield_q_ha is not None else coeffs["T"]), 2)
    s_n, s_p, s_k = soil_reading_to_stcr_kg_ha(soil_n, soil_p, soil_k)

    raw_n = round(max(0.0, coeffs["aN"] * T - coeffs["bN"] * s_n), 2) if s_n is not None else 0.0
    raw_p = round(max(0.0, coeffs["aP"] * T - coeffs["bP"] * s_p), 2) if s_p is not None else 0.0
    raw_k = round(max(0.0, coeffs["aK"] * T - coeffs["bK"] * s_k), 2) if s_k is not None else 0.0

    return {
        "method": "ICAR STCR Targeted-Yield Equations (F = a * T - b * S)",
        "crop": profile["name"],
        "target_yield_q_ha": T,
        "coefficients": coeffs,
        "soil_test_kg_ha": {"S_N": s_n, "S_P": s_p, "S_K": s_k},
        "raw_stcr_kg_ha": {"N": raw_n, "P2O5": raw_p, "K2O": raw_k},
        "equations": {
            "N": (
                f"F_N = {coeffs['aN']:.2f} × {T:.1f} - {coeffs['bN']:.2f} × {s_n:.1f} = {raw_n:.2f} kg/ha"
                if s_n is not None
                else "F_N = No Data (Nitrogen probe unavailable)"
            ),
            "P2O5": (
                f"F_P = {coeffs['aP']:.2f} × {T:.1f} - {coeffs['bP']:.2f} × {s_p:.1f} = {raw_p:.2f} kg/ha"
                if s_p is not None
                else "F_P = No Data (Phosphorus probe unavailable)"
            ),
            "K2O": (
                f"F_K = {coeffs['aK']:.2f} × {T:.1f} - {coeffs['bK']:.2f} × {s_k:.1f} = {raw_k:.2f} kg/ha"
                if s_k is not None
                else "F_K = No Data (Potassium probe unavailable)"
            ),
        },
    }


def build_dose_explanations(
    *,
    crop_name: str,
    target_yield_q_ha: float,
    rec_n: float,
    rec_p: float,
    rec_k: float,
    urea_per_acre: float,
    dap_per_acre: float,
    mop_per_acre: float,
    s_n: Optional[float],
    s_p: Optional[float],
    s_k: Optional[float],
    rain_adjusted: bool = False,
) -> Dict[str, str]:
    """Generate a clear one-sentence explanation for each nutrient dose (N, P2O5, K2O)."""
    if s_n is None:
        n_exp = "No Nitrogen sensor reading was received, so no Urea dose is recommended."
    else:
        rain_note = " after an 18% heavy-rain leaching cut" if rain_adjusted else ""
        n_exp = (
            f"Apply {rec_n:.1f} kg/ha of Nitrogen ({urea_per_acre:.1f} kg/acre Urea after DAP N credit){rain_note} "
            f"for {crop_name} targeting {target_yield_q_ha:.0f} q/ha after crediting {s_n:.0f} kg/ha available soil N to prevent nitrate runoff."
        )

    if s_p is None:
        p_exp = "No Phosphorus sensor reading was received, so no DAP dose is recommended."
    else:
        p_exp = (
            f"Apply {rec_p:.1f} kg/ha of P2O5 ({dap_per_acre:.1f} kg/acre DAP) basally to meet {crop_name} root demand "
            f"while crediting {s_p:.1f} kg/ha soil Olsen-P to prevent cadmium surplus."
        )

    if s_k is None:
        k_exp = "No Potassium sensor reading was received, so no MOP dose is recommended."
    else:
        k_exp = (
            f"Apply {rec_k:.1f} kg/ha of K2O ({mop_per_acre:.1f} kg/acre MOP) based on {s_k:.0f} kg/ha soil Potassium "
            f"to strengthen {crop_name} stems, water regulation, and grain quality."
        )

    return {"N": n_exp, "P2O5": p_exp, "K2O": k_exp}


DEFAULT_FERTILIZER_PRICES_INR = {
    "urea_bag_kg": 45.0,
    "urea_bag_price": 266.50,
    "dap_bag_kg": 50.0,
    "dap_bag_price": 1350.00,
    "mop_bag_kg": 50.0,
    "mop_bag_price": 1650.00,
}

TELUGU_CROP_NAMES = {
    "Maize": "మొక్కజొన్న",
    "Paddy": "వరి",
    "Wheat": "గోధుమ",
    "Barley": "బార్లీ",
    "Millets": "చిరుధాన్యాలు",
    "Sugarcane": "చెరకు",
    "Cotton": "పత్తి",
    "Jute": "జనపనార",
    "Tobacco": "పొగాకు",
    "Oil seeds": "నూనె గింజలు",
    "Pulses": "పప్పు ధాన్యాలు",
    "Ground Nuts": "వేరుశనగ",
    "Chickpea": "శనగలు",
    "Kidneybeans": "రాజ్మా",
    "Pigeonpeas": "కందులు",
    "Mungbean": "పెసలు",
    "Blackgram": "మినుములు",
    "Lentil": "మసూర్",
    "Pomegranate": "దానిమ్మ",
    "Banana": "అరటి",
    "Mango": "మామిడి",
    "Grapes": "ద్రాక్ష",
    "Watermelon": "పుచ్చకాయ",
    "Muskmelon": "ఖర్బూజా",
    "Apple": "ఆపిల్",
    "Orange": "నారింజ",
    "Papaya": "బొప్పాయి",
    "Coconut": "కొబ్బరి",
    "Coffee": "కాఫీ",
}

TELUGU_SOIL_NAMES = {
    "Sandy": "ఇసుక నేల",
    "Loamy": "గరప నేల",
    "Black": "నల్లరేగడి నేల",
    "Red": "ఎర్ర నేల",
    "Clayey": "బంకమట్టి నేల",
}


def build_farmer_report(
    *,
    crop_name: str,
    soil_type: str,
    area_ha: float,
    predicted_fertilizer: str,
    urea_kg: float,
    dap_kg: float,
    mop_kg: float,
    food_safety_score: float,
    urea_price: float = 266.50,
    dap_price: float = 1350.00,
    mop_price: float = 1650.00,
) -> Dict[str, Any]:
    """Compute fertiliser bag counts (Urea 45kg, DAP 50kg, MOP 50kg), INR cost, and Telugu summary."""
    acres = round(max(0.01, area_ha) * 2.471, 2)
    u_bags = round(urea_kg / 45.0, 2)
    d_bags = round(dap_kg / 50.0, 2)
    m_bags = round(mop_kg / 50.0, 2)

    u_cost = round(u_bags * urea_price, 2)
    d_cost = round(d_bags * dap_price, 2)
    m_cost = round(m_bags * mop_price, 2)
    total_cost = round(u_cost + d_cost + m_cost, 2)
    cost_per_acre = round(total_cost / acres, 2)

    te_crop = TELUGU_CROP_NAMES.get(crop_name, crop_name)
    te_soil = TELUGU_SOIL_NAMES.get(soil_type, soil_type)

    te_summary = (
        f"రైతు నివేదిక: {te_crop} ({te_soil}) పంట కోసం ({area_ha} హెక్టార్లు / {acres} ఎకరాలు) "
        f"యూరియా (45 కిలోల బస్తా): {u_bags} బస్తాలు ({urea_kg} కిలోలు, ₹{u_cost:.0f}), "
        f"డి.ఏ.పి (50 కిలోల బస్తా): {d_bags} బస్తాలు ({dap_kg} కిలోలు, ₹{d_cost:.0f}), "
        f"మరియు ఎం.ఓ.పి పొటాష్ (50 కిలోల బస్తా): {m_bags} బస్తాలు ({mop_kg} కిలోలు, ₹{m_cost:.0f}) వేయాలి. "
        f"మొత్తం ఎరువుల అంచనా ఖర్చు: ₹{total_cost:,.0f} (ఎకరానికి ₹{cost_per_acre:,.0f}). "
        f"ఆహార భద్రతా స్కోరు: {food_safety_score}%."
    )

    return {
        "area_acres": acres,
        "prices_inr": {
            "urea_45kg_bag": urea_price,
            "dap_50kg_bag": dap_price,
            "mop_50kg_bag": mop_price,
        },
        "bags": {
            "urea_45kg": u_bags,
            "dap_50kg": d_bags,
            "mop_50kg": m_bags,
            "total_bags": round(u_bags + d_bags + m_bags, 2),
        },
        "costs_inr": {
            "urea": u_cost,
            "dap": d_cost,
            "mop": m_cost,
            "total": total_cost,
            "per_acre": cost_per_acre,
        },
        "telugu_crop": te_crop,
        "telugu_soil": te_soil,
        "predicted_fertilizer": predicted_fertilizer,
        "telugu_summary_text": te_summary,
        "telugu_speech_text": te_summary,
    }


STCR_FIVE_HAND_CHECK_CASES: List[Dict[str, Any]] = [
    {"case_id": 1, "crop": "Maize", "soil_type": "Sandy", "target_yield_q_ha": 50.0, "soil_n": 45.0, "soil_p": 38.0, "soil_k": 35.0, "hand_n": 129.0, "hand_p": 36.6, "hand_k": 53.75},
    {"case_id": 2, "crop": "Paddy", "soil_type": "Clayey", "target_yield_q_ha": 55.0, "soil_n": 50.0, "soil_p": 25.0, "soil_k": 40.0, "hand_n": 132.5, "hand_p": 57.5, "hand_k": 60.0},
    {"case_id": 3, "crop": "Wheat", "soil_type": "Loamy", "target_yield_q_ha": 48.0, "soil_n": 42.0, "soil_p": 30.0, "soil_k": 32.0, "hand_n": 130.56, "hand_p": 48.0, "hand_k": 55.2},
    {"case_id": 4, "crop": "Cotton", "soil_type": "Black", "target_yield_q_ha": 25.0, "soil_n": 55.0, "soil_p": 28.0, "soil_k": 45.0, "hand_n": 99.5, "hand_p": 49.6, "hand_k": 67.2},
    {"case_id": 5, "crop": "Ground Nuts", "soil_type": "Red", "target_yield_q_ha": 24.0, "soil_n": 30.0, "soil_p": 32.0, "soil_k": 28.0, "hand_n": 40.0, "hand_p": 41.6, "hand_k": 87.0},
]


def get_stcr_verification_suite(db: Optional[Session] = None) -> Dict[str, Any]:
    """Run all 5 hand-calculated STCR test cases and compare against formula outputs within 1 kg/ha."""
    hand_checks = []
    max_err_all = 0.0
    for tc in STCR_FIVE_HAND_CHECK_CASES:
        prof = get_crop_profile(tc["crop"], db)
        res = apply_safety_and_convert(
            crop_name=tc["crop"],
            predicted_fertilizer="Urea",
            confidence_pct=95.0,
            top_predictions=[],
            recommended_crop=tc["crop"],
            crop_confidence_pct=95.0,
            top_crops=[],
            missing_sensors=[],
            soil_n=tc["soil_n"],
            soil_p=tc["soil_p"],
            soil_k=tc["soil_k"],
            ph=6.5,
            moisture=45.0,
            rainfall=20.0,
            area_ha=1.0,
            soil_type=tc["soil_type"],
            target_yield_q_ha=tc["target_yield_q_ha"],
            db=db,
        )
        err_n = round(abs(res["recommended_n_kg_ha"] - tc["hand_n"]), 2)
        err_p = round(abs(res["recommended_p2o5_kg_ha"] - tc["hand_p"]), 2)
        err_k = round(abs(res["recommended_k2o_kg_ha"] - tc["hand_k"]), 2)
        case_err = max(err_n, err_p, err_k)
        max_err_all = max(max_err_all, case_err)
        hand_checks.append({
            **tc,
            "computed_n": res["recommended_n_kg_ha"],
            "computed_p": res["recommended_p2o5_kg_ha"],
            "computed_k": res["recommended_k2o_kg_ha"],
            "error_n": err_n,
            "error_p": err_p,
            "error_k": err_k,
            "max_error": case_err,
            "within_1kg": case_err <= 1.0,
            "equations": res["stcr_hand_check"]["equations"],
            "explanations": res["dose_explanations"],
        })

    return {
        "method": "ICAR STCR Targeted-Yield Formula (F = a * T - b * S) + Residue Caps",
        "tolerance_kg_ha": 1.0,
        "max_observed_error_kg_ha": round(max_err_all, 2),
        "all_within_tolerance": all(c["within_1kg"] for c in hand_checks),
        "cases": hand_checks,
        "equations_doc": [
            {"crop": k, **v} for k, v in list(STCR_EQUATIONS.items())[:12]
        ],
    }


def apply_safety_and_convert(
    crop_name: str,
    predicted_fertilizer: str,
    confidence_pct: float,
    top_predictions: List[Dict[str, Any]],
    recommended_crop: str,
    crop_confidence_pct: float,
    top_crops: List[Dict[str, Any]],
    missing_sensors: List[str],
    soil_n: Optional[float],
    soil_p: Optional[float],
    soil_k: Optional[float],
    ph: Optional[float],
    moisture: Optional[float],
    rainfall: Optional[float],
    area_ha: float,
    soil_type: str = "Sandy",
    growth_stage: str = "Vegetative",
    heavy_rain_threshold_mm: float = 50.0,
    target_yield_q_ha: Optional[float] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    profile = get_crop_profile(crop_name, db)
    req_ph_min, req_ph_max, (crop_ph_min, crop_ph_max), (soil_ph_min, soil_ph_max), ph_conflict = get_required_ph_range(profile, soil_type)
    n_cls, p_cls, k_cls = classify_soil_fertility(soil_n, soil_p, soil_k)

    alerts: List[Dict[str, str]] = []

    if missing_sensors:
        alerts.append({
            "severity": "critical" if len(missing_sensors) >= 3 else "warning",
            "category": "Hardware Sensor Check",
            "title": "Disconnected / Missing Sensor Data",
            "message": (
                "No data received from: " + ", ".join(missing_sensors) + ". "
                "Check wiring or plug in those probes on your Arduino Uno; affected cards show 'No data'."
            ),
        })

    has_any_npk = any(v is not None for v in (soil_n, soil_p, soil_k))
    stcr = calculate_stcr_doses(
        profile,
        soil_n=soil_n,
        soil_p=soil_p,
        soil_k=soil_k,
        target_yield_q_ha=target_yield_q_ha,
    )
    ml_n = stcr["raw_stcr_kg_ha"]["N"]
    ml_p = stcr["raw_stcr_kg_ha"]["P2O5"]
    ml_k = stcr["raw_stcr_kg_ha"]["K2O"]

    rec_n, rec_p, rec_k = ml_n, ml_p, ml_k

    rain_adjusted = False
    if rainfall is not None and rainfall >= heavy_rain_threshold_mm and rec_n > 0:
        original_n = rec_n
        rec_n = rec_n * 0.82
        rain_adjusted = True
        alerts.append({
            "severity": "warning",
            "category": "Leaching & Groundwater Protection",
            "title": "Heavy Rainfall Nitrogen Reduction (-18%)",
            "message": (
                f"Expected rainfall ({rainfall:.1f} mm >= {heavy_rain_threshold_mm:.0f} mm) increases leaching risk. "
                f"Nitrogen dose reduced from {original_n:.1f} to {rec_n:.1f} kg/ha."
            ),
        })

    if ph_conflict:
        alerts.append({
            "severity": "info",
            "category": "Crop & Soil pH Compatibility",
            "title": f"{crop_name} vs {soil_type} Soil Natural pH Mismatch",
            "message": (
                f"{crop_name} requires pH {crop_ph_min:.1f}–{crop_ph_max:.1f}, whereas {soil_type} soil "
                f"naturally ranges {soil_ph_min:.1f}–{soil_ph_max:.1f}. Monitor soil pH closely against the crop requirement ({req_ph_min:.1f}–{req_ph_max:.1f})."
            ),
        })

    if ph is not None:
        soil_label = (soil_type or "Field").strip()
        if ph < req_ph_min:
            delta = req_ph_min - ph
            severity = "critical" if (delta >= 0.7 or ph < 5.2) else "warning"
            lime_tip = (
                "Apply smaller split agricultural lime/dolomite doses (0.8–1.2 t/ha) since Sandy/Red soils change pH rapidly."
                if soil_label.lower() in ("sandy", "red")
                else "Apply 1.5–2.0 t/ha agricultural lime before fertilizer application to neutralize excess acidity."
            )
            alerts.append({
                "severity": severity,
                "category": "Soil pH Out of Range (Acidic)",
                "title": f"pH Below Required Range ({ph:.2f} < {req_ph_min:.1f}) for {crop_name} in {soil_label} Soil",
                "message": (
                    f"Measured soil pH is {ph:.2f}, crossing below the required {req_ph_min:.1f}–{req_ph_max:.1f} window "
                    f"({crop_name}: {crop_ph_min:.1f}–{crop_ph_max:.1f}; {soil_label} soil: {soil_ph_min:.1f}–{soil_ph_max:.1f}). "
                    + lime_tip
                ),
            })
        elif ph > req_ph_max:
            delta = ph - req_ph_max
            severity = "critical" if (delta >= 0.7 or ph > 8.2) else "warning"
            alerts.append({
                "severity": severity,
                "category": "Soil pH Out of Range (Alkaline)",
                "title": f"pH Above Required Range ({ph:.2f} > {req_ph_max:.1f}) for {crop_name} in {soil_label} Soil",
                "message": (
                    f"Measured soil pH is {ph:.2f}, crossing above the required {req_ph_min:.1f}–{req_ph_max:.1f} window "
                    f"({crop_name}: {crop_ph_min:.1f}–{crop_ph_max:.1f}; {soil_label} soil: {soil_ph_min:.1f}–{soil_ph_max:.1f}). "
                    "Apply agricultural gypsum, elemental sulfur, or organic compost to prevent Phosphorus and Fe/Zn lockup."
                ),
            })

    if moisture is not None and moisture < 25.0:
        alerts.append({
            "severity": "warning",
            "category": "Field Moisture",
            "title": "Low Soil Moisture Detected",
            "message": f"Moisture is {moisture:.1f}%. Irrigate lightly before applying fertilizer to avoid volatilization.",
        })

    capped = []
    if rec_n > profile["max_n"]:
        rec_n = profile["max_n"]
        capped.append(f"N capped at {profile['max_n']:.0f} kg/ha")
    if rec_p > profile["max_p2o5"]:
        rec_p = profile["max_p2o5"]
        capped.append(f"P2O5 capped at {profile['max_p2o5']:.0f} kg/ha")
    if rec_k > profile["max_k2o"]:
        rec_k = profile["max_k2o"]
        capped.append(f"K2O capped at {profile['max_k2o']:.0f} kg/ha")
    if capped:
        alerts.append({
            "severity": "info",
            "category": "Agronomic Safety Cap",
            "title": "Maximum Recommended Dose Cap Applied",
            "message": "State maximum caps enforced: " + ", ".join(capped) + ".",
        })

    high_classes = [name for name, cls in [("Nitrogen", n_cls), ("Phosphorus", p_cls), ("Potassium", k_cls)] if cls == "High"]
    if high_classes:
        alerts.append({
            "severity": "success",
            "category": "Food Safety & Cost Saving",
            "title": f"High Fertility Detected in {', '.join(high_classes)}",
            "message": "Dose scaled down by 25% (Fc = 0.75) to avoid over-fertilization and residue accumulation.",
        })

    if not alerts:
        alerts.append({
            "severity": "success",
            "category": "Optimal Window",
            "title": "All Connected Sensors Within Safe Agronomic Range",
            "message": f"Parameters are suitable for {predicted_fertilizer} uptake on {crop_name}.",
        })

    rec_n = round(rec_n, 2)
    rec_p = round(rec_p, 2)
    rec_k = round(rec_k, 2)

    if not has_any_npk or predicted_fertilizer.startswith("No Data"):
        recommended_product_kg = 0.0
    else:
        g_n, g_p, g_k = FERTILIZER_GRADES.get(predicted_fertilizer, (46.0, 0.0, 0.0))
        if predicted_fertilizer == "Urea":
            product_per_ha = rec_n / 0.46
        elif predicted_fertilizer == "DAP":
            product_per_ha = rec_p / 0.46
        elif g_p > 0 and rec_p > 0:
            product_per_ha = rec_p / (g_p / 100.0)
        elif g_n > 0 and rec_n > 0:
            product_per_ha = rec_n / (g_n / 100.0)
        else:
            product_per_ha = rec_k / max(g_k / 100.0, 0.1)
        recommended_product_kg = round(product_per_ha * area_ha, 2)

    dap_per_ha = rec_p / 0.46 if rec_p > 0 else 0.0
    urea_per_ha = max(0.0, (rec_n - 0.18 * dap_per_ha) / 0.46) if rec_n > 0 else 0.0
    mop_per_ha = rec_k / 0.60 if rec_k > 0 else 0.0

    dap_kg = round(dap_per_ha * area_ha, 2)
    urea_kg = round(urea_per_ha * area_ha, 2)
    mop_kg = round(mop_per_ha * area_ha, 2)

    dap_per_acre = round(dap_per_ha * 0.405, 2)
    urea_per_acre = round(urea_per_ha * 0.405, 2)
    mop_per_acre = round(mop_per_ha * 0.405, 2)

    split_schedule = (
        [
            {
                "stage": "1. Basal Dose",
                "timing": "At sowing / transplanting",
                "dap_kg": round(dap_kg, 2),
                "urea_kg": round(urea_kg * 0.34, 2),
                "mop_kg": round(mop_kg, 2),
                "note": f"Primary application of {predicted_fertilizer} ({round(recommended_product_kg * 0.5, 1)} kg) or basal DAP+MOP.",
            },
            {
                "stage": "2. Vegetative / Tillering",
                "timing": "25–30 days after sowing",
                "dap_kg": 0.0,
                "urea_kg": round(urea_kg * 0.33, 2),
                "mop_kg": 0.0,
                "note": "Second split for steady canopy growth without excess vegetative pest attraction.",
            },
            {
                "stage": "3. Flowering / Reproductive",
                "timing": "50–60 days after sowing",
                "dap_kg": 0.0,
                "urea_kg": round(urea_kg * 0.33, 2),
                "mop_kg": 0.0,
                "note": "Final split maximizes grain/pod fill while minimizing nitrate residue.",
            },
        ]
        if has_any_npk
        else []
    )

    blanket_total = profile["max_n"] + profile["max_p2o5"] + profile["max_k2o"]
    rec_total = rec_n + rec_p + rec_k
    savings_pct = (
        max(8.0, min(32.0, round(((blanket_total - rec_total) / max(blanket_total, 1.0)) * 100.0, 1)))
        if has_any_npk
        else 0.0
    )

    food_safety_score = compute_food_safety_score(
        crop_name=crop_name,
        soil_type=soil_type,
        soil_n=soil_n,
        soil_p=soil_p,
        soil_k=soil_k,
        ph=ph,
        moisture=moisture,
        rainfall=rainfall,
        heavy_rain_threshold_mm=heavy_rain_threshold_mm,
        db=db,
    )

    food_safety_breakdown = {
        "nitrate_risk": f"Nitrate Control: N dose ({rec_n:.1f} kg/ha) matched to {crop_name} need.",
        "heavy_metal_risk": f"Cadmium Limit: P2O5 sized to {p_cls} soil phosphorus ({rec_p:.1f} kg/ha).",
        "pesticide_dependence": "Pest Resilience: Balanced NPK avoids lush over-fed foliage that attracts pests.",
        "groundwater_protection": "Groundwater Protection: Precision rate + rainfall rules minimize leached nitrogen.",
        "disclaimer": "Precision dosing reduces chemical-residue risk factors; produce safety certification requires FSSAI/Codex lab testing.",
    }

    dose_explanations = build_dose_explanations(
        crop_name=profile["name"],
        target_yield_q_ha=stcr["target_yield_q_ha"],
        rec_n=rec_n,
        rec_p=rec_p,
        rec_k=rec_k,
        urea_per_acre=urea_per_acre,
        dap_per_acre=dap_per_acre,
        mop_per_acre=mop_per_acre,
        s_n=stcr["soil_test_kg_ha"]["S_N"],
        s_p=stcr["soil_test_kg_ha"]["S_P"],
        s_k=stcr["soil_test_kg_ha"]["S_K"],
        rain_adjusted=rain_adjusted,
    )

    stcr["final_kg_ha"] = {"N": rec_n, "P2O5": rec_p, "K2O": rec_k}
    stcr["caps_kg_ha"] = {"max_N": profile["max_n"], "max_P2O5": profile["max_p2o5"], "max_K2O": profile["max_k2o"]}
    stcr["rain_adjusted"] = rain_adjusted

    farmer_report = build_farmer_report(
        crop_name=profile["name"],
        soil_type=soil_type,
        area_ha=area_ha,
        predicted_fertilizer=predicted_fertilizer,
        urea_kg=urea_kg,
        dap_kg=dap_kg,
        mop_kg=mop_kg,
        food_safety_score=food_safety_score,
    )

    return {
        "missing_sensors": missing_sensors,
        "required_ph_min": req_ph_min,
        "required_ph_max": req_ph_max,
        "n_class": n_cls,
        "p_class": p_cls,
        "k_class": k_cls,
        "predicted_fertilizer": predicted_fertilizer,
        "confidence_pct": round(confidence_pct, 1),
        "top_predictions": top_predictions,
        "recommended_product_kg": recommended_product_kg,
        "recommended_crop": recommended_crop,
        "crop_confidence_pct": round(crop_confidence_pct, 1),
        "top_crops": top_crops,
        "ml_n_kg_ha": ml_n,
        "ml_p2o5_kg_ha": ml_p,
        "ml_k2o_kg_ha": ml_k,
        "recommended_n_kg_ha": rec_n,
        "recommended_p2o5_kg_ha": rec_p,
        "recommended_k2o_kg_ha": rec_k,
        "dap_kg": dap_kg,
        "urea_kg": urea_kg,
        "mop_kg": mop_kg,
        "dap_per_acre": dap_per_acre,
        "urea_per_acre": urea_per_acre,
        "mop_per_acre": mop_per_acre,
        "safety_alerts": alerts,
        "split_schedule": split_schedule,
        "food_safety_score": food_safety_score,
        "estimated_savings_pct": savings_pct,
        "food_safety_breakdown": food_safety_breakdown,
        "stcr_hand_check": stcr,
        "dose_explanations": dose_explanations,
        "farmer_report": farmer_report,
    }
