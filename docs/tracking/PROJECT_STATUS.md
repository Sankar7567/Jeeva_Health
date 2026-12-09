# JeevaCare — Standalone Architecture & Project Status

- **Android Mode**: 100% Standalone (`LocalHealthDb` SQLite + `SecurityUtils` PBKDF2-HMAC-SHA256 + App-private storage + `LocalDocIntelligence` + `LocalPdfExporter` + `BackupService` + `WorkManager` + `BootReceiver` + `LocalModelManager` + `LocalAiEngine`). Works in airplane mode with zero laptop or Wi-Fi dependency.
- **Web Mode**: Local Laptop Starlette/FastAPI + SQLite + Ollama (`qwen2.5:0.5b`) + ES2022 SPA with Portable Backup/Restore parity.
- **Role Parity**: Patient, Clinician, and Admin portals are implemented and verified on both Android and Web.
- **Known Hardware/Environment Boundary**: No physical Android device was attached via ADB during build, so Android verification was performed via `testDebugUnitTest` and `assembleDebug` (`JeevaCare.apk`). On-device GGUF JNI inference runtime is not bundled; `LocalModelManager` imports/verifies `.gguf` files by SHA-256 and `LocalAiEngine` runs deterministic grounded RAG fallback.
