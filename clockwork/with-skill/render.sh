#!/usr/bin/env bash
# CLOCKWORK - procedural film of a tourbillon watch movement (moderngl + numpy audio).
# One command renders out/final.mp4 from scratch; needs an EGL-capable GPU node.
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
[ -x env/bin/python ] || { "${PY:-python3}" -m venv --system-site-packages env; env/bin/pip install -q --no-cache-dir moderngl; }
env/bin/python -B render.py | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -i build/audio.wav \
  -vf "vflip,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709" \
  -c:v libx264 -preset fast -crf 18 -c:a aac -b:a 192k out/final.mp4
rm -r build
