"""Check decoded motion, image content, end fade and both streams."""
import json
import subprocess as sp
import numpy as np

path='out/final.mp4'
probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
v,a=probe['streams']
assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['r_frame_rate'],v['nb_frames'])==('h264',1280,720,'yuv420p','24/1','288')
assert (a['codec_name'],a['sample_rate'],a['channel_layout'])==('aac','44100','stereo')
assert all(float(info['duration'])==12.0 for info in (v,a,probe['format']))
print('288 frames, 1280x720, 24 fps, H.264 yuv420p, 12 seconds, AAC stereo at 44100 Hz')
def decode(*args):
    return sp.check_output(['ffmpeg','-loglevel','error','-xerror','-i',path,*args,'pipe:1'])
rgb=np.frombuffer(decode('-an','-vf','scale=320:180','-pix_fmt','rgb24','-f','rawvideo'),np.uint8)
rgb=rgb.reshape(288,180,320,3).astype('f4')
audio=np.frombuffer(decode('-vn','-f','f32le'),'<f4').reshape(-1,2)
assert len(audio)>=12*44100 and np.all(np.isfinite(audio))
assert np.std(audio[:,0]-audio[:,1])>.001
for k in range(3):
    # Skip transitions and the fade when comparing within each act.
    frames=rgb[96*k+9:96*k+80]
    diff=np.abs(np.diff(frames,axis=0)).mean((1,2,3))
    contrast=frames.std((1,2,3))
    rms=np.sqrt(np.mean(audio[44100*k*4:44100*(k+1)*4]**2))
    print(f'Act {k+1}   min contrast {contrast.min():.2f}   mean consecutive change {diff.mean():.2f}   audio {20*np.log10(rms):.1f} dBFS')
    assert diff.min()>.35 and contrast.min()>12 and rms>.006
    for j in range(k):
        assert np.abs(rgb[96*k+44]-rgb[96*j+44]).mean()>17
assert np.all(rgb[:274].std((1,2,3))>10)
fade=rgb[-14:].mean((1,2,3))
assert np.all(np.diff(fade)<0) and fade[-1]<.2
print('All acts are distinct and animated. Fade ends in black.')
