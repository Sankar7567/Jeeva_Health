import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path
from typing import Any


ALLOWED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "text/plain": ".txt",
}

CATEGORY_KEYWORDS = {
    "prescription": ["rx", "tablet", "tab.", "cap.", "syrup", "mg", "twice daily", "od", "bd", "tid", "prescription", "dosage"],
    "lab_report": ["hemoglobin", "hba1c", "glucose", "cholesterol", "creatinine", "cbc", "lipid", "reference range", "lab", "pathology", "u/l", "mg/dl", "g/dl"],
    "discharge_summary": ["discharge summary", "admitted on", "discharged on", "hospital course", "inpatient", "ward"],
    "consultation_note": ["chief complaint", "consultation", "clinical notes", "assessment", "plan", "opd"],
    "imaging_report": ["x-ray", "ultrasound", "mri", "ct scan", "radiology", "impression", "echocardiogram"],
    "vaccination_record": ["vaccine", "vaccination", "immunization", "dose", "covishield", "covaxin", "tetanus", "hepatitis"],
    "referral_letter": ["referred to", "referral", "kindly evaluate", "specialist opinion"],
    "medical_certificate": ["medical certificate", "fit to resume", "unfit for duty", "rest advised"],
}


def validate_file_magic(content: bytes, declared_mime: str, filename: str) -> str:
    """Validate file signature against allowed types. Returns canonical mime type."""
    ext = Path(filename).suffix.lower()
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if declared_mime == "text/plain" or ext == ".txt":
        try:
            content.decode("utf-8")
            return "text/plain"
        except UnicodeDecodeError:
            pass
    raise ValueError("Unsupported or invalid file format. Allowed: PDF, PNG, JPEG, UTF-8 TXT.")


