#!/usr/bin/env bash
# SLAG CIRCUIT: game.py simulates a seeded 2v2 mech match; render.py + scene.glsl render it (moderngl/EGL, needs a GPU node)
# and synthesize the audio from the same sim events. One command -> out/final.mp4
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
[ -x env/bin/python ] || { "${PY:-python3}" -m venv --system-site-packages env && env/bin/pip -q install --cache-dir build/pip moderngl; }
env/bin/python -B render.py | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 60 -i - -i build/audio.wav \
  -vf "vflip,scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv" \
  -c:v libx264 -preset fast -crf 18 -c:a aac -b:a 192k out/final.mp4
rm -r build
