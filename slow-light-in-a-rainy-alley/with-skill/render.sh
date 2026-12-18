#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
"${PY:-python3}" audio.py
node capture.cjs build/silent.mp4
ffmpeg -v error -y -i build/silent.mp4 -i build/audio.wav -map 0:v -map 1:a -c:v copy -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart out/final.mp4
rm -r build
