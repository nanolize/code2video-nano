#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out build
"${PY:-python3}" render.py |
 ffmpeg -hide_banner -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - -i build/audio.wav -vf vflip -c:v libx264 -threads 12 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart out/final.mp4
rm build/audio.wav
rmdir build
