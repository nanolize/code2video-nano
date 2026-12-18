#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BLENDER=${BLENDER:-blender}
PY=${PY:-python3}
rm -rf build
mkdir -p out build/frames
"$BLENDER" -b --python-exit-code 1 -P scene.py
"$BLENDER" -b build/scene.blend -s 1 -e 1080 -o //frames/frame_#### -a
"$PY" audio.py
"$PY" -B - <<'PY'
import numpy as np,os,subprocess as sp,json,hashlib,io
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from audio import FPS,SR,DUR,FADE
N=round(DUR*FPS)
F='out/final.pending.mp4'
D=Path('build/frames')
paths=[D/f'frame_{i+1:04}.png' for i in range(N)]
assert sorted(D.glob('*.png'))==paths
sha=lambda buf:hashlib.sha256(buf).digest()
def frame(i):
 f=paths[i];data=f.read_bytes()
 assert data[24:29]==bytes([8,2,0,0,0]) and data.endswith(b'IEND\xaeB`\x82')
 Image.open(io.BytesIO(data)).verify()
 im=Image.open(io.BytesIO(data))
 assert im.size==(1920,1080) and im.mode=='RGB'
 raw=im.tobytes()
 Y=im.convert('L',(.2126,.7152,.0722,0))
 hist=np.array(Y.histogram())
 assert 2.5<hist@np.arange(256)/hist.sum()<253 and hist[:4].sum()<hist.sum()*.9999,i
 ref=np.array(Y.resize((256,144),Image.Resampling.BOX))
 if i>FADE*FPS:
  u=(N-1-i)/(N-1-FADE*FPS)
  im.point([round(x*u*u*(3-2*u)) for x in range(256)]*3).save(f,compress_level=2)
 return sha(data),sha(raw),ref
with ThreadPoolExecutor(10) as pool:files,images,ref=zip(*pool.map(frame,range(N)))
assert len(set(files))==len(set(images))==N
ref=np.float32(ref)
def audit(a):
 d=abs(np.diff(a,axis=0))
 md=d.mean((1,2));pulse=abs(np.diff(a,2,axis=0)).mean((1,2))
 tile=d.reshape(-1,9,16,16,16).mean((2,4)).max((1,2))
 assert not np.any(np.convolve((md<.035).astype(int),np.ones(4),'valid')>=4)
 print('motion',[(round(float(m.max()),2),int(m.argmax())+2) for m in (md,pulse,tile)],'lags',*[abs(a[k:]-a[:-k]).mean((1,2)).min() for k in [4,16]],flush=True)
 u=a[60::120];v=a[90::120]
 err=lambda x:abs(x).mean((1,2))
 print('pairs',err(u-v),'phases',err(np.diff(u,axis=0)),flush=True)
 assert u.mean((1,2)).min()>5 and u.std((1,2)).min()>8 and err(u-v).min()>1
 assert min(abs(u[j]-u[k]).mean() for j,k in [(0,2),(2,4),(0,4),(0,8),(4,8)])>8
audit(ref)
ff='ffmpeg -nostdin -loglevel error -xerror -y '.split()
sp.run(ff+f'-framerate 24 -start_number 1 -start_number_range 1 -i build/frames/frame_%04d.png -i build/audio.wav -vf scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset fast -crf 14 -fps_mode passthrough -video_track_timescale 60000 -c:a aac -b:a 320k -movflags +faststart {F}'.split(),check=True)
def probe(q):return json.loads(sp.check_output(['ffprobe','-v','error','-of','json',*q.split(),F]))
v,a=probe('-show_streams -count_frames')['streams']
assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['r_frame_rate'],int(v['nb_read_frames']),v['color_range'],v['color_transfer'],v['color_space'],v['color_primaries'])==('h264',1920,1080,'yuv420p','24/1',N,'tv','bt709','bt709','bt709')
assert float(a['duration'])==float(v['duration'])==DUR and (a['codec_name'],a['channels'],int(a['sample_rate']))==('aac',2,SR)
assert [p['pts'] for p in probe('-select_streams v -show_entries frame=pts')['frames']]==list(range(0,N*2500,2500))
def decode(args):return sp.check_output(ff+['-err_detect','explode','-i',F]+args.split()+['-'])
y=np.frombuffer(decode('-an -vf extractplanes=y,scale=256:144:flags=area -f rawvideo'),np.uint8).reshape(N,144,256)
y=(y.astype('f')-16)*255/219
audit(y)
u=np.clip((N-1-np.arange(N))/(N-1-FADE*FPS),0,1)
diff=abs(y-ref*(u*u*(3-2*u))[:,None,None]).mean((1,2))
print('max luma error',diff.max())
assert diff.max()<3 and y[-1].max()<2
x=np.frombuffer(decode('-vn -f f32le'),'<f4').reshape(-1,2)[:SR*DUR]
rms=10*np.log10((x.reshape(9,5*SR,2)**2).mean(1))
print('stereo RMS',rms,'peak',abs(x).max())
assert np.isfinite(x).all() and abs(x).max()<1 and rms.min()>-54 and np.std(x[:,0]-x[:,1])>.001
os.replace(F,'out/final.mp4')
PY
rm -rf build
