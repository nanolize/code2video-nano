"""Manifest of every production input and subframe kinematics checks."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
from timing import *
def sha(data):return hashlib.sha256(data).hexdigest()
def signature():
    src=sorted(Path('src').glob('*.py'))+[Path(p) for p in ('build_scene.py','render.sh','CONVENTIONS.md','proof.py','check.sh')]
    files={str(f):sha(f.read_bytes()) for f in src}
    return dict(files=files,revision=sha(json.dumps(files,sort_keys=True).encode()))
def run():
    m=signature()
    path=Path('out/qa/freeze.json')
    if len(sys.argv)>1:
        assert m['revision']==json.loads(path.read_text())['revision'],'Source has changed since bake'
        return
    ts=np.arange(-1,4320)/96.
    poses=[camera_pose(t) for t in ts]
    eyes=np.array([x[0] for x in poses])
    d=np.array([x[1] for x in poses])-eyes
    angles=np.column_stack([np.unwrap(np.arctan2(-d[:,0],d[:,1])),np.arctan2(d[:,2],np.linalg.norm(d[:,:2],axis=1))])
    h=np.array([altitude(t) for t in ts])
    assert np.isfinite(h).all() and np.min(np.diff(h))>=-1e-6
    assert np.min(np.linalg.norm(d[:,:2],axis=1))>1
    assert np.min(np.linalg.norm(eyes[:,:2],axis=1))>21
    jumps=[]
    for data in [eyes,(H-h)[:,None],h[:,None]]:
        dist=lambda x:np.linalg.norm(x,axis=1)
        a,b,c=data[:-2:4],data[1:-1:4],data[2::4]
        limit=np.maximum(2,.02*dist(b))
        jumps.extend(np.where((dist(c-a)>limit)&(np.minimum(dist(b-a),dist(c-b))<.05))[0].tolist())
    assert not jumps,jumps
    speed=np.degrees(np.diff(angles,axis=0))*96
    m.update(max_yaw_tilt_rate=np.max(abs(speed),axis=0).tolist(),min_radial_clearance=float(np.min(np.linalg.norm(eyes[:,:2],axis=1)))-20,shutter_jumps=jumps,
             seed=SEED,frames=FRAME_END,fps=FPS,sun=solar_direction(0),events=CUES,rcs=JETS)
    path.write_text(json.dumps(m,indent=2)+'\n')
    print('Revision',m['revision'],flush=True)
if __name__=='__main__':run()
