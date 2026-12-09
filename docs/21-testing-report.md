# JeevaCare — Testing Report

## Summary of Executed Automated Tests

| Suite | Command | Result | Scope Covered |
|---|---|---|---|
| **Backend & Security** | `python3 -m unittest discover -s tests -v` | **8/8 Passed** (`0.717s`) | Auth/session revocation/password reset, family & cross-patient isolation, magic-byte upload validation, idempotent upload, OCR/extraction & review/confirm, revision audit, PDF export, consent sharing & revocation, clinician verification & handover PDF, admin RBAC & audit logs. |
| **AI Companion** | Included in `test_ai_companion.py` | **Passed** | Grounded citations with mocked `qwen2.5:0.5b`, Telugu (`te`) safety guardrails, AI-disabled deterministic fallback, emergency 108/112 notice, conversation history clear. |
| **Web Frontend** | `npm test` (`node --test tests/test_web.mjs`) | **2/2 Passed** | Telugu Unicode rendering, explicit missing-key markers (`[TE-missing: ...]`), static asset presence, `node --check` syntax validation. |
| **Android Unit Tests & APK Build** | `gradle --offline testDebugUnitTest assembleDebug --no-daemon` | **BUILD SUCCESSFUL** | `ApiUrlTest` URL normalization, Kotlin/Compose compilation, `app-debug.apk` (`8.9 MB`) generated. |
| **Live Server Smoke Test** | `uvicorn` + `node server.mjs` + `curl` | **Passed** | `/api/v1/health` (`200`), `/api/v1/system/status` (`sqlite_ok`), Web `/` (`HTTP 200`). |
