#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
export TMPDIR="$scratch"
mkdir -p out
python3 fields.py "$scratch"
python3 score.py "$scratch/score.wav"
node render.cjs "$scratch" "$scratch/film.mp4"
ffmpeg -v error -y -i "$scratch/film.mp4" -i "$scratch/score.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 44100 -ac 2 -movflags +faststart out/final.mp4
ffmpeg -v error -y -i out/final.mp4 -map 0:v -c:v copy -an -movflags +faststart out/silent.mp4
python3 verify.py
