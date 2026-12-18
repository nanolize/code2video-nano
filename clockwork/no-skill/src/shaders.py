"""GLSL sources.  No local arrays and no ?: over calls (driver 535 quirks)."""

COMMON = """
uint pcg(uint v){ uint s = v*747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float u2f(uint n){ return float(n >> 8) * (1.0/16777216.0); }
"""

VS = """
#version 330
invariant gl_Position;
in vec3 in_pos; in vec3 in_nrm; in float in_obj; in vec3 in_f0; in vec2 in_rough; in vec4 in_fin; in float in_flag;
uniform sampler2D u_xf; uniform int u_K; uniform float u_time; uniform mat4 u_vp;
uniform vec4 u_hs;   // r0, r1, total angle, stud angle
out vec3 v_wp; out vec3 v_n; out vec3 v_op; out vec3 v_f0; out vec2 v_rough;
flat out vec4 v_fin; flat out float v_flag; flat out vec2 v_rot; flat out float v_alpha;
void main(){
  int o = int(in_obj + 0.5);
  float ft = u_time * float(u_K - 1);
  int s0 = int(floor(ft)); if (s0 > u_K - 2) s0 = u_K - 2; if (s0 < 0) s0 = 0;
  float f = ft - float(s0);
  vec4 r0 = mix(texelFetch(u_xf, ivec2(4*s0+0, o), 0), texelFetch(u_xf, ivec2(4*s0+4, o), 0), f);
  vec4 r1 = mix(texelFetch(u_xf, ivec2(4*s0+1, o), 0), texelFetch(u_xf, ivec2(4*s0+5, o), 0), f);
  vec4 r2 = mix(texelFetch(u_xf, ivec2(4*s0+2, o), 0), texelFetch(u_xf, ivec2(4*s0+6, o), 0), f);
  vec4 ex = mix(texelFetch(u_xf, ivec2(4*s0+3, o), 0), texelFetch(u_xf, ivec2(4*s0+7, o), 0), f);
  vec3 p = in_pos; vec3 n = in_nrm;
  if (in_fin.x > 8.5) {
    float th = ex.y;
    float Phi = u_hs.z - th;
    float u = in_pos.x;
    float beta = 1.5 * 0.5 * (u_hs.x + u_hs.y) * th / Phi;
    float r = u_hs.x + (u_hs.y - u_hs.x) * u + beta * 4.0 * u * (1.0 - u) + in_pos.y;
    float a = u_hs.w - Phi * (1.0 - u);
    vec2 d = vec2(cos(a), sin(a));
    p = vec3(r * d, in_pos.z);
    n = vec3(0.0, 0.0, 1.0);
    if (in_nrm.x > 0.5) n = vec3(d, 0.0);
    if (in_nrm.x > 1.5) n = vec3(-d, 0.0);
  }
  vec3 wp = vec3(dot(r0.xyz, p) + r0.w, dot(r1.xyz, p) + r1.w, dot(r2.xyz, p) + r2.w);
  v_n = vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
  v_wp = wp; v_op = p; v_f0 = in_f0; v_rough = in_rough; v_fin = in_fin; v_flag = in_flag;
  v_rot = normalize(vec2(r0.x, r1.x) + vec2(1e-6, 0.0));
  v_alpha = ex.x;
  gl_Position = u_vp * vec4(wp, 1.0);
}
"""

FS_DEPTH = """
#version 330
""" + COMMON + """
in vec3 v_wp; flat in float v_alpha; uniform uint u_seed;
void main(){
  if (v_alpha < 0.999) {
    uint h = pcg(uint(gl_FragCoord.x) + 4099u * uint(gl_FragCoord.y) + 7919u * u_seed);
    if (u2f(h) >= v_alpha) discard;
  }
}
"""

FS_CZ = """
#version 330
in vec3 v_wp; flat in float v_alpha; uniform vec3 u_eye; uniform vec3 u_fwd; out vec4 o_col;
void main(){
  if (v_alpha < 0.5) discard;
  o_col = vec4(dot(v_wp - u_eye, u_fwd), 0.0, 0.0, 1.0);
}
"""

