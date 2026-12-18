#!/usr/bin/env bash
# Storm lighthouse film: FFT ocean + GLSL raymarch (moderngl/EGL) + numpy audio -> out/final.mp4
# Run on a GPU node: bash render.sh (builds ./env on first use)
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
export PIP_CACHE_DIR="$PWD/build/pip" __GL_SHADER_DISK_CACHE_PATH="$PWD/build"
[ -x env/bin/python ] || { "${PY:-python3}" -m venv env && env/bin/pip -q install moderngl numpy scipy pillow; }
env/bin/python render.py | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -i build/audio.wav \
  -vf vflip,scale=out_color_matrix=bt709:out_primaries=bt709:out_transfer=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p \
  -c:v libx264 -preset slow -crf 20 -c:a aac -b:a 256k -movflags +faststart out/final.mp4
rm -r build
