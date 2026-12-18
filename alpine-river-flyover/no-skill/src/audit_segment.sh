#!/bin/bash
set -eu
source env.sh
index="$1"
mkdir -p work/frames
p="work/master_$index.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,nb_frames,width,height,r_frame_rate,pix_fmt,duration -of compact "$p"
ffmpeg -v error -threads 5 -y -i "$p" -filter_threads 2 -vf "select='eq(mod(n,150),75)',scale=512:288:flags=lanczos,tile=2x2" -frames:v 1 -threads 1 "work/frames/part$index.png"
stamps=(4.33 8.11 5.45 3.25 4.75 6.21)
ffmpeg -v error -threads 5 -ss "${stamps[$index]}" -y -i "$p" -filter_threads 2 -vf "scale=416:234:flags=lanczos,tile=4x2" -frames:v 1 -threads 1 "work/frames/seq$index.png"
