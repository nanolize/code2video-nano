"""Procedural single-stroke title font.

Glyphs are defined as polylines/arcs on a unit cap-height grid and flattened to
line segments (pixel coordinates).  The segments are uploaded as uniforms and
rasterised to a coverage mask by a GLSL distance-field shader (title.glsl), so
the lower-third titles are generated and drawn entirely on the GPU.
"""
import math


def _arc(cx, cy, rx, ry, a0, a1, n=None):
    """Elliptic arc from angle a0 to a1 (degrees), as a polyline."""
    if n is None:
        n = max(4, int(abs(a1 - a0) / 15.0))
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def _glyphs():
    g = {}
    g['A'] = (0.74, [[(0, 0), (0.37, 1), (0.74, 0)], [(0.125, 0.34), (0.615, 0.34)]])
    g['B'] = (0.62, [[(0, 0), (0, 1)],
                     [(0, 1), (0.32, 1)] + _arc(0.32, 0.76, 0.24, 0.24, 90, -90) + [(0, 0.52)],
                     [(0.32, 0.52), (0.36, 0.52)] + _arc(0.36, 0.26, 0.26, 0.26, 90, -90) + [(0, 0)]])
    g['C'] = (0.74, [_arc(0.42, 0.5, 0.42, 0.5, 48, 312)])
    g['D'] = (0.68, [[(0, 0), (0, 1), (0.24, 1)] + _arc(0.24, 0.5, 0.44, 0.5, 90, -90) + [(0, 0)]])
    g['E'] = (0.54, [[(0.54, 1), (0, 1), (0, 0), (0.54, 0)], [(0, 0.52), (0.44, 0.52)]])
    g['F'] = (0.52, [[(0.52, 1), (0, 1), (0, 0)], [(0, 0.52), (0.42, 0.52)]])
    g['G'] = (0.80, [_arc(0.42, 0.5, 0.42, 0.5, 48, 345) + [(0.83, 0.46), (0.46, 0.46)]])
    g['H'] = (0.66, [[(0, 0), (0, 1)], [(0.66, 0), (0.66, 1)], [(0, 0.52), (0.66, 0.52)]])
    g['I'] = (0.0, [[(0, 0), (0, 1)]])
    g['J'] = (0.46, [[(0.46, 1), (0.46, 0.24)] + _arc(0.23, 0.24, 0.23, 0.24, 0, -180)])
    g['K'] = (0.62, [[(0, 0), (0, 1)], [(0.6, 1), (0, 0.4)], [(0.2, 0.6), (0.62, 0)]])
    g['L'] = (0.50, [[(0, 1), (0, 0), (0.5, 0)]])
    g['M'] = (0.84, [[(0, 0), (0, 1), (0.42, 0.18), (0.84, 1), (0.84, 0)]])
    g['N'] = (0.68, [[(0, 0), (0, 1), (0.68, 0), (0.68, 1)]])
    g['O'] = (0.84, [_arc(0.42, 0.5, 0.42, 0.5, 0, 360, 28)])
    g['P'] = (0.60, [[(0, 0), (0, 1), (0.33, 1)] + _arc(0.33, 0.73, 0.27, 0.27, 90, -90) + [(0, 0.46)]])
    g['Q'] = (0.84, [_arc(0.42, 0.5, 0.42, 0.5, 0, 360, 28), [(0.52, 0.24), (0.86, -0.06)]])
    g['R'] = (0.62, [[(0, 0), (0, 1), (0.33, 1)] + _arc(0.33, 0.73, 0.27, 0.27, 90, -90) + [(0, 0.46)],
                     [(0.3, 0.46), (0.62, 0)]])
    g['S'] = (0.58, [_arc(0.29, 0.745, 0.27, 0.255, 25, 270, 14) + _arc(0.29, 0.255, 0.29, 0.255, 90, -155, 14)[1:]])
    g['T'] = (0.70, [[(0, 1), (0.7, 1)], [(0.35, 1), (0.35, 0)]])
    g['U'] = (0.66, [[(0, 1), (0, 0.33)] + _arc(0.33, 0.33, 0.33, 0.33, 180, 360) + [(0.66, 1)]])
    g['V'] = (0.72, [[(0, 1), (0.36, 0), (0.72, 1)]])
    g['W'] = (0.96, [[(0, 1), (0.24, 0), (0.48, 0.82), (0.72, 0), (0.96, 1)]])
    g['X'] = (0.66, [[(0, 1), (0.66, 0)], [(0, 0), (0.66, 1)]])
    g['Y'] = (0.70, [[(0, 1), (0.35, 0.46), (0.7, 1)], [(0.35, 0.46), (0.35, 0)]])
    g['Z'] = (0.64, [[(0, 1), (0.64, 1), (0, 0), (0.64, 0)]])
    g['-'] = (0.40, [[(0.0, 0.48), (0.40, 0.48)]])
    g['.'] = (0.02, [[(0.0, 0.48), (0.02, 0.48)]])   # mid-dot separator
    return g


GLYPHS = _glyphs()


def layout(text, x, y, cap, tracking=0.32, space=0.55):
    """Return (segments[(x0,y0,x1,y1)], end_x) for `text` with baseline at (x, y) px."""
    segs = []
    cx = x
    for ch in text:
        if ch == ' ':
            cx += space * cap
            continue
        w, strokes = GLYPHS[ch]
        for poly in strokes:
            for (a, b) in zip(poly[:-1], poly[1:]):
                segs.append((cx + a[0] * cap, y + a[1] * cap, cx + b[0] * cap, y + b[1] * cap))
        cx += (w + tracking) * cap
    return segs, cx


# (main title, subtitle) per act -- baselines are in GL pixel coords (origin bottom-left)
TITLES = [
    ("SUNLIT CORAL CANYON", "ACT I  .  VOLUMETRIC DESCENT"),
    ("JELLYFISH BLOOM", "ACT II  .  BIOLUMINESCENT DRIFT"),
    ("ABYSSAL CATHEDRAL", "ACT III  .  DEEP REEF GLOW"),
]
MAIN = dict(x=72.0, y=118.0, cap=30.0, half_w=1.55, tracking=0.34)
SUB = dict(x=72.0, y=78.0, cap=12.0, half_w=0.80, tracking=0.48)