# Fills the gaps between the discrete lens samples in strongly defocused areas: a disc
# filter whose radius is a fraction of the local circle of confusion.  Sharp pixels are
# left untouched and never leak into blurred neighbours (symmetric min() rule).
FS_DOF = """
#version 330
in vec2 v_uv; out vec4 o_col;
uniform sampler2D u_acc, u_cz; uniform vec4 u_lens;   // aperture * px per unit at focus, focus dist, k, r max
float fr(float z){ return min(u_lens.z * u_lens.x * abs(z - u_lens.y) / max(z, 1e-3), u_lens.w); }
void main(){
  ivec2 ip = ivec2(gl_FragCoord.xy);
  float rc = fr(texelFetch(u_cz, ip, 0).r);
  vec3 c0 = texelFetch(u_acc, ip, 0).rgb;
  if (rc < 0.75) { o_col = vec4(c0, 1.0); return; }
  int n = int(ceil(rc * 0.5));
  vec2 px = 1.0 / vec2(textureSize(u_acc, 0));
  vec3 s = vec3(0.0); float ws = 0.0;
  for (int j = -n; j < n; j++) for (int i = -n; i < n; i++) {
    vec2 o = vec2(float(2 * i) + 0.5, float(2 * j) + 0.5);
    float rt = fr(texelFetch(u_cz, ip + ivec2(2 * i, 2 * j), 0).r);
    float w = clamp(min(rt, rc) - length(o) + 1.0, 0.0, 1.0);
    s += w * texture(u_acc, (gl_FragCoord.xy + o) * px).rgb;
    ws += w;
  }
  o_col = vec4(s / max(ws, 1e-4), 1.0);
}
"""

