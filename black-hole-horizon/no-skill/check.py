"""Validate packet identity, elementary formats, presentation lengths and decoded levels."""
import json
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path
import numpy as np

root=Path(sys.argv[1] if len(sys.argv)>1 else 'out')
digest=[]
for name in ['silent.mp4','final.mp4']:
    path=str(root/name)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',path]))
    tracks=info['streams']
    video=tracks[0]
    assert len(tracks)==(1 if name=='silent.mp4' else 2)
    assert (video['codec_name'],video['pix_fmt'],video['width'],video['height'])==('h264','yuv420p',1920,1080)
    assert Fraction(video['avg_frame_rate'])==Fraction(video['r_frame_rate'])==60
    assert int(video['nb_read_frames'])==int(video['nb_frames'])==1440
    assert Fraction(info['format']['duration'])==24
    assert all(Fraction(s['duration'])==24 and Fraction(s['start_time'])==0 for s in tracks)
    h=sp.check_output(['ffmpeg','-v','error','-i',path,'-map','0:v','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
    digest.append(h)
    print(name,'H.264 1920x1080 yuv420p 60 fps,',video['nb_read_frames'],'frames,',video['duration'],'s',h)
assert digest[0]==digest[1]
audio=tracks[1]
assert (audio['codec_name'],audio['channels'],audio['sample_rate'])==('aac',2,'44100')
length=Fraction(audio['time_base'])*int(audio['duration_ts'])*44100
assert length==1058400
# Measure the presentation interval. An AAC-LC packet may contain terminal padding.
pcm=sp.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-af','atrim=end_sample='+str(length),'-f','f32le','-'])
x=np.frombuffer(pcm,'<f4').astype(np.float64).reshape(-1,2)
assert x.shape==(length,2)
peak=np.max(abs(x))
rms=np.sqrt(np.mean(x*x))
assert 0.01<rms<peak<1 and np.mean((x[:,0]-x[:,1])**2)>1e-5
print(f"AAC stereo, {audio['sample_rate']} Hz, {audio['duration']} s, {length} samples/ch, peak {20*np.log10(peak):.3f} dBFS, RMS {20*np.log10(rms):.3f} dBFS")
