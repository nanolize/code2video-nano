#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export TMPDIR="$scratch"
python3 score.py "$scratch/score.wav"
node render.cjs "$scratch/picture.mp4"
# Place the partial AAC block before time zero. The MP4 edit list then
# skips priming and padding together, leaving exactly 1,058,400 samples.
ffmpeg -nostdin -hide_banner -loglevel error -y -i "$scratch/picture.mp4" -i "$scratch/score.wav" -map 0:v -map 1:a -c:v copy -af "adelay=416S:all=1,asetpts=PTS-416" -c:a aac -b:a 320k -ar 44100 -ac 2 -movflags +faststart out/final.mp4
ffmpeg -nostdin -hide_banner -loglevel error -y -i out/final.mp4 -map 0:v:0 -an -c:v copy -movflags +faststart out/silent.mp4
python3 check.py