FS = """
#version 330
""" + COMMON + """
in vec3 v_wp; in vec3 v_n; in vec3 v_op; in vec3 v_f0; in vec2 v_rough;
flat in vec4 v_fin; flat in float v_flag; flat in vec2 v_rot; flat in float v_alpha;
uniform vec3 u_eye; uniform uint u_seed; uniform uint u_pseed; uniform int u_si;
uniform vec3 l0p, l0u, l0v, l0n, l0c; uniform mat4 l0m; uniform sampler2DShadow s0;
uniform vec3 l1p, l1u, l1v, l1n, l1c; uniform mat4 l1m; uniform sampler2DShadow s1;
uniform vec3 l2p, l2u, l2v, l2n, l2c; uniform mat4 l2m; uniform sampler2DShadow s2;
uniform vec3 p0p, p0c, p1p, p1c;
uniform sampler2D u_dial; uniform float u_amb; uniform int u_dbg;
out vec4 o_col;
const float PI = 3.14159265;

float h21(vec2 p, float wrapx){
  ivec2 i = ivec2(floor(p));
  int ix = i.x; if (wrapx > 0.5) { int w = int(wrapx); ix = ix - w * int(floor(float(ix) / float(w))); }
  uint n = pcg(uint(ix + 65536) + pcg(uint(i.y + 65536)));
  return u2f(n);
}
float vnoise(vec2 p, float wrapx){
  vec2 i = floor(p); vec2 f = fract(p); f = f*f*(3.0-2.0*f);
  float a = h21(i, wrapx), b = h21(i + vec2(1.0, 0.0), wrapx), c = h21(i + vec2(0.0, 1.0), wrapx), d = h21(i + vec2(1.0, 1.0), wrapx);
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float shadow(sampler2DShadow s, mat4 m, vec3 p){
  vec4 c = m * vec4(p, 1.0);
  vec3 q = c.xyz / c.w * 0.5 + 0.5;
  if (q.x <= 0.001 || q.x >= 0.999 || q.y <= 0.001 || q.y >= 0.999) return 1.0;
  return texture(s, vec3(q.xy, q.z - 0.00035));
}
// radiance of a rectangular softbox seen from P along L (0 if missed); returns coverage in .a
vec4 softbox(vec3 P, vec3 L, vec3 lp, vec3 lu, vec3 lv, vec3 ln, vec3 lc){
  float dn = dot(L, ln);
  if (dn > -1e-4) return vec4(0.0);
  float t = dot(lp - P, ln) / dn;
  if (t <= 0.0) return vec4(0.0);
  vec3 hp = P + t * L - lp;
  float a = dot(hp, lu) / dot(lu, lu), b = dot(hp, lv) / dot(lv, lv);
  float m = max(abs(a), abs(b));
  float e = 1.0 - smoothstep(0.70, 1.0, m);
  float core = 0.55 + 0.45 * exp(-2.2 * (a*a + b*b));
  return vec4(lc * (e * core), e);
}
vec3 ambient(vec3 L){
  float z = L.z;
  vec3 zen = vec3(0.105, 0.115, 0.14);
  vec3 hor = vec3(0.060, 0.047, 0.034);
  vec3 c = mix(hor, zen, smoothstep(-0.05, 0.85, z));
  c *= 0.75 + 0.5 * (0.5 + 0.5 * dot(normalize(L.xy + vec2(1e-5)), vec2(-0.6, 0.8)));
  c = mix(vec3(0.012, 0.010, 0.009), c, smoothstep(-0.25, 0.05, z));
  return c;
}
vec3 env(vec3 P, vec3 L, vec3 sh, float ao){
  vec4 a = softbox(P, L, l0p, l0u, l0v, l0n, l0c);
  vec4 b = softbox(P, L, l1p, l1u, l1v, l1n, l1c);
  vec4 c = softbox(P, L, l2p, l2u, l2v, l2n, l2c);
  float cov = clamp(a.a + b.a + c.a, 0.0, 1.0);
  return a.rgb * sh.x + b.rgb * sh.y + c.rgb * sh.z + ambient(L) * (1.0 - cov) * ao * u_amb;
}
float lam(vec3 w, vec3 T, vec3 B, vec3 N, float at, float ab){
  float nz = max(abs(dot(w, N)), 1e-4);
  float x = dot(w, T) * at, y = dot(w, B) * ab;
  return 0.5 * (sqrt(1.0 + (x*x + y*y) / (nz*nz)) - 1.0);
}
vec3 fres(vec3 f0, float c){ float m = 1.0 - clamp(c, 0.0, 1.0); float m2 = m*m; return f0 + (vec3(1.0) - f0) * (m2*m2*m); }
// one importance sample of an anisotropic GGX lobe against the environment
vec3 lobe(vec3 P, vec3 V, vec3 N, vec3 T, vec3 B, float at, float ab, vec3 f0, vec2 u, vec3 sh, float ao){
  float r = sqrt(u.y / max(1.0 - u.y, 1e-4));
  float ph = 2.0 * PI * u.x;
  vec3 H = normalize(T * (at * r * cos(ph)) + B * (ab * r * sin(ph)) + N);
  float vh = dot(V, H);
  if (vh <= 0.0) return vec3(0.0);
  vec3 L = 2.0 * vh * H - V;
  float nl = dot(N, L);
  if (nl <= 0.0) return vec3(0.0);
  float nv = max(dot(N, V), 0.03), nh = max(dot(N, H), 1e-3);
  float G = 1.0 / (1.0 + lam(V, T, B, N, at, ab) + lam(L, T, B, N, at, ab));
  float w = min(G * vh / (nv * nh), 4.0);
  return env(P, L, sh, ao) * fres(f0, vh) * w;
}
vec3 pin(vec3 P, vec3 V, vec3 N, vec3 T, vec3 B, float at, float ab, vec3 f0, vec3 pp, vec3 pc){
  vec3 Lv = pp - P; float d2 = dot(Lv, Lv); vec3 L = Lv / sqrt(d2);
  float nl = dot(N, L); if (nl <= 0.0) return vec3(0.0);
  vec3 H = normalize(V + L);
  at = max(at, 0.07); ab = max(ab, 0.07);
  float x = dot(H, T) / at, y = dot(H, B) / ab, z = dot(H, N);
  float q = x*x + y*y + z*z;
  float D = 1.0 / (PI * at * ab * q * q);
  float nv = max(dot(N, V), 0.03);
  float G = 1.0 / (1.0 + lam(V, T, B, N, at, ab) + lam(L, T, B, N, at, ab));
  return pc * fres(f0, dot(V, H)) * (min(D, 60.0) * G / (4.0 * nv) * 10000.0 / d2);
}
void main(){
  uint pix = uint(gl_FragCoord.x) + 4099u * uint(gl_FragCoord.y);
  if (v_alpha < 0.999) {
    uint h = pcg(pix + 7919u * u_seed);
    if (u2f(h) >= v_alpha) discard;
  }
  uint st = pcg(pix ^ pcg(u_pseed));
  vec2 pr = vec2(u2f(st), u2f(pcg(st + 1u)));
  vec2 pr2 = vec2(u2f(pcg(st + 2u)), u2f(pcg(st + 3u)));
  float fi = float(u_si);
  // lobe samples: one low-discrepancy sequence shared by all pixels, dithered per pixel
  vec2 u1 = fract(pr * 0.22 + fi * vec2(0.7548776662, 0.5698402910));
  vec2 u2 = fract(pr2 * 0.22 + vec2(0.37, 0.71) + fi * vec2(0.5698402910, 0.7548776662));

  vec3 N = normalize(v_n);
  vec3 V = normalize(u_eye - v_wp);
  if (dot(N, V) < 0.0) N = normalize(N - 1.02 * dot(N, V) * V);
  float at = v_rough.x, ab = v_rough.y;
  vec3 f0 = v_f0;
  int ft = int(v_fin.x + 0.5);
  vec2 q = v_op.xy - v_fin.yz;
  vec2 To = vec2(1.0, 0.0);
  float tilt = 0.0; float tiltT = 0.0;
  float dark = 1.0;
  if (ft == 1) {                       // circular graining
    float r = length(q); vec2 d = q / max(r, 1e-4); To = vec2(-d.y, d.x);
    float s = vnoise(vec2(r * 85.0, 2.5 * d.x + 3.0), 0.0) * 0.6 + vnoise(vec2(r * 210.0, 2.5 * d.y + 9.0), 0.0) * 0.4;
    tilt = (s - 0.5) * 0.16;
  } else if (ft == 2) {                // straight graining
    vec2 d = vec2(cos(v_fin.w), sin(v_fin.w)); To = d;
    float ac = dot(q, vec2(-d.y, d.x)), al = dot(q, d);
    float s = vnoise(vec2(ac * 85.0, al * 1.3), 0.0) * 0.6 + vnoise(vec2(ac * 210.0, al * 2.1 + 5.0), 0.0) * 0.4;
    tilt = (s - 0.5) * 0.16;
  } else if (ft == 3) {                // Geneva stripes (cotes de Geneve)
    vec2 d = vec2(cos(v_fin.w), sin(v_fin.w)); vec2 pp = vec2(-d.y, d.x);
    float W = 1.35;
    float ac = dot(v_op.xy, pp) / W; float cell = fract(ac) - 0.5;
    float x = cell * W; float rho = 0.80 * W;
    float ang = asin(clamp(x / rho, -1.0, 1.0));
    To = cos(ang) * pp - sin(ang) * d;
    float sarc = dot(v_op.xy, d) - sqrt(max(rho*rho - x*x, 0.0));
    float s = vnoise(vec2(sarc * 70.0, x * 1.5 + floor(ac) * 17.0), 0.0) * 0.6 + vnoise(vec2(sarc * 170.0, x * 2.0 + floor(ac) * 5.0), 0.0) * 0.4;
    tilt = (s - 0.5) * 0.14;
    tiltT = cell * 0.10;
    dark = 1.0 - 0.35 * smoothstep(0.44, 0.5, abs(cell));
  } else if (ft == 4) {                // perlage
    float S = 0.72;
    vec2 g = v_op.xy / S; vec2 gi = floor(g + 0.5);
    vec2 best = gi; float bd = 1e9; float bh = -1.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 c = gi + vec2(float(i), float(j));
      float hh = h21(c, 0.0);
      float dd = length(g - c);
      if (dd < 0.78 && hh > bh) { bh = hh; best = c; bd = dd; }
    }
    vec2 dv = (g - best) * S; float r = length(dv); vec2 d = dv / max(r, 1e-4); To = vec2(-d.y, d.x);
    float s = vnoise(vec2(r * 95.0, bh * 40.0), 0.0);
    tilt = (s - 0.5) * 0.14 + 0.03;
    dark = 1.0 - 0.3 * smoothstep(0.66, 0.78, bd);
  } else if (ft == 5 || ft == 7) {     // radial sunray
    float r = length(q); vec2 d = q / max(r, 1e-4); To = d;
    float th = atan(q.y, q.x) / (2.0 * PI) + 0.5;
    float s = vnoise(vec2(th * 1800.0, r * 0.4), 1800.0) * 0.6 + vnoise(vec2(th * 5200.0, r * 0.7), 5200.0) * 0.4;
    tilt = (s - 0.5) * 0.14;
  }
  vec3 T = vec3(v_rot.x * To.x - v_rot.y * To.y, v_rot.y * To.x + v_rot.x * To.y, 0.0);
  if (ft >= 8 || ft == 0) {
    vec3 c = cross(N, vec3(0.0, 0.0, 1.0));
    if (dot(c, c) < 1e-4) c = vec3(1.0, 0.0, 0.0);
    T = normalize(c);
    if (ft >= 8) { float s = vnoise(vec2(v_wp.z * 80.0, dot(v_wp.xy, T.xy) * 1.5), 0.0); tilt = (s - 0.5) * 0.12; }
  }
  T = normalize(T - N * dot(T, N));
  vec3 B = cross(N, T);
  N = normalize(N + B * tilt + T * tiltT);
  T = normalize(T - N * dot(T, N)); B = cross(N, T);

  vec3 P = v_wp + N * 0.012;
  vec3 sh = vec3(shadow(s0, l0m, P), shadow(s1, l1m, P), shadow(s2, l2m, P));
  float ao = 0.30 + 0.70 * (0.45 * sh.x + 0.35 * sh.y + 0.20 * sh.z);
  vec3 col = vec3(0.0);
  int flag = int(v_flag + 0.5);
  if (flag == 1) {                     // ruby: clear red stone over its polished seat
    vec3 tint = v_f0;
    float nv = max(dot(N, V), 0.0);
    float Fr = fres(vec3(0.08), nv).x;
    col += lobe(v_wp, V, N, T, B, 0.03, 0.03, vec3(0.08), u1, sh, ao);
    col += pin(v_wp, V, N, T, B, 0.05, 0.05, vec3(0.08), p0p, p0c) * sh.x;
    col += pin(v_wp, V, N, T, B, 0.05, 0.05, vec3(0.08), p1p, p1c) * sh.z;
    vec2 ur = fract(pr2 + fi * vec2(0.5698402910, 0.7548776662));
    vec3 inner = lobe(v_wp, V, N, T, B, 0.17, 0.17, vec3(1.0), ur, sh, 1.0);
    vec3 Nb = normalize(N + vec3(0.0, 0.0, 0.8));
    vec3 diff = lobe(v_wp, V, Nb, T, cross(Nb, T), 0.6, 0.6, vec3(1.0), ur.yx, sh, 1.0);
    // longer light path at grazing view -> deeper, darker red; faces towards the lens glow
    vec3 deep = pow(tint, vec3(1.0 + 0.9 * (1.0 - nv)));
    col += deep * (inner * 0.95 + diff * (0.16 + 0.20 * nv) + 0.012) * (1.0 - Fr);
    col += vec3(1.0, 0.20, 0.28) * pow(1.0 - nv, 4.0) * 0.30 * diff;
  } else {
    col += lobe(v_wp, V, N, T, B, at, ab, f0, u1, sh, ao) * dark;
    col += pin(v_wp, V, N, T, B, at, ab, f0, p0p, p0c) * sh.x * dark;
    col += pin(v_wp, V, N, T, B, at, ab, f0, p1p, p1c) * sh.z * dark;
    if (flag == 3) {                   // lacquered dial: clear coat + printed layer
      col += lobe(v_wp, V, normalize(v_n), T, B, 0.03, 0.03, vec3(0.045), u2, sh, ao);
      float m = texture(u_dial, v_op.xy / 32.0 + 0.5).r * step(7.2, v_op.z);
      vec3 Nn = normalize(v_n);
      vec3 E = ambient(Nn) * 2.5 + (l0c * max(dot(Nn, normalize(l0p - v_wp)), 0.0) * sh.x * 0.035
             + l1c * max(dot(Nn, normalize(l1p - v_wp)), 0.0) * sh.y * 0.09 + l2c * max(dot(Nn, normalize(l2p - v_wp)), 0.0) * sh.z * 0.03);
      col = mix(col, vec3(0.93, 0.86, 0.74) * E, m * 0.96);
    }
  }
  if (u_dbg == 1) col = N * 0.5 + 0.5;
  if (u_dbg == 2) col = T * 0.5 + 0.5;
  if (u_dbg == 3) col = sh;
  if (u_dbg == 4) col = f0;
  if (u_dbg == 5) col = vec3(at, ab, v_fin.x / 9.0);
  if (u_dbg == 6) col = lobe(v_wp, V, N, T, B, at, ab, vec3(1.0), u1, vec3(1.0), 1.0);
  if (u_dbg == 8) col = vec3(v_rot * 0.5 + 0.5, 0.0);
  if (u_dbg == 9) col = vec3(To * 0.5 + 0.5, tilt * 3.0 + 0.5);
  if (u_dbg == 10) col = vec3(u1, 0.0);
  if (u_dbg == 7) col = vec3(isnan(col.x) ? 1.0 : 0.0, isinf(col.x) ? 1.0 : 0.0, 0.2);
  o_col = vec4(col, 1.0);
}
"""

