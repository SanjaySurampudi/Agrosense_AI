import json
import re
from typing import Any, Dict, List, Optional

import requests
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.crop_model import Crop
from app.models.sensor_model import AnalysisRecord, SensorReading
from app.services.ai_service import get_all_models_info
from app.services.recommendation_service import (
    DEFAULT_CROPS,
    get_crop_profile,
    get_required_ph_range,
    get_typical_crop_soil_values,
)
from app.services.serial_service import serial_manager

settings = get_settings()

# Crop name aliases across English, Telugu, Hindi, and common variants
CROP_ALIASES: Dict[str, List[str]] = {
    "Maize": ["maize", "corn", "మొక్కజొన్న", "మక్కా", "makka", "मक्का", "भुट्टा"],
    "Paddy": ["paddy", "rice", "వరి", "ధాన్యం", "బియ్యం", "dhan", "chawal", "धान", "चावल"],
    "Wheat": ["wheat", "గోధుమ", "గోధుమలు", "gehu", "गेहूं", "गेहूँ"],
    "Barley": ["barley", "బార్లీ", "జవ", "jau", "जौ"],
    "Millets": ["millets", "millet", "సజ్జలు", "జొన్న", "రాగులు", "bajra", "jowar", "ragi", "बाजरा", "ज्वार"],
    "Sugarcane": ["sugarcane", "చెరకు", "ganna", "गन्ना"],
    "Cotton": ["cotton", "పత్తి", "kapas", "कपास"],
    "Jute": ["jute", "జనపనార", "జూట్", "pat", "जूट"],
    "Tobacco": ["tobacco", "పొగాకు", "tambaku", "तम्बाकू", "तंबाकू"],
    "Oil seeds": ["oil seeds", "oilseed", "నూనె గింజలు", "tilhan", "तिलहन"],
    "Pulses": ["pulses", "పప్పులు", "పప్పు ధాన్యాలు", "dal", "दाल", "दलहन"],
    "Ground Nuts": ["ground nuts", "groundnut", "groundnuts", "peanut", "వేరుశనగ", "మూంగ్‌ఫలి", "moongfali", "मूंगफली"],
    "Chickpea": ["chickpea", "శనగలు", "chana", "चना"],
    "Kidneybeans": ["kidneybeans", "rajma", "రాజ్మా", "राजमा"],
    "Pigeonpeas": ["pigeonpeas", "కందులు", "toor", "arhar", "अरहर", "तूर"],
    "Mothbeans": ["mothbeans", "moth bean", "మొత్", "मोठ"],
    "Mungbean": ["mungbean", "పెసలు", "moong", "मूंग"],
    "Blackgram": ["blackgram", "మినుములు", "urad", "उड़द"],
    "Lentil": ["lentil", "మసూర్", "masoor", "मसूर"],
    "Pomegranate": ["pomegranate", "దానిమ్మ", "anar", "अनार"],
    "Banana": ["banana", "అరటి", "kela", "केला"],
    "Mango": ["mango", "మామిడి", "aam", "आम"],
    "Grapes": ["grapes", "grape", "ద్రాక్ష", "angoor", "अंगूर"],
    "Watermelon": ["watermelon", "పుచ్చకాయ", "tarbooj", "तरबूज"],
    "Muskmelon": ["muskmelon", "ఖర్బూజా", "kharbooja", "खरबूजा"],
    "Apple": ["apple", "ఆపిల్", "యాపిల్", "seb", "सेब"],
    "Orange": ["orange", "నారింజ", "santra", "संतरा"],
    "Papaya": ["papaya", "బొప్పాయి", "papita", "पपीता"],
    "Coconut": ["coconut", "కొబ్బరి", "nariyal", "नारियल"],
    "Coffee": ["coffee", "కాఫీ", "कॉफ़ी", "कॉफी"],
}

SOIL_ALIASES: Dict[str, List[str]] = {
    "Sandy": ["sandy", "ఇసుక", "రేగడి కాదు", "baluai", "बलुई", "रेतीली"],
    "Loamy": ["loamy", "loam", "గరప", "दोमट"],
    "Black": ["black", "నల్లరేగడి", "నల్ల", "kali", "काली"],
    "Red": ["red", "ఎర్ర", "ఎర్రనేల", "lal", "लाल"],
    "Clayey": ["clayey", "clay", "బంకమట్టి", "chikni", "चिकनी"],
}


