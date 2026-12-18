"""Independent checks on a completed release, including optional earlier stills."""
from review import *
from freeze import manifest
import wave
def main():
 frozen=json.loads((A/'freeze.json').read_text())
 assert frozen['files']==manifest()
 dec=json.loads((A/'decode.json').read_text())
 assert dec['unique']==LAST and dec['worst_MAE']<=3
 ref=json.loads((A/'source_summary.json').read_text())
 assert ref['release']==frozen['files']['scene.blend']
 test=Path('out/review/optics')
 if test.is_dir():
  comparisons=[]
  for p in sorted(test.glob('frame_*.png')):
   a=get(p);b=get(S/p.name)
   diff=abs(a.astype('f')-b)
   comparisons.append({'frame':p.stem[-4:],'MAE_RGB':float(diff.mean()),'p99':float(np.percentile(diff,99)),'max':int(diff.max())})
  write('reopen',comparisons)
 flags=json.loads((A/'flags.json').read_text())
 parts=json.loads((A/'segments.json').read_text())
 print('Sections with less than one luma unit of movement',[(v['section'],v['MAE30']) for v in parts if v['MAE30']<1])
 print('Flags',[(r['frame'],r['flags']) for r in flags])
 print('Frame lock',[(f,frame_sample(f)) for f in [334,667,1110,1441,1996]])
 names=['scene.blend','out/final.mp4','out/audio/master.wav','out/audio/anthem.npy','out/audio/flight.npy','out/audio/light.npy']+[str(p) for ext in ('*.py','*.sh','*.md') for p in sorted(Path('.').glob(ext))]
 with (A/'release.sha256').open('w') as out:
  for name in names:
   h=hashlib.sha256()
   with open(name,'rb') as src:
    for buf in iter(lambda:src.read(1024*1024),b''):h.update(buf)
   out.write(h.hexdigest()+'  '+name+'\n')
if __name__=='__main__':main()