VS_QUAD = """
#version 330
in vec2 in_p; out vec2 v_uv;
void main(){ v_uv = in_p * 0.5 + 0.5; gl_Position = vec4(in_p, 1.0, 1.0); }
"""

FS_BG = """
#version 330
in vec2 v_uv; out vec4 o_col; uniform vec3 u_bg;
void main(){ float d = length(v_uv - vec2(0.5, 0.45)); o_col = vec4(u_bg * (1.0 - 0.6 * smoothstep(0.1, 0.8, d)), 1.0); }
"""

FS_DOWN = """
#version 330
in vec2 v_uv; out vec4 o_col; uniform sampler2D u_tex; uniform vec2 u_px; uniform float u_scale; uniform float u_clamp;
void main(){
  vec3 c = vec3(0.0);
  c += texture(u_tex, v_uv + u_px * vec2(-1.0, -1.0)).rgb;
  c += texture(u_tex, v_uv + u_px * vec2( 1.0, -1.0)).rgb;
  c += texture(u_tex, v_uv + u_px * vec2(-1.0,  1.0)).rgb;
  c += texture(u_tex, v_uv + u_px * vec2( 1.0,  1.0)).rgb;
  c = c * 0.25 * u_scale;
  if (u_clamp > 0.0) c = min(c, vec3(u_clamp));
  o_col = vec4(c, 1.0);
}
"""

