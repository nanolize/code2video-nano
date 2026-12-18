"""Check the finished film independently of the renderer."""
import json
import subprocess
from pathlib import Path
import numpy as np

movie = Path(__file__).parent / 'out' / 'final.mp4'
probe = json.loads(subprocess.check_output([
    'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', movie]))
video, audio = probe['streams']
assert float(probe['format']['duration']) == 12
assert (video['codec_name'], video['pix_fmt']) == ('h264', 'yuv420p')
assert (video['width'], video['height']) == (1280, 720)
assert video['avg_frame_rate'] == '24/1'
assert (audio['codec_name'], audio['sample_rate'], audio['channels']) == ('aac', '44100', 2)
assert float(video['duration']) == float(audio['duration']) == 12


def decode(*args):
    return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', movie, *args, '-'])


pixels = decode('-map', '0:v', '-vf', 'scale=320:180', '-pix_fmt', 'rgb24', '-f', 'rawvideo')
frames = np.frombuffer(pixels, dtype=np.uint8).reshape(-1, 180, 320, 3).astype(np.float32)
assert len(frames) == 288
for i, name in enumerate(['Harbor Approach', 'Deck & Cables', 'Drone Constellation']):
    act = frames[i*96:(i+1)*96]
    motion = np.abs(np.diff(act, axis=0)).mean(axis=(1, 2, 3))
    # Exclude the intentional final fade when checking for blank frames.
    visible = act[:-15] if i == 2 else act
    assert visible.std(axis=(1, 2, 3)).min() > 10
    assert motion.mean() > 1
    print(f'{name} — 96 frames, mean absolute frame change {motion.mean():.2f}')
for cut in (96, 192):
    assert np.abs(frames[cut] - frames[cut-1]).mean() > 20
fade = frames[-14:].mean(axis=(1, 2, 3))
assert np.all(np.diff(fade) <= 0) and fade[-1] < 1
sound = np.frombuffer(decode('-map', '0:a', '-f', 'f32le'), dtype='<f4').reshape(-1, 2)
assert np.sqrt((sound**2).mean(axis=0)).min() > .01
assert np.std(sound[:, 0]-sound[:, 1]) > .01
print('Verified 12 seconds of 720p24 H.264 and 44.1 kHz stereo AAC.')
