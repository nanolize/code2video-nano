"""Decode the delivered MP4 to check shot boundaries, motion, fade and stereo mix."""
import json,subprocess as sp
import numpy as np
from PIL import Image
path='out/final.mp4'
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
v,a=info['streams']
assert (v['codec_name'],v['pix_fmt'],v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==('h264','yuv420p',1280,720,'24/1',216)
assert (a['codec_name'],int(a['sample_rate']),a['channels'])==('aac',44100,2)
assert all(float(stream['duration'])==9 for stream in [v,a,info['format']])
def decode(args):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',path]+args+['-'])
frames=np.frombuffer(decode(['-an','-vf','scale=320:180','-pix_fmt','rgb24','-f','rawvideo']),np.uint8).reshape(216,180,320,3)
luma=frames.mean(axis=3)
level=luma.mean(axis=(1,2))
variation=luma.std(axis=(1,2))
motion=np.mean(np.abs(np.diff(luma,axis=0)),axis=(1,2))
print('216 decoded frames, 1280 × 720, 24 fps, H.264 yuv420p, 9.000 s')
for i,j in [(0,72),(72,144),(144,204)]:
    print('Frames %d–%d   mean %.1f   min contrast %.1f   median delta %.2f'%(i+1,j,level[i:j].mean(),variation[i:j].min(),np.median(motion[i:j-1])))
    assert variation[i:j].min()>20 and motion[i:j-1].min()>.1
assert set(np.argsort(motion[:203])[-2:])=={71,143}
print('Cuts after frames 72 and 144, deltas',np.round(motion[[71,143]],2))
print('Fade luma',level[-12:].round(1))
assert all(np.diff(level[-12:])<0) and level[-1]<1
audio=np.frombuffer(decode(['-vn','-f','f32le']),'<f4').reshape(-1,2)
assert len(audio)>=44100*9 and np.abs(audio).max()<1 and np.std(audio[:,0]-audio[:,1])>.005
print('AAC 44.1 kHz stereo, RMS by channel',np.round(np.std(audio,axis=0),4),'peak',round(float(np.abs(audio).max()),3))
still=decode(['-an','-vf',r'select=eq(n\,21)+eq(n\,93)+eq(n\,201),scale=640:360,tile=3x1','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo'])
Image.frombytes('RGB',(1920,360),still).save('out/shots.jpg',quality=95,subsampling=0)
