#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-blender}"
PY="${PY:-python3}"
mkdir -p out
work=$(mktemp -d /dev/shm/pavilion.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
scene=$PWD/scene.py
audio=$PWD/audio.py
out=$PWD/out/final.mp4
cd "$work"
"$PY" "$audio" &
pids=($!)
for start in 1 2; do
  "$BLENDER" --background -t 20 --python-exit-code 1 --python "$scene" -s "$start" -j 2 -a >"$start.log" &
  pids+=($!)
done
wait "${pids[0]}"
for i in 1 2; do
  wait "${pids[i]}" || { tail -40 "$i.log"; exit 1; }
done
ffmpeg -v error -y -framerate 24 -i f%04d.tga -i audio.wav -vf fade=out:s=203:n=12 -c:v libx264 -threads 16 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k "$out"
