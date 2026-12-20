from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import threading

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.sensor_model import AnalysisRecord

settings = get_settings()
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
FERT_DATA_PATH = DATA_DIR / "fertilizer_data.csv"
CROP_DATA_PATH = DATA_DIR / "crop_recommendation.csv"

_model_lock = threading.Lock()
_cached_fert_bundle: Optional[Dict[str, Any]] = None
_cached_crop_bundle: Optional[Dict[str, Any]] = None


def load_fertilizer_dataset(feedback_rows: Optional[List[Dict[str, Any]]] = None) -> pd.DataFrame:
    if not FERT_DATA_PATH.exists():
        raise FileNotFoundError(f"Training dataset not found at {FERT_DATA_PATH}")

    raw = pd.read_csv(FERT_DATA_PATH)
    raw.columns = [c.strip() for c in raw.columns]

    rename_map = {
        "Temparature": "temperature",
        "Temperature": "temperature",
        "Humidity": "humidity",
        "Moisture": "moisture",
        "Soil Type": "soil_type",
        "Crop Type": "crop_type",
        "Nitrogen": "nitrogen",
        "Potassium": "potassium",
        "Phosphorous": "phosphorous",
        "Phosphorus": "phosphorous",
        "Fertilizer Name": "fertilizer_name",
    }
    df = raw.rename(columns=rename_map)

    for col in ["soil_type", "crop_type", "fertilizer_name"]:
        df[col] = df[col].astype(str).str.strip()

    if feedback_rows:
        df = pd.concat([df, pd.DataFrame(feedback_rows)], ignore_index=True)

    return df


def load_crop_dataset() -> pd.DataFrame:
    if not CROP_DATA_PATH.exists():
        raise FileNotFoundError(f"Crop recommendation dataset not found at {CROP_DATA_PATH}")
    df = pd.read_csv(CROP_DATA_PATH)
    df.columns = [c.strip() for c in df.columns]
    df["label"] = df["label"].astype(str).str.strip()
    return df


