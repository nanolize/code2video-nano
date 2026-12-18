#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build out
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-$(nproc)}"
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -ffp-contract=fast orrery.cpp -lm -o build/orrery
build/orrery --score build/score.wav
build/orrery | ffmpeg -hide_banner -loglevel error -y \
  -f rawvideo -pix_fmt rgb24 -s:v 1280x720 -r 24 -i pipe:0 -i build/score.wav \
  -sws_flags fast_bilinear -filter_threads 2 -c:v libx264 -threads 4 -preset ultrafast -crf 15 \
  -pix_fmt yuv420p -g 96 -c:a aac -b:a 192k -movflags +faststart out/final.mp4
