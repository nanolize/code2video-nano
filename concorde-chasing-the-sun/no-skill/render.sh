#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BLENDER_BIN="${BLENDER:-blender}"
PY_BIN="${PY:-python3}"
mkdir -p out/frames out/audio out/audit
trap 'echo "Production interrupted on line $LINENO" >&2' ERR
for bin in "$BLENDER_BIN" "$PY_BIN" ffmpeg ffprobe; do command -v "$bin" >/dev/null || { echo "Missing required tool" >&2; exit 1; }; done
"$PY_BIN" -c 'import timing,numpy'
if [[ "${PREVIEW:-0}" == 1 ]]; then
 export TIER="${TIER:-preview}"
 case "$TIER" in board|preview|still|look|test) ;; *) echo 'Invalid preview tier'; exit 1;; esac
 mkdir -p "out/$TIER"
 "$BLENDER_BIN" --background --python-exit-code 1 --python build_scene.py
 "$BLENDER_BIN" --background "$TIER.blend" --python-exit-code 1 --python device.py -o "//out/$TIER/frame_####" -f "${FRAMES:-80,250,415,580,775,990,1190,1360,1580,1850,2130,2390}"
 exit 0
fi
export TIER=final
"$PY_BIN" - <<'PY'
from pathlib import Path
import re
for dirname in ('out/frames','out/assembly'):
 for p in Path(dirname).glob('frame_*.png'):
  if re.fullmatch('frame_[0-9]{4}.png',p.name):p.unlink()
PY
"$BLENDER_BIN" --background --python-exit-code 1 --python build_scene.py | tee out/audit/build.log
test -s scene.blend
"$PY_BIN" freeze.py
"$BLENDER_BIN" --background scene.blend --python-exit-code 1 --python device.py -s 1 -e 2520 -o //out/frames/frame_#### -a 2>&1 | tee out/audit/render.log || bash ranges.sh
"$PY_BIN" score.py
"$PY_BIN" review.py
"$PY_BIN" finish.py
"$PY_BIN" report.py
