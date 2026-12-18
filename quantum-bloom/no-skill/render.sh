#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
export TMPDIR="$stage"
export OPENBLAS_NUM_THREADS=1
mkdir -p out
python score.py "$stage/score.f32"
node driver.cjs "$stage"
# AAC has 1024-sample blocks. Put the 416 alignment samples before time
# zero, so the MP4 edit list removes them together with the encoder delay.
ffmpeg -nostdin -y -loglevel error -i "$stage/silent.mp4" \
    -f f32le -ar 44100 -ac 2 -i "$stage/score.f32" \
    -map 0:v:0 -map 1:a:0 -c:v copy -video_track_timescale 60000 \
    -af 'adelay=416S:all=1,asetpts=PTS-416' -c:a aac -b:a 320k \
    -ar 44100 -ac 2 -movflags +faststart "$stage/final.mp4"
python verify.py "$stage"
mv -f -- "$stage/silent.mp4" out/silent.mp4
mv -f -- "$stage/final.mp4" out/final.mp4