FS_BLUR = """
#version 330
in vec2 v_uv; out vec4 o_col; uniform sampler2D u_tex; uniform vec2 u_dir;
void main(){
  vec3 c = texture(u_tex, v_uv).rgb * 0.227027;
  c += (texture(u_tex, v_uv + u_dir * 1.3846).rgb + texture(u_tex, v_uv - u_dir * 1.3846).rgb) * 0.316216;
  c += (texture(u_tex, v_uv + u_dir * 3.2308).rgb + texture(u_tex, v_uv - u_dir * 3.2308).rgb) * 0.070270;
  o_col = vec4(c, 1.0);
}
"""

FS_POST = """
#version 330
""" + COMMON + """
in vec2 v_uv; out vec4 o_col;
uniform sampler2D u_acc, u_b1, u_b2, u_b3, u_b4;
uniform float u_scale, u_expo, u_fade, u_bloom; uniform uint u_frame;
vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
void main(){
  vec3 c = texture(u_acc, v_uv).rgb * u_scale;
  vec3 bl = texture(u_b1, v_uv).rgb * 0.34 + texture(u_b2, v_uv).rgb * 0.28 + texture(u_b3, v_uv).rgb * 0.22 + texture(u_b4, v_uv).rgb * 0.16;
  c = mix(c, bl, u_bloom);
  vec2 d = v_uv - 0.5; d.x *= 1.25;
  float vig = 1.0 - 0.55 * smoothstep(0.25, 0.95, length(d) * 1.25);
  c *= vig * u_expo;
  // gentle grade: cool shadows, warm highlights
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(c, c * vec3(0.90, 0.98, 1.12), 0.5 * (1.0 - smoothstep(0.0, 0.35, l)));
  c = mix(c, c * vec3(1.05, 1.0, 0.93), 0.6 * smoothstep(0.3, 1.5, l));
  c = aces(c * 0.82);
  c = pow(c, vec3(1.0 / 2.2));
  l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(l), c, 1.06);
  c *= u_fade;
  uint h = pcg(uint(gl_FragCoord.x) + 4099u * uint(gl_FragCoord.y) + 104729u * u_frame);
  float g = (u2f(h) + u2f(pcg(h + 1u)) - 1.0);
  c += g * (0.004 + 0.006 * (1.0 - l)) * u_fade + (u2f(pcg(h + 2u)) - 0.5) / 255.0;   // light grain + dither
  o_col = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""
