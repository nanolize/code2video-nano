"""Code-generated sign atlas: a hand-written stroke font, an invented glyph script,
pictograms and full-colour holographic ads. No font files are used."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 512
NLAYERS = 64

FONT = {
    'A': [[(0, 0), (0, 4), (2, 6), (4, 4), (4, 0)], [(0, 2.4), (4, 2.4)]],
    'B': [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(3, 3), (4, 2), (4, 1), (3, 0), (0, 0)]],
    'C': [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]],
    'D': [[(0, 0), (0, 6), (2.5, 6), (4, 4.5), (4, 1.5), (2.5, 0), (0, 0)]],
    'E': [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    'F': [[(4, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]],
    'G': [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 3), (2, 3)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'I': [[(2, 0), (2, 6)], [(1, 0), (3, 0)], [(1, 6), (3, 6)]],
    'J': [[(4, 6), (4, 1), (3, 0), (1, 0), (0, 1)]],
    'K': [[(0, 0), (0, 6)], [(4, 6), (0, 3), (4, 0)]],
    'L': [[(0, 6), (0, 0), (4, 0)]],
    'M': [[(0, 0), (0, 6), (2, 3), (4, 6), (4, 0)]],
    'N': [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    'O': [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)]],
    'P': [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]],
    'Q': [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)], [(2.5, 1.5), (4, 0)]],
    'R': [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    'S': [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    'T': [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    'U': [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)]],
    'V': [[(0, 6), (2, 0), (4, 6)]],
    'W': [[(0, 6), (1, 0), (2, 3.5), (3, 0), (4, 6)]],
    'X': [[(0, 0), (4, 6)], [(0, 6), (4, 0)]],
    'Y': [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]],
    'Z': [[(0, 6), (4, 6), (0, 0), (4, 0)]],
    '0': [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)], [(0.9, 1.3), (3.1, 4.7)]],
    '1': [[(1, 4.6), (2, 6), (2, 0)], [(1, 0), (3, 0)]],
    '2': [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (0, 0), (4, 0)]],
    '3': [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1.5, 3)], [(3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    '4': [[(3, 0), (3, 6), (0, 2), (4, 2)]],
    '5': [[(4, 6), (0, 6), (0, 3.5), (3, 3.5), (4, 2.5), (4, 1), (3, 0), (1, 0), (0, 1)]],
    '6': [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2.5), (3, 3.5), (0, 3.5)]],
    '7': [[(0, 6), (4, 6), (1.5, 0)]],
    '8': [[(1, 3), (0, 4), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3)]],
    '9': [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 3.5), (1, 2.5), (4, 2.5)]],
    '-': [[(0.5, 3), (3.5, 3)]],
    '/': [[(0.5, 0), (3.5, 6)]],
    '.': [[(1.8, 0), (2.2, 0)]],
    ' ': [],
}

WORDS = ['NEOVA', 'KUROI', 'HALO-9', 'ZENITH', 'OMNI', 'VANTA', 'LUMEN', 'RAMEN', 'HOTEL', 'ARCADE',
         'NOODLE', 'SYNTH', 'ORBIT', 'VOLT', 'PULSE', '24H', 'KARAOKE', 'DATA', 'TAXI', 'OPEN']


def stroke(d, pts, w, fill):
    pts = [(float(x), float(y)) for x, y in pts]
    if len(pts) == 1:
        pts = pts * 2
    d.line(pts, fill=fill, width=int(max(1, round(w))), joint='curve')
    r = w / 2.0
    for (x, y) in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def draw_text(d, text, x0, y0, cw, ch, w, fill, gap=0.28):
    """Draw text with the stroke font. (x0,y0) top-left; cw/ch glyph box size."""
    x = x0
    for chh in text:
        for pl in FONT.get(chh, []):
            stroke(d, [(x + px / 4.0 * cw, y0 + (1 - py / 6.0) * ch) for px, py in pl], w, fill)
        x += cw * (1 + gap)
    return x


def text_width(text, cw, gap=0.28):
    return len(text) * cw * (1 + gap) - cw * gap


def rand_glyph(rng):
    """Invented script: a few strokes on a 5x5 lattice."""
    st = []
    n = rng.randint(3, 6)
    used_h, used_v = set(), set()
    for _ in range(n):
        t = rng.randint(0, 7)
        if t <= 1:
            y = int(rng.choice([0, 2, 4])) if rng.rand() < 0.8 else int(rng.choice([1, 3]))
            a = int(rng.choice([0, 0, 1])); b = int(rng.choice([3, 4, 4]))
            if y in used_h:
                continue
            used_h.add(y); st.append([(a, y), (b, y)])
        elif t <= 3:
            x = int(rng.choice([0, 2, 4])) if rng.rand() < 0.8 else int(rng.choice([1, 3]))
            a = int(rng.choice([0, 0, 1])); b = int(rng.choice([3, 4, 4]))
            if x in used_v:
                continue
            used_v.add(x); st.append([(x, a), (x, b)])
        elif t == 4:
            x, y = rng.randint(0, 3), rng.randint(0, 3)
            st.append([(x, y), (x + 2, y), (x + 2, y + 2)] if rng.rand() < 0.5 else [(x, y + 2), (x, y), (x + 2, y)])
        elif t == 5:
            x, y = rng.randint(0, 3), rng.randint(0, 3)
            st.append([(x, y + 2), (x + 2, y)] if rng.rand() < 0.5 else [(x, y), (x + 2, y + 2)])
        else:
            x, y = rng.randint(1, 4), rng.randint(1, 4)
            st.append([(x - 0.5, y - 0.5), (x + 0.5, y - 0.5), (x + 0.5, y + 0.5), (x - 0.5, y + 0.5), (x - 0.5, y - 0.5)])
    if len(st) < 2:
        st += [[(0, 0), (4, 0)], [(2, 0), (2, 4)]]
    return st


def draw_glyph(d, g, x0, y0, sz, w, fill):
    for pl in g:
        stroke(d, [(x0 + px / 4.0 * sz, y0 + py / 4.0 * sz) for px, py in pl], w, fill)


def neonize(img):
    """Hot core + soft glow."""
    a = np.asarray(img, dtype=np.float32) / 255.0
    g1 = np.asarray(img.filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255.0
    g2 = np.asarray(img.filter(ImageFilter.GaussianBlur(18)), dtype=np.float32) / 255.0
    return np.clip(a * 0.85 + g1 * 0.55 + g2 * 0.5, 0, 1)


def poly(n, cx, cy, r, rot=0.0):
    return [(cx + r * np.cos(rot + i * 2 * np.pi / n), cy + r * np.sin(rot + i * 2 * np.pi / n)) for i in range(n + 1)]


def icon(k, W=512):
    im = Image.new('L', (W, W), 0)
    d = ImageDraw.Draw(im)
    w = 15
    c = W / 2
    f = 255
    if k == 0:      # eye
        t = np.linspace(0, np.pi, 30)
        up = [(60 + 392 * i / 29.0, c - 150 * np.sin(a)) for i, a in enumerate(t)]
        dn = [(60 + 392 * i / 29.0, c + 150 * np.sin(a)) for i, a in enumerate(t)]
        stroke(d, up, w, f); stroke(d, dn, w, f); stroke(d, poly(30, c, c, 78), w, f); stroke(d, poly(12, c, c, 18), w, f)
    elif k == 1:    # chevrons
        for i in range(3):
            y = 110 + i * 120
            stroke(d, [(110, y), (c, y + 110), (402, y)], w, f)
    elif k == 2:    # noodle bowl
        t = np.linspace(0, np.pi, 24)
        stroke(d, [(c + 190 * np.cos(a), 290 + 150 * np.sin(a)) for a in t] + [(c + 190, 290)], w, f)
        stroke(d, [(110, 452), (402, 452)], w, f)
        for i in range(3):
            x = 170 + i * 86
            stroke(d, [(x + 22 * np.sin(yy / 22.0), 240 - yy) for yy in range(0, 170, 8)], w * 0.7, f)
        stroke(d, [(300, 300), (470, 150)], w * 0.7, f); stroke(d, [(330, 300), (480, 190)], w * 0.7, f)
    elif k == 3:    # cocktail
        stroke(d, [(90, 90), (422, 90), (c, 290), (90, 90)], w, f)
        stroke(d, [(c, 290), (c, 440)], w, f); stroke(d, [(160, 440), (352, 440)], w, f)
        stroke(d, poly(14, 300, 150, 26), w * 0.7, f); stroke(d, [(300, 150), (380, 40)], w * 0.6, f)
    elif k == 4:    # bolt
        stroke(d, [(300, 40), (130, 280), (250, 280), (200, 472), (390, 220), (265, 220), (300, 40)], w, f)
    elif k == 5:    # heart
        t = np.linspace(0, 2 * np.pi, 60)
        stroke(d, [(c + 12.5 * 16 * np.sin(a) ** 3, 235 - 12.5 * (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a))) for a in t], w, f)
    elif k == 6:    # triangle in circle
        stroke(d, poly(48, c, c, 205), w, f); stroke(d, poly(3, c, c + 10, 150, -np.pi / 2), w, f); stroke(d, poly(10, c, c + 20, 22), w, f)
    elif k == 7:    # cat
        stroke(d, poly(40, c, 290, 160), w, f)
        stroke(d, [(118, 215), (120, 70), (220, 150)], w, f); stroke(d, [(394, 215), (392, 70), (292, 150)], w, f)
        stroke(d, [(180, 270), (215, 250), (250, 270)], w * 0.8, f); stroke(d, [(262, 270), (297, 250), (332, 270)], w * 0.8, f)
        stroke(d, [(236, 330), (256, 350), (276, 330)], w * 0.7, f)
        for s in (-1, 1):
            stroke(d, [(c + s * 60, 345), (c + s * 215, 320)], w * 0.5, f); stroke(d, [(c + s * 60, 365), (c + s * 215, 385)], w * 0.5, f)
    elif k == 8:    # note
        stroke(d, [(200, 380), (200, 100), (400, 60), (400, 340)], w, f)
        stroke(d, poly(20, 150, 385, 52), w, f); stroke(d, poly(20, 350, 345, 52), w, f); stroke(d, [(200, 160), (400, 120)], w, f)
    elif k == 9:    # signal arcs
        for i, r in enumerate((90, 170, 250)):
            t = np.linspace(-2.3, -0.84, 24)
            stroke(d, [(c + r * np.cos(a), 420 + r * np.sin(a)) for a in t], w, f)
        stroke(d, poly(12, c, 420, 20), w, f)
    elif k == 10:   # hexagons
        stroke(d, poly(6, c, c, 210, np.pi / 6), w, f); stroke(d, poly(6, c, c, 120, np.pi / 6), w, f); stroke(d, poly(6, c, c, 36, np.pi / 6), w, f)
    else:           # star
        pts = []
        for i in range(11):
            r = 215 if i % 2 == 0 else 92
            pts.append((c + r * np.cos(-np.pi / 2 + i * np.pi / 5), c + 14 + r * np.sin(-np.pi / 2 + i * np.pi / 5)))
        stroke(d, pts, w, f)
    return neonize(im)


def hsv(h, s, v):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


def ad(k, rng, glyphs):
    """Full colour ad, drawn at 512x768 then squeezed into the square layer."""
    W, H = 512, 768
    pal = [(0.92, 0.55), (0.52, 0.85), (0.08, 0.62), (0.75, 0.5), (0.33, 0.9), (0.0, 0.55), (0.6, 0.1), (0.14, 0.8)][k % 8]
    c1 = np.array(hsv(pal[0], 0.9, 0.42)); c2 = np.array(hsv(pal[1], 0.85, 0.10))
    hi = np.array(hsv(pal[1], 0.75, 1.0)); hot = np.array(hsv(pal[0], 0.55, 1.0))
    yy = np.linspace(0, 1, H)[:, None, None]
    xx = np.linspace(0, 1, W)[None, :, None]
    img = c1 * (1 - yy) ** 1.5 + c2 * yy ** 0.8 + 0.0 * xx
    layers = []       # (mask image, colour)

    def new():
        im = Image.new('L', (W, H), 0)
        return im, ImageDraw.Draw(im)
    kind = k % 5
    im, d = new()
    if kind == 0:     # retro sun with slits + horizon grid
        d.ellipse([96, 120, 416, 440], fill=255)
        for i in range(7):
            y = 300 + i * 22
            d.rectangle([80, y, 432, y + 4 + i * 2], fill=0)
        layers.append((im, hot * 1.1))
        im, d = new()
        for i in range(9):
            y = 470 + (i / 8.0) ** 2 * 150
            d.line([(0, y), (W, y)], fill=255, width=3)
        for i in range(-8, 9):
            d.line([(256 + i * 26, 470), (256 + i * 110, 625)], fill=255, width=3)
        layers.append((im, hi))
    elif kind == 1:   # giant glyph
        draw_glyph(d, glyphs[(k * 7) % len(glyphs)], 106, 110, 300, 34, 255)
        layers.append((im, hi * 1.1))
        im, d = new()
        stroke(d, poly(60, 256, 260, 215), 6, 255); stroke(d, poly(60, 256, 260, 236), 3, 255)
        layers.append((im, hot))
    elif kind == 2:   # product capsule + burst
        for i in range(24):
            a = i * np.pi / 12
            d.line([(256 + 110 * np.cos(a), 280 + 110 * np.sin(a)), (256 + 250 * np.cos(a), 280 + 250 * np.sin(a))], fill=255, width=5)
        layers.append((im, hot * 0.8))
        im, d = new()
        d.rounded_rectangle([196, 130, 316, 430], radius=58, fill=255)
        d.rectangle([196, 270, 316, 290], fill=0)
        layers.append((im, hi * 1.15))
    elif kind == 3:   # equaliser / data
        for i in range(14):
            h = 60 + 260 * abs(np.sin(i * 1.7 + k)) * (0.5 + 0.5 * rng.rand())
            d.rectangle([52 + i * 30, 450 - h, 52 + i * 30 + 20, 450], fill=255)
        layers.append((im, hi))
        im, d = new()
        pts = [(40 + i * 18, 190 + 70 * np.sin(i * 0.5 + k) + 30 * np.sin(i * 1.3)) for i in range(25)]
        stroke(d, pts, 7, 255)
        layers.append((im, hot * 1.2))
    else:             # big eye / target
        for r in (210, 150, 96):
            stroke(d, poly(60, 256, 280, r), 9, 255)
        d.ellipse([216, 240, 296, 320], fill=255)
        layers.append((im, hi))
        im, d = new()
        d.line([(20, 280), (492, 280)], fill=255, width=4); d.line([(256, 40), (256, 520)], fill=255, width=4)
        layers.append((im, hot))
    # headline
    im, d = new()
    word = WORDS[(k * 3 + 1) % len(WORDS)]
    cw = min(72.0, 400.0 / (len(word) * 1.28))
    tw = text_width(word, cw)
    draw_text(d, word, (W - tw) / 2, 560, cw, cw * 1.55, max(8, cw * 0.17), 255)
    layers.append((im, np.array([1.0, 1.0, 1.0])))
    # glyph strip + small print
    im, d = new()
    for i in range(6):
        draw_glyph(d, glyphs[(k * 5 + i) % len(glyphs)], 60 + i * 68, 696, 44, 6, 255)
    for i in range(3):
        d.rectangle([40, 30 + i * 14, 40 + 60 + (i * 53 + k * 31) % 160, 36 + i * 14], fill=255)
    for i in range(18):
        if (i * 7 + k) % 3:
            d.rectangle([330 + i * 9, 28, 334 + i * 9, 66], fill=255)
    layers.append((im, hi * 0.9))
    for m, col in layers:
        a = np.asarray(m, dtype=np.float32)[:, :, None] / 255.0
        g = np.asarray(m.filter(ImageFilter.GaussianBlur(9)), dtype=np.float32)[:, :, None] / 255.0
        img = img * (1 - a) + col * a + col * g * 0.35
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS)
    return np.asarray(out, dtype=np.float32) / 255.0


def build_atlas(seed=3):
    rng = np.random.RandomState(seed)
    glyphs = [rand_glyph(rng) for _ in range(48)]
    at = np.zeros((NLAYERS, S, S, 4), dtype=np.float32)
    # 0..19 words, drawn 3:1 then squeezed
    for i, wd in enumerate(WORDS):
        W, H = S * 3, S
        im = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(im)
        cw = min(250.0, (W - 150) / (len(wd) * 1.28 - 0.28))
        tw = text_width(wd, cw)
        ch = 300.0
        draw_text(d, wd, (W - tw) / 2, (H - ch) / 2, cw, ch, 34, 255)
        if i % 3 == 0:
            d.rounded_rectangle([22, 22, W - 22, H - 22], radius=60, outline=255, width=14)
        elif i % 3 == 1:
            d.line([(60, H - 44), (W - 60, H - 44)], fill=255, width=14)
        g = neonize(im)
        g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS), dtype=np.float32) / 255.0
        at[i, :, :, :3] = g[:, :, None]
    # 20..35 vertical invented-script signs, drawn 1:4 then squeezed (tile seamlessly in y)
    for i in range(16):
        W, H = S, S * 4
        im = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(im)
        n = 4
        for j in range(n):
            draw_glyph(d, glyphs[(i * 4 + j) % len(glyphs)], 96, 96 + j * 512, 320, 40, 255)
        if i % 2 == 0:
            d.line([(34, 0), (34, H)], fill=255, width=12); d.line([(W - 34, 0), (W - 34, H)], fill=255, width=12)
        g = neonize(im)
        g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS), dtype=np.float32) / 255.0
        at[20 + i, :, :, :3] = g[:, :, None]
    for i in range(12):
        at[36 + i, :, :, :3] = icon(i)[:, :, None]
    for i in range(16):
        at[48 + i, :, :, :3] = ad(i, rng, glyphs)
    at[..., 3] = 1.0
    return (np.clip(at, 0, 1) * 255).astype(np.uint8), glyphs


def title_image(glyphs, W=1920, H=1080):
    """Opening title, lower left. Returns float32 HxW (single channel)."""
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    x = 120
    draw_text(d, 'NEON RAIN', x, 835, 46, 74, 7, 255, gap=0.5)
    d.line([(x, 936), (x + 600, 936)], fill=200, width=2)
    for i in range(9):
        draw_glyph(d, glyphs[(i * 3 + 2) % len(glyphs)], x + i * 34, 954, 20, 2.4, 190)
    draw_text(d, 'SECTOR 07 / 23.41', x + 345, 956, 9.5, 17, 2, 170, gap=0.55)
    a = np.asarray(im, dtype=np.float32) / 255.0
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(7)), dtype=np.float32) / 255.0
    return np.clip(a + g * 0.6, 0, 1)


if __name__ == '__main__':
    import sys, time
    t = time.time()
    at, gl = build_atlas()
    print('atlas', at.shape, '%.1fs' % (time.time() - t))
    # contact sheet
    sheet = np.zeros((8 * 256, 8 * 256, 3), dtype=np.uint8)
    for i in range(64):
        im = Image.fromarray(at[i, :, :, :3]).resize((256, 256))
        sheet[(i // 8) * 256:(i // 8 + 1) * 256, (i % 8) * 256:(i % 8 + 1) * 256] = np.asarray(im)
    Image.fromarray(sheet).save(sys.argv[1] if len(sys.argv) > 1 else 'atlas.png')
    Image.fromarray((title_image(gl) * 255).astype(np.uint8)).save((sys.argv[1] if len(sys.argv) > 1 else 'atlas.png').replace('.png', '_title.png'))