def detect_text_language(text: str, preferred_lang: str = "en") -> str:
    """Detect script from the user's question; fall back to the UI-selected language."""
    if not text:
        return (preferred_lang or "en").split("-")[0].lower()

    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    if re.search(r"[\u0D00-\u0D7F]", text):
        return "ml"
    if re.search(r"[\u0980-\u09FF]", text):
        return "bn"
    if re.search(r"[\u0A80-\u0AFF]", text):
        return "gu"
    if re.search(r"[\u0A00-\u0A7F]", text):
        return "pa"
    if re.search(r"[\u0600-\u06FF]", text):
        return "ur"

    # Romanized Telugu / Hindi word cues
    low = text.lower()
    if any(w in low.split() for w in ("ela", "undi", "panta", "matti", "entha", "cheppu", "yemiti", "telugu")):
        return "te"
    if any(w in low.split() for w in ("kaisa", "kaise", "fasal", "mitti", "kitna", "batao", "hindi")):
        return "hi"

    return (preferred_lang or "en").split("-")[0].lower()


def _translate_text(text: str, target_lang: str, source_lang: str = "en") -> str:
    """Best-effort lightweight translation via public HTTP endpoint; safe offline fallback."""
    target = (target_lang or "en").split("-")[0].lower()
    source = (source_lang or "en").split("-")[0].lower()
    if not text or target == source:
        return text

    try:
        resp = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text},
            timeout=2.5,
        )
        if resp.status_code == 200:
            payload = resp.json()
            if isinstance(payload, list) and payload and isinstance(payload[0], list):
                translated = "".join(part[0] for part in payload[0] if part and part[0])
                if translated.strip():
                    return translated.strip()
    except Exception:
        pass
    return text


def _extract_crop_and_soil(
    question_lower: str,
    explicit_crop: Optional[str],
    explicit_soil: Optional[str],
    db: Session,
) -> tuple[Optional[str], Optional[str]]:
    detected_crop = explicit_crop
    for canonical, tokens in CROP_ALIASES.items():
        if any(tok in question_lower for tok in tokens):
            detected_crop = canonical
            break

    # Also check custom DB crops not in CROP_ALIASES
    if not detected_crop:
        for c in db.query(Crop).all():
            if c.name.lower() in question_lower:
                detected_crop = c.name
                break

    detected_soil = explicit_soil
    for canonical, tokens in SOIL_ALIASES.items():
        if any(tok in question_lower for tok in tokens):
            detected_soil = canonical
            break

    return detected_crop, detected_soil


