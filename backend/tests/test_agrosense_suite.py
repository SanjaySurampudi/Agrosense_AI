from datetime import datetime, timezone
from pathlib import Path
import unittest

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.database.connection import SessionLocal, engine
from app.main import app
from app.services.sensor_service import save_sensor_and_analyze
from app.services.serial_service import parse_arduino_line


def _reset_clean_db():
    engine.dispose()
    db_file = Path("agrosense.db")
    if db_file.exists():
        db_file.unlink()
    rate_limiter.reset()


def _login(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    body = res.json()
    assert "hashed_password" not in body["user"]
    return {"Authorization": f"Bearer {body['access_token']}"}


class AgroSenseTestSuite(unittest.TestCase):
    """End-to-end & integration tests covering R1-R5, RBAC, audit logs, STCR, and USB sensors."""

    def setUp(self):
        _reset_clean_db()

    def tearDown(self):
        _reset_clean_db()

    def test_e2e_main_user_flow_and_rbac_audit(self):
        """Walk through full farm lifecycle: Register -> Sensors -> AI/STCR -> Telugu Report -> Officer Feedback -> Admin Audit."""
        device_key = get_settings().ESP32_API_KEY

        with TestClient(app) as client:
            # 1. Empty-state before readings arrive
            self.assertIsNone(client.get("/api/sensors/latest").json())
            self.assertEqual(client.get("/api/sensors/stream").json(), [])
            self.assertIsNone(client.get("/api/recommendations/latest").json())
            self.assertEqual(client.get("/api/history/").json(), [])
            self.assertEqual(client.get("/api/health").json()["status"], "healthy")

            # 2. Register a new farmer (public registration always forces role='farmer')
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Anil Farmer",
                    "email": "anil@farm.in",
                    "password": "farmerpass123",
                    "farm_name": "Anil Green Plot",
                    "location": "Warangal, Telangana",
                    "default_area_ha": 1.2,
                },
            )
            self.assertEqual(reg.status_code, 201, reg.text)
            reg_data = reg.json()
            self.assertEqual(reg_data["user"]["role"], "farmer")
            self.assertNotIn("hashed_password", reg_data["user"])
            farmer_h = {"Authorization": f"Bearer {reg_data['access_token']}"}

            # Duplicate email rejected cleanly (400)
            dup = client.post(
                "/api/auth/register",
                json={"full_name": "Dup", "email": "anil@farm.in", "password": "farmerpass123"},
            )
            self.assertEqual(dup.status_code, 400)

            # Update farmer settings & read /me
            me = client.get("/api/auth/me", headers=farmer_h)
            self.assertEqual(me.status_code, 200)
            upd = client.put(
                "/api/auth/settings",
                headers=farmer_h,
                json={"default_area_ha": 1.5, "heavy_rain_threshold_mm": 60.0},
            )
            self.assertEqual(upd.status_code, 200)
            self.assertEqual(upd.json()["default_area_ha"], 1.5)

            # 3. Hardware telemetry ingest requires valid JWT or X-Device-Key
            bad_dev = client.post(
                "/api/sensors/ingest",
                headers={"X-Device-Key": "wrong-key"},
                json={"crop_name": "Maize", "soil_type": "Sandy", "N": 45, "P": 38, "K": 35},
            )
            self.assertEqual(bad_dev.status_code, 401)

            dev_hdr = {"X-Device-Key": device_key} if device_key else farmer_h
            for i in range(5):
                ing = client.post(
                    "/api/sensors/ingest",
                    headers=dev_hdr,
                    json={
                        "device_id": "ESP32-FIELD-01",
                        "crop_name": "Maize",
                        "soil_type": "Sandy",
                        "N": 43 + i,
                        "P": 38,
                        "K": 35,
                        "ph": 6.5,
                        "moisture": 42,
                        "soil_temp": 26.0,
                        "temp": 27.0,
                        "humidity": 65.0,
                        "source": "esp32",
                    },
                )
                self.assertEqual(ing.status_code, 200, ing.text)

            # Legacy /predict hardware route also works cleanly with device header
            leg = client.post(
                "/predict",
                headers=dev_hdr,
                json={"crop": "Maize", "soil_type": "Sandy", "N": 45, "P": 38, "K": 35, "ph": 6.5, "moisture": 42, "temp": 27, "humidity": 65},
            )
            self.assertEqual(leg.status_code, 200, leg.text)

            # 4. 5-reading average & 3 soil-card capture
            avg = client.get("/api/sensors/averaged-sample", params={"window": 5}).json()
            self.assertTrue(avg["ready"])
            self.assertEqual(avg["sample_count"], 5)

            cap = client.post("/api/sensors/soil-cards/1/capture", params={"window": 5}, headers=farmer_h)
            self.assertEqual(cap.status_code, 200, cap.text)
            upd_cards = client.post("/api/sensors/soil-cards/update-all", params={"window": 5}, headers=farmer_h)
            self.assertEqual(upd_cards.status_code, 200)
            self.assertEqual(len(upd_cards.json()["samples"]), 3)

            # 5. Manual AI + STCR Prediction & Telugu Farmer Report / PDF / TTS / Assistant
            pred = client.post(
                "/api/analysis/predict",
                headers=farmer_h,
                json={
                    "crop": "Maize",
                    "soil_type": "Sandy",
                    "N": 45,
                    "P": 38,
                    "K": 35,
                    "ph": 6.4,
                    "moisture": 42,
                    "temp": 26,
                    "humidity": 60,
                    "target_yield_q_ha": 50.0,
                    "save_record": True,
                },
            )
            self.assertEqual(pred.status_code, 200, pred.text)
            pred_json = pred.json()
            rec_id = pred_json["id"]
            self.assertAlmostEqual(pred_json["recommended_n_kg_ha"], 129.0, delta=1.0)
            self.assertIn("N", pred_json["dose_explanations"])

            pdf = client.get("/api/recommendations/latest/report-pdf")
            self.assertEqual(pdf.status_code, 200)
            self.assertEqual(pdf.content[:4], b"%PDF")

            csv_exp = client.get("/api/history/export")
            self.assertEqual(csv_exp.status_code, 200)
            self.assertIn("Predicted_Fertilizer", csv_exp.text)

            ask_te = client.post("/api/assistant/ask", json={"question": "నా మొక్కజొన్న పంట స్థితి ఎలా ఉంది?", "language": "te"})
            self.assertEqual(ask_te.status_code, 200)
            self.assertEqual(ask_te.json()["detected_language"], "te")

            # 6. Farmer blocked (403) on Officer/Admin operations
            self.assertEqual(
                client.post(
                    f"/api/history/{rec_id}/feedback",
                    headers=farmer_h,
                    json={"actual_yield_kg_ha": 5200, "lab_n": 46, "verified_fertilizer": "Urea"},
                ).status_code,
                403,
            )
            self.assertEqual(client.post("/api/analysis/retrain", headers=farmer_h).status_code, 403)
            self.assertEqual(client.delete("/api/history/clear", headers=farmer_h).status_code, 403)
            self.assertEqual(client.get("/api/audit/", headers=farmer_h).status_code, 403)

            # 7. Agri Officer verifies lab feedback, creates/updates crop, updates soil card, retrains ML model
            officer_h = _login(client, "officer@agrosense.ai", "officer123")
            fb = client.post(
                f"/api/history/{rec_id}/feedback",
                headers=officer_h,
                json={"actual_yield_kg_ha": 5100, "lab_n": 46, "lab_p": 37, "lab_k": 34, "verified_fertilizer": "Urea"},
            )
            self.assertEqual(fb.status_code, 200, fb.text)
            self.assertTrue(fb.json()["feedback_submitted"])

            c_add = client.post(
                "/api/crops/",
                headers=officer_h,
                json={
                    "name": "SorghumDemo",
                    "category": "Millet",
                    "base_n": 80,
                    "base_p2o5": 40,
                    "base_k2o": 40,
                    "max_n": 110,
                    "max_p2o5": 60,
                    "max_k2o": 60,
                },
            )
            self.assertEqual(c_add.status_code, 201, c_add.text)
            cid = c_add.json()["id"]
            c_upd = client.put(f"/api/crops/{cid}", headers=officer_h, json={"current_stage": "Flowering"})
            self.assertEqual(c_upd.status_code, 200)

            sc_upd = client.put("/api/sensors/soil-cards/1", headers=officer_h, json={"card_n": 48.0})
            self.assertEqual(sc_upd.status_code, 200)

            retrain = client.post("/api/analysis/retrain", headers=officer_h)
            self.assertEqual(retrain.status_code, 200)
            self.assertEqual(retrain.json()["status"], "retrained")

            # Officer blocked (403) on Admin actions
            self.assertEqual(client.delete(f"/api/crops/{cid}", headers=officer_h).status_code, 403)
            self.assertEqual(client.delete("/api/history/clear", headers=officer_h).status_code, 403)
            self.assertEqual(client.get("/api/audit/", headers=officer_h).status_code, 403)

            # 8. Admin manages users, views Audit Log, deletes crop, clears history
            admin_h = _login(client, "admin@agrosense.ai", "admin123")
            users_res = client.get("/api/auth/users", headers=admin_h)
            self.assertEqual(users_res.status_code, 200)
            anil_id = next(u["id"] for u in users_res.json()["users"] if u["email"] == "anil@farm.in")
            promo = client.put(f"/api/auth/users/{anil_id}/role", headers=admin_h, json={"role": "agri_officer"})
            self.assertEqual(promo.status_code, 200)
            self.assertEqual(promo.json()["role"], "agri_officer")

            self.assertEqual(client.delete(f"/api/crops/{cid}", headers=admin_h).status_code, 204)
            clr = client.delete("/api/history/clear", headers=admin_h)
            self.assertEqual(clr.status_code, 200)

            audit = client.get("/api/audit/", headers=admin_h)
            self.assertEqual(audit.status_code, 200)
            actions = {row["action"] for row in audit.json()["logs"]}
            for expected in (
                "USER_REGISTERED",
                "RUN_AI_ANALYSIS",
                "ACCESS_DENIED",
                "VERIFY_LAB_FEEDBACK",
                "CREATE_CROP",
                "UPDATE_CROP",
                "RETRAIN_ML_MODEL",
                "CHANGE_USER_ROLE",
                "DELETE_CROP",
                "CLEAR_FARM_HISTORY",
            ):
                self.assertIn(expected, actions)

    def test_serial_stcr_ph_rate_limit_and_validation(self):
        """Verify Arduino parser, STCR 5 hand-check suite, crop+soil pH alerts, validation 422, and 429 rate limit."""
        # Serial parser cases
        p_all_off = parse_arduino_line('{"nitrogen":0,"phosphorus":0,"potassium":0,"ph":0.00,"moisture":0,"airTemp":0.0,"humidity":0.0,"soilTemp":0.0}')
        self.assertIsNotNone(p_all_off)
        self.assertIsNone(p_all_off["N"])
        self.assertIsNone(p_all_off["P"])
        self.assertIsNone(p_all_off["soil_temp"])
        p_json = parse_arduino_line('{"nitrogen":37,"phosphorus":0,"potassium":0,"ph":6.50,"moisture":38,"airTemp":26.0,"humidity":52.0,"soilTemp":0.0}')
        self.assertIsNotNone(p_json)
        self.assertEqual(p_json["N"], 37.0)
        self.assertEqual(p_json["P"], 0.0)
        self.assertIsNone(p_json["soil_temp"])
        self.assertIsNotNone(parse_arduino_line("N:40,P:35,K:30,pH:6.6,M:40,T:26,H:55"))
        self.assertIsNone(parse_arduino_line("GARBAGE LINE"))

        with TestClient(app) as client:
            farmer_h = _login(client, "rakesh@agrosense.ai", "agrosense123")

            # STCR 5-case hand-check verification <= 1 kg/ha
            stcr = client.get("/api/recommendations/stcr-verification").json()
            self.assertEqual(len(stcr["cases"]), 5)
            self.assertTrue(stcr["all_within_tolerance"])
            self.assertLessEqual(stcr["max_observed_error_kg_ha"], 1.0)

            # Food safety matrix, model info, permissions matrix, hardware spec, typical values
            self.assertEqual(client.get("/api/recommendations/food-safety-matrix").status_code, 200)
            self.assertEqual(client.get("/api/analysis/model-info").status_code, 200)
            self.assertEqual(client.get("/api/audit/permissions-matrix").status_code, 200)
            self.assertEqual(client.get("/api/sensors/hardware-spec").status_code, 200)
            self.assertEqual(client.get("/api/crops/typical-values", params={"crop": "Apple", "soil_type": "Sandy"}).status_code, 200)

            # Crop + soil pH alerts
            r_alert = client.post(
                "/api/analysis/predict",
                headers=farmer_h,
                json={"crop": "Maize", "soil_type": "Sandy", "N": 42, "P": 38, "K": 35, "ph": 7.6, "moisture": 41, "temp": 27, "humidity": 76, "save_record": False},
            ).json()
            self.assertTrue(any("pH Above Required Range" in a["title"] for a in r_alert["safety_alerts"]))

            # Validation failure (422) & failed login (401)
            self.assertEqual(client.post("/api/analysis/predict", headers=farmer_h, json={"crop": "Maize", "ph": 99.0}).status_code, 422)
            self.assertEqual(client.post("/api/recommendations/tts", json={"text": "", "lang": "te"}).status_code, 422)
            self.assertEqual(client.post("/api/auth/login", json={"email": "rakesh@agrosense.ai", "password": "wrong"}).status_code, 401)

            # Multi-date field history check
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
                        device_id="FIELD-E2E-01",
                        created_at=datetime(2026, 12, d, 10, 0, tzinfo=timezone.utc),
                    )
            finally:
                db_s.close()

            flds = client.get("/api/history/fields").json()["fields"]
            e2e_fld = next(f for f in flds if f["field_id"] == "FIELD-E2E-01")
            self.assertEqual(e2e_fld["sampling_dates_count"], 3)

            # Bounded +-5 reload NPK
            gen1 = client.post("/api/sensors/reload-npk", headers=farmer_h).json()
            self.assertFalse(gen1["regenerated"])

            # Rate limiting (429 Too Many Requests)
            rate_limiter.reset()
            codes = [client.get("/api/auth/rate-limit-probe").status_code for _ in range(7)]
            self.assertEqual(codes[:5], [200, 200, 200, 200, 200])
            self.assertEqual(codes[5:], [429, 429])


if __name__ == "__main__":
    unittest.main()
