#!/usr/bin/env bash
# Abyssal Bloom: render.py synthesizes build/audio.wav, then pipes 288 raymarched
# moderngl/EGL frames (scene.frag) to ffmpeg -> out/final.mp4 (1280x720, 24 fps, 12 s)
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
"${PY:-python3}" render.py |
  ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - -i build/audio.wav \
  -vf vflip -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k out/final.mp4
rm -r build
