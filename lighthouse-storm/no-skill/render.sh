#!/bin/bash
# Lighthouse in a storm -- renders out/final.mp4 from scratch (run on a GPU node: EGL).
#   bash render.sh            full quality (2x2 supersampling, 3 motion-blur sub-frames per frame)
#   SS=1 SUB=1 bash render.sh quick preview
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
ROOT=$PWD
FFBIN="${FFMPEG_BIN:-$(dirname "$(command -v ffmpeg)")}"
PYBASE="${BASE_PYTHON:-$(command -v python3)}"
export PATH=$FFBIN:$PATH
export PIP_CACHE_DIR=$ROOT/.cache/pip
export PYTHONDONTWRITEBYTECODE=1
export __GL_SHADER_DISK_CACHE_PATH=$ROOT/.cache/gl      # keep the driver's shader cache inside this directory
export XDG_CACHE_HOME=$ROOT/.cache
SS=${SS:-2}; SUB=${SUB:-3}; CRF=${CRF:-19}; PRESET=${PRESET:-slow}
WORK=${WORK:-$ROOT/work/final}
OUT=${OUT:-$ROOT/out/final.mp4}
mkdir -p "$WORK" "$(dirname "$OUT")" logs .cache/pip .cache/gl

# 1. python environment (moderngl + numpy + scipy), created inside this directory if missing;
#    packages come from ./wheels (offline) and only fall back to the package index if that fails
VENV=${VENV:-$ROOT/env}
if ! "$VENV/bin/python" -c "import moderngl, numpy, scipy, PIL" >/dev/null 2>&1; then
  echo "[render.sh] creating the render environment"
  $PYBASE -m venv "$VENV"
  "$VENV/bin/pip" install -q --disable-pip-version-check --no-index --find-links "$ROOT/wheels" moderngl==5.13.0 numpy==2.5.5 scipy==1.18.1 pillow \
    || "$VENV/bin/pip" install -q --disable-pip-version-check moderngl==5.13.0 numpy==2.5.5 scipy==1.18.1 pillow
fi
PY=$VENV/bin/python

# 2. prepass: choose the ocean phase so a big crest hits the reef on cue, list the spray events
$PY src/scene.py "$WORK/events.json" | tail -1

# 3. soundtrack (wind, rain, sea, wave impacts, thunder, fog horn, score) -> wav
$PY src/audio.py "$WORK/events.json" "$WORK/audio.wav" | tail -2

# 4. picture: five shots, each rendered on the GPU and piped straight into x264
: > "$WORK/concat.txt"
for i in 0 1 2 3 4; do
  set +e
  $PY src/render.py --shot $i --out "$WORK/shot_$i.mp4" --ffmpeg "$FFBIN/ffmpeg" --ss "$SS" --sub "$SUB" \
      --crf "$CRF" --preset "$PRESET" --work "$WORK" 2>&1 | grep -E "^(GL:|done|GUARD)|rror|Traceback"
  rc=${PIPESTATUS[0]}
  set -e
  if [ "$rc" -ne 0 ] || [ ! -s "$WORK/shot_$i.mp4" ]; then echo "[render.sh] shot $i failed (rc=$rc)"; exit 1; fi
  echo "file '$WORK/shot_$i.mp4'" >> "$WORK/concat.txt"
done

# 5. join the shots and mux the audio (AAC)
ffmpeg -y -loglevel error -f concat -safe 0 -i "$WORK/concat.txt" -i "$WORK/audio.wav" \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "$OUT"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,pix_fmt,nb_frames -of compact "$OUT"
NF=$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$OUT")
[ "$NF" = "1980" ] || { echo "[render.sh] expected 1980 frames, got $NF"; exit 1; }
echo "[render.sh] wrote $OUT"
