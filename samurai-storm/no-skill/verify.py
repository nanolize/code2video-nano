"""Check delivered streams, including sample-accurate MP4 timeline and video payload."""
import hashlib,json,subprocess
import numpy as np
from fractions import Fraction
def capture(*args):
    return subprocess.check_output(list(args))
def check(file,with_audio):
    data=json.loads(capture('ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',file))
    assert len(data['streams'])==1+int(with_audio)
    v=data['streams'][0]
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert (v['width'],v['height'])==(1920,1080)
    assert Fraction(v['avg_frame_rate'])==60 and Fraction(v['r_frame_rate'])==60
    assert int(v['nb_read_frames'])==int(v['nb_frames'])==1440
    assert int(v['duration_ts'])*Fraction(v['time_base'])==24
    assert float(data['format']['duration'])==24
    print(file, v['codec_name'],v['pix_fmt'],v['width'],v['height'],v['avg_frame_rate'],'fps',v['nb_read_frames'],'frames',v['duration'],'s')
    if with_audio:
        a=data['streams'][1]
        assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='44100'
        assert int(a['duration_ts'])*Fraction(a['time_base'])==24
        assert float(a['start_time'])==float(v['start_time'])==0.
        print(a['codec_name'],a['sample_rate'],'Hz',a['channel_layout'],a['duration'],'s',a['duration_ts'],'ticks at',a['time_base'])
        # AAC access units are padded to 1024 samples. Respect the edit duration.
        pcm=capture('ffmpeg','-v','error','-i',file,'-map','0:a:0','-t',a['duration'],'-f','f32le','-')
        pcm=np.frombuffer(pcm,dtype='<f4').reshape(-1,2).astype(float)
        assert pcm.shape==(1058400,2)
        peak=np.max(np.abs(pcm))
        rms=np.sqrt(np.mean(pcm**2))
        assert 0<rms<peak<1 and not np.array_equal(pcm[:,0],pcm[:,1])
        print('AAC decoded on timeline',len(pcm),'samples/channel, peak %.3f dBFS, RMS %.3f dBFS'%(20*np.log10(peak),20*np.log10(rms)))
    else:
        print('No audio')
    return capture('ffmpeg','-v','error','-i',file,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-').decode().strip()
main=check('out/final.mp4',True)
silent=check('out/silent.mp4',False)
assert main==silent
print('Identical picture stream',main)
