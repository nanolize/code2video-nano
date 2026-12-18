#!/bin/bash
# IRONFALL ARENA - one-command re-render.  Run on a GPU node:  bash render.sh
# 1) plays the deterministic 2v2 match (src/game.py), 2) renders every frame from game state with
# OpenGL/EGL (src/main.py -> build/video.mp4), 3) synthesises the soundtrack from the same event
# log (src/audio.py -> build/audio.wav), 4) muxes out/final.mp4 (H.264 yuv420p + AAC).
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
ROOT=$PWD
FFDIR="${FFMPEG_BIN:-$(dirname "$(command -v ffmpeg)")}"
[ -x "$FFDIR/ffmpeg" ] && export PATH="$FFDIR:$PATH"
command -v ffmpeg >/dev/null || { echo "ffmpeg not found"; exit 1; }
mkdir -p build out tmp .cache
export PIP_CACHE_DIR="$ROOT/.cache/pip" XDG_CACHE_HOME="$ROOT/.cache"
export __GL_SHADER_DISK_CACHE_PATH="$ROOT/build/glcache"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$__GL_SHADER_DISK_CACHE_PATH"

VENV="${C2V_VENV:-$ROOT/env}"          # python env lives inside the project directory; created on first run
PY="$VENV/bin/python"
if ! { [ -x "$PY" ] && "$PY" -c "import numpy, scipy, moderngl, PIL" 2>/dev/null; }; then
  PY0="${BASE_PYTHON:-$(command -v python3)}"
  [ -x "$PY0" ] || PY0=$(command -v python3)
  echo "[render.sh] creating the render environment"
  "$PY0" -m venv "$VENV"
  "$VENV/bin/pip" install -q numpy==2.2.6 moderngl==5.12.0 pillow==11.3.0 scipy==1.15.3
  "$PY" -c "import numpy, scipy, moderngl, PIL; print('[render.sh] env ok: numpy', numpy.__version__, 'moderngl', moderngl.__version__)"
fi
[ "${1:-}" = "--setup-only" ] && exit 0

echo "[render.sh] rendering video (game sim + OpenGL)"; date -u +%H:%M:%S
"$PY" src/main.py --out build/video.mp4 --ffmpeg "$(command -v ffmpeg)"
echo "[render.sh] synthesising audio"; date -u +%H:%M:%S
"$PY" src/audio.py build/audio_events.json build/audio.wav
echo "[render.sh] muxing"; date -u +%H:%M:%S
ffmpeg -y -loglevel error -i build/video.mp4 -i build/audio.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000 \
       -movflags +faststart out/final.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt,r_frame_rate,duration,sample_rate,channels -of default=nw=1 out/final.mp4
echo "[render.sh] done: out/final.mp4"; date -u +%H:%M:%S
