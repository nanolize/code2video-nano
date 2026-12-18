#!/bin/bash
# quick animatic of all shots (half quality) for motion review
FF="${FFMPEG:-ffmpeg}"
for i in ${SHOTS:-0 1 2 3 4}; do
  ./env/bin/python src/render.py --shot $i --out work/anim_$i.mp4 --ss ${SS:-1} --sub ${SUB:-1} --preset veryfast --crf 20 --ffmpeg "$FF" 2>&1 | grep -E "done|GUARD|rror|Trace"
done
