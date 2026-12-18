"""2D HUD layer drawn with instanced quads: solid / skewed bars, glyph-atlas text, rings."""
import os
import numpy as np
import moderngl
from PIL import Image, ImageDraw, ImageFont

VS = r'''
#version 330
uniform vec2 u_res;
in vec2 in_pos;
in vec4 i_rect; in vec4 i_uv; in vec4 i_col; in vec4 i_par;
out vec2 v_p; out vec2 v_uv; flat out vec4 v_col; flat out vec4 v_par; flat out vec2 v_wh;
void main(){
  vec2 c = in_pos*0.5+0.5;
  vec2 wh = i_rect.zw;
  vec2 lp = c*(wh + 2.0) - 1.0;
  float skew = i_par.y*step(i_par.x, 0.5);
  vec2 px = i_rect.xy + lp + vec2(skew*(wh.y - lp.y), 0.0);
  v_p = lp; v_wh = wh; v_col = i_col; v_par = i_par;
  v_uv = mix(i_uv.xy, i_uv.zw, (lp)/wh);
  gl_Position = vec4(px/u_res*2.0 - 1.0, 0.0, 1.0);
}
'''
FS = r'''
#version 330
uniform sampler2D t_atlas;
in vec2 v_p; in vec2 v_uv; flat in vec4 v_col; flat in vec4 v_par; flat in vec2 v_wh;
out vec4 o_col;
void main(){
  float mode = v_par.x;
  float a = 1.0;
  if(mode < 0.5){
    a = clamp(min(v_p.x, v_wh.x - v_p.x) + 0.5, 0.0, 1.0)*clamp(min(v_p.y, v_wh.y - v_p.y) + 0.5, 0.0, 1.0);
    float g = clamp(v_p.x/v_wh.x, 0.0, 1.0);
    if(v_par.z > 0.0) a *= mix(1.0, 1.0 - g, v_par.z);
    if(v_par.z < 0.0) a *= mix(1.0, g, -v_par.z);
    if(v_par.w > 0.0){ float gy = clamp(v_p.y/v_wh.y, 0.0, 1.0); a *= mix(1.0, 1.0 - gy, v_par.w); }
  } else if(mode < 1.5){
    if(v_p.x < 0.0 || v_p.y < 0.0 || v_p.x > v_wh.x || v_p.y > v_wh.y) discard;
    a = texture(t_atlas, v_uv).r;
  } else {
    vec2 q = v_p - v_wh*0.5;
    float d = length(q);
    float r = v_wh.x*0.5 - v_par.z*0.5 - 1.0;
    a = clamp(v_par.z*0.5 - abs(d - r) + 0.5, 0.0, 1.0);
    float ang = atan(q.x, -q.y)/6.2831853; ang = ang - floor(ang);
    a *= step(ang, v_par.w);
  }
  o_col = vec4(v_col.rgb, v_col.a*a);
}
'''


