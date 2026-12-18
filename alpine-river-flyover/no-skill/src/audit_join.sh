#!/bin/bash
set -euo pipefail
source env.sh
idx="$1"
p="work/master_$idx.mp4"
mkdir -p work/frames
stamps=(9.8 9.85 0 6.87 9.51 0)
ffmpeg -threads 5 -v error -ss "${stamps[$idx]}" -y -i "$p" -filter_threads 2 -vf "scale=300:168:flags=lanczos,tile=4x2" -frames:v 1 -threads 1 "work/frames/cut$idx.png"
ffmpeg -v error -xerror -threads 5 -i "$p" -filter_threads 2 -vf "scale=160:90:flags=area,format=gray" -f rawvideo -threads 1 - | python -c '
import sys
import numpy as np
a=np.frombuffer(sys.stdin.buffer.read(),np.uint8).reshape(600,90,160).astype(np.int16)
delta=abs(np.diff(a,axis=0)).mean(axis=(1,2))
print("max abs diff of consecutive frames at 160x90",round(delta.max(),3),"at index",delta.argmax()+1)
print("Luminance at the beginning and end",a[0].mean().round(3),a[-1].mean().round(3))
assert delta.max()<12
'
