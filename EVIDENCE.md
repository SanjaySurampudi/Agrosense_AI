# AgroSense AI — Phase-2 Evidence Matrix (`EVIDENCE.md`)

**Team:** Eco Pioneers (`HWA26-DE89`) · **Seat:** Team No. 114 · Seat 114 · Hall 4.1  
**Project:** AI-Based Fertilizer Optimization for Safer, Residue-Minimized Crop Production  
**Repository:** https://github.com/SanjaySurampudi/Agrosense_AI · **Tag:** `phase2-final`  
**Demo Video:** `[Add video filename / URL]` *(update `[MM:SS]` timestamps below)*  
**Live Deployment (optional):** `[Add URL if deployed, or "Localhost via .\start.ps1 / Docker Compose"]`

---

## Submission Deliverables Summary

| Deliverable | File | Size / Details |
| :--- | :--- | :--- |
| **README** | `README.md` | Run steps, env vars, test commands, 3-tier Mermaid architecture (`< 1 MB`) |
| **Documentation PDF** | `HWA26-DE89_docs.pdf` | 24-page project documentation with diagrams & prototype photos (`2.64 MB`, max `25 MB`) |
| **Screenshots Zip** | `screenshots.zip` | 24 organized PNGs across `R1`–`R5` & `Extras` (`7.38 MB`, max `50 MB`, images only) |
| **Evidence Index** | `EVIDENCE.md` | Traceability mapping for `R1`–`R5` and `NFR` (`< 1 MB`) |

---

## R1: Soil Sensing Node *(10 pts · MC-2)*

| Check | Implementation File(s) & Endpoint | Automated Test(s) | Screenshot(s) / Doc Figure | Video Time | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **1. Reads NPK (RS485), pH, moisture & temp every 10s** | `arduino/agrosense_esp32_r1/agrosense_esp32_r1.ino` (`SAMPLE_INTERVAL_MS = 10000UL`, `GPIO16/17/4/34/35/5/18`)<br>`arduino/agrosense_uno/agrosense_uno.ino` (`D2/D3/D4/A0/A1/D5/D6`, 9600 baud)<br>`backend/app/services/serial_service.py` | `backend/test_api.py` (`#2` parser, `#3` USB endpoints, `#4` partial missing, `#5` missing NPK)<br>`backend/tests/test_agrosense_suite.py` (`test_serial_stcr_ph_rate_limit_and_validation`) | `screenshots/R1_Soil_Sensing_Node/02_Live_Monitoring_Arduino_USB_Packet_Alerts.png`<br>`screenshots/R1_Soil_Sensing_Node/06_Live_Monitoring_LCD_Pin_Mapping_Sensor_Streams.png`<br>`HWA26-DE89_docs.pdf` Fig. 2 & Fig. 3 (pp. 6–7) | `[MM:SS]` | Verified |
| **2. Readings sent to cloud & shown on app** | `backend/app/routes/sensors.py` (`POST /api/sensors/ingest`, `GET /api/sensors/latest`, `GET /api/sensors/stream`, `GET /api/sensors/serial/status`)<br>`frontend/src/pages/Dashboard.jsx`, `LiveMonitoring.jsx` | `backend/tests/test_agrosense_suite.py` (`test_e2e_main_user_flow_and_rbac_audit`)<br>`backend/test_api.py` (`#1`, `#10` strict real-data-only) | `screenshots/R1_Soil_Sensing_Node/01_Dashboard_Live_Past_Telemetry_Latest.png`<br>`screenshots/R1_Soil_Sensing_Node/05_Live_Monitoring_NPK_Telemetry_Trend_Chart.png`<br>`screenshots/R1_Soil_Sensing_Node/07_Raw_USB_RX_Disconnected_Zero_Probe_Handling.png` | `[MM:SS]` | Verified |
| **3. Compared with 3 soil-card samples; diffs in table** | `backend/app/services/sensor_service.py` (`list_soil_card_comparisons`, `capture_soil_card_sample`, `refresh_soil_cards_with_latest`)<br>`backend/app/routes/sensors.py` (`GET /api/sensors/soil-cards`, `PUT /api/sensors/soil-cards/{slot}`, `POST .../capture`, `POST .../update-all`)<br>`frontend/src/components/SoilCardComparisonPanel.jsx` | `backend/test_api.py` (`#9`: 5-reading averaging & 3 soil-card comparison table) | `screenshots/R1_Soil_Sensing_Node/03_Live_Monitoring_Soil_Card_Comparison_5Read_Avg.png`<br>`screenshots/R1_Soil_Sensing_Node/04_Dashboard_Soil_Card_Comparison_3Samples_Diff.png` | `[MM:SS]` | Verified |
| **4. Five readings averaged per sample (noise reduction)** | `arduino/agrosense_esp32_r1/agrosense_esp32_r1.ino` (`SAMPLE_COUNT = 5`)<br>`backend/app/services/sensor_service.py` (`get_averaged_sensor_sample`)<br>`GET /api/sensors/averaged-sample?window=5` | `backend/test_api.py` (`#9`) | `screenshots/R1_Soil_Sensing_Node/03_Live_Monitoring_Soil_Card_Comparison_5Read_Avg.png`<br>`HWA26-DE89_docs.pdf` Fig. 9 (p. 14) | `[MM:SS]` | Verified |

