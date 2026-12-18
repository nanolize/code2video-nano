#!/usr/bin/env bash
# Cyber Harbor Bridge: audio.py -> build/audio.wav, capture.cjs (scene.js via headless Chromium) -> build/silent.mp4, mux -> out/final.mp4
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
"$PY" audio.py
node capture.cjs build/silent.mp4
ffmpeg -v error -y -i build/silent.mp4 -i build/audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart out/final.mp4
rm -r build
