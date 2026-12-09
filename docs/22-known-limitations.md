# JeevaCare — Known Limitations

1. **Offline Model Pull**: In environments without internet, `qwen2.5:0.5b` cannot be pulled from Ollama; JeevaCare transparently reports `ai_available: false` and operates via deterministic record-grounded retrieval.
2. **Image OCR**: Local `tesseract` is not pre-installed on the reference workstation; PDF text extraction works via `pdftotext`, while image uploads are preserved and flagged `ocr_engine_not_installed_manual_review_required` for human entry.
3. **Voice Interaction**: Offline Telugu/English ASR/TTS is deferred as a future extension so reliability and the ≤ 2B total stack budget are not compromised.
4. **Browser Reminders**: Web reminders only fire while the browser tab is open; background offline notifications are provided by the Android app.
5. **Local LAN HTTP**: Local Wi-Fi prototype uses HTTP; TLS is required for untrusted networks.
