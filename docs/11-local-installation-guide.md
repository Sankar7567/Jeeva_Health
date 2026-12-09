# JeevaCare — Local Installation & Deployment Guide

## Prerequisites (Ubuntu/Linux)
- Python 3.12+ (`uv` or `venv`)
- Node.js 20+
- Poppler (`pdftotext`) for local PDF text extraction
- Optional: Ollama (`http://127.0.0.1:11434`) with `qwen2.5:0.5b` (`ollama pull qwen2.5:0.5b` when online)
- Optional: Android SDK 35 + OpenJDK 17+ for APK builds

## 1. Backend Setup
```bash
cd /home/sankar/health/backend
cp .env.example .env
source .venv/bin/activate
python3 scripts/seed_demo.py
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 2. Web Frontend Setup
```bash
cd /home/sankar/health/web
npm start
```
Open `http://localhost:5173` in your browser.

## 3. Android LAN Connection
1. Find your laptop's Wi-Fi IP (e.g., `192.168.1.36`).
2. In the JeevaCare Android app login screen, set **Laptop Backend URL** to `http://192.168.1.36:8000/api/v1` (or `http://10.0.2.2:8000/api/v1` for Android Emulator).
