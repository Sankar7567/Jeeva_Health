# JeevaCare — Decision Log

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-09 | Use SQLite via SQLAlchemy 2.0 repository layer (with PostgreSQL `DATABASE_URL` support) | PostgreSQL is not installed on the target laptop; SQLite provides zero-config local reliability while keeping Postgres migration trivial. |
| 2026-12-09 | Use `rapidocr-onnxruntime` + `pypdf` + `pdftoppm` for local OCR | System `tesseract` is not installed; `rapidocr-onnxruntime` runs on CPU in Python with Apache 2.0 license and high accuracy on prescriptions/lab reports. |
| 2026-12-09 | Evaluate `qwen2.5:0.5b` (494M params) via Ollama for local SLM | Existing cached `minicpm5-2b` exceeds the 1B primary LLM constraint; `qwen2.5:0.5b` is <1B, Apache 2.0, ~398MB, fast on CPU. |
| 2026-12-09 | Use ReportLab / pure-Python PDF generation for health summary export | Reliable offline PDF generation without headless browser dependencies. |
