# JeevaCare — Android & Web Feature Parity Matrix

Both **Android (100% Standalone)** and **Web (Local Laptop Backend + SPA)** independently implement the same JeevaCare specification with zero mandatory cross-dependency.

| Capability | Android (Standalone) | Web (Local Laptop) |
|---|---|---|
| Local Authentication (Register/Login/Logout/Recovery) | `LocalAuthService` + PBKDF2-HMAC-SHA256 + SQLite `sessions` | `auth_routes.py` + `scrypt` + SQLite `sessions` |
| Synthetic Demo Account Seeding | `DemoSeeder.seedIfEmpty()` (Patient, Clinician, Admin) | `scripts/seed_demo.py` |
| Patient & Dependent Family Profiles | `LocalHealthDb` `patient_profiles` + strict isolation | `profile_routes.py` + `get_owned_profile()` |
| Document Vault (Upload/Capture/Delete/Original Preservation) | App-private `filesDir/documents/` + SHA-256 + magic-byte check | `backend/data/uploads/` + SHA-256 + magic-byte check |
| Local Extraction & Review/Confirm + Revisions | `LocalDocIntelligence` + `record_revisions` audit | `doc_intelligence.py` + `record_revisions` audit |
| Longitudinal Timeline (Filter, Search, Manual Entry) | `TimelineScreen` + `LocalHealthDb` | `patient.js` Timeline + `record_routes.py` |
| Health Insights & Lab Charts | Compose `Canvas` line chart + med history + missing flags | SVG line chart + med history + missing flags |
| Local AI Companion (Record Q&A vs Education + Guardrails) | `LocalAiEngine` + `LocalModelManager` (GGUF import/SHA-256) | `ai_companion.py` + Ollama `qwen2.5:0.5b` |
| AI-Disabled / Model-Unavailable Fallback | Deterministic grounded retrieval + citations + status banner | Deterministic grounded retrieval + citations + status pill |
| Local Reminders & Notifications | `WorkManager` + `NotificationChannel` (works in airplane mode) | Web reminder list + browser notice |
| PDF Health Summary Export | Native `android.graphics.pdf.PdfDocument` | Pure-Python PDF 1.4 generator (`pdf_export.py`) |
| Consent-Scoped Clinician Sharing & Revocation | `consent_shares` table + `ShareScreen` | `share_routes.py` + `Sharing` tab |
| Clinician Portal (Shared Timeline, Verify, Notes, Handover PDF) | `ClinicianDashboard` + `PdfDocument` handover | `clinician.js` + `clinician_routes.py` |
| Administration Portal (Users, Roles, Audit Logs, AI/Storage) | `AdminDashboard` + `audit_logs` + `LocalModelManager` | `admin.js` + `admin_routes.py` |
| Portable Backup & Restore (JSON + Checksum) | `BackupService` (export/import with duplicate handling) | `backup_routes.py` (export/import with duplicate handling) |
