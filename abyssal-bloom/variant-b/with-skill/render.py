import sys, moderngl, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.io import wavfile
from scipy.signal import butter, lfilter
W, H, FPS, DUR, SR = 1280, 720, 24, 12, 44100
N_FRAMES = int(round(DUR * FPS)); N_SAMPLES = int(round(DUR * SR)); TAU = 2 * np.pi

span = lambda d: np.arange(int(round(d * SR))) / SR
filt = lambda x, fc: lfilter(*butter(2, fc / (.5 * SR)), x)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(7); mix = np.zeros((2, N_SAMPLES)); out = 0; tt = span(DUR)
def put(x, t0, g=1, pan=.5):
    i = int(round(t0 * SR)); n = max(0, min(len(x), N_SAMPLES - i))
    mix[0, i:i+n] += x[:n] * g * (1 - pan); mix[1, i:i+n] += x[:n] * g * pan
def bus(a, b):  # crossfade the cues placed so far into the act window [a, b]
    global out
    out = out + mix * np.clip((tt - a) / .8 + .5, 0, 1) * np.clip((b - tt) / .8 + .5, 0, 1); mix[:] = 0
t = span(4.6)
for pan in (.15, .85): put(filt(rng.standard_normal(len(t)), 260) * (.6 + .4 * np.sin(TAU * .3 * t + 4 * pan)), 0, 3, pan)
for k, m in enumerate((50, 57, 62, 66, 69, 73, 76)):
    put(np.sin(TAU * hz(m) * t) * (.55 + .45 * np.sin(TAU * (2.5 + .9 * k) * t + k)), 0, .12, k / 6)
bus(.4, 4)
n = span(1.2)
for k in range(17):
    f = hz((74, 78, 81, 83, 86, 90, 93)[rng.integers(7)])
    x = (np.sin(TAU * f * n) + .35 * np.sin(TAU * 2.76 * f * n) * np.exp(-9 * n)) * np.exp(-4.5 * n) * np.minimum(n * 400, 1)
    put(x, 3.7 + k * .27, .22, .2 + .6 * (k % 2)); put(x, 3.9 + k * .27, .09, .8 - .6 * (k % 2))
n = span(2.3)
for t0, f0, f1, pan in ((4, 150, 240, .3), (6, 230, 140, .7)):
    ph = TAU * np.cumsum(f0 + (f1 - f0) * (.5 - .5 * np.cos(np.pi * n / 2.3)) + 3 * np.sin(TAU * 5 * n)) / SR
    put(sum(np.sin(h * ph) / h ** 2 for h in (1, 2, 3, 4)) * np.sin(np.pi * n / 2.3) ** 2, t0, .3, pan)
put(np.sin(TAU * hz(38) * t) + filt(rng.standard_normal(len(t)), 400) * 2, 3.5, .15)
bus(4, 8)
sw = 1 - np.exp(-1.2 * t)
for k, m in enumerate((26, 33, 38, 45, 50, 57, 62)):
    ph = TAU * hz(m) * t
    put((np.sin(ph) + .3 * np.sin(2 * ph) + .15 * np.sin(3 * ph)) * sw * (1 + .2 * np.sin(TAU * .5 * t + k)), 7.5, .14, .2 + .1 * k)
ph = TAU * np.cumsum(hz(55 - np.clip(t - 2, 0, 1))) / SR  # sus4 G3 resolving to F#3
put((np.sin(ph) + .3 * np.sin(2 * ph)) * sw, 7.5, .16); put(filt(rng.standard_normal(len(t)), 90) * sw, 7.5, 3)
bus(8, 11.6)
peak = float(np.abs(out).max())
assert np.isfinite(peak) and peak > 1e-3 and out.shape == (2, N_SAMPLES)
wavfile.write('build/audio.wav', SR, (out.T / peak * .88 * 32767).astype(np.int16))

ctx = moderngl.create_standalone_context(backend='egl')
fbo = ctx.simple_framebuffer((W, H)); fbo.use(); ctx.enable(moderngl.BLEND)
quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4'))
SRC = open('scene.frag').read()
def fsq(i):
    pr = ctx.program(vertex_shader='#version 330\nin vec2 p;void main(){gl_Position=vec4(p,0,1);}',
                     fragment_shader=f'#version 330\n#define SCENE {i}\n' + SRC)
    return pr, ctx.simple_vertex_array(pr, quad, 'p')
PASSES = [fsq(i) for i in (1, 2, 3)]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
im = Image.new('L', (W, 480)); dr = ImageDraw.Draw(im)
for i, (a, b) in enumerate((('SUNLIT CORAL CANYON', 'Act I  ·  Volumetric Descent'), ('JELLYFISH BLOOM', 'Act II  ·  Bioluminescent Drift'),
                            ('ABYSSAL CATHEDRAL', 'Act III  ·  Deep Reef Glow'))):
    y = 160 * i; dr.rectangle((70, y + 22, 77, y + 138), 255)
    dr.text((102, y + 14), a, 255, ImageFont.truetype(F % '-Bold', 60)); dr.text((104, y + 92), 'Abyssal Bloom  ·  ' + b, 255, ImageFont.truetype(F % '', 40))
ctx.texture((W, 480), 2, Image.merge('LA', (im, im.filter(ImageFilter.GaussianBlur(9)))).tobytes()).use()
for f in range(N_FRAMES):
    t = f / FPS
    for s, (pr, vao) in enumerate(PASSES):
        a = min(max((t - 4 * s) / .8 + .5, 0), 1) if s else 1
        if a > 0 and t < 4 * s + 4.4: pr['T'] = t; pr['A'] = a; vao.render(moderngl.TRIANGLE_STRIP)
    sys.stdout.buffer.write(fbo.read(components=3))
    if f % 180 == 0: print('frame', f, file=sys.stderr)
