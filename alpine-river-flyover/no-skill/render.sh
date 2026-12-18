#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out logs work pythonlibs tmp cache bin
source env.sh
if ! python -c 'import moderngl, glcontext' 2>/dev/null; then
    python -m pip install --target pythonlibs moderngl==5.13.0 glcontext==3.2.0
fi
if ! python -c 'import numpy, scipy, PIL' 2>/dev/null; then
    python -m pip install --target pythonlibs numpy==2.4.6 scipy==1.15.2 pillow==11.2.1
fi
date -u
python -u src/music.py | tee logs/score.log
options=(movie --name master --width 2560 --grid 16384 --fps 60 --samples 4 --quality 2 --crf 14 --preset medium)
bash job "${options[@]}" | tee logs/master.log
date -u
bash finish.sh
date -u