def _build_farm_snapshot(db: Session, target_crop: Optional[str], target_soil: Optional[str]) -> Dict[str, Any]:
    latest_reading = (
        db.query(SensorReading)
        .order_by(SensorReading.created_at.desc(), SensorReading.id.desc())
        .first()
    )
    latest_rec = (
        db.query(AnalysisRecord)
        .order_by(AnalysisRecord.created_at.desc(), AnalysisRecord.id.desc())
        .first()
    )

    active_crop = target_crop or (latest_rec.crop_name if latest_rec else (latest_reading.crop_name if latest_reading else "Maize"))
    active_soil = target_soil or (latest_rec.soil_type if latest_rec else (latest_reading.soil_type if latest_reading else "Sandy"))

    crop_row = db.query(Crop).filter(Crop.name.ilike(active_crop)).first()
    profile = get_crop_profile(active_crop, db)
    req_ph_min, req_ph_max, crop_ph, soil_ph, ph_conflict = get_required_ph_range(profile, active_soil)
    typical = get_typical_crop_soil_values(active_crop, active_soil, db)

    missing = json.loads(latest_rec.missing_sensors_json or "[]") if latest_rec else []
    alerts = json.loads(latest_rec.safety_alerts_json or "[]") if latest_rec else []

    return {
        "active_crop": profile["name"],
        "active_soil": active_soil,
        "crop_stage": crop_row.current_stage if crop_row else profile.get("current_stage", "Vegetative"),
        "required_ph_min": req_ph_min,
        "required_ph_max": req_ph_max,
        "crop_ph": crop_ph,
        "soil_ph": soil_ph,
        "ph_conflict": ph_conflict,
        "base_npk_kg_ha": {
            "N": profile["base_n"],
            "P2O5": profile["base_p2o5"],
            "K2O": profile["base_k2o"],
        },
        "max_npk_kg_ha": {
            "N": profile["max_n"],
            "P2O5": profile["max_p2o5"],
            "K2O": profile["max_k2o"],
        },
        "food_safety_note": profile.get("food_safety_note", ""),
        "typical_parameters": typical["parameters"],
        "soil_retention_note": typical["soil_retention_note"],
        "has_live_telemetry": latest_reading is not None,
        "serial_connected": serial_manager.connected,
        "serial_port": serial_manager.port,
        "latest_reading": (
            {
                "device_id": latest_reading.device_id,
                "crop": latest_reading.crop_name,
                "soil_type": latest_reading.soil_type,
                "N": latest_reading.soil_n,
                "P": latest_reading.soil_p,
                "K": latest_reading.soil_k,
                "ph": latest_reading.ph,
                "moisture": latest_reading.moisture,
                "soil_temp": latest_reading.soil_temp,
                "air_temp": latest_reading.air_temp,
                "humidity": latest_reading.humidity,
                "rainfall": latest_reading.rainfall,
                "recorded_at": latest_reading.created_at.isoformat() if latest_reading.created_at else None,
            }
            if latest_reading
            else None
        ),
        "latest_analysis": (
            {
                "crop_name": latest_rec.crop_name,
                "soil_type": latest_rec.soil_type,
                "area_ha": latest_rec.area_ha,
                "predicted_fertilizer": latest_rec.predicted_fertilizer,
                "confidence_pct": latest_rec.confidence_pct,
                "recommended_product_kg": latest_rec.recommended_product_kg,
                "recommended_crop": latest_rec.recommended_crop,
                "crop_confidence_pct": latest_rec.crop_confidence_pct,
                "n_class": latest_rec.n_class,
                "p_class": latest_rec.p_class,
                "k_class": latest_rec.k_class,
                "dap_kg": latest_rec.dap_kg,
                "urea_kg": latest_rec.urea_kg,
                "mop_kg": latest_rec.mop_kg,
                "dap_per_acre": latest_rec.dap_per_acre,
                "urea_per_acre": latest_rec.urea_per_acre,
                "mop_per_acre": latest_rec.mop_per_acre,
                "food_safety_score": latest_rec.food_safety_score,
                "missing_sensors": missing,
                "alerts": alerts,
            }
            if latest_rec
            else None
        ),
    }


def _try_llm_answer(question: str, reply_lang: str, snapshot: Dict[str, Any]) -> Optional[str]:
    """Use configured Gemini or OpenAI key for open-ended multilingual farmer Q&A."""
    system_prompt = (
        "You are AgroSense Voice AI, a concise, practical precision-agriculture assistant speaking to a farmer. "
        f"Reply strictly in language code '{reply_lang}' using simple spoken sentences (2 to 5 sentences max, no markdown stars or tables). "
        "Base all live sensor values, missing probes ('No data'), pH alerts, fertilizer kg/acre doses, and crop typical values strictly on the FARM_CONTEXT JSON below. "
        "If the farmer asks any general farming, pest, disease, irrigation, weather, or agricultural question beyond sensor readings, give accurate, safe agronomic advice.\n\n"
        f"FARM_CONTEXT:\n{json.dumps(snapshot, default=str)}"
    )

    if settings.GEMINI_API_KEY:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={settings.GEMINI_API_KEY}"
            )
            resp = requests.post(
                url,
                json={
                    "contents": [
                        {"role": "user", "parts": [{"text": f"{system_prompt}\n\nFarmer question: {question}"}]}
                    ]
                },
                timeout=8.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                if text.strip():
                    return text.strip()
        except Exception:
            pass

    if settings.OPENAI_API_KEY:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question},
                    ],
                    "max_tokens": 260,
                    "temperature": 0.4,
                },
                timeout=8.0,
            )
            if resp.status_code == 200:
                text = resp.json()["choices"][0]["message"]["content"]
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass

    return None