def train_and_save_fertilizer_model(
    feedback_rows: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    df = load_fertilizer_dataset(feedback_rows=feedback_rows)
    feature_cols = [
        "temperature",
        "humidity",
        "moisture",
        "soil_type",
        "crop_type",
        "nitrogen",
        "potassium",
        "phosphorous",
    ]
    X = df[feature_cols]
    y = df["fertilizer_name"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    cat_cols = ["soil_type", "crop_type"]
    num_cols = ["temperature", "humidity", "moisture", "nitrogen", "potassium", "phosphorous"]

    rf_pre = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols)],
        remainder="passthrough",
    )
    rf_pipeline = Pipeline([
        ("pre", rf_pre),
        ("rf", RandomForestClassifier(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)),
    ])
    rf_pipeline.fit(X_train, y_train)
    rf_pred = rf_pipeline.predict(X_test)

    lr_pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ("num", StandardScaler(), num_cols),
    ])
    lr_pipeline = Pipeline([
        ("pre", lr_pre),
        ("lr", LogisticRegression(max_iter=1000, random_state=42)),
    ])
    lr_pipeline.fit(X_train, y_train)
    lr_pred = lr_pipeline.predict(X_test)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(rf_pipeline, X, y, cv=cv, scoring="accuracy")

    ohe_names = list(rf_pipeline.named_steps["pre"].named_transformers_["cat"].get_feature_names_out(cat_cols))
    importances = rf_pipeline.named_steps["rf"].feature_importances_
    soil_imp = sum(imp for name, imp in zip(ohe_names, importances) if name.startswith("soil_type_"))
    crop_imp = sum(imp for name, imp in zip(ohe_names, importances) if name.startswith("crop_type_"))

    label_map = {
        "temperature": "Temperature (°C)",
        "humidity": "Air Humidity (%)",
        "moisture": "Soil Moisture (%)",
        "nitrogen": "Nitrogen (N)",
        "potassium": "Potassium (K)",
        "phosphorous": "Phosphorous (P)",
    }
    feature_importance_list = [
        {"feature": "Soil Type", "importance": round(float(soil_imp) * 100, 2)},
        {"feature": "Crop Type", "importance": round(float(crop_imp) * 100, 2)},
    ]
    for col, imp in zip(num_cols, importances[len(ohe_names):]):
        feature_importance_list.append({
            "feature": label_map.get(col, col),
            "importance": round(float(imp) * 100, 2),
        })
    feature_importance_list.sort(key=lambda x: x["importance"], reverse=True)

    class_counts = y.value_counts().to_dict()
    per_class = []
    for cls_name in sorted(class_counts.keys()):
        mask = y_test == cls_name
        cls_acc = float(np.mean(rf_pred[mask] == y_test[mask])) if mask.any() else 1.0
        per_class.append({
            "fertilizer": cls_name,
            "samples": int(class_counts[cls_name]),
            "test_accuracy": round(cls_acc * 100, 1),
        })

    metrics = {
        "model_name": "RandomForestClassifier (200 trees, max_depth=15)",
        "dataset_source": "backend/data/fertilizer_data.csv",
        "dataset_rows": int(len(df)),
        "feedback_rows_included": int(len(feedback_rows) if feedback_rows else 0),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "classes": sorted(list(class_counts.keys())),
        "soil_types": sorted(df["soil_type"].unique().tolist()),
        "crop_types": sorted(df["crop_type"].unique().tolist()),
        "rf_metrics": {
            "accuracy": round(float(accuracy_score(y_test, rf_pred)) * 100, 2),
            "f1_weighted": round(float(f1_score(y_test, rf_pred, average="weighted")) * 100, 2),
            "cv5_accuracy_mean": round(float(np.mean(cv_scores)) * 100, 2),
            "cv5_accuracy_std": round(float(np.std(cv_scores)) * 100, 2),
        },
        "baseline_lr_metrics": {
            "accuracy": round(float(accuracy_score(y_test, lr_pred)) * 100, 2),
            "f1_weighted": round(float(f1_score(y_test, lr_pred, average="weighted")) * 100, 2),
        },
        "per_class": per_class,
        "feature_importances": feature_importance_list,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    bundle = {"model": rf_pipeline, "metrics": metrics}
    model_path = Path(settings.MODEL_PATH)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)

    global _cached_fert_bundle
    _cached_fert_bundle = bundle
    return metrics


def train_and_save_crop_model() -> Dict[str, Any]:
    df = load_crop_dataset()
    feature_cols = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    X = df[feature_cols]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    rf_pipeline = Pipeline([
        ("rf", RandomForestClassifier(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)),
    ])
    rf_pipeline.fit(X_train, y_train)
    rf_pred = rf_pipeline.predict(X_test)

    lr_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(max_iter=1000, random_state=42)),
    ])
    lr_pipeline.fit(X_train, y_train)
    lr_pred = lr_pipeline.predict(X_test)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(rf_pipeline, X, y, cv=cv, scoring="accuracy")

    label_map = {
        "N": "Nitrogen (N)",
        "P": "Phosphorous (P)",
        "K": "Potassium (K)",
        "temperature": "Temperature (°C)",
        "humidity": "Air Humidity (%)",
        "ph": "Soil pH",
        "rainfall": "Rainfall (mm)",
    }
    importances = rf_pipeline.named_steps["rf"].feature_importances_
    feature_importance_list = sorted(
        [{"feature": label_map.get(col, col), "importance": round(float(imp) * 100, 2)} for col, imp in zip(feature_cols, importances)],
        key=lambda x: x["importance"],
        reverse=True,
    )

    metrics = {
        "model_name": "RandomForestClassifier (200 trees, max_depth=15)",
        "dataset_source": "backend/data/crop_recommendation.csv",
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "classes": sorted(y.unique().tolist()),
        "rf_metrics": {
            "accuracy": round(float(accuracy_score(y_test, rf_pred)) * 100, 2),
            "f1_weighted": round(float(f1_score(y_test, rf_pred, average="weighted")) * 100, 2),
            "cv5_accuracy_mean": round(float(np.mean(cv_scores)) * 100, 2),
            "cv5_accuracy_std": round(float(np.std(cv_scores)) * 100, 2),
        },
        "baseline_lr_metrics": {
            "accuracy": round(float(accuracy_score(y_test, lr_pred)) * 100, 2),
            "f1_weighted": round(float(f1_score(y_test, lr_pred, average="weighted")) * 100, 2),
        },
        "feature_importances": feature_importance_list,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    bundle = {"model": rf_pipeline, "metrics": metrics}
    crop_path = Path(settings.CROP_MODEL_PATH)
    crop_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, crop_path)

    global _cached_crop_bundle
    _cached_crop_bundle = bundle
    return metrics


