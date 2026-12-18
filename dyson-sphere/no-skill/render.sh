#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT
export WIDTH=1920 MSAA=4
export TMPDIR="$WORK"
mkdir -p out
python3 score.py "$WORK/score.wav"
node film.cjs
# AAC frames contain 1024 samples. Place the 416 alignment samples in the
# priming interval, so even a raw decode ends on the last sample of the score.
ffmpeg -nostdin -loglevel error -y -i "$WORK/silent.mp4" -i "$WORK/score.wav" \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -ar 44100 -ac 2 -b:a 320k \
  -af 'adelay=416S:all=1,asetpts=PTS-416' -movie_timescale 44100 -movflags +faststart "$WORK/final.mp4"
python3 verify.py "$WORK"
mv "$WORK/silent.mp4" "$WORK/final.mp4" out/
