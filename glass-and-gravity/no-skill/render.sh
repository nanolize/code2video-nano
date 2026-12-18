#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build out
start=$SECONDS
# Leave two logical CPUs for the encoder. Respect an explicit film worker count.
threads=$(env -u OMP_NUM_THREADS nproc)
workers=$((threads > 2 ? threads - 2 : 1))
export OMP_NUM_THREADS=${FILM_THREADS:-$workers}
export OMP_WAIT_POLICY=PASSIVE
g++ -std=c++17 -O3 -ffast-math -march=native -fopenmp film.cpp -lm -o build/film
build/film --score out/score.wav
build/film | ffmpeg -nostdin -hide_banner -loglevel error -y \
  -f rawvideo -pix_fmt rgb24 -video_size 1280x720 -framerate 24 -i pipe:0 \
  -i out/score.wav -map 0:v -map 1:a -vf 'scale=out_color_matrix=bt709,format=yuv420p' \
  -c:v libx264 -preset veryfast -crf 16 -threads:v 4 -g 96 -colorspace bt709 \
  -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -ar 44100 -ac 2 \
  -movflags +faststart out/final.mp4
echo "Wrote out/final.mp4 in $((SECONDS-start)) s" >&2
