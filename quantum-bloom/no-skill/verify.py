"""Verify stream durations, copy identity and actual decoded audio length."""
import hashlib
import json
import pathlib
import subprocess
import sys
import numpy as np

base = pathlib.Path(sys.argv[1])
def run(*argv):
    return subprocess.check_output(list(map(str,argv)))

def probe(path, audio):
    info = json.loads(run("ffprobe","-v","error","-count_frames","-show_streams",
                          "-show_format","-of","json",path))
    assert info['format']['duration']=='24.000000'
    streams = info['streams']
    assert len(streams)==1+audio
    video = next(s for s in streams if s['codec_type']=='video')
    for key, expected in dict(codec_name='h264',pix_fmt='yuv420p',width=1920,height=1080,
                     r_frame_rate='60/1',avg_frame_rate='60/1',nb_frames='1440',
                     nb_read_frames='1440',duration='24.000000',start_time='0.000000').items():
        assert video[key]==expected, (path,key,video[key],expected)
    print(path.name, video['codec_name'],video['pix_fmt'],video['width'],'x',video['height'],
          video['r_frame_rate'],'fps',video['nb_read_frames'],'frames',video['duration'],'s')
    if audio:
        a = next(s for s in streams if s['codec_type']=='audio')
        for key,expected in dict(codec_name='aac',sample_rate='44100',channels=2,
                      duration='24.000000',duration_ts=1058400,time_base='1/44100',
                      start_time='0.000000').items():
            assert a[key]==expected, (key,a[key],expected)
        raw = run('ffmpeg','-v','error','-xerror','-i',path,'-map','0:a:0','-f','f32le','-')
        y = np.frombuffer(raw,'<f4').astype(float).reshape(-1,2)
        assert len(y)==1058400 and np.isfinite(y).all()
        peak,rms=np.max(np.abs(y)),np.sqrt(np.mean(y*y))
        assert 0.01<rms<peak<1
        print(a['codec_name'],a['channel_layout'],a['sample_rate'],'Hz',a['duration'],'s',
              len(y),'decoded samples per channel',
              'peak %.3f dBFS, RMS %.3f dBFS'%(20*np.log10(peak),20*np.log10(rms)))
    else:
        print('No audio stream')
    return run('ffmpeg','-v','error','-i',path,'-map','0:v:0','-c:v','copy',
               '-f','hash','-hash','sha256','-').decode().strip()

x = probe(base/'silent.mp4',False)
y = probe(base/'final.mp4',True)
assert x==y, 'Video streams differ'
print('Identical video packet payloads',x)
