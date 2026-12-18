from pathlib import Path
from timing import *
import json,hashlib,time,sys
root=Path('out/audit')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def manifest():
 return {p:sha(p) for p in 'build_scene.py device.py timing.py shots.py aircraft.py metal.py cabin.py earth.py crown.py production.py scene.blend score.py'.split()}
if __name__=='__main__':
 root.mkdir(parents=True,exist_ok=True)
 if 'check' in sys.argv:
  assert json.loads((root/'freeze.json').read_text())['files']==manifest()
 else:
  data=manifest()
  print('Frozen',data['scene.blend'])
  (root/'freeze.json').write_text(json.dumps(dict(files=data,time=time.time(),settings=dict(engine='Cycles',samples=48,seed=SEED,colour='AgX MHC',shutter=.5)),indent=2))
