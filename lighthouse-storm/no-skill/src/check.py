"""Self-check of the delivered film: container/stream facts, audio peak, every-frame scan for black,
repeated or outlier frames, and a contact sheet.   Usage: check.py out/final.mp4 work/qa"""
import sys, os, json, subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL

FFBIN = os.environ.get('FFMPEG_BIN', '')
FFMPEG, FFPROBE = os.path.join(FFBIN, 'ffmpeg'), os.path.join(FFBIN, 'ffprobe')


def main():
    path = sys.argv[1]; qa = sys.argv[2] if len(sys.argv) > 2 else 'work/qa'
    os.makedirs(qa, exist_ok=True)
    info = json.loads(subprocess.check_output([FFPROBE, '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path]))
    ok = True
    for s in info['streams']:
        if s['codec_type'] == 'video':
            print('video:', s['codec_name'], s['profile'], f"{s['width']}x{s['height']}", s['pix_fmt'], 'fps', s['r_frame_rate'],
                  'frames', s.get('nb_frames'), 'dur', s.get('duration'), 'color', s.get('color_space'), s.get('color_primaries'), s.get('color_transfer'), s.get('color_range'))
            ok &= s['codec_name'] == 'h264' and s['width'] == 1920 and s['height'] == 1080 and s['pix_fmt'] == 'yuv420p' and s['r_frame_rate'] in ('30/1', '60/1')
            vdur = float(s['duration']); nfr = int(s['nb_frames'])
        else:
            print('audio:', s['codec_name'], s['sample_rate'], 'Hz', s['channels'], 'ch', 'dur', s.get('duration'), 'bitrate', s.get('bit_rate'))
            ok &= s['codec_name'] == 'aac'
            adur = float(s['duration'])
    dur = float(info['format']['duration'])
    print(f"container duration {dur:.3f}s  size {int(info['format']['size']) / 1e6:.1f} MB  bitrate {int(info['format']['bit_rate']) / 1e6:.2f} Mb/s")
    print(f'video {vdur:.3f}s vs audio {adur:.3f}s  (diff {abs(vdur - adur) * 1000:.0f} ms)')
    ok &= 55.0 <= dur <= 75.0 and abs(vdur - adur) < 0.1
    # audio peak from the decoded AAC
    pcm = subprocess.check_output([FFMPEG, '-v', 'error', '-i', path, '-vn', '-f', 'f32le', '-ac', '2', '-'])
    a = np.frombuffer(pcm, np.float32).reshape(-1, 2)
    peak = 20 * np.log10(np.abs(a).max() + 1e-12)
    rms = 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-12)
    print(f'audio decoded peak {peak:.2f} dBFS  rms {rms:.2f} dBFS  silent-seconds {int(np.sum(np.abs(a).reshape(-1, 2)[: len(a) // 48000 * 48000].reshape(-1, 48000 * 2).max(1) < 1e-3))}')
    ok &= peak <= -1.0
    # per-second loudness profile
    sec = a[: len(a) // 48000 * 48000].reshape(-1, 48000 * 2)
    prof = 20 * np.log10(np.sqrt((sec ** 2).mean(1)) + 1e-9)
    print('rms per second (dB):', ' '.join(f'{x:.0f}' for x in prof))
    # every-frame scan on small grey frames
    w, h = 320, 180
    raw = subprocess.check_output([FFMPEG, '-v', 'error', '-i', path, '-vf', f'scale={w}:{h}', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    n = len(fr)
    mean = fr.mean((1, 2))
    ydif = np.abs(fr[1:] - fr[:-1]).mean((1, 2))
    print(f'frames decoded {n} (expected {TL.NFRAMES}); mean luma min {mean.min():.1f} max {mean.max():.1f}')
    ok &= n == TL.NFRAMES
    t = np.arange(n) / TL.FPS
    fade = np.array([TL.fade(x) for x in t])
    black = [int(i) for i in np.nonzero((mean < 4.0) & (fade > 0.25))[0]]
    print('black frames outside fades:', black)
    ok &= not black
    cuts = [int(round(a * TL.FPS)) for a, _ in TL.SHOTS[1:]]
    flash = np.zeros(n, bool)
    for ev in TL.LIGHTNING:
        i0 = int(ev['t'] * TL.FPS) - 2; flash[max(i0, 0): i0 + 30] = True
    dup, spike = [], []
    for i in range(1, n):
        lo, hi = max(0, i - 12), min(n - 1, i + 12)
        med = np.median(ydif[lo:hi])
        d = ydif[i - 1]
        if fade[i] > 0.3 and d < 0.25 * med and not (48.4 < t[i] < 49.3):     # the lamp-flare white-out cut is exempt
            dup.append((i, round(float(d), 2), round(float(med), 2)))
        if d > 3.0 * med + 1.0 and not flash[i] and all(abs(i - c) > 1 for c in cuts) and not (48.0 < t[i] < 49.8):
            spike.append((i, round(float(d), 2), round(float(med), 2)))
    print('possible repeated frames:', dup)
    print('unexplained difference spikes (not at cuts/lightning):', spike)
    ok &= not dup
    np.save(os.path.join(qa, 'ydif.npy'), ydif)
    # contact sheet (every 2 s)
    subprocess.check_call([FFMPEG, '-y', '-v', 'error', '-i', path, '-vf', 'fps=1/2,scale=384:216,tile=6x6', '-frames:v', '1', os.path.join(qa, 'contact.png')])
    print('contact sheet ->', os.path.join(qa, 'contact.png'))
    print('RESULT:', 'PASS' if ok else 'CHECK')


if __name__ == '__main__':
    main()
