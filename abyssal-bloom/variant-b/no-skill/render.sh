#!/usr/bin/env bash
# Abyssal Bloom -- deterministic GPU render: produces out/final.mp4 (1280x720, 24 fps, 12.0 s)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
PY="${PY:-python3}"
mkdir -p out
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
exec "$PY" src/render.py --out out/final.mp4
