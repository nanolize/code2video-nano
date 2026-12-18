set -eu
"${BLENDER:-blender}" -b --python-exit-code 1 -P proof.py
"${BLENDER:-blender}" -b proof.blend -o //out/qa/proof_#### -f 3,1,2,4,5
"${PY:-python3}" - <<'PY'
from PIL import Image
import numpy as np
a=[np.array(Image.open('out/qa/proof_%04d.png'%f),dtype=float) for f in range(1,6)]
print([x.mean() for x in a])
assert all(x.shape==(270,480,3) and 10<x.mean()<250 and x.std()>15 for x in a)
assert all(abs(y-x).mean()>.5 for x,y in zip(a,a[1:]))
PY