def _format_crop_status_en(snapshot: Dict[str, Any], asked_crop: Optional[str]) -> str:
    crop = snapshot["active_crop"]
    soil = snapshot["active_soil"]
    req_min = snapshot["required_ph_min"]
    req_max = snapshot["required_ph_max"]
    base = snapshot["base_npk_kg_ha"]
    lr = snapshot["latest_reading"]
    la = snapshot["latest_analysis"]

    lines = [
        f"Crop profile for {crop} in {soil} soil (growth stage: {snapshot['crop_stage']}): "
        f"required soil pH is {req_min} to {req_max}, and standard NPK uptake target is "
        f"{base['N']:.0f} kg Nitrogen, {base['P2O5']:.0f} kg Phosphorus, and {base['K2O']:.0f} kg Potassium per hectare."
    ]

    if lr and la:
        ph_txt = f"{lr['ph']:.2f}" if lr["ph"] is not None else "No data"
        moist_txt = f"{lr['moisture']:.0f}%" if lr["moisture"] is not None else "No data"
        npk_txt = (
            f"N={lr['N']}, P={lr['P']}, K={lr['K']}"
            if lr["N"] is not None
            else "NPK probe has No data"
        )
        temp_txt = f"{lr['air_temp']:.1f}°C" if lr["air_temp"] is not None else "No data"

        if asked_crop and asked_crop.lower() != la["crop_name"].lower():
            lines.append(
                f"Your latest sensor reading (logged under {la['crop_name']}) shows {npk_txt}, "
                f"pH {ph_txt}, moisture {moist_txt}, and air temperature {temp_txt}."
            )
            if lr["ph"] is not None:
                if lr["ph"] < req_min or lr["ph"] > req_max:
                    lines.append(
                        f"Warning: measured pH {lr['ph']:.2f} is outside {crop}'s required {req_min} to {req_max} window."
                    )
                else:
                    lines.append(f"Good news: measured pH {lr['ph']:.2f} fits {crop} in {soil} soil.")
        else:
            lines.append(
                f"Live field telemetry shows {npk_txt}, soil pH {ph_txt}, moisture {moist_txt}, and temperature {temp_txt}. "
                f"AI recommends {la['predicted_fertilizer']} with Urea {la['urea_per_acre']} kg/acre, "
                f"DAP {la['dap_per_acre']} kg/acre, and MOP {la['mop_per_acre']} kg/acre "
                f"(Food Safety Score {la['food_safety_score']}%)."
            )
            if la["alerts"]:
                top_alert = la["alerts"][0]
                lines.append(f"Active alert — {top_alert['title']}: {top_alert['message']}")
    else:
        lines.append(
            "No live sensor readings are stored yet. Connect your Arduino Uno on Live Monitoring or run Manual Analysis to evaluate live field values."
        )

    lines.append(snapshot["food_safety_note"])
    return " ".join(lines)


