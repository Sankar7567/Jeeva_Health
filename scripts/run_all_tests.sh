#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== 1. Backend & AI Tests ==="
cd "$ROOT_DIR/backend"
source .venv/bin/activate
python3 -m unittest discover -s tests -v

echo "=== 2. Web Frontend Tests ==="
cd "$ROOT_DIR/web"
npm test

echo "=== 3. Android Unit Tests ==="
cd "$ROOT_DIR/android"
GRADLE_BIN="/home/sankar/.gradle/wrapper/dists/gradle-8.9-bin/90cnw93cvbtalezasaz0blq0a/gradle-8.9/bin/gradle"
if [ -x "$GRADLE_BIN" ]; then
  "$GRADLE_BIN" --offline testDebugUnitTest --no-daemon
else
  echo "Gradle binary not found at $GRADLE_BIN; skipping Android unit tests."
fi
