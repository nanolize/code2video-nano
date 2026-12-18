#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out build
python3 audio.py
node capture.cjs out/silent.mp4
# Move AAC padding to the encoder preroll so decoding ends on the last sample.
ffmpeg -v error -y -i out/silent.mp4 -i build/audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -af "adelay=416S:all=1,asetpts=PTS-416" -c:a aac -b:a 288k -movflags +faststart out/final.mp4
rm build/audio.wav
rmdir build
