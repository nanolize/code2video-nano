#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
name=${1:?Specify a preview name}
times=${2:?Specify a comma-separated time list}
./run_gpu.sh ./env/bin/python src/render.py --scale "${4:-0.5}" --ns "${3:-48}" --times "$times" --outdir "build/prev_$name" --sheet "build/sheet_$name.png" 2>&1 | grep -v "^t=" | tail -5
