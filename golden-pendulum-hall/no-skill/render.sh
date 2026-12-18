#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export NODE_PATH="${NODE_PATH:-$PWD/node_modules}"
export THREE_DIR="${THREE_DIR:-$NODE_PATH/three}"
export CHROMIUM_EXEC="${CHROMIUM_EXEC:-$(command -v chromium || command -v chromium-browser || command -v chrome-headless-shell || true)}"
[[ -n "$CHROMIUM_EXEC" ]] || { echo "Set CHROMIUM_EXEC to your Chromium executable." >&2; exit 1; }
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export STAGE="$(mktemp -d /dev/shm/pendulum-XXXXXXXX)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p out
( "${PY:-python3}" score.py "$STAGE" || { touch "$STAGE/failed"; exit 1; } ) &
sound=$!
g++ -std=c++17 -Ofast -march=native finish.cpp -o "$STAGE/finish"
node direct.cjs
wait "$sound"
