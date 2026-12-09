# JeevaCare — Product Requirements Document (PRD)

## 1. Product Overview
**JeevaCare** is a patient-first, local-first, AI-assisted personal health companion and longitudinal health record platform designed initially for patients and families in Andhra Pradesh, India (with English and Telugu support).

### Problem Statement
Patients visiting multiple healthcare providers accumulate fragmented paper and digital records—prescriptions, lab reports, discharge summaries, consultation notes, imaging reports, and vaccination records. These records are often hard to organise, difficult for non-clinicians to understand, duplicated, or unavailable during follow-up visits.

### Positioning
Existing public and private initiatives—including ABDM, eSanjeevani, and Andhra Pradesh's SANJEEVANI—focus on healthcare delivery, telemedicine, digital health infrastructure, and interoperability. **JeevaCare does not replace these systems** and makes no claim of official integration or certification with them. Instead, JeevaCare empowers patients to organise, understand, review, follow up on, and consent-share their own longitudinal records locally.

## 2. Core Principles
1. **Patient-first, not hospital-first**: Records belong to the patient/family account.
2. **Local-first, not cloud-dependent**: Runs on a local workstation/laptop + Android device over local Wi-Fi, with zero paid cloud APIs or mandatory internet.
3. **Useful without AI**: Every core workflow (auth, profiles, upload, manual entry, timeline, search, reminders, export, sharing, clinician review, admin, audit) works with AI completely disabled.
4. **AI-assisted, never AI-dependent**: Bounded ≤ 1B parameter local SLM for explanation, summarisation, and grounded Q&A; deterministic code handles all calculations, dates, reminders, permissions, and conflict detection.
5. **Evidence-based provenance**: Every fact distinguishes `patient_entered`, `ai_extracted`, `patient_confirmed`, `clinician_verified`, `unverified`, and `conflicting`.

## 3. Target Users & Roles
- **Patient (`patient`)**: Manages personal and dependent family profiles, uploads documents, reviews extractions, views timeline and insights, manages reminders, queries AI companion, exports PDFs, grants/revokes sharing consent.
- **Clinician (`clinician`)**: Authenticates to Clinician Portal, views only explicitly consented patient records (time-limited), reviews source documents, verifies or corrects extracted records, adds clinician notes and follow-ups, generates consultation summaries and handovers.
- **Administrator (`admin`)**: Manages users, roles, clinician/facility metadata, views audit logs, monitors system health, AI service status, and local storage without bypassing patient consent.

## 4. Functional Requirements
1. **Authentication & Accounts**: Registration, login, logout, Argon2/PBKDF2 password hashing, local token/session management with expiration and revocation, password change, local recovery code reset.
2. **Patient & Family Profiles**: Separate health profiles (name, DOB, computed age, contact, emergency contact, blood group, allergies, conditions, surgeries, hospitalisations, notes, photo). Strict profile isolation under family accounts.
3. **Medical Document Management**: Camera/image/PDF upload, manual record entry, category tagging (9 categories), preview, search, deletion, original file preservation with SHA-256 checksums.
4. **Document Intelligence Pipeline**: Validation → Preprocessing → Local OCR → Classification → Structured Extraction → Confidence Assessment → Duplicate & Conflict Detection → Human Review → Audit-logged Record Creation.
5. **Longitudinal Health Timeline**: Chronological view with date/category/status filtering, search, source document linking, and explicit verification badges.
6. **AI Health Companion**: Visibly separated *Record-Based Q&A* (strictly grounded with source citations, dates, verification status, conflict/missing-data disclosure) and *General Health Education*. Safety guardrails prohibit diagnosis, prescribing, dose changes, or emergency substitution. Per-profile isolated conversation memory with clear/review controls.
7. **Health Insights**: Deterministic lab measurement charts over time, comparisons, medication history, upcoming follow-ups, missing/incomplete document indicators.
8. **Reminders & Notifications**: Local reminders for medications (only from recorded prescriptions or user entry—never AI-generated), appointments, investigations, follow-ups, vaccinations, habits. Completion/skip/reschedule, quiet hours, self-reported adherence tracking.
9. **Record Export & Sharing**: PDF health summary export (distinguishing original records from AI summaries), selected-record export, time-limited local-network consent grants to clinicians, instant revocation, sharing history.
10. **Clinician & Admin Portals**: Dedicated role-based interfaces for clinical verification/handover and system/audit administration.
11. **Bilingual Support**: English and Telugu (`te`) Unicode UI and explicit untranslated-key markers (never silent fake translations).

## 5. Non-Functional Requirements
- **Minimum Android**: Android 8.1 (API 26).
- **AI Stack Budget**: Primary LLM ≤ 1B parameters; total AI stack ≤ 2B parameters; CPU-compatible inference mandatory.
- **Security**: No plaintext secrets/medical payloads in logs; strict RBAC and profile isolation; synthetic data only in demos.