---

## R2: Residue-Minimised Fertiliser Recommendation *(9 pts · MC-2)*

| Check | Implementation File(s) & Endpoint | Automated Test(s) | Screenshot(s) / Doc Figure | Video Time | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **1. N, P, K calculated via documented STCR equations for crop & target yield** | `backend/app/services/recommendation_service.py` (`calculate_stcr_doses`, `apply_safety_and_convert`)<br>`backend/app/services/ai_service.py` (Dual Random Forest + feedback retraining)<br>`POST /api/analysis/predict` | `backend/test_api.py` (`#11` food safety score, `#13` STCR equations)<br>`backend/tests/test_agrosense_suite.py` (`test_serial_stcr_ph_rate_limit_and_validation`) | `screenshots/R2_Residue_Minimised_Recommendation/01_STCR_Equations_Hand_Check_Split_Schedule.png`<br>`screenshots/R2_Residue_Minimised_Recommendation/03_Crop_Healthiness_Pie_Food_Safety_Score.png`<br>`screenshots/R2_Residue_Minimised_Recommendation/04_Typical_Parameter_Values_Comparison.png`<br>`screenshots/R2_Residue_Minimised_Recommendation/05_Crop_Management_Baselines_Safety_Caps.png`<br>`screenshots/R2_Residue_Minimised_Recommendation/06_Manual_Analysis_Target_Yield_Input.png` | `[MM:SS]` | Verified |
| **2. Matches 5 hand-calculated test cases within `1 kg/ha`** | `backend/app/services/recommendation_service.py` (`STCR_FIVE_HAND_CHECK_CASES`, `get_stcr_verification_suite`)<br>`GET /api/recommendations/stcr-verification` | `backend/test_api.py` (`#13`: **5/5 passed, max error `0.0 kg/ha`**) | `screenshots/R2_Residue_Minimised_Recommendation/02_STCR_5_Test_Cases_Hand_Verification_Passed.png`<br>`HWA26-DE89_docs.pdf` pp. 21–22 (Fig. 16) | `[MM:SS]` | Verified (`0.0 kg/ha`) |
| **3. ≥ 8 of 10 recommendations rated correct by agriculture faculty reviewer** | `backend/app/routes/history.py` (`POST /api/history/{id}/feedback`)<br>External faculty validation sheet | Manual agronomic review *(not automated)* | `[Add signed review / screenshot if available]` | `[MM:SS]` | Pending faculty evidence |
| **4. Each dose explained in one sentence** | `backend/app/services/recommendation_service.py` (`build_dose_explanations`)<br>`frontend/src/pages/Recommendations.jsx` | `backend/test_api.py` (`#13`) | `screenshots/R3_Farmer_Report_Field_History/01_Farmer_Report_Bags_INR_Cost_Telugu_PDF_Voice.png` | `[MM:SS]` | Verified |

