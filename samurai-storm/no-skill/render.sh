#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
mkdir -p out
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work"
export OPENBLAS_NUM_THREADS=1
python sound.py "$work/score.wav"
node render.js out
ffmpeg -hide_banner -v warning -y -i out/silent.mp4 -i "$work/score.wav" \
    -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 320k -ar 44100 -ac 2 \
    -movie_timescale 44100 -movflags +faststart out/final.mp4
python verify.py
