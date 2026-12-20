import io
from pathlib import Path
import re
from typing import Any, Dict, Optional

from gtts import gTTS
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.services.recommendation_service import build_farmer_report

_FONT_REGISTERED = False
_ACTIVE_FONT = "Helvetica"


def _ensure_telugu_font() -> str:
    global _FONT_REGISTERED, _ACTIVE_FONT
    if _FONT_REGISTERED:
        return _ACTIVE_FONT

    candidates = [
        r"C:\Windows\Fonts\Nirmala.ttc",
        r"C:\Windows\Fonts\NirmalaS.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
    ]
    for path_str in candidates:
        p = Path(path_str)
        if p.exists():
            try:
                if p.suffix.lower() == ".ttc":
                    pdfmetrics.registerFont(TTFont("AgroTelugu", str(p), subfontIndex=0))
                else:
                    pdfmetrics.registerFont(TTFont("AgroTelugu", str(p)))
                _ACTIVE_FONT = "AgroTelugu"
                _FONT_REGISTERED = True
                return _ACTIVE_FONT
            except Exception:
                pass

    _FONT_REGISTERED = True
    _ACTIVE_FONT = "Helvetica"
    return _ACTIVE_FONT


def generate_telugu_farmer_pdf(
    rec_data: Dict[str, Any],
    *,
    urea_price: float = 266.50,
    dap_price: float = 1350.00,
    mop_price: float = 1650.00,
) -> bytes:
    """Render printable Farmer Report PDF in Telugu with bags, INR costs, and safety scores via ReportLab."""
    font_name = _ensure_telugu_font()
    report = build_farmer_report(
        crop_name=rec_data.get("crop_name", "Maize"),
        soil_type=rec_data.get("soil_type", "Sandy"),
        area_ha=float(rec_data.get("area_ha", 1.0)),
        predicted_fertilizer=rec_data.get("predicted_fertilizer", "Urea"),
        urea_kg=float(rec_data.get("urea_kg", 0.0)),
        dap_kg=float(rec_data.get("dap_kg", 0.0)),
        mop_kg=float(rec_data.get("mop_kg", 0.0)),
        food_safety_score=float(rec_data.get("food_safety_score", 0.0)),
        urea_price=urea_price,
        dap_price=dap_price,
        mop_price=mop_price,
    )

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header banner
    c.setFillColor(colors.HexColor("#064e3b"))
    c.rect(0, height - 92, width, 92, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont(font_name, 18)
    c.drawString(36, height - 42, "AgroSense AI — తెలుగు రైతు ఎరువుల నివేదిక")
    c.setFont(font_name, 10)
    c.drawString(
        36,
        height - 64,
        f"పంట (Crop): {report['telugu_crop']} ({rec_data.get('crop_name')})  |  నేల (Soil): {report['telugu_soil']}  |  విస్తీర్ణం: {rec_data.get('area_ha')} ha ({report['area_acres']} acres)",
    )
    c.drawString(36, height - 80, f"ఫీల్డ్ / పరికరం: {rec_data.get('device_id', 'FIELD-01')}  |  ఆహార భద్రతా స్కోరు: {rec_data.get('food_safety_score')}%")

    y = height - 125
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont(font_name, 13)
    c.drawString(36, y, "1. ఎరువుల మోతాదు (బస్తాలలో) & అంచనా ఖర్చు (₹)")
    y -= 22

    # Table header
    c.setFillColor(colors.HexColor("#ecfdf5"))
    c.rect(36, y - 6, width - 72, 22, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#065f46"))
    c.setFont(font_name, 10)
    cols = [44, 185, 275, 360, 445]
    headers = ["ఎరువు (Fertiliser)", "కిలోలు (kg)", "బస్తాలు (Bags)", "ధర/బస్తా (₹)", "మొత్తం ఖర్చు (₹)"]
    for x, h in zip(cols, headers):
        c.drawString(x, y, h)
    y -= 24

    rows = [
        ("యూరియా (Urea 45kg)", f"{rec_data.get('urea_kg', 0):.2f} kg", f"{report['bags']['urea_45kg']} బస్తాలు", f"₹{urea_price:.2f}", f"₹{report['costs_inr']['urea']:.2f}"),
        ("డి.ఏ.పి (DAP 50kg)", f"{rec_data.get('dap_kg', 0):.2f} kg", f"{report['bags']['dap_50kg']} బస్తాలు", f"₹{dap_price:.2f}", f"₹{report['costs_inr']['dap']:.2f}"),
        ("ఎం.ఓ.పి (MOP 50kg)", f"{rec_data.get('mop_kg', 0):.2f} kg", f"{report['bags']['mop_50kg']} బస్తాలు", f"₹{mop_price:.2f}", f"₹{report['costs_inr']['mop']:.2f}"),
    ]

    c.setFillColor(colors.HexColor("#1e293b"))
    for row in rows:
        for x, val in zip(cols, row):
            c.drawString(x, y, val)
        c.setStrokeColor(colors.HexColor("#e2e8f0"))
        c.line(36, y - 6, width - 36, y - 6)
        y -= 22

    # Total row
    c.setFillColor(colors.HexColor("#fef3c7"))
    c.rect(36, y - 6, width - 72, 22, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#92400e"))
    c.setFont(font_name, 11)
    c.drawString(44, y, "మొత్తం (Total)")
    c.drawString(275, y, f"{report['bags']['total_bags']} బస్తాలు")
    c.drawString(445, y, f"₹{report['costs_inr']['total']:.2f} (₹{report['costs_inr']['per_acre']:.0f}/acre)")
    y -= 36

    # Soil Telemetry Summary
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont(font_name, 12)
    c.drawString(36, y, "2. ప్రస్తుత మట్టి సెన్సార్ విలువలు & మోతాదు వివరణ")
    y -= 18
    c.setFont(font_name, 10)
    c.drawString(
        36,
        y,
        f"N: {rec_data.get('soil_n') or 'No data'}  |  P: {rec_data.get('soil_p') or 'No data'}  |  K: {rec_data.get('soil_k') or 'No data'}  |  pH: {rec_data.get('ph') or 'No data'}  |  తేమ: {rec_data.get('moisture') or 'No data'}%",
    )
    y -= 22

    # Print wrapped Telugu summary and dose explanations
    c.setFillColor(colors.HexColor("#065f46"))
    c.setFont(font_name, 10)
    summary_text = report["telugu_summary_text"]
    words = summary_text.split(" ")
    line = ""
    for w in words:
        cand = f"{line} {w}".strip()
        if len(cand) > 78:
            c.drawString(36, y, line)
            y -= 16
            line = w
        else:
            line = cand
    if line:
        c.drawString(36, y, line)
        y -= 24

    explanations = rec_data.get("dose_explanations") or {}
    c.setFillColor(colors.HexColor("#334155"))
    c.setFont(font_name, 9)
    for k, label in [("N", "Nitrogen"), ("P2O5", "Phosphorus"), ("K2O", "Potassium")]:
        exp = explanations.get(k)
        if exp:
            text_line = f"• {label}: {exp}"
            for start in range(0, len(text_line), 95):
                c.drawString(36, y, text_line[start:start + 95])
                y -= 14
            y -= 4

    c.showPage()
    c.save()
    return buf.getvalue()


def normalize_text_for_tts(text: str, lang: str = "te") -> str:
    """Prevent TTS engines from misreading decimals (e.g. 6.34) as clock times ('udhayam 6:34')."""
    if not text:
        return ""
    short = (lang or "te").split("-")[0].lower()

    if short == "te":
        cleaned = re.sub(r"₹\s*([\d,]+(?:\.\d+)?)", r"\1 రూపాయలు", text)
        cleaned = cleaned.replace("₹", " రూపాయలు ")
        cleaned = re.sub(r"(\d+)\.(\d+)", r"\1 పాయింట్ \2", cleaned)
        cleaned = cleaned.replace("%", " శాతం")
    elif short == "hi":
        cleaned = re.sub(r"₹\s*([\d,]+(?:\.\d+)?)", r"\1 रुपये", text)
        cleaned = cleaned.replace("₹", " रुपये ")
        cleaned = re.sub(r"(\d+)\.(\d+)", r"\1 दशमलव \2", cleaned)
        cleaned = cleaned.replace("%", " प्रतिशत")
    else:
        cleaned = re.sub(r"₹\s*([\d,]+(?:\.\d+)?)", r"\1 rupees", text)
        cleaned = cleaned.replace("₹", " rupees ")
        cleaned = re.sub(r"(\d+)\.(\d+)", r"\1 point \2", cleaned)
        cleaned = cleaned.replace("%", " percent")

    # Remove colons right before numbers so TTS does not treat them as HH:MM timestamps
    cleaned = re.sub(r":\s*(?=\d)", ", ", cleaned)
    cleaned = cleaned.replace("డి.ఏ.పి", "డి ఏ పి").replace("ఎం.ఓ.పి", "ఎం ఓ పి")
    return re.sub(r"\s+", " ", cleaned).strip()


def generate_speech_mp3(text: str, lang: str = "te") -> Optional[bytes]:
    """Generate MP3 speech via gTTS for te/hi/en; returns None if offline."""
    if not text:
        return None
    normalized = (lang or "te").split("-")[0].lower()
    if normalized not in ("te", "hi", "en", "ta", "kn", "ml", "mr", "bn", "gu", "pa"):
        normalized = "en"
    spoken = normalize_text_for_tts(text, lang=normalized)
    try:
        tts = gTTS(text=spoken[:1200], lang=normalized)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return None


def generate_telugu_speech_mp3(telugu_text: str) -> Optional[bytes]:
    """Generate Telugu MP3 spoken summary via gTTS; returns None if offline."""
    return generate_speech_mp3(telugu_text, lang="te")
