"""Decode source negatives before any display fades. Only NumPy is required."""
from timing import *
from pathlib import Path
import os,sys,csv,json,struct,zlib,hashlib,subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor
try:
 from PIL import Image
except ImportError: Image=None
A=Path('out/audit');S=Path('out/frames');D=Path('out/assembly')
def run(cmd,**kw):
 return subprocess.run(cmd,check=True,**kw)
def write(name,content):
 (A/(name+'.json')).write_text(json.dumps(content,ensure_ascii=False,indent=2,default=lambda a:a.item()))
def table(name,rows):
 with (A/(name+'.csv')).open('w') as h:
  w=csv.DictWriter(h,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def file(f):return 'frame_%04d.png'%f
def png(p):
 d=p.read_bytes();assert d[:8]==b'\x89PNG\r\n\x1a\n',p
 k=8;count=0
 while k<len(d):
  n=struct.unpack_from('>I',d,k)[0];tag=d[k+4:k+8]
  assert k+12+n<=len(d) and zlib.crc32(memoryview(d)[k+4:k+8+n])==struct.unpack_from('>I',d,k+8+n)[0],p
  if k==8:assert tag==b'IHDR' and struct.unpack_from('>IIBB',d,k+8)==(1920,1080,8,2),p
  k+=12+n
  if tag==b'IDAT':count+=1
  if tag==b'IEND':break
 assert tag==b'IEND' and n==0 and k==len(d) and count,p
 return hashlib.sha256(d).hexdigest()
def get(p):
 if Image:
  with Image.open(p) as i:
   assert i.mode=='RGB' and i.size==(1920,1080)
   return np.array(i)
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','rawvideo','-pix_fmt','rgb24','-'])
 return np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
def save(p,im):
 if Image:Image.fromarray(im).save(p,compress_level=2)
 else:run(['ffmpeg','-v','error','-y','-f','rawvideo','-video_size','1920x1080','-pixel_format','rgb24','-i','-','-frames:v','1',str(p)],input=im.tobytes())
def luminosity(c):
 return np.float32(.2126)*c[:,:,0]+np.float32(.7152)*c[:,:,1]+np.float32(.0722)*c[:,:,2]
def thumbnail(y):return y.reshape(54,20,96,20).mean((1,3))
def half15(y,axis):
 q=y.swapaxes(axis,-1);v=q.reshape(*q.shape[:-1],-1,15)
 h=v[...,7]*.5
 return (np.stack((v[...,:7].sum(-1)+h,v[...,8:].sum(-1)+h),axis=-1).reshape(*v.shape[:-2],-1)/7.5).swapaxes(axis,-1)
def scan(record):
 f,rgb=record;p=S/file(f)
 checksum=png(p)
 if rgb is None:rgb=get(p)
 assert rgb.shape==(1080,1920,3)
 digest=hashlib.sha256(rgb).hexdigest()
 y=luminosity(rgb)
 Y=half15(half15(y,0),1)
 y8=y.astype('uint8');hist=np.bincount(y8.ravel(),minlength=256)
 pct=np.searchsorted(np.cumsum(hist),np.array([.01,.5,.99])*y.size)
 mean=float(y.mean());std=float(y.std())
 d=dict(frame=f,shot=shot(f),take=take(f),mean=mean,std=std,minimum=float(y.min()),maximum=float(y.max()),p1=pct[0],p50=pct[1],p99=pct[2],black=hist[:4].sum()/y.size,white=hist[252:].sum()/y.size,sha256=digest,png=checksum)
 assert 2.5<=mean<=253 and d['maximum']>3 and d['black']<.992 and d['white']<.992 and std>.16,(f,d)
 return d,Y,thumbnail(y)
def motion(a,y):
 v=(a+y)*.5;dx=(v[1:-1,2:]-v[1:-1,:-2])*.5;dy=(v[2:,1:-1]-v[:-2,1:-1])*.5
 dt=(a-y)[1:-1,1:-1]
 def patch(v):return v[:136,:248].reshape(17,8,31,8).mean((1,3))
 xx,xy,yy,xz,yz=map(patch,[dx*dx,dx*dy,dy*dy,dx*dt,dy*dt])
 det=xx*yy-xy*xy;use=det>np.maximum(.079*(xx+yy)**2,.23)
 if not use.any():return 0.,0.
 return tuple(float(np.median(q[use]/det[use])*3.75) for q in (xz*yy-yz*xy,yz*xx-xz*xy))
def compare(thumbs,frames):
 rows=[];cutslog=[];last=(0.,0.);hold=0
 for i,y in enumerate(thumbs):
  f=i+1;n=f-take(f);row=dict(frame=f,shot=shot(f),take=take(f),md=0.,md4=0.,md16=0.,peak_tile=0.,x=-1,y=-1,vx=0.,vy=0.,jerk=0.,pulse=0.,brightness=0.,flags='')
  if not n:
   if i:cutslog.append(dict(frame=f,difference=float(abs(y-thumbs[i-1]).mean())))
   hold=0
  else:
   a=thumbs[i-1];dist=abs(y-a)
   row['md']=float(dist.mean())
   for lag in (4,16):
    if n>=lag:row['md'+str(lag)]=float(abs(y-thumbs[i-lag]).mean())
   hold=hold+1 if row['md']<.035 else 0
   if hold>=4:row['flags']='slow '
   tiles=dist.reshape(9,16,16,16).mean((1,3));row['y'],row['x']=map(int,np.unravel_index(tiles.argmax(),tiles.shape));row['peak_tile']=float(tiles.max())
   vx,vy=motion(a,y)
   if n>=2:
    row['pulse']=float(abs(y-2*a+thumbs[i-2]).mean())
    row['jerk']=hypot(vx-last[0],vy-last[1])
   row['brightness']=abs(frames[i]['mean']-frames[i-1]['mean'])
   last=(vx,vy);row.update(vx=vx,vy=vy)
  rows.append(row)
 for i,d in enumerate(rows):
  group=[r for r in rows[max(0,i-12):i+13] if r['take']==d['take'] and r['frame']!=r['take']]
  for k,floor in [('md',2.4),('pulse',3.2),('peak_tile',39),('jerk',2.6),('brightness',2.85)]:
   a=np.array([r[k] for r in group]);med=np.median(a)
   if d[k]-med>max(7*np.median(abs(a-med)),floor):d['flags']+=k+' '
 table('temporal',rows);write('cuts',cutslog)
 flags=[d for d in rows if d['flags']];write('flags',flags)
 segments=[]
 for sec,start,end in [(f'ninth {j+1}',280*j+1,280*j+280) for j in range(9)]+[(f'shot {j+1}',u,v) for j,(u,v) in enumerate(shots)]:
  mid=(start+end+1)//2;pair=abs(thumbs[mid-1]-thumbs[mid+29]).mean()
  segments.append(dict(section=sec,start=start,end=end,center=mid,MAE30=float(pair),mean_delta=float(np.mean([a['md'] for a in rows[start-1:end]])),mean=float(np.mean([a['mean'] for a in frames[start-1:end]]))))
 write('segments',segments);return flags
def fadegain(f):
 u=sat((f/FPS-104.2)/.8)
 return .5+.5*cos(pi*u)
def inspect():
 A.mkdir(parents=True,exist_ok=True)
 from freeze import manifest
 freeze=json.loads((A/'freeze.json').read_text());assert manifest()==freeze['files']
 files=sorted(S.iterdir())
 assert [p.name for p in files]==[file(i) for i in range(1,LAST+1)],('wrong indices',len(files))
 assert all(p.stat().st_mtime>=freeze['time']-5 for p in files),'stale file'
 frames=[];seen={};thumbs=[];ref=[];dupes=[]
 if not Image:
  pipe=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-start_number','1','-i',str(S/'frame_%04d.png'),'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
 with ThreadPoolExecutor(10) as ex:
  for lo in range(1,2521,30):
   def records():
    for f in range(lo,lo+30):
     yield f,None if Image else np.frombuffer(pipe.stdout.read(6220800),np.uint8).reshape(1080,1920,3)
   for d,y,small in ex.map(scan,records()):
    key=d['sha256']
    if key in seen:dupes.append((seen[key],d['frame']))
    seen[key]=d['frame'];frames.append(d);thumbs.append(y);ref.append(small)
   if lo%300==1:print('Audited through',lo+29,flush=True)
 if not Image:assert pipe.wait()==0
 table('frames',frames)
 flags=compare(thumbs,frames)
 np.save(A/'thumbnails.npy',np.array(thumbs,dtype=np.float16))
 table('events',[dict(event=v,sample=frame_sample(f),**frames[f-1]) for f,v in cues.items()])
 means=[d['mean'] for d in frames]
 summary=dict(decoded=len(frames),unique=len(seen),duplicates=dupes,missing=[],flags=len(flags),luma=[min(means),max(means)],release=freeze['files']['scene.blend'],integrity='pass' if not dupes else 'fail')
 print(summary,flush=True);write('source_summary',summary)
 assert not dupes and len(seen)==LAST
 # No release fade before this point.
 D.mkdir(exist_ok=True)
 for i in range(1,2521):
  dst=D/file(i);src=S/file(i)
  if dst.exists():dst.unlink()
  if i<2501:os.link(src,dst)
  else:
   rgb=np.rint(get(src)*fadegain(i)).astype(np.uint8);save(dst,rgb)
   ref[i-1]=thumbnail(luminosity(rgb))
 assert len(list(D.glob('*.png')))==LAST
 np.save(A/'ref.npy',ref)
if __name__=='__main__':inspect()
