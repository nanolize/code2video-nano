#!/usr/bin/env bash
# NEONFALL: procedural rainy-night neon city flight (moderngl/GLSL frames + numpy audio) -> out/final.mp4
# Run on a GPU node (headless EGL): bash render.sh   First run builds ./env from PyPI.
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
[ -x env/bin/python ] || { "${PY:-python3}" -m venv env && env/bin/pip install -q --no-cache-dir moderngl==5.13.0 numpy==2.5.5 scipy==1.18.1 pillow==13.0.0; }
env/bin/python -B render.py | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 60 -i - -i build/audio.wav \
  -vf "vflip,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709" \
  -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart out/final.mp4
rm -r build