def get_model_bundle() -> Dict[str, Any]:
    global _cached_fert_bundle
    if _cached_fert_bundle is not None:
        return _cached_fert_bundle

    with _model_lock:
        if _cached_fert_bundle is not None:
            return _cached_fert_bundle
        model_path = Path(settings.MODEL_PATH)
        if model_path.exists():
            loaded = joblib.load(model_path)
            if isinstance(loaded, dict) and loaded.get("metrics", {}).get("dataset_source") == "backend/data/fertilizer_data.csv":
                _cached_fert_bundle = loaded
                return _cached_fert_bundle
        train_and_save_fertilizer_model()
        return _cached_fert_bundle  # type: ignore[return-value]


def get_crop_model_bundle() -> Dict[str, Any]:
    global _cached_crop_bundle
    if _cached_crop_bundle is not None:
        return _cached_crop_bundle

    with _model_lock:
        if _cached_crop_bundle is not None:
            return _cached_crop_bundle
        crop_path = Path(settings.CROP_MODEL_PATH)
        if crop_path.exists():
            loaded = joblib.load(crop_path)
            if isinstance(loaded, dict) and loaded.get("metrics", {}).get("dataset_source") == "backend/data/crop_recommendation.csv":
                _cached_crop_bundle = loaded
                return _cached_crop_bundle
        train_and_save_crop_model()
        return _cached_crop_bundle  # type: ignore[return-value]


def get_all_models_info() -> Dict[str, Any]:
    fert = get_model_bundle()["metrics"]
    crop = get_crop_model_bundle()["metrics"]
    # Keep top-level keys compatible while exposing crop_model_metrics
    return {
        **fert,
        "crop_model": crop,
    }


def _normalize_crop_for_fert(crop: str) -> str:
    c = crop.strip().lower()
    mapping = {
        "rice": "Paddy",
        "paddy": "Paddy",
        "maize": "Maize",
        "cotton": "Cotton",
        "wheat": "Wheat",
        "barley": "Barley",
        "sugarcane": "Sugarcane",
        "tobacco": "Tobacco",
        "millets": "Millets",
        "oil seeds": "Oil seeds",
        "pulses": "Pulses",
        "chickpea": "Pulses",
        "kidneybeans": "Pulses",
        "pigeonpeas": "Pulses",
        "mothbeans": "Pulses",
        "mungbean": "Pulses",
        "blackgram": "Pulses",
        "lentil": "Pulses",
        "groundnut": "Ground Nuts",
        "ground nuts": "Ground Nuts",
    }
    return mapping.get(c, crop.strip())


def normalize_npk_for_fertilizer_model(n: float, p: float, k: float) -> Tuple[float, float, float]:
    """
    Align high-range ESP32 / kg/ha NPK readings (> 45) proportionally into
    fertilizer_data.csv's sensor scale (N 0-42, P 0-42, K 0-19) while leaving
    readings already inside the dataset scale untouched.
    """
    if max(n, p, k) <= 45.0:
        return float(n), float(p), float(k)

    # Lab kg/ha (> 200) vs 0-140/205 probe scale
    n_max = 560.0 if n > 160.0 else 140.0
    p_max = 145.0
    k_max = 450.0 if k > 220.0 else 205.0

    n_scaled = float(np.clip((n / n_max) * 42.0, 0.0, 42.0))
    p_scaled = float(np.clip((p / p_max) * 42.0, 0.0, 42.0))
    k_scaled = float(np.clip((k / k_max) * 19.0, 0.0, 19.0))
    return round(n_scaled, 2), round(p_scaled, 2), round(k_scaled, 2)


