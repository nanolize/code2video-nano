#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build out
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp render.cpp -lm -o build/render
build/render | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - \
  -i build/audio.wav -c:v libx264 -threads 4 -preset veryfast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k out/final.mp4
rm build/{render,audio.wav}
rmdir build
