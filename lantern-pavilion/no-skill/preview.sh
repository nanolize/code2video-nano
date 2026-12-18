#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
source ./env.sh
if (( ! $# )); then set -- 1 94 202; fi
FRAMES=$(mktemp -d /dev/shm/pavilion-preview-XXXXXXXX)
export FRAMES
trap 'rm -rf -- "$FRAMES"' EXIT
"$BLENDER" --background --factory-startup -t 18 --python-exit-code 1 --python pavilion.py -- "$@" > "$FRAMES/log" 2>&1 || { tail -30 "$FRAMES/log"; exit 1; }
grep '^Frame ' "$FRAMES/log"
"$PY" - "$FRAMES" <<'PY'
import sys
from pathlib import Path
from PIL import Image
for fn in Path(sys.argv[1]).glob('*.bmp'):
    dest=Path('/tmp')/('p'+fn.stem+'.png')
    Image.open(fn).save(dest)
    print(dest)
PY
