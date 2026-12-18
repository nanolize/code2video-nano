#!/bin/bash
# Clockwork: re-render the whole film from source with one command.
#
#   bash render.sh            -> out/final.mp4  (1920x1080, 30 fps, H.264 + AAC, 67.2 s)
#
# Run it directly on a node with an NVIDIA GPU (EGL/OpenGL 3.3); no display needed.
# Everything (venv, pip cache, shader cache, temp files)
# stays inside this directory.  Options (environment variables):
#   NS=144       samples per frame (lens x time x light samples)
#   SCALE=1.0    resolution scale, e.g. SCALE=0.34 NS=24 for a 5-minute draft
#   CRF=20       x264 quality (about 17 Mbit/s)
#   FFMPEG_BIN   directory holding ffmpeg/ffprobe (default: PATH)
set -euo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
ROOT=$PWD
NS=${NS:-144}
SCALE=${SCALE:-1.0}
CRF=${CRF:-20}
mkdir -p build out logs cache/pip cache/glshader cache/tmp

# keep caches / temp files inside the project directory
export PIP_CACHE_DIR=$ROOT/cache/pip
export PIP_DISABLE_PIP_VERSION_CHECK=1
export __GL_SHADER_DISK_CACHE_PATH=$ROOT/cache/glshader
export XDG_CACHE_HOME=$ROOT/cache
export TMPDIR=$ROOT/cache/tmp
export PYTHONUNBUFFERED=1

# ---- ffmpeg / ffprobe -----------------------------------------------------------
FFDEF="${FFMPEG_BIN:-$(dirname "$(command -v ffmpeg)")}"
if [ -n "${FFMPEG_BIN:-}" ] && [ -x "$FFMPEG_BIN/ffmpeg" ]; then FFB=$FFMPEG_BIN
elif [ -x "$FFDEF/ffmpeg" ]; then FFB=$FFDEF
else FFB=$(dirname "$(command -v ffmpeg)"); fi
export FFMPEG=$FFB/ffmpeg
FFPROBE=$FFB/ffprobe

# ---- python environment (created on first use) ----------------------------------
PY=$ROOT/env/bin/python
if ! { [ -x "$PY" ] && "$PY" -c "import numpy, scipy, moderngl, shapely, mapbox_earcut, PIL" 2>/dev/null; }; then
  BASEPY="${BASE_PYTHON:-$(command -v python3)}"
  [ -x "$BASEPY" ] || BASEPY=$(command -v python3)
  echo "[render.sh] creating the render environment"
  "$BASEPY" -m venv "$ROOT/env"
  "$PY" -m pip install -q -r "$ROOT/requirements.txt"
fi

T0=$(date +%s)
# ---- 1. escapement / balance simulation (always recomputed) -----------------------
echo "[render.sh] 1/4 simulation"
CLOCKWORK_RESIM=1 "$PY" src/sim.py
"$PY" src/check.py

# ---- 2. soundtrack ----------------------------------------------------------------
echo "[render.sh] 2/4 audio"
"$PY" src/audio.py build/audio.wav

# ---- 3. picture (one OpenGL process, frames piped straight into x264) -------------
echo "[render.sh] 3/4 video  (scale $SCALE, $NS samples per frame)"
"$PY" src/render.py --scale "$SCALE" --ns "$NS" --crf "$CRF" --out build/video.mp4

# ---- 4. mux -----------------------------------------------------------------------
echo "[render.sh] 4/4 mux"
"$FFMPEG" -y -loglevel error -i build/video.mp4 -i build/audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 \
  -movflags +faststart out/final.mp4

"$FFPROBE" -v error -show_entries stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames,duration,sample_rate,channels \
  -show_entries format=duration,size -of default=nw=1 out/final.mp4
echo "[render.sh] done in $(( ($(date +%s) - T0) / 60 )) min -> out/final.mp4"
