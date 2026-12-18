#!/usr/bin/env bash
# Retry complete, disjoint absolute ranges on farms with interrupted transfers.
set -euo pipefail
cd "$(dirname "$0")"
"${PY:-python3}" freeze.py check
for start in 1 631 1261 1891; do
 end=$((start+629))
 echo "Sharded retry $start through $end"
 "${BLENDER:-blender}" -b scene.blend --python-exit-code 1 -P device.py -s "$start" -e "$end" -o //out/frames/frame_#### -a 2>&1 | tee "out/audit/retry_$start.log"
done