def predict_fertilizer(
    crop: str,
    soil_type: str,
    soil_n: float,
    soil_p: float,
    soil_k: float,
    moisture: float,
    temperature: float,
    humidity: float,
) -> Tuple[str, float, List[Dict[str, Any]]]:
    bundle = get_model_bundle()
    model: Pipeline = bundle["model"]

    n_in, p_in, k_in = normalize_npk_for_fertilizer_model(soil_n, soil_p, soil_k)
    row = pd.DataFrame([{
        "temperature": float(temperature),
        "humidity": float(humidity),
        "moisture": float(moisture),
        "soil_type": soil_type.strip(),
        "crop_type": _normalize_crop_for_fert(crop),
        "nitrogen": n_in,
        "potassium": k_in,
        "phosphorous": p_in,
    }])

    probs = model.predict_proba(row)[0]
    classes = model.classes_
    ranked = sorted(
        [{"fertilizer": str(cls), "probability_pct": round(float(prob) * 100, 1)} for cls, prob in zip(classes, probs)],
        key=lambda x: x["probability_pct"],
        reverse=True,
    )
    return ranked[0]["fertilizer"], ranked[0]["probability_pct"], ranked[:3]


def predict_recommended_crop(
    soil_n: float,
    soil_p: float,
    soil_k: float,
    temperature: float,
    humidity: float,
    ph: float,
    rainfall: float,
) -> Tuple[str, float, List[Dict[str, Any]]]:
    bundle = get_crop_model_bundle()
    model: Pipeline = bundle["model"]

    row = pd.DataFrame([{
        "N": float(soil_n),
        "P": float(soil_p),
        "K": float(soil_k),
        "temperature": float(temperature),
        "humidity": float(humidity),
        "ph": float(ph),
        "rainfall": float(rainfall),
    }])

    probs = model.predict_proba(row)[0]
    classes = model.classes_
    ranked = sorted(
        [{"crop": str(cls).title(), "probability_pct": round(float(prob) * 100, 1)} for cls, prob in zip(classes, probs)],
        key=lambda x: x["probability_pct"],
        reverse=True,
    )
    return ranked[0]["crop"], ranked[0]["probability_pct"], ranked[:3]


def retrain_with_feedback(db: Session) -> Dict[str, Any]:
    records = db.query(AnalysisRecord).filter(AnalysisRecord.feedback_submitted == True).all()
    feedback_rows: List[Dict[str, Any]] = []
    for rec in records:
        eff_fert = (rec.verified_fertilizer or rec.predicted_fertilizer or "").strip()
        if not eff_fert:
            continue
        n_val = rec.lab_n if rec.lab_n is not None else rec.soil_n
        p_val = rec.lab_p if rec.lab_p is not None else rec.soil_p
        k_val = rec.lab_k if rec.lab_k is not None else rec.soil_k
        n_in, p_in, k_in = normalize_npk_for_fertilizer_model(n_val, p_val, k_val)
        feedback_rows.append({
            "temperature": rec.air_temp,
            "humidity": rec.humidity,
            "moisture": rec.moisture,
            "soil_type": rec.soil_type or "Sandy",
            "crop_type": _normalize_crop_for_fert(rec.crop_name),
            "nitrogen": n_in,
            "potassium": k_in,
            "phosphorous": p_in,
            "fertilizer_name": eff_fert,
        })
    train_and_save_fertilizer_model(feedback_rows=feedback_rows)
    return get_all_models_info()
