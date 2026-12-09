# JeevaCare — Competition Demonstration Script (Innovision AP 2026)

**Theme**: Healthcare & Public Welfare  
**Data**: 100% synthetic demonstration records (Ramesh Rao & Lakshmi Rao).

## Step-by-Step Live Walkthrough
1. **Start Local Stack**: Run `./scripts/start_local.sh` (no internet required).
2. **Patient Registration & Profile**: Open `http://localhost:5173`, sign in as `patient@jeevacare.local` (`DemoPatient@123`), show the **Active Profile Switcher** separating Ramesh Rao from dependent Lakshmi Rao.
3. **Upload & Process Document**: Upload a synthetic lab report/prescription `.txt` or `.pdf` under **Documents & OCR**, showing automatic classification, lab extraction, and duplicate/conflict checks.
4. **Review & Confirm**: Open **Health Timeline**, inspect the `ai_extracted` badge, and click **Confirm Record** (`patient_confirmed`), preserving the audit revision trail.
5. **AI Companion & Safety**: Open **AI Companion**, ask a record-based question (showing citations, dates, and honest `AI Offline` or `AI Online` status), switch to **తెలుగు** to show Telugu Unicode UI, and test an urgent symptom prompt to demonstrate the 108/112 emergency guardrail.
6. **Health Insights & Reminders**: Show the real SVG HbA1c/Glucose chart in **Health Insights** and mark a medication reminder completed (self-reported) in **Reminders**.
7. **PDF Export & Consent Sharing**: In **Sharing & Export**, download the PDF Health Summary and grant time-limited consent for selected records to `Dr. Anitha Devi`.
8. **Clinician Portal**: Sign in as `clinician@jeevacare.local` (`DemoClinician@123`), verify a shared record (`clinician_verified`), add a follow-up note, and export the **Handover PDF**.
9. **Revocation & Admin Audit**: Revoke the share as the patient, confirm clinician access is immediately blocked, then sign in as `admin@jeevacare.local` (`DemoAdmin@123`) to inspect **Audit Logs** and toggle AI on/off.
10. **Android Mobile App**: Show the Android app connecting over local Wi-Fi, offline document queuing in `pending_uploads`, and local notification scheduling.