def _rule_based_answer_en(question_en: str, snapshot: Dict[str, Any], asked_crop: Optional[str]) -> str:
    q = question_en.lower()
    crop = snapshot["active_crop"]
    soil = snapshot["active_soil"]
    lr = snapshot["latest_reading"]
    la = snapshot["latest_analysis"]
    typ_map = {p["key"]: p for p in snapshot["typical_parameters"]}

    # 1. Explicit live alerts / pH check
    if any(k in q for k in ("ph", "acid", "alkal", "lime", "gypsum", "alert", "warning")):
        req_min, req_max = snapshot["required_ph_min"], snapshot["required_ph_max"]
        if lr and lr["ph"] is not None:
            ph = lr["ph"]
            if ph < req_min:
                return (
                    f"Measured soil pH is {ph:.2f}, which is too acidic for {crop} in {soil} soil (required {req_min} to {req_max}). "
                    "Apply agricultural lime or dolomite before adding fertilizer so nutrients remain available to roots."
                )
            if ph > req_max:
                return (
                    f"Measured soil pH is {ph:.2f}, which is too alkaline for {crop} in {soil} soil (required {req_min} to {req_max}). "
                    "Apply agricultural gypsum, elemental sulfur, or organic compost to unlock Phosphorus and iron uptake."
                )
            return f"Your measured soil pH {ph:.2f} is optimal for {crop} in {soil} soil (required {req_min} to {req_max})."
        return f"For {crop} in {soil} soil, keep pH between {req_min} and {req_max}. No live pH sensor reading is connected right now."

    # 2. Fertilizer / Urea / DAP / MOP / Dose questions
    if any(k in q for k in ("fertilizer", "urea", "dap", "mop", "dose", "dosage", "kg", "acre", "apply", "split", "nutrient", "npk")):
        if la and la["predicted_fertilizer"] != "No Data":
            return (
                f"For {la['crop_name']} on {la['soil_type']} soil ({la['area_ha']} ha), AI recommends {la['predicted_fertilizer']} "
                f"({la['confidence_pct']}% confidence). Per acre doses are Urea {la['urea_per_acre']} kg/acre, "
                f"DAP {la['dap_per_acre']} kg/acre, and MOP {la['mop_per_acre']} kg/acre. "
                "Apply DAP, MOP, and one-third of Urea as basal dose, then split remaining Urea at vegetative and flowering stages."
            )
        base = snapshot["base_npk_kg_ha"]
        return (
            f"Typical fertilizer baseline for {crop} is {base['N']:.0f} kg N, {base['P2O5']:.0f} kg P2O5, and {base['K2O']:.0f} kg K2O per hectare. "
            "Connect an active NPK probe or enter NPK in Manual Analysis so the AI can compute exact Urea, DAP, and MOP kg/acre doses."
        )

    # 3. Best crop / crop recommendation / suitable crop
    if any(k in q for k in ("best crop", "which crop", "recommend crop", "suitable crop", "grow")):
        if la and la["recommended_crop"] != "No Data":
            return (
                f"Based on your live soil NPK, pH, temperature, and humidity, the Crop Recommendation ML model "
                f"suggests {la['recommended_crop']} with {la['crop_confidence_pct']}% confidence."
            )
        return (
            "The Crop Recommendation model evaluates N, P, K, pH, temperature, humidity, and rainfall across 22 crops. "
            "Send live N, P, K, and pH readings from Arduino or Manual Analysis to get your top-3 matching crops."
        )

    # 4. Typical values / ideal range
    if any(k in q for k in ("typical", "ideal", "normal", "range", "required")):
        n_p, p_p, k_p, m_p, ph_p = typ_map["N"], typ_map["P"], typ_map["K"], typ_map["moisture"], typ_map["ph"]
        return (
            f"Typical values for {crop} in {soil} soil: Nitrogen {n_p['min']} to {n_p['max']}, "
            f"Phosphorus {p_p['min']} to {p_p['max']}, Potassium {k_p['min']} to {k_p['max']}, "
            f"Soil pH {ph_p['min']} to {ph_p['max']}, and Moisture {m_p['min']} to {m_p['max']}%. "
            f"{snapshot['soil_retention_note']}."
        )

    # 5. Live sensor / moisture / irrigation / arduino USB status
    if any(k in q for k in ("sensor", "arduino", "usb", "com", "no data", "moisture", "water", "irrigat", "temperature", "humidity")):
        if "arduino" in q or "usb" in q or "com" in q:
            st = f"Connected on {snapshot['serial_port']}" if snapshot["serial_connected"] else "Currently disconnected"
            return (
                f"Arduino USB status: {st}. Make sure Arduino IDE Serial Monitor is closed, scan USB ports on Live Monitoring, "
                "and select 9600 baud. Any unplugged probe displays 'No data' automatically."
            )
        if lr:
            m_txt = f"{lr['moisture']:.0f}%" if lr["moisture"] is not None else "No data"
            m_rng = typ_map["moisture"]
            advice = ""
            if lr["moisture"] is not None and lr["moisture"] < 25:
                advice = " Soil is dry—irrigate lightly before applying fertilizer to prevent nitrogen loss."
            return (
                f"Latest sensors: Moisture is {m_txt} (typical for {soil} soil: {m_rng['min']}–{m_rng['max']}%), "
                f"Air Temp {lr['air_temp']}°C, Humidity {lr['humidity']}%, Soil pH {lr['ph']}.{advice}"
            )
        return "No live sensor data has arrived yet. Connect your Arduino Uno on Live Monitoring or use Manual Analysis."

    # 6. Pests / yellow leaves / disease / organic / yield / general agronomy FAQ
    if any(k in q for k in ("yellow", "chlorosis", "pale leaf", "leaves turning")):
        return (
            f"Yellowing leaves on {crop} usually point to Nitrogen deficiency, waterlogging, or iron/zinc lockup above pH 7.5. "
            "Check your Soil pH and Nitrogen on the Dashboard: if pH is above range apply compost or gypsum, and split Urea rather than over-dosing."
        )
    if any(k in q for k in ("pest", "insect", "worm", "aphid", "fungus", "disease", "spray")):
        return (
            f"Avoid excess Nitrogen on {crop}, as lush over-fed leaves attract aphids and bollworms. "
            "Maintain balanced Potassium for strong cell walls, ensure good drainage, and inspect undersides of leaves early morning before spraying neem oil or targeted biocontrols."
        )
    if any(k in q for k in ("organic", "compost", "manure", "vermicompost", "biofertilizer", "natural")):
        return (
            f"You can pair precision chemical doses with 2 to 4 tonnes per hectare of well-decomposed farmyard manure or vermicompost. "
            f"In {soil} soil, organic matter improves water retention, buffers pH toward {snapshot['required_ph_min']}–{snapshot['required_ph_max']}, and reduces fertilizer runoff."
        )
    if any(k in q for k in ("model", "accuracy", "ai", "healthy", "harmful", "food safety", "cancer")):
        info = get_all_models_info()
        return (
            f"AgroSense AI uses two Random Forest models: the Fertilizer Classifier (~{info['rf_metrics']['accuracy']}% accuracy) "
            f"and Crop Recommendation Classifier (~{info['crop_model']['rf_metrics']['accuracy']}% accuracy). "
            "Food safety caps prevent nitrate and cadmium surplus so your crop stays in the Healthy slice rather than Harmful."
        )

    # 7. Default / Crop Status / General fallback — still informative and crop-aware!
    if asked_crop or any(k in q for k in ("status", "crop", "health", "report", "how is", "check", "summary", "condition")):
        return _format_crop_status_en(snapshot, asked_crop)

    # General fallback combining crop status + helpful guidance for any general question
    base_status = _format_crop_status_en(snapshot, asked_crop)
    return (
        f"Here is your current update for {crop} in {soil} soil: {base_status} "
        "You can ask me about pH alerts, Urea/DAP/MOP doses per acre, irrigation moisture, pests, organic practices, or typical crop values."
    )


