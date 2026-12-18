#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PY="${PY:-python3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p out
exec "$PY" film.py
