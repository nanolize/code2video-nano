#!/bin/bash
set -eu
source env.sh
input="${1:?input}"
fps="${2:?fps}"
name="${3:?name}"
dest="work/$name"
mkdir -p "$dest"
ffmpeg -v error -y -threads 5 -i "$input" -filter_threads 2 -vf "select='eq(mod(n,$((5*fps/2))),$((5*fps/4)))',scale=480:270:flags=lanczos,tile=4x6" -frames:v 1 -threads 1 "$dest/sheet.png"
for stamp in 9.8 13.8 19.97 29.79 30.05 35.48 36.87 40.14 44.19 49.51 49.87 55.3;do
  ffmpeg -v error -y -threads 5 -ss "$stamp" -i "$input" -frames:v 1 -filter_threads 2 -vf "scale=336:189:flags=lanczos,tile=4x2" -threads 1 "$dest/strip$stamp.png"
done
