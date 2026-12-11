#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/backend"
source .venv/bin/activate
python3 scripts/seed_demo.py

echo "============================================================"
echo " JeevaCare Web App:  http://localhost:5173"
echo "                 or  http://localhost:8000"
echo " Backend API:        http://localhost:8000/api/v1/health"
echo "============================================================"

uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACK_PID=$!

cd "$ROOT_DIR/web"
node server.mjs &
WEB_PID=$!

trap "kill $BACK_PID $WEB_PID 2>/dev/null || true" EXIT
wait
