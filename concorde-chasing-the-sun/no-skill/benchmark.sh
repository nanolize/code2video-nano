#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
bl="${BLENDER:-blender}"
py="${PY:-python3}"
"$py" freeze.py check
dir=out/review/benchmark
mkdir -p "$dir"
cp scene.blend device.py landmarks.py timing.py "$dir"
frames=$("$py" -c 'import timing,random;print(",".join(map(str,random.Random(timing.SEED).sample(timing.bench,64))))')
(
 cd "$dir"
 "$bl" -b scene.blend --python-exit-code 1 -P device.py -P landmarks.py -o //frame_#### -f "$frames"
) > "$dir/render.log" 2>&1
if [[ -f out/frames/frame_2520.png ]]; then "$py" evidence.py benchmark;fi