---

## R3: Farmer Report and Field History *(7 pts · MC-3)*

| Check | Implementation File(s) & Endpoint | Automated Test(s) | Screenshot(s) / Doc Figure | Video Time | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **1. Telugu report shows doses in bags (Urea 45 kg, DAP 50 kg, MOP 50 kg)** | `backend/app/services/recommendation_service.py` (`build_telugu_farmer_summary`)<br>`backend/app/services/report_service.py` (`generate_telugu_farmer_pdf`)<br>`GET /api/recommendations/latest/report-pdf` | `backend/test_api.py` (`#14`: Telugu report bags + ReportLab PDF check) | `screenshots/R3_Farmer_Report_Field_History/01_Farmer_Report_Bags_INR_Cost_Telugu_PDF_Voice.png`<br>`HWA26-DE89_docs.pdf` Fig. 7 (p. 12) | `[MM:SS]` | Verified *(add opened PDF screenshot if desired)* |
| **2. Cost estimate in ₹ from current fertiliser prices** | `backend/app/routes/recommendations.py` (`urea_price=266.50`, `dap_price=1350.00`, `mop_price=1650.00` query params)<br>`frontend/src/pages/Recommendations.jsx` | `backend/test_api.py` (`#14`) | `screenshots/R3_Farmer_Report_Field_History/01_Farmer_Report_Bags_INR_Cost_Telugu_PDF_Voice.png` | `[MM:SS]` | Verified |
| **3. Per-field history kept for ≥ 3 sampling dates** | `backend/app/routes/history.py` (`GET /api/history/`, `GET /api/history/fields`, `GET /api/history/export`)<br>`frontend/src/pages/History.jsx` | `backend/tests/test_agrosense_suite.py` (`test_serial_stcr_ph_rate_limit_and_validation`: asserts `sampling_dates_count == 3`)<br>`backend/test_api.py` (`#12`, `#14`: 3-date field history) | `screenshots/R3_Farmer_Report_Field_History/02_History_Per_Field_Sampling_Dates_CSV_Feedback.png` *(currently shows `2` live dates — add 3rd date screenshot before demo)* | `[MM:SS]` | Code & test verified *(capture 3rd date in UI)* |
| **4. Spoken summary plays in Telugu** | `backend/app/services/report_service.py` (`normalize_text_for_tts`)<br>`backend/app/routes/recommendations.py` (`GET /api/recommendations/latest/telugu-audio`, `POST /api/recommendations/tts`)<br>`frontend/src/utils/speech.js` (`prepareTextForSpeech`) | `backend/test_api.py` (`#14`: TTS endpoint validation) | `screenshots/R3_Farmer_Report_Field_History/01_Farmer_Report_Bags_INR_Cost_Telugu_PDF_Voice.png` (`Play Spoken Summary` button) | `[MM:SS]` | Verified *(demonstrate audio in video)* |

---

## R4: Role-Based Access and Protection of Farm Data *(7 pts · MC-3)*

