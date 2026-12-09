# JeevaCare — Threat Model & Security Controls

| Threat | Mitigation |
|---|---|
| Unauthorised cross-patient or cross-family access | Every profile/document/record/reminder query filters by `account_user_id == current_user.id` (for patients) or active `consent_shares` (for clinicians). |
| Role escalation | Role checked via FastAPI dependencies (`require_role`); registration only permits `patient` by default (clinician/admin seeded or admin-managed). |
| Malicious file upload / path traversal | Magic-byte & MIME validation, 20 MB limit, UUID filenames, stored outside web root. |
| Token / session theft | Bearer tokens stored as SHA-256 hashes in `sessions` table with expiry and explicit revocation on logout/password change. |
| Sensitive data in logs | Logging middleware logs method, path, status, latency, and user ID only—never passwords, tokens, or medical document text. |
| Clinician over-reach | Clinicians only see `allowed_record_ids` on non-revoked, non-expired `consent_shares`. |
| Local network exposure | Prototype runs on local Wi-Fi; documented limitation regarding HTTP vs TLS on LAN; recommends trusted private Wi-Fi. |
