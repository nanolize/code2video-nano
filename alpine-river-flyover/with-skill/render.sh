#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"${PY:-python3}" render.py | ffmpeg -v error -y -filter_threads 1 -f rawvideo -pix_fmt rgb24 -s 2560x1440 -r 60 -i - -i build/audio.wav \
  -vf vflip,scale=out_color_matrix=bt709 -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:v libx264 -threads 8 -preset fast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart out/final.mp4
ff(){ ffmpeg -v error -y -filter_threads 1 "$@"; }
web(){ ff -threads 3 -i out/final.mp4 -i build/audio.wav -map 0:v -vf fps=30,scale=1280:720:flags=lanczos -c:v libx264 -threads 5 -preset fast -b:v 1660k -passlogfile build/web -pass "$@"; }
web 1 -an -f null /dev/null
web 2 -map 1:a -c:a aac -b:a 128k -movflags +faststart out/final_web.mp4
test "$(stat -c%s out/final_web.mp4)" -le 14000000
ff -ss 34 -threads 6 -i out/final.mp4 -vf scale=1920:1080:flags=lanczos -frames:v 1 -q:v 1 out/poster.jpg
ff -threads 6 -i out/final.mp4 -vf 'select=eq(mod(n-75\,150)\,0),scale=480:270,tile=4x6' -frames:v 1 -q:v 2 out/contact_sheet.jpg
rm -r build
