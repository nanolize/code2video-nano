#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/frames out
"${BLENDER:-blender}" -b --python-exit-code 1 -P scene.py
"${BLENDER:-blender}" -b build/scene.blend -s 1 -e 2520 -o //frames/frame_#### -a
"${PY:-python3}" -B audio.py
"${PY:-python3}" -B - <<'PY'
from timing import *
import subprocess as sp, hashlib, os, sys, json
out='out/.final.pending.mp4'
ff='ffmpeg -nostdin -y -v error -xerror '.split()
assert sorted(os.listdir('build/frames'))==[f'frame_{f:04d}.png' for f in range(1,N_FRAMES+1)]
reader=sp.Popen(ff+'-framerate 24 -start_number 1 -i build/frames/frame_%04d.png -pix_fmt rgb24 -f rawvideo -'.split(),stdout=sp.PIPE)
writer=sp.Popen(ff+('-f rawvideo -s 1920x1080 -pix_fmt rgb24 -r 24 -i - -i build/audio.wav -vf scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -c:v libx264 -preset fast -crf 15 -fps_mode passthrough -video_track_timescale 24000 -c:a aac -b:a 256k -ar 48000 -movflags +faststart '+out).split(),stdin=sp.PIPE)
seen=set();thumb=[];levels=[]
for f in range(1,N_FRAMES+1):
    b=reader.stdout.read(W*H*3)
    digest=hashlib.sha256(b).digest()
    assert len(b)==W*H*3 and digest not in seen,f
    seen.add(digest)
    x=np.frombuffer(b,np.uint8).reshape(H,W,3)
    y=x[:,:,0]*np.float32(.2126)+x[:,:,1]*np.float32(.7152)+x[:,:,2]*np.float32(.0722)
    levels.append(y.mean())
    assert 2.5<levels[-1]<253 and y.max()>3,f
    if f>=2501:
        g=(105-f/24)/.8
        b=np.rint(x*np.float32(g)).astype('u1').tobytes()
        y*=g
    thumb.append(y.reshape(54,20,96,20).mean((1,3)))
    writer.stdin.write(b)
    if f%180==0:print(f,'frames',file=sys.stderr)
writer.stdin.close()
assert reader.wait()==writer.wait()==0
print('Unique frames, luma',len(seen),min(levels),max(levels))
v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',out]))['streams']
assert v['width']==W and v['height']==H and v['nb_frames']=='2520' and v['r_frame_rate']==v['avg_frame_rate']=='24/1'
assert v['color_space']==v['color_transfer']==v['color_primaries']=='bt709' and v['color_range']=='tv' and v['pix_fmt']=='yuv420p'
assert a['channels']==2 and a['sample_rate']=='48000' and all(float(s['duration'])==DUR and float(s['start_time'])==0 for s in (v,a))
b=sp.check_output(ff+['-i',out]+ '-an -vf extractplanes=y,scale=96:54:flags=area:in_range=full:out_range=full,format=gray -f rawvideo -'.split())
y=np.frombuffer(b,'u1').reshape(N_FRAMES,54,96)
err=np.abs(np.clip((y.astype('f')-16)*255/219,0,255)-thumb).mean((1,2))
print('Maximum luma error',err.max(),'frame',err.argmax()+1)
assert err.max()<=3
a=np.frombuffer(sp.check_output(ff+['-i',out,'-vn','-f','f32le','-']),'<f').reshape(-1,2)[:N_SAMPLES]
print('AAC peak',np.max(abs(a)), 'RMS',10*np.log10(np.mean(a*a,0)))
assert len(a)==N_SAMPLES and np.isfinite(a).all() and np.max(abs(a))<1
for n in (9,21):assert (10*np.log10((a*a).reshape(n,-1,2).mean(1))).min()>-54
os.replace(out,'out/final.mp4')
PY
rm -r build
