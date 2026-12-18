#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TIER=final PREVIEW=0
mkdir -p out/benchmark
"${BLENDER:-blender}" -b --python-exit-code 1 -P build_scene.py
"${BLENDER:-blender}" -b scene.blend -s 1 -e 1080 -j 17 -o //out/benchmark/frame_#### -a
"${PY:-python3}" src/sheet.py benchmark 69,188,307,426,545,664,783,902,1021
