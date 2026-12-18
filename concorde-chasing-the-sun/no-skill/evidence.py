"""Development-only review exports. Does not modify any film negative."""
from review import *
from timing import bench
from PIL import ImageDraw
import re
R=Path('out/review')
def gallery():
 out=R/'blind';out.mkdir(exist_ok=True)
 frames=sorted(set(bench+[376,435,475,520,610,638,680,762,854,1125,1210,1284,1354,1461,1645,1700,1745,1791,1900,2165])) if (S/file(2520)).is_file() else sorted(int(x.stem[-4:]) for x in (R/'r2').glob('frame_*.png'))
 for j in range(0,len(frames),15):
  fs=frames[j:j+15];a=Image.new('RGB',(432*3,243*((len(fs)+2)//3)))
  for i,f in enumerate(fs):
   p=next(d/file(f) for d in (S,R/'native',R/'r2',R/'r1') if (d/file(f)).exists())
   with Image.open(p) as im:a.paste(im.resize((432,243)),(i%3*432,i//3*243))
  a.save(out/('%d.jpg'%(1+j//15)),quality=95)
 (A/'review_order.json').write_text(json.dumps(frames))
def reviewflags():
 flags=json.loads((A/'flags.json').read_text());ids=[]
 for d in flags:
  if not ids or ids[-1]['frame']+3<=d['frame']:ids.append(d)
 for j in range(0,len(ids),6):
  group=ids[j:j+6];a=Image.new('RGB',(1600,206*len(group)));draw=ImageDraw.Draw(a)
  for k,d in enumerate(group):
   f=d['frame']
   for col,u in enumerate(range(f-2,f+3)):
    if 1<=u<=2520:
     with Image.open(S/file(u)) as im:a.paste(im.resize((320,180)),(320*col,206*k))
   x=d['x']*20+640;y=206*k+d['y']*20
   draw.rectangle((x,y,x+20,y+20),outline='orange')
   draw.text((6,206*k+183),'%04d   %s   md %.3f  tile %s,%s   %.1f'%(f,d['flags'],d['md'],d['x'],d['y'],d['peak_tile']))
  a.save(R/('flag%02d.jpg'%(j//6)),quality=91)
def benchmark():
 path=R/'benchmark'
 txt=(path/'render.log').read_text()
 times=[float(m)*60+float(sec) for m,sec in re.findall(r'Time: (\d+):([.\d]+) \(Saving',txt)]
 ids=list(map(int,re.findall(r"Saved: .*frame_(\d+).png",txt)))
 assert sorted(ids)==bench and len(times)==64,(ids,times)
 peak=max(map(float,re.findall(r'Peak ([.\d]+)M',txt)))
 mem=max(map(float,re.findall(r'Peak:([.\d]+)M',txt)))
 results=[]
 for f,t in zip(ids,times):
  p=path/file(f);png(p);y=get(p)
  z=get(S/file(f));err=abs(z.astype('f')-y)
  results.append(dict(frame=f,seconds=t,same=bool(np.array_equal(y,z)),mean_abs=float(err.mean()),max=int(err.max())))
 write('benchmark',dict(run=results,median=float(np.median(times)),p95=float(np.percentile(times,95)),peakMB=peak,cycles_peakMB=mem,by_shot={i:float(np.median([q['seconds'] for q in results if shot(q['frame'])==i])) for i in range(1,13)}))
if __name__=='__main__':
 for k in sys.argv[1:]:globals()[k]()