def _native_telugu_fallback(snapshot: Dict[str, Any]) -> str:
    crop = snapshot["active_crop"]
    soil = snapshot["active_soil"]
    req_min, req_max = snapshot["required_ph_min"], snapshot["required_ph_max"]
    lr, la = snapshot["latest_reading"], snapshot["latest_analysis"]
    if lr and la:
        ph_s = f"{lr['ph']:.2f}" if lr["ph"] is not None else "డేటా లేదు"
        m_s = f"{lr['moisture']:.0f}%" if lr["moisture"] is not None else "డేటా లేదు"
        return (
            f"{crop} ({soil} నేల) స్థితి: కావలసిన pH {req_min} నుండి {req_max}. "
            f"ప్రస్తుత సెన్సార్ మట్టి pH {ph_s}, తేమ {m_s}. "
            f"AI సూచించిన ఎరువు {la['predicted_fertilizer']} — ఎకరానికి యూరియా {la['urea_per_acre']} కిలోలు, "
            f"DAP {la['dap_per_acre']} కిలోలు, MOP {la['mop_per_acre']} కిలోలు వేయండి."
        )
    return (
        f"{crop} ({soil} నేల) కు కావలసిన pH {req_min} నుండి {req_max}. "
        "ప్రస్తుతం లైవ్ సెన్సార్ డేటా లేదు. Arduino USB లేదా మాన్యువల్ విశ్లేషణ ఉపయోగించండి."
    )


