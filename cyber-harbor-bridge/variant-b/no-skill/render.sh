#!/usr/bin/env bash
# CYBER HARBOR BRIDGE — deterministic procedural film render.
#   bash render.sh   ->   out/final.mp4  (1280x720, 24 fps, 12.0 s, H.264 yuv420p + AAC stereo)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

export NODE_PATH="${NODE_PATH:-$PWD/node_modules}"
export THREE_DIR="${THREE_DIR:-$NODE_PATH/three}"
export CHROMIUM_EXEC="${CHROMIUM_EXEC:-$(command -v chromium || command -v chromium-browser || command -v chrome-headless-shell || true)}"
[[ -n "$CHROMIUM_EXEC" ]] || { echo "Set CHROMIUM_EXEC to your Chromium executable." >&2; exit 1; }
PY="${PY:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python3

mkdir -p out
rm -f out/final.mp4 out/video.mp4 out/audio.wav
START=$(date +%s.%N)

# 1) procedural soundtrack (runs in parallel with the picture render)
"$PY" src/audio.py out/audio.wav &
AUDIO_PID=$!

# 2) picture: Three.js in headless Chromium (SwiftShader WebGL) -> raw frames -> libx264
node src/render.cjs out/video.mp4
wait "$AUDIO_PID"

# 3) mux: copy video, encode AAC stereo, exact 12.0 s
ffmpeg -hide_banner -loglevel error -y -i out/video.mp4 -i out/audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 44100 -ac 2 -t 12 \
  -movflags +faststart -map_metadata -1 -fflags +bitexact -flags:a +bitexact out/final.mp4
rm -f out/video.mp4

END=$(date +%s.%N)
printf '[render.sh] out/final.mp4 ready in %.1fs\n' "$(echo "$END - $START" | bc -l 2>/dev/null || echo 0)"
