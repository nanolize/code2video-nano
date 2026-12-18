#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TIER=final PREVIEW=0 PYTHONDONTWRITEBYTECODE=1
B="${BLENDER:-blender}"
P="${PY:-python3}"
mkdir -p out/qa out/frames
# Only generated intermediates from previous renders share these paths.
rm -rf out/encode out/qa/{decode_strips,source_strips,delivery}
rm -f out/frames/*.png out/qa/{source,decode}*.npy out/final.pending.mp4
"$P" src/freeze.py
bash check.sh >out/qa/proof.log 2>&1 || { tail -40 out/qa/proof.log; exit 1; }
"$B" --background --python-exit-code 1 --python build_scene.py | tee out/qa/build.log
"$P" src/freeze.py verify
sha256sum scene.blend > out/qa/scene.sha256
# The animation launcher owns distribution across all available devices.
"$B" --background scene.blend -s 1 -e 1080 -o //out/frames/frame_#### -a 2>&1 | tee out/qa/production.log
"$P" src/freeze.py verify
"$P" src/audio.py >out/qa/audio.log 2>&1 &
sound_pid=$!
for attempt in 1 2 3;do
    if "$P" src/audit.py;then break;fi
    if [[ $attempt -ge 3 || ! -s out/qa/bad.txt ]];then exit 1;fi
    sha256sum -c out/qa/scene.sha256
    "$B" -b scene.blend -o //out/frames/frame_#### -f "$(paste -sd, out/qa/bad.txt)" >"out/qa/retry-$attempt.log" 2>&1
done
wait "$sound_pid" || { tail -40 out/qa/audio.log; exit 1; }
"$P" src/freeze.py verify
"$P" src/encode.py
