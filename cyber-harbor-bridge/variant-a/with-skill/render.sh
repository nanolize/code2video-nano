#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out build
pids=()
for i in 0 1 2; do
  node capture.cjs build/$i.mp4 &
  pids+=($!)
done
"$PY" audio.py
for p in "${pids[@]}"; do wait "$p"; done
printf 'file %s.mp4\n' 0 1 2 >build/list
ffmpeg -v error -y -f concat -i build/list -i build/audio.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart out/final.mp4
rm -r build
