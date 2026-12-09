# JeevaCare — User Manual (Patient, Clinician & Admin)

## 1. Patient Guide
1. **Register / Sign In**: Create an account (save your local recovery code) or sign in with the demo patient account.
2. **Family Profiles**: Use the **Family Profiles** tab to add dependents (spouse, child, parent). Always check the **Active Profile** banner before uploading or asking questions.
3. **Upload Documents**: Upload prescriptions, lab reports, or discharge summaries (PDF, PNG, JPEG, TXT). Review extracted values in **Health Timeline** and click **Confirm Record** to promote `ai_extracted` drafts to `patient_confirmed`.
4. **Health Insights**: View numeric lab charts over time, medication history, and missing-information indicators.
5. **AI Companion**: Choose **Record-Based Q&A** for questions grounded in your records (with dates and citations), or **General Health Education** for general terminology.
6. **Reminders**: Schedule medication or follow-up reminders and log self-reported completion.
7. **Sharing & PDF Export**: Download a PDF Health Summary or grant time-limited consent to a clinician for selected records only; revoke anytime.

## 2. Clinician Guide
1. Sign in with a clinician account (`clinician@jeevacare.local`).
2. View only patients who granted active consent.
3. Inspect shared records, click **Verify Record** or **Flag Conflict**, add clinician notes/follow-ups, and export a **Handover PDF**.

## 3. Administrator Guide
1. Sign in with an admin account (`admin@jeevacare.local`).
2. Manage user activation/roles, inspect **Audit Logs**, monitor local disk storage, and toggle **AI Enabled / Disabled** or change the local Ollama model.
