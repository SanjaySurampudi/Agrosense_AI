<div align="center">

# AgroSense AI

### AI-Based Fertilizer Optimization & Food Safety Platform for Safer, Residue-Minimized Crop Production

![FastAPI](https://img.shields.io/badge/FastAPI-0.115.6-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18%20%2B%20Vite%206%20%2B%20Tailwind%204-0EA5E9?style=for-the-badge&logo=react&logoColor=white)
![scikit-learn](https://img.shields.io/badge/ML-Dual%20Random%20Forest-F59E0B?style=for-the-badge&logo=scikitlearn&logoColor=white)
![Languages](https://img.shields.io/badge/i18n-EN%20%7C%20%E0%B0%A4%E0%B1%86%E0%B0%B2%E0%B1%81%E0%B0%97%E0%B1%81%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%A8%E0%A5%8D%E0%A4%A6%E0%A5%80-10B981?style=for-the-badge)

**Team Eco Pioneers (`HWA26-DE89`)** · HackWithAditya 2026  
*Precision IoT soil sensing, STCR target-yield fertilizer dosing, multilingual voice & PDF farmer reporting, government schemes & crop insurance hub, and role-based farm data security.*

[Quick Start](#prerequisites--setup) · [Run Options](#how-to-run-the-project) · [Architecture](#system-architecture) · [Login Portals](#demo-login-portals) · [Hardware Setup](#hardware-setup-optional) · [Tests](#automated-tests--performance) · [Full PDF Docs](HWA26-DE89_docs.pdf)

</div>

---

## Overview

**AgroSense AI** connects live soil sensors with agronomic **STCR (Soil-Test Crop Response)** target-yield equations and **Dual Random Forest** classifiers so farmers apply only the nutrients their crop and soil need — cutting nitrate leaching, phosphate residue, and excess input cost.

### Key Features
- **IoT & USB Soil Sensing:** Streams **NPK (RS485 Modbus)**, **pH**, **soil moisture**, **air/soil temperature**, and **humidity** from **ESP32 (Wi-Fi every 10s)** or **Arduino Uno (USB COM)**, averages **5 readings** to filter noise, compares against **3 Soil Health Card** samples, and displays strict **`No data`** when any probe is disconnected (no random/fake fallback values).
- **Dual ML + STCR Dosing Engine:** Pairs a **Fertilizer Grade Classifier** (7 grades) and **Best-Fit Crop Advisor** (30 crops) with STCR target-yield equations verified against 5 benchmark cases. Sizes **DAP (18-46-0)** first, subtracts its 18% N from **Urea (46% N)**, sizes **MOP (60% K2O)**, and provides one-sentence dose explanations.
- **Crop Safety & Live Health Pie:** Computes crop + soil-type specific **pH windows**, heavy-rainfall N reduction (`>= 50 mm`), max nutrient caps, and an interactive **Healthy vs. Harmful** Food Safety Score (`0–100%`).
- **Multilingual Farmer UX (`EN` / `తెలుగు` / `हिन्दी`):** Full UI translation, **360 px** mobile layout, replayable **5-step onboarding guide**, **ReportLab Telugu PDF** with **45 kg Urea / 50 kg DAP & MOP bags** and **₹ cost** breakdown, TTS speech summaries (with decimal/currency clock-bug normalization), and a **Voice AI Assistant**.
- **Government Schemes & Insurances Hub (`/schemes`):** Dedicated in-app page featuring **9 official Central & Andhra Pradesh portals** (Department of Fertilizers, Fertilizer Subsidy, PKVY, MDA, GOBARdhan, PM-KISAN, Annadata Sukhibhava, PMFBY Crop Insurance, AP e-Crop) with category filters and full English, Telugu, and Hindi translations.
- **RBAC Security & Audit Log:** Separate login portals (`/login`, `/agrosense/preadmin`, `/agrosense/admin`), `bcrypt` + HS256 JWT auth, `403` role guards, Pydantic `422` validation, sliding-window rate limiting (`429`), `.env` secret isolation, and an Admin **Critical Actions Audit Log**.

---

## System Architecture

AgroSense AI uses a **three-tier architecture** where FastAPI serves both the REST API and the compiled React 18 SPA from a single origin on port `8000`:

```mermaid
flowchart TB
    subgraph L1["Field Sensing Layer"]
        ESP["ESP32 Wi-Fi Node (NPK, pH, Moisture, Temp · 5-read avg, every 10s)"]
        UNO["Arduino Uno R3 (USB Serial COM · 9600 baud, JSON / KV)"]
        MAN["Manual Entry (Soil Health Card / Lab Values)"]
    end

    subgraph L2["FastAPI Backend & AI Engine (Port 8000)"]
        SEC["Security Middleware (JWT HS256 / X-Device-Key · bcrypt · RBAC 403 · Rate Limit 429)"]
        VAL["Ingestion & Sanitizer (Pydantic v2 422 · Faulty / 0 / 255 -> None)"]
        ML["Dual Random Forest ML (7-class Fertilizer Grade · 30-crop Advisor)"]
        STCR["ICAR-STCR Dosing Engine (F = a*T - b*S · Caps · 18% Rain Cut · DAP-first)"]
        REP["Reporting & Voice (Food Safety Score · ReportLab Telugu PDF · gTTS)"]
        DB[("SQLite DB (6 tables: users, crops, sensor_readings, analysis_records, soil_card_samples, audit_logs)")]
    end

    subgraph L3["Presentation Layer (React 18 + Vite 6 + Tailwind CSS 4)"]
        UI["12-Page SPA (360 px Mobile · EN / తెలుగు / हिन्दी)"]
        POR["Role Portals (/login · /agrosense/preadmin · /agrosense/admin)"]
        HUB["Voice AI Assistant & Govt. Schemes Hub (/schemes · 9 Portals)"]
    end

    ESP -->|"HTTP POST /api/sensors/ingest"| SEC
    UNO -->|"USB Serial (serial_service.py)"| SEC
    MAN -->|"REST JSON /api/analysis/predict"| SEC
    SEC --> VAL --> ML --> STCR --> REP --> DB
    DB --> UI
    REP -->|"JSON / PDF / MP3"| HUB
    SEC --> POR
```

### End-to-End Data Flow
1. **Capture:** Telemetry enters from the **ESP32** (`HTTP POST`, 5-reading average every 10s), **Arduino Uno** (`USB COM` at 9600 baud), or **Manual Analysis**.
2. **Authenticate & Limit:** Middleware verifies **JWT** or **`X-Device-Key`**, checks role permissions (`403` on mismatch), and enforces sliding-window IP rate limits (`429` on burst).
3. **Validate & Sanitize:** Pydantic v2 validates inputs (`422`), and `parse_arduino_line()` coerces faulty or disconnected probes (`null`, `NaN`, `-1`, `0/0/0`, `255/255/255`) to `None` (`No Data` — zero fake values).
4. **Analyze & Dose:** Two Random Forest classifiers predict the fertilizer grade and top-3 suitable crops, while the **ICAR-STCR** engine computes exact `N`, `P2O5`, and `K2O` doses, applies crop caps and the 18% heavy-rain N cut, and sizes **DAP → Urea (subtracting DAP's 18% N) → MOP**.
5. **Store & Deliver:** Results, Food Safety Score, and critical actions are persisted in SQLite (`audit_logs` for Admin) and returned as JSON, **Telugu PDF**, **MP3 speech**, and translated **EN / తెలుగు / हिन्दी** screens.

---

## Prerequisites & Setup

### System Requirements
- **Python** `3.11+` (tested on **Python 3.13**; Docker uses `python:3.13-slim`)
- **Node.js** `20+` (Docker uses `node:22-alpine`) and `npm`
- **PowerShell** (Windows) *or* **Docker Desktop** (Windows / macOS / Linux)
- *(Optional)* Arduino Uno R3 or ESP32 hardware + USB cable for live soil sensor telemetry

### 1. Get the Code
Clone the repository (or unzip the submission archive) and move into the project root:

```bash
git clone <your-repo-url>
cd AgroSense_AI
```

### 2. Configure Environment Variables
Copy [`backend/.env.example`](backend/.env.example) to `backend/.env` (the PowerShell launcher does this automatically if missing):

```powershell
Copy-Item backend\.env.example backend\.env
```

Update secrets in `backend/.env` before deploying to production:

| Variable | Description | Example / Default |
| :--- | :--- | :--- |
| `APP_ENV` | Runtime mode (`development` or `production`) | `development` |
| `SECRET_KEY` | HS256 JWT signing secret | `replace-with-a-random-32-byte-secret-key` |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime in minutes | `1440` |
| `DATABASE_URL` | SQLAlchemy SQLite URL | `sqlite:///./agrosense.db` |
| `CORS_ORIGINS` | Allowed frontend origins (comma-separated) | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000` |
| `MODEL_PATH` | Serialized Fertilizer RF classifier path | `./fert_model.pkl` |
| `CROP_MODEL_PATH` | Serialized Crop Recommendation RF path | `./crop_model.pkl` |
| `ESP32_API_KEY` | Shared key verified via `X-Device-Key` header | `replace-with-your-esp32-device-key` |
| `GEMINI_API_KEY` | Optional Gemini key for enhanced Voice AI | *(empty / optional)* |
| `OPENAI_API_KEY` | Optional OpenAI key for enhanced Voice AI | *(empty / optional)* |

> [!NOTE]
> On first startup, the backend automatically creates SQLite tables, seeds the 3 demo accounts, seeds 30 crop baselines and 3 Soil Health Card slots, and loads/trains both Random Forest models (`fert_model.pkl` and `crop_model.pkl`).

---

## How to Run the Project

### Option 1 — One-Command Launch on Windows (Recommended)
Automatically creates `backend/.env`, sets up `backend/.venv` + installs `requirements.txt` if missing, builds `frontend/dist` if missing, and starts the full-stack server on **`http://127.0.0.1:8000`**:

```powershell
.\start.ps1
```

Optional flags:
- Rebuild the frontend bundle before launching:
  ```powershell
  .\start.ps1 -RebuildFrontend
  ```
- If PowerShell blocks script execution:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\start.ps1
  ```

### Option 2 — Docker Compose (Any OS)
Builds the React frontend (`node:22-alpine`) and runs FastAPI (`python:3.13-slim`) in a single container with persistent SQLite storage (`agrosense_data` volume at `/app/backend/data/agrosense.db`):

```bash
docker compose up --build
```

Open **`http://localhost:8000`**.

### Option 3 — Manual Dev Mode (Separate Backend & Frontend)
Useful for active development with Vite hot-reload (works on Windows, macOS, and Linux):

**Terminal 1 — Backend (FastAPI on port `8000`):**
```powershell
cd backend
python -m venv .venv
# Windows:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate
pip install -r requirements.txt
Copy-Item .env.example .env   # (macOS/Linux: cp .env.example .env)
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — Frontend (Vite on port `5173`):**
```powershell
cd frontend
npm ci
npm run dev
```

Open **`http://localhost:5173`**. To produce a static production build served by FastAPI:
```powershell
cd frontend
npm run build
```

### Verify Server Health
Once running, open or curl:
- Web App: `http://127.0.0.1:8000`
- Health Endpoint: `http://127.0.0.1:8000/api/health`
- Interactive API Docs (Swagger UI): `http://127.0.0.1:8000/docs`

---

## Demo Login Portals

Role-specific login routes keep Farmer, Agri Officer (`Pre-Admin`), and System `Admin` access strictly separated:

| Role | Portal URL | Demo Email | Demo Password | Key Capabilities |
| :--- | :--- | :--- | :--- | :--- |
| **Farmer** | `/login` | `rakesh@agrosense.ai` | `agrosense123` | Live/Past monitoring, USB Serial, Manual STCR analysis, Telugu/Hindi PDF & voice, Schemes & Insurances (`/schemes`), Voice AI |
| **Agri Officer (`Pre-Admin`)** | `/agrosense/preadmin` | `officer@agrosense.ai` | `officer123` | Farmer actions + Lab/yield verification, Crop safety cap edits, Soil card lab edits, ML model retrain |
| **Admin** | `/agrosense/admin` | `admin@agrosense.ai` | `admin123` | Full governance + User role assignment, Crop deletion, Clear History, **Critical Actions Audit Log** |

> Self-registration at `/register` always assigns the `farmer` role. Only an `admin` can promote accounts from `/audit-security`.

---

## Hardware Setup (Optional)

AgroSense AI works fully without hardware (via **Manual Analysis** or `/api/sensors/ingest`). To connect live sensors:

1. **ESP32 Wi-Fi Soil Node** — Flash [`arduino/agrosense_esp32_r1/agrosense_esp32_r1.ino`](arduino/agrosense_esp32_r1/agrosense_esp32_r1.ino):
   - Set `WIFI_SSID`, `WIFI_PASS`, `CLOUD_INGEST_URL` (e.g., `http://<your-pc-ip>:8000/api/sensors/ingest`), and `DEVICE_API_KEY` (matching `ESP32_API_KEY` in `backend/.env`).
   - Averages 5 readings and posts JSON every 10 seconds.
2. **Arduino Uno R3 (USB Serial)** — Flash [`arduino/agrosense_uno/agrosense_uno.ino`](arduino/agrosense_uno/agrosense_uno.ino):
   - Close **Arduino IDE Serial Monitor** so the COM port is free.
   - In the web app, open **Live Monitoring** → **Scan USB Ports** → **Connect Arduino USB**.
   - Alternatively, run the standalone bridge script:
     ```powershell
     cd backend
     .\.venv\Scripts\python.exe arduino_usb_bridge.py --port COM3 --baud 9600 --crop Maize --soil Sandy
     ```

---

## Automated Tests & Performance

Stop any running `.\start.ps1` server first (to prevent SQLite locks), then run the one-command test, coverage (`>= 60%` gate), and `< 2s` latency benchmark runner (automatically backs up and restores `backend/agrosense.db`):

```powershell
.\run_tests.ps1
```

Individual scripts inside `backend/`:
- `.\.venv\Scripts\python.exe run_coverage.py` — Runs `tests/test_agrosense_suite.py` and checks backend line coverage (documented baseline: **`78.9%`** across `backend/app/`).
- `.\.venv\Scripts\python.exe test_api.py` — Integration assertions (serial parsing, missing sensors, pH alerts, soil cards, STCR, Telugu PDF, RBAC, rate limiting).
- `.\.venv\Scripts\python.exe perf_benchmark.py` — Measures min / avg / p95 / max latency over 15 iterations per core endpoint against the `< 2000 ms` target.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React `18.3.1`, Vite `6.0.6`, Tailwind CSS `4.0.0`, React Router `7.1.1`, Axios `1.7.9`, Lucide Icons `0.469.0`, Custom SVG Charts, Web Speech API |
| **Backend** | Python (`3.11+` / `3.13`), FastAPI `0.115.6`, Uvicorn `0.34.0`, SQLAlchemy `2.0.36`, Pydantic `2.10.4`, ReportLab `5.1.3`, gTTS `2.5.4`, PySerial `3.5` |
| **Machine Learning** | `scikit-learn 1.6.1` (`RandomForestClassifier`, `LogisticRegression` baseline, `StratifiedKFold`), `pandas 2.2.3`, `numpy 2.2.1`, `joblib 1.4.2` |
| **Security** | `python-jose 3.3.0` (HS256 JWT), `bcrypt 4.2.1`, `hmac` device key verification, thread-safe sliding-window rate limiter |
| **Hardware** | Arduino Uno R3 (`arduino/agrosense_uno/`), ESP32 + MAX485 RS485 NPK + pH + Moisture + DS18B20/DHT22 (`arduino/agrosense_esp32_r1/`) |

---

## Project Structure

```text
AgroSense_AI/
├── arduino/
│   ├── agrosense_esp32_r1/     # ESP32 Wi-Fi soil node (5-reading avg, 10s POST)
│   └── agrosense_uno/          # Arduino Uno R3 USB Serial sketch
├── backend/
│   ├── app/
│   │   ├── core/               # config.py (.env), security.py (JWT/bcrypt/RBAC), rate_limiter.py
│   │   ├── database/           # SQLAlchemy engine & SQLite session setup
│   │   ├── models/             # User, Crop, SensorReading, AnalysisRecord, SoilCardSample, AuditLog
│   │   ├── routes/             # auth, sensors, analysis, crops, recommendations, history, assistant, audit
│   │   ├── schemas/            # Pydantic v2 validation schemas
│   │   └── services/           # Dual RF ML, STCR engine, ReportLab PDF/TTS, USB serial, Audit logger
│   ├── data/                   # crop_recommendation.csv & fertilizer_data.csv
│   ├── tests/                  # test_agrosense_suite.py (E2E & integration suite)
│   ├── arduino_usb_bridge.py   # Optional standalone USB serial -> HTTP bridge
│   ├── perf_benchmark.py       # < 2000 ms latency benchmark
│   ├── run_coverage.py         # Coverage runner (>= 60% gate)
│   ├── test_api.py             # Granular API integration script
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/
│       ├── components/         # Header, Sidebar, ChartCard, CropHealthPieCard, SoilCardComparisonPanel,
│       │                       # TypicalValuesCard, OnboardingModal, VoiceAssistantWidget, StatusBadge
│       ├── context/            # AuthContext, LanguageContext (EN / తెలుగు / हिन्दी)
│       ├── pages/              # Dashboard, LiveMonitoring, AIAnalysis, Recommendations, CropManagement,
│       │                       # ManualAnalysis, History, GovernmentSchemes, AuditSecurity, Settings, Login, Register
│       └── utils/speech.js     # Multilingual TTS & decimal/currency speech normalizer
├── start.ps1                   # One-command Windows setup & launch
├── run_tests.ps1               # One-command test, coverage & benchmark runner
├── Dockerfile & docker-compose.yml & render.yaml
├── HWA26-DE89_docs.pdf         # Full project documentation (PDF)
└── README.md
```

---

## Troubleshooting

| Issue | Fix |
| :--- | :--- |
| **`.\start.ps1` blocked by ExecutionPolicy** | Run `powershell -ExecutionPolicy Bypass -File .\start.ps1`. |
| **COM port busy / `ClearCommError` on USB** | Close **Arduino IDE Serial Monitor**, click **Scan USB Ports**, then **Connect Arduino USB**. Run natively on Windows (not inside Docker) for COM port access. |
| **Stale UI after frontend edits or rebuild** | Press **`Ctrl + Shift + R`** to hard-reload the latest `frontend/dist/assets/*.js` bundle. |
| **SQLite locked during `.\run_tests.ps1`** | Stop the running `.\start.ps1` server (`Ctrl + C`) before running tests. |
| **Docker container persistence** | Docker stores SQLite inside named volume `agrosense_data` (`/app/backend/data/agrosense.db`). Run `docker compose down -v` only if you want to wipe saved data. |

---

## Documentation

- **[HWA26-DE89_docs.pdf](HWA26-DE89_docs.pdf)** — Complete formatted project documentation (PDF): architecture, hardware pinouts, STCR formulas, API endpoint tables, Government Schemes & Insurances hub, RBAC capability matrix, testing, and troubleshooting.