class HUD:
    def __init__(self, ctx, W, H, fontdir):
        self.ctx, self.W, self.H = ctx, W, H
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1], dtype='f4').tobytes())
        self.MAX = 6000
        self.buf = ctx.buffer(reserve=self.MAX * 64, dynamic=True)
        self.vao = ctx.vertex_array(self.prog, [(self.quad, '2f', 'in_pos'), (self.buf, '4f 4f 4f 4f/i', 'i_rect', 'i_uv', 'i_col', 'i_par')])
        self.AS = 2048
        self.atlas = np.zeros((self.AS, self.AS), np.uint8)
        self.tex = ctx.texture((self.AS, self.AS), 1, dtype='f1')
        self.tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.dirty = False
        self.shelf_x, self.shelf_y, self.shelf_h = 2, 2, 0
        self.glyphs = {}
        self.fonts = {}
        self.fontfiles = {'b': 'Rajdhani-Bold.ttf', 's': 'Rajdhani-SemiBold.ttf', 'm': 'Rajdhani-Medium.ttf', 'mono': 'ShareTechMono-Regular.ttf'}
        self.fontdir = fontdir
        self.rows = []
        self.alpha = 1.0

    def font(self, key, size):
        k = (key, size)
        if k not in self.fonts:
            path = os.path.join(self.fontdir, self.fontfiles[key])
            if not os.path.exists(path):
                path = os.path.join(self.fontdir, 'LiberationSans-Bold.ttf')
            self.fonts[k] = ImageFont.truetype(path, size)
        return self.fonts[k]

    def glyph(self, key, size, ch):
        k = (key, size, ch)
        g = self.glyphs.get(k)
        if g is not None:
            return g
        f = self.font(key, size)
        x0, y0, x1, y1 = f.getbbox(ch)
        w, h = max(1, x1 - x0) + 2, max(1, y1 - y0) + 2
        img = Image.new('L', (w, h), 0)
        ImageDraw.Draw(img).text((1 - x0, 1 - y0), ch, font=f, fill=255)
        if self.shelf_x + w + 2 > self.AS:
            self.shelf_x = 2
            self.shelf_y += self.shelf_h + 2
            self.shelf_h = 0
        ax, ay = self.shelf_x, self.shelf_y
        self.atlas[ay:ay + h, ax:ax + w] = np.asarray(img)
        self.shelf_x += w + 2
        self.shelf_h = max(self.shelf_h, h)
        self.dirty = True
        g = (ax / self.AS, ay / self.AS, (ax + w) / self.AS, (ay + h) / self.AS, w, h, x0 - 1, y0 - 1, f.getlength(ch))
        self.glyphs[k] = g
        return g

    # ---- primitives (pixel coords, y down). colours are 0..1 sRGB + alpha
    def rect(self, x, y, w, h, col, skew=0.0, grad=0.0, vgrad=0.0):
        if w <= 0 or h <= 0:
            return
        self.rows.append((x, y, w, h, 0, 0, 0, 0, col[0], col[1], col[2], col[3] * self.alpha, 0.0, skew, grad, vgrad))

    def ring(self, cx, cy, r, th, col, frac=1.0):
        self.rows.append((cx - r - 1, cy - r - 1, 2 * r + 2, 2 * r + 2, 0, 0, 0, 0, col[0], col[1], col[2], col[3] * self.alpha, 2.0, 0.0, th, frac))

    def measure(self, s, size, font='b', spacing=0.0, mono=False, scale=1.0):
        if scale != 1.0:
            return self.measure(s, size, font, spacing, mono) * scale
        w = 0.0
        dw = self.glyph(font, size, '0')[8] if mono else 0.0
        for ch in s:
            g = self.glyph(font, size, ch)
            w += (dw if (mono and ch.isdigit()) else g[8]) + spacing
        return w - spacing if s else 0.0

    def text(self, s, x, y, size, col, font='b', align='l', spacing=0.0, mono=False, shadow=0.0, scale=1.0):
        size = int(round(size))
        w = self.measure(s, size, font, spacing, mono) * scale
        if align == 'c':
            x -= w / 2
        elif align == 'r':
            x -= w
        if shadow > 0:
            self._text(s, x + 2, y + 2, size, (0, 0, 0, col[3] * shadow), font, spacing, mono, scale)
        self._text(s, x, y, size, col, font, spacing, mono, scale)
        return w

    def _text(self, s, x, y, size, col, font, spacing, mono, k=1.0):
        dw = self.glyph(font, size, '0')[8] if mono else 0.0
        a = col[3] * self.alpha
        for ch in s:
            g = self.glyph(font, size, ch)
            adv = dw if (mono and ch.isdigit()) else g[8]
            if ch != ' ':
                ox = (adv - g[8]) * 0.5
                if k == 1.0:
                    self.rows.append((round(x + g[6] + ox), round(y + g[7]), g[4], g[5], g[0], g[1], g[2], g[3], col[0], col[1], col[2], a, 1.0, 0, 0, 0))
                else:
                    self.rows.append((x + (g[6] + ox) * k, y + g[7] * k, g[4] * k, g[5] * k, g[0], g[1], g[2], g[3], col[0], col[1], col[2], a, 1.0, 0, 0, 0))
            x += (adv + spacing) * k

    def flush(self, fbo):
        if not self.rows:
            return
        if self.dirty:
            self.tex.write(self.atlas.tobytes())
            self.dirty = False
        arr = np.array(self.rows[:self.MAX], 'f4')
        self.rows = []
        self.buf.write(arr.tobytes())
        ctx = self.ctx
        fbo.use()
        ctx.viewport = (0, 0, self.W, self.H)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        self.tex.use(0)
        self.prog['t_atlas'].value = 0
        self.prog['u_res'].value = (self.W, self.H)
        self.vao.render(instances=len(arr))
        ctx.disable(moderngl.BLEND)