| Check | Implementation File(s) & Endpoint | Automated Test(s) | Screenshot(s) / Doc Figure | Video Time | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **1. Roles: `farmer`, `agri_officer`, `admin`; API returns `403` for wrong role** | `backend/app/core/security.py` (`require_roles`)<br>`backend/app/routes/auth.py` (`/api/auth/login`, `/register` forces `farmer`, `/users/{id}/role`)<br>`frontend/src/pages/Login.jsx` (`/login`, `/agrosense/preadmin`, `/agrosense/admin`) | `backend/tests/test_agrosense_suite.py` (`test_e2e_main_user_flow_and_rbac_audit`)<br>`backend/test_api.py` (`#12`, `#15`: `403` checks across roles) | `screenshots/R4_RBAC_Security_Audit/01_Farmer_Role_Matrix_403_Blocked.png`<br>`screenshots/R4_RBAC_Security_Audit/03_Admin_Role_Session_Governance_View.png` | `[MM:SS]` | Verified *(optional: add Officer session shot)* |
| **2. Inputs validated (`422`), rate-limited (`429`), errors never crash app** | `backend/app/schemas/*.py` (Pydantic v2)<br>`backend/app/core/rate_limiter.py` (`RateLimitMiddleware`)<br>`backend/app/main.py` (global exception handlers)<br>`GET /api/auth/rate-limit-probe` | `backend/tests/test_agrosense_suite.py` (`test_serial_stcr_ph_rate_limit_and_validation`: asserts `[200×5, 429, 429]`)<br>`backend/test_api.py` (`#15`: `422` & `429`) | `screenshots/R4_RBAC_Security_Audit/02_Farmer_403_And_Rate_Limiter_429_Triggered.png` | `[MM:SS]` | Verified |
| **3. Passwords hashed, secrets in `.env`, sensitive fields not exposed** | `backend/app/core/security.py` (`bcrypt`), `backend/app/core/config.py` (`.env` loader)<br>`backend/.env.example`, `.gitignore` (excludes `.env`, `*.db`, `*.pkl`)<br>`backend/app/services/audit_service.py` (redaction) | `backend/test_api.py` (`#15`: zero secret/password hash leak check) | `README.md` (Env Vars table)<br>`HWA26-DE89_docs.pdf` p. 19 | `[MM:SS]` | Verified |
| **4. Critical actions written to audit log (admin-only)** | `backend/app/models/audit_model.py` (`audit_logs`)<br>`backend/app/routes/audit.py` (`GET /api/audit/`, `GET /api/audit/permissions-matrix`)<br>`frontend/src/pages/AuditSecurity.jsx` | `backend/test_api.py` (`#15`)<br>`backend/tests/test_agrosense_suite.py` (`test_e2e_main_user_flow_and_rbac_audit`) | `screenshots/R4_RBAC_Security_Audit/04_Admin_Critical_Actions_Audit_Log.png`<br>`screenshots/R4_RBAC_Security_Audit/02_Farmer_403_And_Rate_Limiter_429_Triggered.png` | `[MM:SS]` | Verified |

---

## R5: Telugu and Hindi Support & Accessible Web App *(5 pts · MC-4)*

| Check | Implementation File(s) & Endpoint | Automated Test(s) | Screenshot(s) / Doc Figure | Video Time | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **1. All screens in EN, తెలుగు, हिन्दी with language switch** | `frontend/src/context/LanguageContext.jsx`<br>`frontend/src/components/Header.jsx`, `frontend/src/pages/Settings.jsx`<br>`frontend/src/pages/GovernmentSchemes.jsx` | `backend/test_api.py` (`#8`: multilingual Voice AI EN/TE/HI) | `screenshots/R5_Telugu_Hindi_Accessibility/01_Language_Switch_EN_TE_HI_And_Onboarding_Settings.png`<br>`screenshots/R5_Telugu_Hindi_Accessibility/02_Full_Telugu_UI_Govt_Schemes_Page.png` | `[MM:SS]` | Verified *(add Hindi UI screenshot if desired)* |
| **2. Key result/alert read aloud (TTS) in selected language** | `frontend/src/utils/speech.js` (`prepareTextForSpeech`)<br>`frontend/src/components/VoiceAssistantWidget.jsx`<br>`frontend/src/pages/Dashboard.jsx` (`Read Aloud Result & Alerts`) | `backend/test_api.py` (`#8`, `#14`) | `screenshots/R1_Soil_Sensing_Node/01_Dashboard_Live_Past_Telemetry_Latest.png`<br>`screenshots/R3_Farmer_Report_Field_History/01_Farmer_Report_Bags_INR_Cost_Telugu_PDF_Voice.png` | `[MM:SS]` | Verified *(play audio in video)* |
| **3. Works at `360 px` width without horizontal scroll + Lighthouse ≥ 90** | `frontend/src/layouts/DashboardLayout.jsx` (`overflow-x-clip`, skip link `#main-content`, responsive Tailwind grids)<br>`frontend/src/components/Sidebar.jsx` (mobile drawer) | Manual browser / Lighthouse check | `[Add 360 px screenshot & Lighthouse score screenshot]` | `[MM:SS]` | Pending Lighthouse screenshot |
| **4. First-run onboarding (≤ 5 steps), replayable** | `frontend/src/components/OnboardingModal.jsx`<br>`frontend/src/components/Header.jsx` (`Guide` button)<br>`frontend/src/pages/Settings.jsx` (`Replay 5-step getting started guide`) | Manual UI check | `screenshots/R5_Telugu_Hindi_Accessibility/01_Language_Switch_EN_TE_HI_And_Onboarding_Settings.png` | `[MM:SS]` | Verified *(add open modal shot if desired)* |

