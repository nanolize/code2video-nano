import subprocess as sp
from pathlib import Path
import json
import sys
import numpy as np

folder=Path(sys.argv[1])
hashes=[]
for name in ['silent.mp4','final.mp4']:
    f=folder/name
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',f]))
    v=streams['streams'][0]
    assert float(streams['format']['duration'])==24
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert (v['width'],v['height'])==(1920,1080)
    assert v['avg_frame_rate']==v['r_frame_rate']=='60/1'
    assert float(v['duration'])==24 and int(v['nb_read_frames'])==int(v['nb_frames'])==1440
    assert float(v['start_time'])==0
    assert len(streams['streams'])==(1 if name=='silent.mp4' else 2)
    hashes.append(sp.check_output(['ffmpeg','-v','error','-i',f,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-']).decode().strip())
    print(name, v['codec_name'],v['pix_fmt'],v['width'],v['height'],v['avg_frame_rate'],v['duration'],v['nb_read_frames'],hashes[-1])
assert hashes[0]==hashes[1]
a=streams['streams'][1]
assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','44100',2)
assert float(a['duration'])==24 and a['duration_ts']==1058400 and float(a['start_time'])==0
pcm=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',f,'-map','0:a:0','-f','f32le','-']),np.float32).reshape(-1,2)
assert pcm.shape==(1058400,2)
levels=20*np.log10([np.max(np.abs(pcm)),np.sqrt(np.mean(pcm**2))])
assert np.isfinite(levels).all() and levels[0]<0 and np.std(pcm[:,0]-pcm[:,1])>0
print('AAC stereo',a['sample_rate'],a['duration'],len(pcm),'samples/ch. Peak %.3f dBFS, RMS %.3f dBFS'%tuple(levels))
