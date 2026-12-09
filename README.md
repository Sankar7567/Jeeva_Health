# JeevaCare — Local-First AI Health Companion

**JeevaCare** is a patient-first, local-first, AI-assisted personal health companion and longitudinal health record platform built for **Innovision AP 2026** (*Healthcare & Public Welfare*).

## Positioning
Public and private healthcare systems—such as ABDM, eSanjeevani, and Andhra Pradesh's SANJEEVANI—address healthcare delivery, telemedicine, and interoperability. **JeevaCare does not replace these systems** and makes no claim of official integration or certification with them. Instead, JeevaCare helps patients and families organise, understand, verify, follow up on, and consent-share their own fragmented health records locally.

## Key Capabilities
- **Local-First Architecture**: Runs on a Linux laptop (FastAPI/Starlette + SQLite + local file storage + Web SPA) with an Android 8.1+ mobile app connecting over local Wi-Fi—zero paid cloud APIs or mandatory internet.
- **Useful Without AI**: Every core workflow (authentication, family profiles, document upload, manual record entry, timeline, search, insights, reminders, PDF export, consent sharing, clinician review, admin audit) works when AI is disabled or unavailable.
- **Bounded Local AI**: Configured for `qwen2.5:0.5b` (494M params, ≤ 1B constraint) via Ollama, with strict separation between **Record-Based Q&A** (with source citations, dates, verification status) and **General Health Education**, plus deterministic emergency/safety guardrails.
- **Bilingual (English & Telugu)**: Full Unicode support in Web and Android.
- **Role-Based Portals**: Patient Portal, Clinician Portal (consent-scoped), and Administration Portal.

## Quick Start
1. **Run all automated tests**:
   ```bash
   ./scripts/run_all_tests.sh
   ```
2. **Start Backend + Web Frontend locally**:
   ```bash
   ./scripts/start_local.sh
   ```
   - Web Frontend: `http://localhost:5173`
   - Backend API: `http://localhost:8000/api/v1/health`
3. **Synthetic Demo Accounts** (seeded by `backend/scripts/seed_demo.py`):
   - Patient: `patient@jeevacare.local` / `DemoPatient@123`
   - Clinician: `clinician@jeevacare.local` / `DemoClinician@123`
   - Admin: `admin@jeevacare.local` / `DemoAdmin@123`

## Documentation Index
- [PRD](docs/01-prd.md) | [Architecture](docs/02-architecture.md) | [Database Schema](docs/03-database-schema.md) | [API Spec](docs/04-api-specification.md)
- [AI Pipeline](docs/07-ai-pipeline-design.md) | [Threat Model](docs/08-threat-model.md) | [Offline & Sync Spec](docs/09-offline-sync-spec.md)
- [Local Installation](docs/11-local-installation-guide.md) | [Android Build](docs/12-android-build-guide.md) | [AI Model Evaluation](docs/14-ai-model-documentation.md)
- [Security & Privacy](docs/15-security-privacy.md) | [User Manual](docs/16-user-manual.md) | [Known Limitations](docs/22-known-limitations.md)
- [Competition Demo Script](docs/23-competition-demo-script.md)
