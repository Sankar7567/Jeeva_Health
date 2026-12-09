# JeevaCare — Offline & Synchronisation Specification (Android + Web)

1. **Local Storage (Android Room)**: Caches authenticated user session metadata, `patient_profiles`, `health_records` (timeline), `reminders`, and `pending_uploads`.
2. **Offline Document Capture**: When the laptop backend is unreachable, captured camera images or selected PDFs are copied to app-private storage (`filesDir/pending_uploads/`) and enqueued in Room (`PendingUploadEntity` with `client_upload_id` UUID and SHA-256 checksum).
3. **WorkManager Sync**: `UploadSyncWorker` runs with `NetworkType.CONNECTED` constraint and exponential backoff.
4. **Duplicate & Interrupt Safety**: Backend accepts `Idempotency-Key` (`client_upload_id`) so retried uploads never create duplicate documents.
5. **Connection State UI**: Top banner clearly shows `Connected to <server>` vs `Offline Mode — Showing cached records & queued uploads`.
6. **Honest Boundaries**: AI Companion Q&A, OCR processing, and clinician sharing require the laptop backend; offline mode explicitly disables/badges those actions rather than faking results.
