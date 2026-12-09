# JeevaCare — AI Pipeline & Document Intelligence Design

## 1. Document Processing Pipeline (10 Stages)
1. **File Validation**: Extension + magic-byte check (`.pdf`, `.png`, `.jpg`, `.jpeg`), max size 20 MB, safe UUID filename.
2. **Image Preprocessing**: Auto-orientation, grayscale/contrast normalisation via Pillow before OCR.
3. **Local OCR**:
   - PDFs: Direct text extraction via `pypdf` first; if scanned/image-only, render pages via `pdftoppm` and run `rapidocr-onnxruntime` (CPU ONNX).
   - Images: `rapidocr-onnxruntime` on CPU.
4. **Document Classification**: Deterministic keyword scoring across 9 categories (`prescription`, `lab_report`, `discharge_summary`, `consultation_note`, `imaging_report`, `vaccination_record`, `referral_letter`, `medical_certificate`, `other`), optionally refined by local SLM when AI is enabled.
5. **Structured Extraction**: Deterministic regex/rule extractors for dates, provider/facility, patient name, lab test rows (test name, value, unit, reference range), and medication lines (drug, dose, frequency, duration), optionally assisted by local SLM JSON extraction.
6. **Confidence Assessment**: Per-field and overall confidence score (`0.0 - 1.0`). Low-confidence or OCR-uncertain fields are flagged `needs_review`.
7. **Duplicate Detection**: SHA-256 hash match + same date/category/provider check.
8. **Conflict Detection**: Deterministic comparison against existing `health_records` and `lab_measurements` on the same profile (e.g., conflicting blood group, duplicate date with differing values).
9. **Human Review**: Extracted items remain `ai_extracted` / `unverified` until the patient confirms (`patient_confirmed`) or a clinician verifies (`clinician_verified`).
10. **Record Creation & Audit**: Every edit creates a `record_revisions` entry; previous values are never silently overwritten.

## 2. AI Companion Architecture
- **Strict Mode Separation**:
  - `record_qa`: Retrieves relevant `health_records` & `lab_measurements` for the **selected profile only**. Constructs a grounded prompt with record IDs, dates, verification statuses, and conflict notes. If no records match, responds transparently that information is unavailable.
  - `general_education`: Answers general health terminology/preventive concepts without claiming facts about the patient.
- **Safety Guardrails (Deterministic Pre/Post Checks)**:
  - Urgent symptom keywords (chest pain, difficulty breathing, severe bleeding, suicidal ideation, stroke signs) trigger an immediate deterministic emergency care advisory.
  - Refuses diagnosis, prescribing, dose changes, or stopping prescribed treatment.
- **AI-Disabled Fallback**:
  - When `AI_ENABLED=false` or Ollama is unavailable, `/system/status` reports `ai_available: false`. Document upload, deterministic regex extraction, timeline, insights, reminders, export, and sharing continue normally.
