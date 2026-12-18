#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out build
python3 audio.py
node capture.cjs out/silent.mp4
ffmpeg -v error -y -i out/silent.mp4 -i build/audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -movflags +faststart out/final.mp4
rm build/audio.wav
rmdir build
