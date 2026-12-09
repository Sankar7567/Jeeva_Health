# JeevaCare — Local-First AI Health Companion

**JeevaCare** is a patient-first, local-first, AI-assisted personal health companion and longitudinal health record platform built for **Innovision AP 2026** (*Healthcare & Public Welfare*).

## Positioning
Public and private healthcare systems—such as ABDM, eSanjeevani, and Andhra Pradesh's SANJEEVANI—address healthcare delivery, telemedicine, and interoperability. **JeevaCare does not replace these systems** and makes no claim of official integration or certification with them. Instead, JeevaCare helps patients and families organise, understand, verify, follow up on, and consent-share their own fragmented health records locally.

## Key Capabilities
- **Local-First Architecture**: Runs on a Linux laptop (Starlette/FastAPI + SQLite + local file storage + Web SPA) with an Android 8.1+ mobile app connecting over local Wi-Fi—zero paid cloud APIs or mandatory internet.
- **Useful Without AI**: Every core workflow (authentication, family profiles, document upload, manual record entry, timeline, search, insights, reminders, PDF export, consent sharing, clinician review, admin audit) works when AI is disabled or unavailable.
- **Bounded Local AI**: Configured for `qwen2.5:0.5b` (494M params, ≤ 1B constraint) via Ollama, with strict separation between **Record-Based Q&A** (with source citations, dates, verification status) and **General Health Education**, plus deterministic emergency/safety guardrails.
- **Bilingual (English & Telugu)**: Full Unicode support in Web and Android.
- **Role-Based Portals**: Patient Portal, Clinician Portal (consent-scoped), and Administration Portal.

---

## 1. Run the Backend & Web App

### Option A: One-Command Startup
```bash
cd /home/sankar/health
./scripts/start_local.sh
```
This seeds the synthetic demo database and starts:
- **Web App**: `http://localhost:5173`
- **Backend API**: `http://localhost:8000/api/v1/health`

### Option B: Separate Terminals
**Terminal 1 (Backend)**:
```bash
cd /home/sankar/health/backend
source .venv/bin/activate
python3 scripts/seed_demo.py
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
**Terminal 2 (Web Frontend)**:
```bash
cd /home/sankar/health/web
npm start
```
**Optional Terminal 3 (Local AI via Ollama)**:
```bash
ollama serve
# If not already pulled (requires internet once):
ollama pull qwen2.5:0.5b
```
*(If Ollama is not running, JeevaCare automatically operates in `AI Offline` mode using deterministic record-grounded retrieval.)*

### Synthetic Demo Accounts
- **Patient**: `patient@jeevacare.local` / `DemoPatient@123`
- **Clinician**: `clinician@jeevacare.local` / `DemoClinician@123`
- **Admin**: `admin@jeevacare.local` / `DemoAdmin@123`

---

## 2. Build & Run the Android App (Android 8.1+)

1. **Make sure the laptop backend is running** (`./scripts/start_local.sh`).
2. **Build the APK** (if not already built):
   ```bash
   cd /home/sankar/health/android
   /home/sankar/.gradle/wrapper/dists/gradle-8.9-bin/90cnw93cvbtalezasaz0blq0a/gradle-8.9/bin/gradle --offline assembleDebug --no-daemon
   ```
   Output APK: `android/app/build/outputs/apk/debug/app-debug.apk`
3. **Install on your phone or emulator via ADB**:
   ```bash
   adb devices
   adb install -r /home/sankar/health/android/app/build/outputs/apk/debug/app-debug.apk
   ```
4. **Connect to the Laptop Backend**:
   - **Real Android Phone (same Wi-Fi)**: Find your laptop's IP (`ip -4 addr show | grep inet`), then enter `http://<LAPTOP_IP>:8000/api/v1` (e.g. `http://192.168.1.36:8000/api/v1`) in the **Laptop Backend URL** field on the Android login screen.
   - **Android Emulator**: Keep the default `http://10.0.2.2:8000/api/v1`.
   - Sign in with `patient@jeevacare.local` / `DemoPatient@123` or register a new account.

---

## 3. Run All Automated Tests
```bash
cd /home/sankar/health
./scripts/run_all_tests.sh
```

## Documentation Index
- [PRD](docs/01-prd.md) | [Architecture](docs/02-architecture.md) | [Database Schema](docs/03-database-schema.md) | [API Spec](docs/04-api-specification.md)
- [AI Pipeline](docs/07-ai-pipeline-design.md) | [Threat Model](docs/08-threat-model.md) | [Offline & Sync Spec](docs/09-offline-sync-spec.md)
- [Local Installation](docs/11-local-installation-guide.md) | [Android Build](docs/12-android-build-guide.md) | [AI Model Evaluation](docs/14-ai-model-documentation.md)
- [Security & Privacy](docs/15-security-privacy.md) | [User Manual](docs/16-user-manual.md) | [Testing Report](docs/21-testing-report.md)
- [Known Limitations](docs/22-known-limitations.md) | [Competition Demo Script](docs/23-competition-demo-script.md)