---

## NFR: Performance, Automated Tests & One-Command Setup *(4 pts · MC-4)*

| Check | Implementation File(s) & Command | Measured / Documented Result | Screenshot(s) / Doc Figure | Video Time | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **1. Recommendation under `2 seconds`** | `backend/perf_benchmark.py` (15 iterations/endpoint) | Avg **`4.4–94.1 ms`**, Max **`123.7 ms`** (`POST /api/sensors/ingest`), `POST /api/analysis/predict` Avg **`75.6 ms`** | `HWA26-DE89_docs.pdf` p. 23<br>`[Add terminal screenshot of perf_benchmark.py]` | `[MM:SS]` | Documented *(add terminal shot)* |
| **2. Automated tests (`≥ 60%` coverage), one command** | `run_tests.ps1`, `backend/run_coverage.py` | **`78.9%`** (`1,838 / 2,331` statements across `backend/app/`) | `HWA26-DE89_docs.pdf` p. 22<br>`[Add terminal screenshot of .\run_tests.ps1]` | `[MM:SS]` | Documented *(add terminal shot)* |
| **3. E2E / integration test walks main user flow** | `backend/tests/test_agrosense_suite.py` (`test_e2e_main_user_flow_and_rbac_audit`, `test_serial_stcr_ph_rate_limit_and_validation`)<br>`backend/test_api.py` (15 checks) | Full flow: Register → IoT Ingest → STCR → PDF → Officer → Admin → `403`/`422`/`429` | `[Add terminal screenshot of passing suite]` | `[MM:SS]` | Implemented *(add terminal shot)* |
| **4. One-command setup & `README.md`** | `start.ps1`, `Dockerfile`, `docker-compose.yml`, `render.yaml`, `README.md` | `.\start.ps1` / `docker compose up --build`; README includes run steps, env vars, test commands & Mermaid architecture | `README.md` | `[MM:SS]` | Verified |

---

## Remaining Items to Fill Before Final Submission

1. **Video timestamps:** Replace each `[MM:SS]` placeholder above with the exact timestamp in `HWA26-DE89_demo.mp4`.
2. **Faculty review (R2.3):** Record reviewer name/date and result (`≥ 8/10` correct).
3. **Lighthouse Accessibility score (R5.3):** Run Chrome DevTools Lighthouse on `http://127.0.0.1:8000` (desktop & `360 px` mobile) and add the score.
4. **Optional screenshots:** `.\run_tests.ps1` terminal output (`NFR`), Hindi UI (`R5`), opened Telugu PDF (`R3`), and a 3rd sampling date in `History & Feedback` (`R3`).
5. **Minor consistency notes:** Ensure clean `backend/agrosense.db` on fresh demo runs (older local DB files may retain legacy `usb_serial_sim_npk` records); note the app route is `/schemes` (`frontend/src/App.jsx`).
