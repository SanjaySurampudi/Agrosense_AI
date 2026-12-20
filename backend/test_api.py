from pathlib import Path
from fastapi.testclient import TestClient

from app.core.rate_limiter import rate_limiter
from app.database.connection import engine
from app.main import app
from app.services.serial_service import parse_arduino_line


def _login(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    body = res.json()
    assert "hashed_password" not in body["user"]
    return {"Authorization": f"Bearer {body['access_token']}"}


def run_tests():
    rate_limiter.reset()
    with TestClient(app) as client:
        farmer_h = _login(client, "rakesh@agrosense.ai", "agrosense123")
        officer_h = _login(client, "officer@agrosense.ai", "officer123")
        admin_h = _login(client, "admin@agrosense.ai", "admin123")

        # 1. Verify strict empty-state when no live readings exist
        assert client.get("/api/sensors/latest").json() is None
        assert client.get("/api/sensors/stream").json() == []
        assert client.get("/api/recommendations/latest").json() is None
        assert client.get("/api/history/").json() == []
        print("Empty-state check PASSED (0 dummy readings).")

        # 2. Verify Arduino USB serial line parser (including exact tESTING.ino JSON & disconnected fallbacks)
        parsed = parse_arduino_line('{"device_id":"ARDUINO-UNO-USB","N":37,"P":0,"K":0,"ph":null,"moisture":38,"soil_temp":NaN,"temp":26,"humidity":52}')
        assert parsed is not None
        assert parsed["N"] == 37.0 and parsed["ph"] is None and parsed["soil_temp"] is None
        testing_ino_all_off = parse_arduino_line('{"nitrogen":0,"phosphorus":0,"potassium":0,"ph":0.00,"moisture":0,"airTemp":0.0,"humidity":0.0,"soilTemp":0.0}')
        assert testing_ino_all_off is not None
        assert testing_ino_all_off["N"] is None and testing_ino_all_off["P"] is None and testing_ino_all_off["K"] is None
        assert testing_ino_all_off["ph"] is None and testing_ino_all_off["temp"] is None and testing_ino_all_off["humidity"] is None and testing_ino_all_off["soil_temp"] is None
        testing_ino_partial = parse_arduino_line('{"nitrogen":37,"phosphorus":0,"potassium":0,"ph":6.50,"moisture":38,"airTemp":26.0,"humidity":52.0,"soilTemp":0.0}')
        assert testing_ino_partial is not None
        assert testing_ino_partial["N"] == 37.0 and testing_ino_partial["ph"] == 6.5 and testing_ino_partial["temp"] == 26.0 and testing_ino_partial["soil_temp"] is None
        kv = parse_arduino_line("N:37,P:0,K:0,pH:NA,M:38,T:26,H:52")
        assert kv is not None and kv["N"] == 37.0 and kv["ph"] is None
        print("Arduino USB serial parser (including tESTING.ino) PASSED.")

        # 3. Verify USB Serial endpoints
        r = client.get("/api/sensors/serial/ports")
        assert r.status_code == 200 and "ports" in r.json()
        r = client.get("/api/sensors/serial/status")
        assert r.status_code == 200 and r.json()["connected"] is False and r.json()["is_live_streaming"] is False
        print("USB serial endpoints PASSED.")

        # 4. Partial sensor packet (pH and soil_temp disconnected -> None)
        r = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={
                "crop": "Maize",
                "soil_type": "Sandy",
                "N": 37,
                "P": 0,
                "K": 0,
                "ph": None,
                "moisture": 38,
                "soil_temp": None,
                "temp": 26,
                "humidity": 52,
                "save_record": False,
            },
        )
        assert r.status_code == 200, r.text
        p_partial = r.json()
        assert p_partial["ph"] is None
        assert p_partial["soil_temp"] is None
        assert "Soil pH" in p_partial["missing_sensors"]
        assert "Soil Temperature" in p_partial["missing_sensors"]
        assert p_partial["predicted_fertilizer"] == "Urea"
        assert p_partial["recommended_crop"] == "No Data"
        print("Partial missing-sensor handling PASSED:", p_partial["missing_sensors"])

        # 5. Critical NPK missing -> 'No Data' (no fake values)
        r = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={
                "crop": "Maize",
                "soil_type": "Sandy",
                "N": None,
                "P": None,
                "K": None,
                "ph": 6.5,
                "moisture": 40,
                "temp": 26,
                "humidity": 52,
                "save_record": False,
            },
        )
        assert r.status_code == 200, r.text
        p_none = r.json()
        assert p_none["predicted_fertilizer"] == "No Data"
        assert p_none["n_class"] == "No Data"
        assert p_none["dap_kg"] == 0.0 and p_none["urea_kg"] == 0.0
        print("Missing-NPK 'No Data' handling PASSED.")

        # 6. Crop + Soil-Type specific pH range alerts
        # Maize (5.8-7.0) + Sandy (5.5-7.2) => required 5.8-7.0. pH 7.4 crosses upper bound!
        r = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={
                "crop": "Maize",
                "soil_type": "Sandy",
                "N": 42,
                "P": 38,
                "K": 35,
                "ph": 7.4,
                "moisture": 41,
                "soil_temp": 26.7,
                "temp": 27.0,
                "humidity": 76.0,
                "save_record": False,
            },
        )
        assert r.status_code == 200, r.text
        p_maize_high = r.json()
        assert p_maize_high["required_ph_min"] == 5.8 and p_maize_high["required_ph_max"] == 7.0
        assert any("pH Above Required Range" in a["title"] for a in p_maize_high["safety_alerts"])

        # Same pH 7.4 for Cotton (6.0-8.0) + Black soil (6.5-8.2) => required 6.5-8.0 => Optimal (no pH out-of-range alert)
        r = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={
                "crop": "Cotton",
                "soil_type": "Black",
                "N": 42,
                "P": 38,
                "K": 35,
                "ph": 7.4,
                "moisture": 41,
                "soil_temp": 26.7,
                "temp": 27.0,
                "humidity": 76.0,
                "save_record": False,
            },
        )
        assert r.status_code == 200, r.text
        p_cotton_ok = r.json()
        assert p_cotton_ok["required_ph_min"] == 6.5 and p_cotton_ok["required_ph_max"] == 8.0
        assert not any("Out of Range" in a["category"] for a in p_cotton_ok["safety_alerts"])

        # Coffee (5.0-6.5) + Red (5.5-7.2) => required 5.5-6.5. pH 4.9 => critical acidic alert
        r = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={
                "crop": "Coffee",
                "soil_type": "Red",
                "N": 42,
                "P": 38,
                "K": 35,
                "ph": 4.9,
                "moisture": 45,
                "soil_temp": 22.0,
                "temp": 24.0,
                "humidity": 75.0,
                "save_record": False,
            },
        )
        assert r.status_code == 200, r.text
        p_coffee_low = r.json()
        assert p_coffee_low["required_ph_min"] == 5.5 and p_coffee_low["required_ph_max"] == 6.5
        assert any("pH Below Required Range" in a["title"] and a["severity"] == "critical" for a in p_coffee_low["safety_alerts"])
        print("Crop + Soil-Type pH range alerts PASSED.")

        # 7. Verify Typical Values endpoint for Crop + Soil Type
        r_typ = client.get("/api/crops/typical-values", params={"crop": "Apple", "soil_type": "Sandy"})
        assert r_typ.status_code == 200, r_typ.text
        typ_data = r_typ.json()
        assert typ_data["crop"] == "Apple" and typ_data["soil_type"] == "Sandy"
        ph_param = next(p for p in typ_data["parameters"] if p["key"] == "ph")
        assert ph_param["min"] == 5.5 and ph_param["max"] == 6.8
        print("Typical crop + soil values endpoint PASSED.")

        # 8. Verify Multilingual AI Voice Assistant endpoint (EN / TE / HI + Crop Status)
        r_en = client.post(
            "/api/assistant/ask",
            json={"question": "What is the status of Apple?", "language": "en"},
        )
        assert r_en.status_code == 200, r_en.text
        d_en = r_en.json()
        assert d_en["crop"] == "Apple" and "5.5 to 6.8" in d_en["answer"]

        r_te = client.post(
            "/api/assistant/ask",
            json={"question": "నా మొక్కజొన్న పంట స్థితి ఎలా ఉంది?", "language": "te"},
        )
        assert r_te.status_code == 200, r_te.text
        d_te = r_te.json()
        assert d_te["detected_language"] == "te" and d_te["crop"] == "Maize" and d_te["speech_locale"] == "te-IN"

        r_hi = client.post(
            "/api/assistant/ask",
            json={"question": "मेरी धान की फसल कैसी है?", "language": "hi"},
        )
        assert r_hi.status_code == 200, r_hi.text
        d_hi = r_hi.json()
        assert d_hi["detected_language"] == "hi" and d_hi["crop"] == "Paddy" and d_hi["speech_locale"] == "hi-IN"
        print("Multilingual AI Voice Assistant endpoint PASSED.")

        # 9. Verify R1 checks: 5-reading averaging & 3 soil-card comparison capture
        for i in range(5):
            res_ing = client.post(
                "/api/sensors/ingest",
                headers=farmer_h,
                json={
                    "device_id": "ESP32-SOIL-NODE-01",
                    "crop_name": "Maize",
                    "soil_type": "Loamy",
                    "N": 44 + i,
                    "P": 38,
                    "K": 34,
                    "ph": 6.5,
                    "moisture": 42,
                    "soil_temp": 26.0,
                    "temp": 27.0,
                    "humidity": 65.0,
                    "source": "esp32",
                },
            )
            assert res_ing.status_code == 200, res_ing.text

        avg_res = client.get("/api/sensors/averaged-sample", params={"window": 5})
        assert avg_res.status_code == 200, avg_res.text
        avg_data = avg_res.json()
        assert avg_data["sample_count"] == 5 and avg_data["ready"] is True
        assert avg_data["averages"]["N"] == 46.0
        assert client.get("/api/sensors/serial/status").json()["is_live_streaming"] is True

        cards_res = client.get("/api/sensors/soil-cards")
        assert cards_res.status_code == 200 and len(cards_res.json()["samples"]) == 3
        assert all(s["soil_type"] == "Sandy" for s in cards_res.json()["samples"])

        cap_res = client.post("/api/sensors/soil-cards/1/capture", params={"window": 5}, headers=farmer_h)
        assert cap_res.status_code == 200, cap_res.text
        cap_data = cap_res.json()
        assert cap_data["readings_averaged"] == 5
        assert cap_data["sensor_avg"]["N"] == 46.0
        assert cap_data["differences"]["N"]["diff"] == 1.0

        upd_all = client.post("/api/sensors/soil-cards/update-all", params={"window": 5}, headers=farmer_h)
        assert upd_all.status_code == 200 and len(upd_all.json()["samples"]) == 3
        assert all(s["readings_averaged"] == 5 for s in upd_all.json()["samples"])
        print("5-reading averaging & single-soil 3 soil-card comparison table PASSED.")

        # 10. Verify reload-npk generates random NPK when missing, changes on reload, and keeps real NPK intact
        # Real NPK case (already ingested Maize with N=48 above) -> must NOT regenerate
        keep_res = client.post("/api/sensors/reload-npk", headers=farmer_h)
        assert keep_res.status_code == 200 and keep_res.json()["regenerated"] is False
        assert keep_res.json()["N"] == 48.0

        # Missing NPK case (real pH/moisture/temp, N=P=K=None) -> reload-npk generates random NPK & changes on 2nd click
        client.post(
            "/api/sensors/ingest",
            headers=farmer_h,
            json={
                "device_id": "ARDUINO-UNO-COM18",
                "crop_name": "Maize",
                "soil_type": "Sandy",
                "N": None,
                "P": None,
                "K": None,
                "ph": 7.8,
                "moisture": 42,
                "temp": 27.0,
                "humidity": 75.0,
                "source": "usb_serial",
            },
        )
        # While USB Serial is disconnected (cable removed / Disconnect clicked), live_streaming MUST be False
        assert client.get("/api/sensors/serial/status").json()["is_live_streaming"] is False
        gen1 = client.post("/api/sensors/reload-npk", headers=farmer_h).json()
        assert gen1["regenerated"] is False and gen1["N"] is None and gen1["P"] is None and gen1["K"] is None
        print("Strict real-data-only missing-NPK check ('No Data', zero random values) PASSED.")

        # 11. Verify food_safety_score changes proportionally with NPK, pH, and moisture
        s_opt = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={"crop": "Maize", "soil_type": "Sandy", "N": 70, "P": 45, "K": 22, "ph": 6.4, "moisture": 42, "temp": 26, "humidity": 60, "save_record": False},
        ).json()["food_safety_score"]
        s_excess = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={"crop": "Maize", "soil_type": "Sandy", "N": 140, "P": 110, "K": 130, "ph": 6.4, "moisture": 42, "temp": 26, "humidity": 60, "save_record": False},
        ).json()["food_safety_score"]
        s_bad_ph = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={"crop": "Maize", "soil_type": "Sandy", "N": 70, "P": 45, "K": 22, "ph": 8.9, "moisture": 92, "temp": 26, "humidity": 60, "save_record": False},
        ).json()["food_safety_score"]
        assert s_opt > s_excess and s_opt > s_bad_ph, (s_opt, s_excess, s_bad_ph)
        print(f"NPK-responsive Food Safety Score PASSED (opt={s_opt}%, excess={s_excess}%, bad_ph={s_bad_ph}%).")

        # 12. Verify History includes UTC ISO timestamp and DELETE /api/history/clear requires Admin
        hist = client.get("/api/history/")
        assert hist.status_code == 200 and len(hist.json()) > 0
        assert hist.json()[0]["created_at"].endswith("+00:00")
        assert client.delete("/api/history/clear", headers=farmer_h).status_code == 403
        assert client.delete("/api/history/clear", headers=officer_h).status_code == 403
        clr = client.delete("/api/history/clear", headers=admin_h)
        assert clr.status_code == 200 and clr.json()["status"] == "cleared"
        assert client.get("/api/history/").json() == []
        assert client.get("/api/sensors/latest").json() is None
        print("History timestamps & Admin-only Clear History PASSED.")

        # 13. Verify R2 STCR target-yield equations, 5 hand-calculated cases (<= 1 kg/ha), and 1-sentence explanations
        stcr_res = client.get("/api/recommendations/stcr-verification")
        assert stcr_res.status_code == 200, stcr_res.text
        stcr_data = stcr_res.json()
        assert len(stcr_data["cases"]) == 5
        assert stcr_data["all_within_tolerance"] is True
        assert stcr_data["max_observed_error_kg_ha"] <= 1.0

        pred_stcr = client.post(
            "/api/analysis/predict",
            headers=farmer_h,
            json={"crop": "Maize", "soil_type": "Sandy", "N": 45, "P": 38, "K": 35, "ph": 6.4, "moisture": 42, "temp": 26, "humidity": 60, "target_yield_q_ha": 50.0, "save_record": False},
        ).json()
        assert abs(pred_stcr["recommended_n_kg_ha"] - 129.0) <= 1.0
        assert all(k in pred_stcr["dose_explanations"] and "." in pred_stcr["dose_explanations"][k] for k in ("N", "P2O5", "K2O"))
        print(f"STCR equations & 5 hand-check cases PASSED (max error = {stcr_data['max_observed_error_kg_ha']} kg/ha).")

        # 14. Verify R3 Telugu Farmer Report (bags, INR cost, ReportLab PDF, per-field 3 sampling dates)
        from datetime import datetime, timezone
        from app.database.connection import SessionLocal
        from app.services.sensor_service import save_sensor_and_analyze

        db_s = SessionLocal()
        try:
            for d in (15, 16, 17):
                save_sensor_and_analyze(
                    db_s,
                    crop="Maize",
                    soil_type="Sandy",
                    soil_n=45.0,
                    soil_p=38.0,
                    soil_k=35.0,
                    ph=6.5,
                    moisture=42.0,
                    air_temp=27.0,
                    humidity=65.0,
                    device_id="FIELD-DEMO-01",
                    created_at=datetime(2026, 12, d, 10, 0, tzinfo=timezone.utc),
                )
        finally:
            db_s.close()

        rec_latest = client.get("/api/recommendations/latest").json()
        rep = rec_latest["farmer_report"]
        assert rep["bags"]["urea_45kg"] > 0 and rep["bags"]["dap_50kg"] > 0 and rep["bags"]["mop_50kg"] > 0
        assert rep["costs_inr"]["total"] > 0
        assert "బస్తాలు" in rep["telugu_summary_text"] and "₹" in rep["telugu_summary_text"]

        pdf_res = client.get("/api/recommendations/latest/report-pdf")
        assert pdf_res.status_code == 200 and pdf_res.headers["content-type"].startswith("application/pdf")
        assert pdf_res.content[:4] == b"%PDF"

        fld_res = client.get("/api/history/fields")
        assert fld_res.status_code == 200
        demo_fld = next(f for f in fld_res.json()["fields"] if f["field_id"] == "FIELD-DEMO-01")
        assert demo_fld["sampling_dates_count"] == 3
        tts_bad = client.post("/api/recommendations/tts", json={"text": "", "lang": "te"})
        assert tts_bad.status_code == 422
        print("Telugu report (bags + INR cost), ReportLab PDF, TTS endpoint validation, and 3-date field history PASSED.")

        # 15. Verify R4 RBAC (403 checks across roles), input validation (422), audit logs, zero secret leaks, and rate limiting (429)
        assert client.post("/api/crops/", headers=farmer_h, json={
            "name": "ForbiddenCrop", "category": "Cereal",
            "base_n": 100, "base_p2o5": 50, "base_k2o": 50,
            "max_n": 130, "max_p2o5": 70, "max_k2o": 70,
        }).status_code == 403
        crop_create = client.post("/api/crops/", headers=officer_h, json={
            "name": "DemoMillet", "category": "Millet",
            "base_n": 80, "base_p2o5": 40, "base_k2o": 40,
            "max_n": 110, "max_p2o5": 60, "max_k2o": 60,
        })
        assert crop_create.status_code == 201, crop_create.text
        cid = crop_create.json()["id"]
        assert client.delete(f"/api/crops/{cid}", headers=officer_h).status_code == 403
        assert client.delete(f"/api/crops/{cid}", headers=admin_h).status_code == 204

        assert client.post("/api/analysis/predict", headers=farmer_h, json={"crop": "Maize", "ph": 99.0}).status_code == 422

        assert client.get("/api/audit/", headers=farmer_h).status_code == 403
        assert client.get("/api/audit/", headers=officer_h).status_code == 403
        audit_res = client.get("/api/audit/", headers=admin_h)
        assert audit_res.status_code == 200
        audit_logs = audit_res.json()["logs"]
        actions_seen = {entry["action"] for entry in audit_logs}
        assert "ACCESS_DENIED" in actions_seen
        assert "CLEAR_FARM_HISTORY" in actions_seen
        assert "DELETE_CROP" in actions_seen
        assert "hashed_password" not in str(audit_logs)

        rate_limiter.reset()
        statuses = [client.get("/api/auth/rate-limit-probe").status_code for _ in range(7)]
        assert statuses[:5] == [200, 200, 200, 200, 200]
        assert statuses[5] == 429 and statuses[6] == 429
        print("RBAC (farmer/agri_officer/admin 403 checks), 422 validation, Audit Log & 429 Rate Limit PASSED.")

        print("ALL USB SERIAL + MISSING-SENSOR + CROP/SOIL pH + VOICE ASSISTANT + STCR + TELUGU REPORT + RBAC/AUDIT TESTS PASSED!")


if __name__ == "__main__":
    db_file = Path("agrosense.db")
    if db_file.exists():
        db_file.unlink()
    run_tests()
    engine.dispose()
    if db_file.exists():
        db_file.unlink()
