#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export OPENBLAS_NUM_THREADS=1
mkdir -p out
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work"
python3 score.py "$work/master.wav"
node capture.cjs render "$work"
ffmpeg -hide_banner -loglevel warning -y -i "$work/silent.mp4" -i "$work/master.wav" \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 288k -ar 44100 -ac 2 \
  -movflags +faststart "$work/final.mp4"
python3 check.py "$work"
mv -f -- "$work/silent.mp4" "$work/final.mp4" out/