def extract_text_locally(file_path: Path, mime_type: str) -> tuple[str, str]:
    """Extract text using local tools (pdftotext for PDFs, UTF-8 read for TXT, OCR if available for images)."""
    if mime_type == "text/plain":
        return file_path.read_text(encoding="utf-8", errors="replace"), "completed"

    if mime_type == "application/pdf":
        if shutil.which("pdftotext"):
            res = subprocess.run(
                ["pdftotext", "-layout", str(file_path), "-"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip(), "completed"
        return "", "ocr_unavailable_for_scanned_pdf"

    if mime_type in ("image/png", "image/jpeg"):
        if shutil.which("tesseract"):
            res = subprocess.run(
                ["tesseract", str(file_path), "stdout", "--psm", "6"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip(), "completed"
        return "", "ocr_engine_not_installed_manual_review_required"

    return "", "failed"


def classify_document(text: str, hint_category: str = "other") -> tuple[str, float]:
    lower = text.lower()
    best_cat = hint_category if hint_category != "other" else "other"
    best_score = 0
    for cat, kws in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in kws if kw in lower)
        if score > best_score:
            best_score = score
            best_cat = cat
    confidence = min(0.95, 0.45 + best_score * 0.12) if best_score > 0 else 0.35
    return best_cat, round(confidence, 2)


def _extract_date(text: str) -> str | None:
    # Match YYYY-MM-DD or DD/MM/YYYY or DD-MM-YYYY
    m_iso = re.search(r"\b(20\d{2}|19\d{2})-(\d{2})-(\d{2})\b", text)
    if m_iso:
        return m_iso.group(0)
    m_dmy = re.search(r"\b(\d{2})[/-](\d{2})[/-](20\d{2}|19\d{2})\b", text)
    if m_dmy:
        d, m, y = m_dmy.groups()
        try:
            return date(int(y), int(m), int(d)).isoformat()
        except ValueError:
            return None
    return None


def _extract_provider(text: str) -> str | None:
    for line in text.splitlines()[:12]:
        clean = line.strip()
        if any(w in clean.lower() for w in ["hospital", "clinic", "diagnostics", "labs", "medical centre", "health center", "dr."]):
            return clean[:180]
    return None


def _extract_labs(text: str) -> list[dict[str, Any]]:
    labs: list[dict[str, Any]] = []
    # Pattern e.g. "HbA1c: 6.8 % (Ref: 4.0 - 5.6)" or "Fasting Glucose   118   mg/dL   70-100"
    pattern = re.compile(
        r"^(?P<name>[A-Za-z][A-Za-z0-9\s\-/()]{2,40}?)\s*[:\-]?\s+"
        r"(?P<val>\d+(?:\.\d+)?)\s*"
        r"(?P<unit>mg/dL|g/dL|mmol/L|%|U/L|IU/L|mmHg|beats/min|cells/uL|10\^3/uL)?\s*"
        r"(?:\((?:Ref|Normal|Range)?[:\s]*(?P<ref>[^)]+)\))?",
        re.IGNORECASE | re.MULTILINE,
    )
    seen = set()
    for m in pattern.finditer(text):
        name = m.group("name").strip(" :-")
        if len(name) < 3 or name.lower() in {"date", "age", "phone", "id", "page", "reg", "bill"}:
            continue
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        val_str = m.group("val")
        labs.append(
            {
                "test_name": name,
                "value_numeric": float(val_str),
                "value_text": val_str,
                "unit": (m.group("unit") or "").strip() or None,
                "reference_range": (m.group("ref") or "").strip() or None,
            }
        )
    return labs[:20]


def _extract_medications(text: str) -> list[dict[str, str]]:
    meds: list[dict[str, str]] = []
    med_re = re.compile(
        r"(?:Tab\.?|Cap\.?|Syr\.?|Inj\.?|Rx)\s+([A-Za-z0-9\-\s]{2,40}?)\s+(\d+\s*(?:mg|mcg|g|ml))\b([^\n]*)",
        re.IGNORECASE,
    )
    for m in med_re.finditer(text):
        meds.append(
            {
                "medication": m.group(1).strip(),
                "dosage": m.group(2).strip(),
                "instructions": m.group(3).strip(" -:;"),
            }
        )
    return meds[:15]


def run_document_pipeline(
    *,
    file_path: Path,
    mime_type: str,
    hint_category: str = "other",
    existing_records: list[dict] | None = None,
) -> dict[str, Any]:
    """Run deterministic local extraction + conflict checks."""
    ocr_text, ocr_status = extract_text_locally(file_path, mime_type)
    category, confidence = classify_document(ocr_text, hint_category)
    doc_date = _extract_date(ocr_text)
    provider = _extract_provider(ocr_text)
    labs = _extract_labs(ocr_text)
    meds = _extract_medications(ocr_text)

    if not ocr_text.strip():
        confidence = 0.0

    # Conflict check against existing records
    conflicts: list[str] = []
    if existing_records and doc_date and labs:
        for rec in existing_records:
            if rec.get("event_date") == doc_date and rec.get("record_type") == "lab_test":
                conflicts.append(
                    f"Existing lab record '{rec.get('title')}' already exists for {doc_date}; verify values do not conflict."
                )

    needs_review = (
        ocr_status != "completed"
        or confidence < 0.75
        or len(labs) > 0
        or len(meds) > 0
        or len(conflicts) > 0
    )

    extraction = {
        "document_date": doc_date,
        "provider_name": provider,
        "category": category,
        "lab_measurements": labs,
        "medications": meds,
        "conflicts": conflicts,
        "needs_review": needs_review,
        "notes": (
            "Text extracted locally; review required before confirming."
            if ocr_text
            else "No text could be extracted automatically (image/scanned PDF without local Tesseract OCR). Please enter key details manually."
        ),
    }

    return {
        "ocr_status": ocr_status,
        "ocr_text": ocr_text,
        "category": category,
        "document_date": doc_date,
        "provider_name": provider,
        "extraction": extraction,
        "confidence": confidence,
    }
