#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PY="${PY:-python3}"
: "${THREE_DIR:=$(node -p "require('node:path').dirname(require('node:path').dirname(require.resolve('three')))")}"
export THREE_DIR
mkdir -p work out
node verify-timing.mjs
node timing.mjs > work/cues.json
"$PY" surfaces.py

# A failed post-production or QA pass can resume using a verified intermediate.
# This cache is removed after success. A clean build always runs Chromium.
inputs=(index.html film.mjs street.mjs timing.mjs render.mjs end.glsl light.glsl surfaces.py work/masonry.bin work/grain.bin)
if test -f work/picture.sha256 && sha256sum --status -c work/picture.sha256; then
    echo "Using checksummed 1080-frame intermediate"
else
    node render.mjs render 1920
    sha256sum "${inputs[@]}" work/picture.mp4 > work/picture.sha256
fi
"$PY" sound.py
ffmpeg -v error -i work/picture.mp4 -an -fps_mode passthrough -pix_fmt yuv420p -f rawvideo pipe:1 |
    "$PY" finish.py |
    ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s 1920x1080 -r 24 -i pipe:0 \
    -i work/score.wav -map 0:v:0 -map 1:a:0 -pix_fmt yuv420p -c:v libx264 -profile:v high \
    -preset medium -threads 12 -crf 14 -color_range tv -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
    -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 \
    -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 \
    -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart out/final.mp4
rm -f work/f[0-9]*.png
"$PY" preflight.py out/final.mp4
rm -f work/picture.mp4 work/picture.sha256
