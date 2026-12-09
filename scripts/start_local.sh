#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/backend"
source .venv/bin/activate
python3 scripts/seed_demo.py

echo "Starting JeevaCare Backend on http://0.0.0.0:8000 ..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACK_PID=$!

echo "Starting JeevaCare Web Frontend on http://0.0.0.0:5173 ..."
cd "$ROOT_DIR/web"
node server.mjs &
WEB_PID=$!

trap "kill $BACK_PID $WEB_PID 2>/dev/null || true" EXIT
wait
