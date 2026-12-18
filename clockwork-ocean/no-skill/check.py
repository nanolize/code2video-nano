"""Validate the finished streams and the actual decoded stereo track."""
import subprocess
import json
import numpy as np
def command(*args):
    return subprocess.check_output(args)
def check(file, audio):
    meta=json.loads(command('ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',file))
    streams=meta['streams']
    assert len(streams)==1+audio and meta['format']['duration']=='24.000000'
    v=streams[0]
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert v['width']==1920 and v['height']==1080 and v['avg_frame_rate']==v['r_frame_rate']=='60/1'
    assert v['nb_read_frames']==v['nb_frames']=='1440'
    assert v['duration']=='24.000000' and v['start_pts']==0
    print(file, 'H.264 yuv420p 1920x1080 60 fps',v['nb_read_frames'],'frames',v['duration'],'s',flush=True)
    if audio:
        a=streams[1]
        assert a['codec_name']=='aac' and a['sample_rate']=='44100' and a['channels']==2
        assert a['channel_layout']=='stereo' and a['time_base']=='1/44100'
        assert a['start_pts']==0 and a['duration_ts']==1058400 and a['duration']=='24.000000'
        pcm=np.frombuffer(command('ffmpeg','-nostdin','-v','error','-i',file,'-map','0:a:0','-f','f32le','-'),dtype='<f4').reshape(-1,2)
        assert pcm.shape==(1058400,2)
        peak, rms=20*np.log10(np.max(abs(pcm))),10*np.log10(np.mean(pcm**2))
        print('AAC stereo 44100 Hz',a['duration'],'s',len(pcm),'samples per channel',flush=True)
        print('Decoded peak %.3f dBFS, RMS %.3f dBFS'%(peak,rms),flush=True)
        assert -35<rms<peak<0 and np.std(pcm[:,0]-pcm[:,1])>.001
    else:
        print('No audio',flush=True)
    return command('ffmpeg','-nostdin','-v','error','-i',file,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-')
a=check('out/final.mp4',True)
b=check('out/silent.mp4',False)
assert a==b
print('Identical video streams',a.decode().strip())
