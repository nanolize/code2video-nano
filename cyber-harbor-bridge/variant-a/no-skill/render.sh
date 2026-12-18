#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export NODE_PATH="${NODE_PATH:-$PWD/node_modules}"
export THREE_DIR="${THREE_DIR:-$NODE_PATH/three}"
export CHROMIUM_EXEC="${CHROMIUM_EXEC:-$(command -v chromium || command -v chromium-browser || command -v chrome-headless-shell || true)}"
[[ -n "$CHROMIUM_EXEC" ]] || { echo "Set CHROMIUM_EXEC to your Chromium executable." >&2; exit 1; }
export PY="${PY:-python3}"
export OPENBLAS_NUM_THREADS=1
mkdir -p out
export TEMP_FILM=$(mktemp -d /tmp/harbor.XXXXXXXX)
trap 'rm -rf "$TEMP_FILM"' EXIT
start=$SECONDS
"$PY" score.py "$TEMP_FILM/score.wav" &
music=$!
g++ -O3 -march=native -ffast-math -std=c++17 optics.cpp -o "$TEMP_FILM/optics" &
build=$!
wait "$build"
node render.cjs
wait "$music"
ffmpeg -loglevel error -y -i "$TEMP_FILM/picture.mp4" -i "$TEMP_FILM/score.wav" -c:v copy -c:a aac -b:a 224k -movflags +faststart -t 12 out/final.mp4
echo "Finished out/final.mp4 in $((SECONDS-start)) s"
