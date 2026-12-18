#!/usr/bin/env bash
# Reopen the production file at board sampling, jumping backwards as well as forwards.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out/motion
"${BLENDER:-blender}" -b scene.blend --python-exit-code 1 --python-expr "import bpy; s=bpy.context.scene; s.render.resolution_percentage=33; s.cycles.samples=4; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='CUDA';p.refresh_devices(); [setattr(d,'use',d.type=='CUDA') for d in p.devices]" -o //out/motion/frame_#### -f 960,961,840,841,720,721,600,601,480,481,360,361,240,241,120,121,61,91,181,211,301,331,421,451,541,571,661,691,781,811,901,931,1021,1051,526..531,973..978
"${PY:-python3}" src/sheet.py motion 120,121,240,241,360,361,480,481,600,601,720,721,840,841,960,961,526,531
