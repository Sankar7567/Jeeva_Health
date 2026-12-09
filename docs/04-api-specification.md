# JeevaCare — API Specification & Role Matrix

Base URL: `/api/v1`

## Endpoints Summary
- **Health & System**: `GET /health`, `GET /system/status` (includes AI status, storage, DB status)
- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `POST /auth/change-password`, `POST /auth/reset-password`, `GET /auth/me`
- **Profiles (Patient/Family)**: `GET /profiles`, `POST /profiles`, `GET /profiles/{id}`, `PATCH /profiles/{id}`, `DELETE /profiles/{id}`
- **Documents**: `GET /profiles/{id}/documents`, `POST /profiles/{id}/documents` (multipart upload), `GET /documents/{doc_id}`, `GET /documents/{doc_id}/file`, `POST /documents/{doc_id}/process`, `DELETE /documents/{doc_id}`
- **Records & Timeline**: `GET /profiles/{id}/records`, `POST /profiles/{id}/records`, `GET /records/{rec_id}`, `PATCH /records/{rec_id}`, `POST /records/{rec_id}/confirm`, `GET /records/{rec_id}/revisions`
- **Insights**: `GET /profiles/{id}/insights` (deterministic lab series, med history, upcoming follow-ups, missing/incomplete flags)
- **Reminders**: `GET /profiles/{id}/reminders`, `POST /profiles/{id}/reminders`, `PATCH /reminders/{rem_id}`, `POST /reminders/{rem_id}/log`, `DELETE /reminders/{rem_id}`
- **AI Companion**: `GET /profiles/{id}/ai/history`, `POST /profiles/{id}/ai/ask`, `DELETE /profiles/{id}/ai/history`
- **Sharing & Export**: `GET /profiles/{id}/export/pdf`, `GET /profiles/{id}/shares`, `POST /profiles/{id}/shares`, `POST /shares/{share_id}/revoke`
- **Clinician Portal**: `GET /clinician/shares`, `GET /clinician/patients/{profile_id}/timeline`, `POST /clinician/records/{rec_id}/verify`, `POST /clinician/patients/{profile_id}/notes`, `GET /clinician/patients/{profile_id}/handover`
- **Admin Portal**: `GET /admin/users`, `PATCH /admin/users/{user_id}`, `GET /admin/audit-logs`, `GET /admin/system-metrics`, `PATCH /admin/settings`

## Role & Permission Matrix

| Capability | Patient | Clinician | Admin |
|---|---|---|---|
| Manage own & family profiles | Yes (own account only) | No | No |
| Upload/delete own family documents | Yes | No | No |
| Confirm extracted records | Yes (own family) | No | No |
| Query AI companion for own family | Yes | No | No |
| Grant/revoke clinician share | Yes (own family) | No | No |
| View shared patient records | Own only | Yes (active consent only, selected records) | No (unless explicit policy) |
| Verify/correct clinical records | No | Yes (with active consent) | No |
| View audit logs & system health | Own account activity | Own activity | Full system audit logs |
| Manage user roles/accounts | Self only | Self only | Yes |
