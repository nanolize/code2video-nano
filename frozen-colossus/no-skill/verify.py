"""Fail the render on a timing, mastering, codec or bitstream mismatch."""
import subprocess, json
import numpy as np

def output(*cmd):
    return subprocess.check_output(cmd)
def inspect(filename):
    content=json.loads(output('ffprobe','-v','error','-count_frames','-show_format','-show_streams','-of','json',filename))
    video,*rest=content['streams']
    assert video['codec_name']=='h264' and video['pix_fmt']=='yuv420p'
    assert (video['width'],video['height'])==(1920,1080)
    assert video['avg_frame_rate']==video['r_frame_rate']=='60/1'
    assert video['nb_read_frames']==video['nb_frames']=='1440'
    assert float(content['format']['duration'])==float(video['duration'])==24 and video['start_pts']==0
    vid_hash=output('ffmpeg','-v','error','-i',filename,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-').decode().strip()
    print(filename,video['codec_name'],video['pix_fmt'],'1920x1080p60',video['nb_read_frames'],'frames',video['duration'],'seconds',vid_hash)
    if filename.endswith('silent.mp4'):
        assert not rest
        print('No audio stream')
    else:
        audio,=rest
        assert (audio['codec_name'],audio['sample_rate'],audio['channel_layout'])==('aac','44100','stereo')
        assert audio['time_base']=='1/44100' and audio['start_pts']==0 and audio['duration_ts']==1058400
        assert float(audio['duration'])==24
        # Respect the track edit length. The final AAC access unit contains padding.
        pcm=output('ffmpeg','-v','error','-i',filename,'-map','0:a:0','-af','atrim=end_sample=1058400','-f','f32le','-')
        x=np.frombuffer(pcm,dtype='<f4').reshape((-1,2)).astype(float)
        assert x.shape==(1058400,2) and np.isfinite(x).all()
        peak=20*np.log10(np.max(abs(x)))
        rms=10*np.log10(np.mean(x*x))
        print('AAC stereo',audio['sample_rate'],'Hz',audio['duration'],'seconds',len(x),'samples/channel, peak %.3f dBFS, RMS %.3f dBFS'%(peak,rms))
        assert -30<rms<peak<0
    return vid_hash
assert inspect('out/final.mp4')==inspect('out/silent.mp4')
