#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
b=$(mktemp -d)
trap 'rm -rf "$b"' EXIT
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp render.cpp -lm -o "$b/render"
cd "$b"
./render | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - -i audio.wav \
  -filter_threads 2 -c:v libx264 -preset veryfast -threads 4 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k "$OLDPWD/out/final.mp4"
