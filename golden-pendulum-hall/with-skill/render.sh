#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build out
"$PY" audio.py &
pid=$!
node capture.cjs build/silent.mp4
wait "$pid"
ffmpeg -v error -y -i build/silent.mp4 -i build/audio.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart out/final.mp4
rm build/{silent.mp4,audio.wav}
rmdir build
