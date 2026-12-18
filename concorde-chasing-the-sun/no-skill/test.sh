#!/usr/bin/env bash
set -eu
t=${TIER:-test}
D=out/review/$1
mkdir -p "$D"
TIER=$t "${BLENDER:-blender}" -b --python-exit-code 1 -P build_scene.py > "$D/build.log" 2>&1 || { tail -25 "$D/build.log";exit 1; }
"${BLENDER:-blender}" -b "${FILE:-$t.blend}" --python-exit-code 1 -P device.py -o "//$D/frame_####" -f "$2" > "$D/render.log" 2>&1 || { tail -25 "$D/render.log";exit 1; }
