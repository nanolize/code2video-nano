#!/usr/bin/env bash
set -eu
tag=$1
export TIER=$2
frames=$3
mkdir -p "out/$tag"
"${BLENDER:-blender}" -b --python-exit-code 1 -P build_scene.py
file=preview.blend
if [[ $TIER = final ]];then file=scene.blend;fi
"${BLENDER:-blender}" -b "$file" -o "//out/$tag/frame_####" -f "$frames"