def _native_hindi_fallback(snapshot: Dict[str, Any]) -> str:
    crop = snapshot["active_crop"]
    soil = snapshot["active_soil"]
    req_min, req_max = snapshot["required_ph_min"], snapshot["required_ph_max"]
    lr, la = snapshot["latest_reading"], snapshot["latest_analysis"]
    if lr and la:
        ph_s = f"{lr['ph']:.2f}" if lr["ph"] is not None else "डेटा नहीं"
        m_s = f"{lr['moisture']:.0f}%" if lr["moisture"] is not None else "डेटा नहीं"
        return (
            f"{crop} ({soil} मिट्टी) की स्थिति: आवश्यक pH {req_min} से {req_max}। "
            f"वर्तमान सेंसर pH {ph_s}, नमी {m_s}। "
            f"AI सुझाव: {la['predicted_fertilizer']} — प्रति एकड़ यूरिया {la['urea_per_acre']} किग्रा, "
            f"DAP {la['dap_per_acre']} किग्रा, और MOP {la['mop_per_acre']} किग्रा डालें।"
        )
    return (
        f"{crop} ({soil} मिट्टी) के लिए आवश्यक pH {req_min} से {req_max} है। "
        "अभी कोई लाइव सेंसर डेटा नहीं है। कृपया Arduino USB जोड़ें या मैनुअल विश्लेषण चलाएं।"
    )


def answer_farmer_question(
    db: Session,
    *,
    question: str,
    preferred_lang: str = "en",
    crop: Optional[str] = None,
    soil_type: Optional[str] = None,
) -> Dict[str, Any]:
    raw_q = (question or "").strip()
    reply_lang = detect_text_language(raw_q, preferred_lang=preferred_lang)

    # Detect crop/soil in original text first (handles Telugu/Hindi crop words), then also translated English query
    asked_crop, asked_soil = _extract_crop_and_soil(raw_q.lower(), crop, soil_type, db)

    question_en = raw_q
    if reply_lang != "en":
        translated_q = _translate_text(raw_q, target_lang="en", source_lang=reply_lang)
        if translated_q:
            question_en = translated_q
        if not asked_crop or not asked_soil:
            c2, s2 = _extract_crop_and_soil(question_en.lower(), asked_crop, asked_soil, db)
            asked_crop = asked_crop or c2
            asked_soil = asked_soil or s2

    snapshot = _build_farm_snapshot(db, asked_crop, asked_soil)

    # 1. Try optional LLM if API key is configured
    llm_reply = _try_llm_answer(raw_q, reply_lang, snapshot)
    used_mode = "llm"
    if llm_reply:
        final_answer = llm_reply
    else:
        used_mode = "agrosense_engine"
        answer_en = _rule_based_answer_en(question_en, snapshot, asked_crop)
        if reply_lang != "en":
            translated = _translate_text(answer_en, target_lang=reply_lang, source_lang="en")
            if translated != answer_en:
                final_answer = translated
            elif reply_lang == "te":
                final_answer = _native_telugu_fallback(snapshot)
            elif reply_lang == "hi":
                final_answer = _native_hindi_fallback(snapshot)
            else:
                final_answer = answer_en
        else:
            final_answer = answer_en

    voice_locale_map = {
        "en": "en-IN",
        "te": "te-IN",
        "hi": "hi-IN",
        "ta": "ta-IN",
        "kn": "kn-IN",
        "ml": "ml-IN",
        "mr": "mr-IN",
        "bn": "bn-IN",
        "gu": "gu-IN",
        "pa": "pa-IN",
        "es": "es-ES",
        "fr": "fr-FR",
        "de": "de-DE",
        "ar": "ar-SA",
    }

    return {
        "answer": final_answer,
        "detected_language": reply_lang,
        "speech_locale": voice_locale_map.get(reply_lang, f"{reply_lang}-{reply_lang.upper()}" if len(reply_lang) == 2 else "en-IN"),
        "crop": snapshot["active_crop"],
        "soil_type": snapshot["active_soil"],
        "mode": used_mode,
        "has_live_telemetry": snapshot["has_live_telemetry"],
    }
