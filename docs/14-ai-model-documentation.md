# JeevaCare — AI Model Evaluation & Documentation

## 1. Constraints
- **Primary Reasoning & Response LLM**: ≤ 1 billion parameters.
- **Total Local AI Stack Budget**: ≤ 2 billion parameters.
- **CPU-compatible inference**: Mandatory.
- **No cloud APIs**: Local Ollama HTTP API (`http://127.0.0.1:11434`) only.

## 2. Candidate Model Evaluation

| Model | Parameters | License | Disk Size (Q4) | RAM (CPU) | CPU Speed | Languages | Intended Tasks | Known Limitations |
|---|---|---|---|---|---|---|---|---|
| **Qwen2.5-0.5B-Instruct** (`qwen2.5:0.5b`) — *Recommended* | **494M (0.49B)** | Apache 2.0 | ~398 MB | ~1.0 GB | Fast (~25-40 tok/s on 12-core x86_64) | English, multilingual (limited Telugu) | Grounded summarisation, terminology explanation, Q&A over retrieved records | Small context reasoning; must never be used for diagnosis or dose calculation |
| **SmolLM2-360M-Instruct** (`smollm2:360m`) | **362M (0.36B)** | Apache 2.0 | ~270 MB | ~0.8 GB | Very fast | Primarily English | Lightweight English record summarisation | Weak Telugu support |
| **IBM Granite 3.1 Dense 2B** (`granite3.1-dense:2b`) | **2.0B** | Apache 2.0 | ~1.5 GB | ~2.5 GB | Moderate | English, multilingual | Evaluated for IBM ecosystem alignment | **Exceeds 1B primary LLM constraint** — not selected for primary role |
| **OpenBMB MiniCPM5-2B** (`openbmb/minicpm5-2b:latest`) | **~2.0B** | Apache 2.0 | 1.6 GB (observed cached) | ~2.6 GB | Moderate | English, Chinese | Observed pre-cached on local workstation | **Exceeds 1B primary LLM constraint**; only usable if explicitly configured by admin |

## 3. Local OCR & Document Processing
- **PDF Text Extraction**: `pdftotext` (Poppler, system binary) — zero LLM parameters, deterministic, instant.
- **Image/Scanned PDF OCR**: `tesseract` (if installed) or manual review fallback. Note: On the inspected workstation, `tesseract` is not installed, so uploaded images/scanned PDFs are preserved safely and flagged `ocr_engine_not_installed_manual_review_required` for human entry rather than faking OCR output.

## 4. Local Ollama Verification
`qwen2.5:0.5b` (`397 MB`, 494M parameters) is pulled in local Ollama (`http://127.0.0.1:11434`) and verified end-to-end with JeevaCare's `AIProvider` (`app/ai/provider.py`) for both `general_education` and `record_qa` modes. When Ollama is stopped or `AI_ENABLED=false`, `AIProvider` reports `ai_available: false` and falls back to deterministic record-grounded retrieval and safety guardrails.

## 5. Voice Interaction (Future Extension)
Reliable offline Telugu ASR/TTS within a 2B total stack budget without internet is not included in this prototype; a clean, accessible text-first UI in English and Telugu Unicode is provided instead.
