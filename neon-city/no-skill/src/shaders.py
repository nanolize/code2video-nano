"""GLSL sources for the neon city renderer."""

COMMON = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
uniform mat4 uVP;
uniform vec3 uCam;
uniform float uTime;
uniform float uReflect;
uniform sampler2D uLightMap;
uniform vec4 uFlash;       // x, z, intensity, unused
uniform vec3 uMoonDir;
const float EXT = 4600.0;
vec3 SAN(vec3 c){ if (any(isnan(c)) || any(isinf(c))) return vec3(0.0); return clamp(c, vec3(0.0), vec3(1000.0)); }
const float CB = 640.0;
const float CT = 900.0;
float hash11(float p){ p = fract(p*0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash21(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y)*p3.z); }
float hash31(vec3 p3){ p3 = fract(p3*0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y)*p3.z); }
vec4 lightMap4(vec2 xz, float lod){ return textureLod(uLightMap, xz/(2.0*EXT) + 0.5, lod); }
vec3 lightMap(vec2 xz, float lod){ return lightMap4(xz, lod).rgb; }
vec3 neonCol(float i){
  vec3 c = vec3(1.00, 0.08, 0.50);
  c = mix(c, vec3(0.05, 0.85, 1.00), step(0.5, i));
  c = mix(c, vec3(1.00, 0.32, 0.04), step(1.5, i));
  c = mix(c, vec3(0.55, 0.18, 1.00), step(2.5, i));
  c = mix(c, vec3(0.15, 1.00, 0.45), step(3.5, i));
  c = mix(c, vec3(1.00, 0.80, 0.15), step(4.5, i));
  c = mix(c, vec3(1.00, 0.06, 0.08), step(5.5, i));
  c = mix(c, vec3(0.20, 0.42, 1.00), step(6.5, i));
  return c;
}
vec3 fogColAt(vec3 p){
  float hg = exp(-max(p.y, 0.0)/260.0);
  vec3 lm = lightMap(p.xz, 4.5);
  vec3 base = mix(vec3(0.003, 0.005, 0.012), vec3(0.010, 0.009, 0.020), hg);
  float below = 1.0 - smoothstep(600.0, 760.0, p.y);
  vec3 c = (base + lm*(0.65*hg + 0.07))*below;
  c += vec3(0.004, 0.007, 0.015)*(1.0 - below);
  float fd = length(p.xz - uFlash.xy);
  c += uFlash.z*vec3(0.55, 0.65, 1.0)*(0.07*exp(-fd/2500.0) + 0.15*exp(-fd*fd/(700.0*700.0)))*below;
  return c;
}
float fogTau(vec3 p){
  vec3 d = p - uCam; float L = length(d);
  float y0 = max(uCam.y, 0.0), y1 = max(p.y, 0.0);
  float tt = (y1 - y0)/300.0;
  tt += step(abs(tt), 1e-3)*2e-3;
  float f = (1.0 - exp(-tt))/tt;
  float tau = 0.00085*L*exp(-y0/300.0)*f;
  float lo = min(y0, y1), hi = max(y0, y1);
  float fr = clamp((630.0 - lo)/max(hi - lo, 1.0), 0.0, 1.0);
  tau += 0.00013*L*fr;
  return tau;
}
vec3 applyFog(vec3 col, vec3 p){
  float T = exp(-fogTau(p));
  vec3 d = p - uCam; float L = length(d);
  vec3 ps = uCam + d*(min(L, 700.0)*0.5/max(L, 1.0));
  return col*T + fogColAt(ps)*(1.0 - T);
}
'''

FS_VS = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
in vec2 in_pos;
out vec2 vUV;
void main(){ vUV = in_pos*0.5 + 0.5; gl_Position = vec4(in_pos, 0.0, 1.0); }
'''

# ------------------------------------------------------------------ sky
SKY_FS = COMMON + r'''
in vec2 vUV; out vec4 fragColor;
uniform mat4 uInvVP;
uniform float uUnder;       // 1 when the camera is below the cloud deck
void main(){
  vec4 a = uInvVP*vec4(vUV*2.0 - 1.0, 1.0, 1.0);
  vec3 d = normalize(a.xyz/a.w - uCam);
  float h = max(d.y, 0.0);
  vec3 col = mix(vec3(0.013, 0.022, 0.050), vec3(0.0015, 0.003, 0.010), POW(h, 0.45));
  float md = dot(d, uMoonDir);
  col += vec3(0.20, 0.28, 0.48)*POW(max(md, 0.0), 30.0)*0.035 + vec3(0.5, 0.6, 0.85)*POW(max(md, 0.0), 900.0)*0.09 + vec3(0.6, 0.7, 0.9)*POW(max(md, 0.0), 6000.0)*0.30;
  // stars
  vec2 sp = vec2(atan(d.x, d.z), asin(clamp(d.y, -1.0, 1.0)))*260.0;
  vec2 ic = floor(sp); vec2 fc = fract(sp) - 0.5;
  float hs = hash21(ic);
  vec2 so = (vec2(hash21(ic + 3.7), hash21(ic + 9.1)) - 0.5)*0.7;
  float star = step(0.955, hs)*smoothstep(0.16, 0.0, length(fc - so))*(0.3 + 0.7*hash21(ic + 1.3));
  star *= 0.75 + 0.25*sin(uTime*(2.0 + 5.0*hs) + hs*40.0);
  col += vec3(0.8, 0.88, 1.0)*star*0.9*smoothstep(0.0, 0.12, d.y)*(1.0 - smoothstep(0.9990, 0.9996, md));
  // moon disc
  float R = 0.0236;                       // angular radius (rad), exaggerated
  vec3 mr = normalize(cross(vec3(0.0, 1.0, 0.0), uMoonDir));
  vec3 mu = cross(uMoonDir, mr);
  vec2 mq = vec2(dot(d, mr), dot(d, mu))/R;
  float rr = length(mq);
  if (md > 0.0 && rr < 1.05) {
    float z = sqrt(max(1.0 - rr*rr, 0.0));
    vec2 q = mq*(1.0 + 0.25*(1.0 - z));
    float m = 0.0;
    m += 0.50*(sin(q.x*3.1 + 1.0)*sin(q.y*2.7 + 0.4));
    m += 0.30*(sin(q.x*6.3 + q.y*2.0 + 2.0)*sin(q.y*5.1 - q.x*1.7));
    m += 0.20*(sin(q.x*13.0 + 0.7)*sin(q.y*11.0 + 1.9));
    float maria = smoothstep(-0.05, 0.45, m);
    float cr = 0.0;
    vec2 g = q*5.0; vec2 gi = floor(g); vec2 gf = fract(g) - 0.5;
    float ch = hash21(gi + 17.0);
    float cd = length(gf - (vec2(hash21(gi + 2.0), hash21(gi + 5.0)) - 0.5)*0.5);
    cr = step(0.6, ch)*smoothstep(0.03, 0.0, abs(cd - 0.16*ch))*0.5;
    vec3 mc = vec3(1.0, 0.97, 0.90)*(0.55 + 0.45*z)*(1.0 - 0.38*maria) + cr*0.25;
    float edge = 1.0 - smoothstep(0.985, 1.01, rr);
    col = mix(col, mc*1.55, edge);
  }
  if (uUnder > 0.5) {
    // overcast ceiling lit by the city
    float tc = (CB - uCam.y)/max(d.y, 0.02);
    vec3 pc = uCam + d*min(tc, 20000.0);
    col = vec3(0.010, 0.010, 0.018) + lightMap(pc.xz, 6.0)*1.3;
  }
  col = applyFog(col, uCam + d*30000.0);
  fragColor = vec4(col, 1.0);
}
'''

# ------------------------------------------------------------------ boxes (buildings, bridges, traffic bodies)
BOX_VS = COMMON + r'''
in vec3 in_pos; in vec3 in_nrm;
in vec3 i_c; in vec3 i_h; in vec4 i_a; in vec2 i_b; in vec3 i_dir; in vec3 i_mv;
out vec3 vW; out vec3 vL; flat out vec3 vN; flat out vec4 vA; flat out vec2 vB; flat out vec3 vH;
void main(){
  vec3 c = i_c + i_dir*mod(i_mv.z + i_mv.x*uTime, i_mv.y);
  vec3 w = c + in_pos*i_h;
  vW = w; vL = in_pos*i_h; vN = in_nrm; vA = i_a; vB = i_b; vH = i_h;
  gl_Position = uVP*vec4(w, 1.0);
}
'''

BOX_FS = COMMON + r'''
in vec3 vW; in vec3 vL; flat in vec3 vN; flat in vec4 vA; flat in vec2 vB; flat in vec3 vH;
out vec4 fragColor;
vec3 windowTint(float t, float h){
  vec3 warm = vec3(1.0, 0.64, 0.34), neutral = vec3(1.0, 0.86, 0.66), cool = vec3(0.60, 0.80, 1.0);
  vec3 c = mix(warm, neutral, step(0.5, t));
  c = mix(c, cool, step(1.5, t));
  vec3 colr = 0.5 + 0.5*cos(6.2831*(h*3.0 + vec3(0.0, 0.33, 0.67)));
  c = mix(c, mix(cool, colr, 0.28), step(2.5, t));
  c = mix(c, vec3(0.3, 0.9, 1.0), step(0.955, h));
  c = mix(c, vec3(1.0, 0.25, 0.6), step(0.98, h));
  return c;
}
void main(){
  if (uReflect > 0.5 && vW.y < 0.0) discard;
  float seed = vA.x; float kind = vA.y;
  vec3 N = vN;
  vec3 Vd = uCam - vW; float dist = length(Vd); vec3 V = Vd/dist;
  float low = exp(-max(vW.y, 0.0)/55.0);
  vec3 lm = lightMap(vW.xz + N.xz*10.0, 1.5);
  float above = smoothstep(CT - 60.0, CT + 30.0, vW.y);
  vec3 amb = vec3(0.010, 0.013, 0.022) + lm*(3.2*low + 0.25);
  amb += above*vec3(0.05, 0.07, 0.12)*(0.25 + 2.2*max(dot(N, uMoonDir), 0.0));
  vec3 R = reflect(-V, N);
  float fr = 0.04 + 0.96*POW(1.0 - max(dot(N, V), 0.0), 5.0);
  vec3 env = fogColAt(vW + R*150.0);
  vec3 col;
  float mega = step(0.5, kind)*step(kind, 1.5);
  if (kind > 3.5) {
    col = vec3(0.03, 0.033, 0.04)*amb*6.0 + env*(0.25 + 0.75*fr)*1.6;
    col += vec3(0.9, 0.75, 0.5)*0.25*step(0.25, vL.y/vH.y)*step(abs(N.y), 0.5)*step(vL.y/vH.y, 0.8);
  } else if (kind > 1.5 && kind < 2.5) {
    col = vec3(0.05, 0.05, 0.055)*amb*5.0 + env*fr*0.4;
  } else if (abs(N.y) < 0.5) {
    vec2 tdir = vec2(-N.z, N.x);
    float u = dot(vL.xz, tdir);
    float hw = abs(dot(vH.xz, abs(tdir)));
    float y = vW.y;
    float fh = mix(3.2, 4.0, hash11(seed*1.37));
    float fw = mix(1.7, 3.3, hash11(seed*2.71));
    vec2 m = vec2(0.14, 0.20);
    float ribbon = step(0.5, vB.x)*step(vB.x, 1.5);
    float strip = step(1.5, vB.x);
    fw *= 1.0 + 2.0*ribbon;
    m.x = mix(m.x, 0.035, ribbon);
    m = mix(m, vec2(0.2, 0.05), strip);
    vec2 g = vec2(u/fw + 0.5, y/fh);
    vec2 cell = floor(g); vec2 f = fract(g);
    float faceId = N.x + N.z*2.0;
    float hc = hash31(vec3(cell, seed + faceId*17.0));
    float hfl = hash21(vec2(cell.y, seed));
    float pl = vA.z;
    pl = mix(pl, 0.96, step(hfl, 0.07));
    pl = mix(pl, 0.02, step(0.92, hfl));
    float lit = step(hc, pl);
    vec2 fwid = fwidth(g) + 1e-5;
    vec2 e = smoothstep(m - fwid, m + fwid, f)*(1.0 - smoothstep(1.0 - m*vec2(1.0, 0.6) - fwid, 1.0 - m*vec2(1.0, 0.6) + fwid, f));
    float wmask = e.x*e.y;
    float hb = hash31(vec3(cell.yx, seed*3.1 + faceId));
    vec3 wc = windowTint(vB.y, hb);
    float bright = mix(0.14, 1.15, hb*hb);
    float inter = 0.55 + 0.45*smoothstep(0.25, 0.95, f.y);
    inter *= 0.72 + 0.28*step(0.5, fract(f.x*2.0 + hb*7.0));
    inter *= 1.0 - 0.6*step(0.7, hash11(hb*91.0))*step(f.y, 0.55);          // blinds / furniture
    float px = max(fwid.x, fwid.y);
    float lod = smoothstep(0.30, 1.1, px);
    float cover = (1.0 - 2.0*m.x)*(1.0 - 1.6*m.y);
    vec3 meanTint = windowTint(vB.y, 0.4);
    vec3 emit = mix(wc*bright*inter*lit*wmask, meanTint*(pl*0.34*cover), lod);
    vec3 wallc = mix(vec3(0.016, 0.018, 0.024), vec3(0.040, 0.036, 0.034), hash11(seed*5.3));
    float glass = mix(wmask*(1.0 - lit), 0.35, lod);
    col = wallc*amb*4.5;
    vec3 refl = env*1.2 + lm*low*0.7;
    col = mix(col, refl, clamp(mix(fr*0.6, fr*1.5 + 0.10, glass), 0.0, 1.0));
    col += emit;
    float fu = fwidth(u) + 1e-5;
    if (vA.w > -0.5) {
      vec3 ac = neonCol(vA.w);
      float w0 = 0.35;
      float edge = smoothstep(hw - w0 - fu, hw - w0 + fu, abs(u))*min(1.0, 1.5*w0/fu);
      float fy = fwidth(vL.y) + 1e-5;
      float top = smoothstep(vH.y - 0.9 - fy, vH.y - 0.9 + fy, vL.y)*min(1.0, 1.8/fy);
      float sl = max(edge, top);
      // megatowers: vertical light fins and accent floors
      float dfin = abs(fract(u/11.0 + 0.5) - 0.5)*11.0;
      float fins = (1.0 - smoothstep(0.07, 0.07 + fu, dfin))*min(1.0, 0.22/fu)*mega;
      float band = step(0.975, hash21(vec2(cell.y, seed*1.9)))*mega;
      col += ac*(sl*1.2 + fins*1.0 + band*0.5*(0.4 + 0.6*e.y));
    }
    if (kind > 2.5) col += vec3(0.25, 0.9, 1.0)*step(abs(vL.y), 0.25)*0.9;       // bridge light line
  } else if (N.y > 0.5) {
    col = vec3(0.035, 0.036, 0.04)*amb*5.0 + env*0.25;
    if (vA.w > -0.5 && kind < 1.5) {
      float ed = min(vH.x - abs(vL.x), vH.z - abs(vL.z));
      float fe = fwidth(ed) + 1e-5;
      col += neonCol(vA.w)*(1.0 - smoothstep(0.5, 0.5 + fe, ed))*min(1.0, 1.0/fe)*2.2;
    }
  } else {
    col = vec3(0.02)*amb*4.0;
    float fx = fwidth(vL.x) + 1e-5;
    float ln = 1.0 - smoothstep(0.25, 0.25 + fx, abs(fract(vL.x/5.0 + 0.5) - 0.5)*5.0);
    col += vec3(0.5, 0.95, 1.0)*ln*2.5;
  }
  col = applyFog(col, vW);
  fragColor = vec4(col, 1.0);
}
'''

# ------------------------------------------------------------------ ground
GROUND_VS = COMMON + r'''
in vec3 in_pos;
out vec3 vW;
void main(){ vW = in_pos; gl_Position = uVP*vec4(in_pos, 1.0); }
'''

GROUND_FS = COMMON + r'''
in vec3 vW; out vec4 fragColor;
uniform sampler2D uRefl; uniform sampler3D uNoise;
uniform vec2 uRes; uniform float uRain; uniform float uReflOn;
vec2 ripple(vec2 p, float t){
  vec2 acc = vec2(0.0);
  for (int k = 0; k < 2; k++) {
    vec2 g = p*(0.8 + 0.55*float(k)) + float(k)*17.3;
    vec2 c = floor(g); vec2 f = fract(g) - 0.5;
    float h = hash21(c + float(k)*7.0);
    float tt = fract(t*(0.8 + 0.5*h) + h*10.0);
    vec2 o = (vec2(hash21(c + 3.1), hash21(c + 5.7)) - 0.5)*0.5;
    vec2 dv = f - o; float d = length(dv) + 1e-4;
    float rad = 0.42*tt;
    float ring = sin(46.0*(d - rad))*smoothstep(rad + 0.05, rad, d)*smoothstep(rad - 0.14, rad, d)*(1.0 - tt);
    acc += dv/d*ring;
  }
  return acc;
}
float lampPool(float lat, float al){
  float dx = abs(abs(lat) - 12.5);
  float dz = min(abs(al - 32.0), abs(al - 68.0));
  float r2 = dx*dx + dz*dz;
  return 729.0/POW(81.0 + r2, 1.5);
}
float lineAA(float x, float w, float fw){ return clamp((w - abs(x))/fw + 0.5, 0.0, 1.0)*min(1.0, 2.5*w/fw); }
void main(){
  vec2 xz = vW.xz;
  vec3 Vd = uCam - vW; float dist = length(Vd); vec3 V = Vd/dist;
  vec2 q = mod(xz + 50.0, 100.0) - 50.0;
  vec2 ad = abs(q);
  float dS = min(ad.x, ad.y);
  float selx = step(ad.x, ad.y);
  float lat = mix(q.y, q.x, selx);
  float along = mix(xz.x, xz.y, selx);
  float dO = max(ad.x, ad.y);
  float inter = 1.0 - smoothstep(14.5, 15.5, dO);
  vec2 pz = xz - vec2(900.0, -200.0);
  float plaza = (1.0 - smoothstep(84.0, 85.0, abs(pz.x)))*(1.0 - smoothstep(84.0, 85.0, abs(pz.y)));
  float road = (1.0 - smoothstep(10.3, 10.5, dS))*(1.0 - plaza);
  float street = 1.0 - smoothstep(14.8, 15.0, dS);
  float walk = street*(1.0 - road)*(1.0 - plaza);
  float n1 = texture(uNoise, vec3(xz/47.0, 0.37)).r;
  float n2 = texture(uNoise, vec3(xz/9.0, 0.71)).g;
  float n3 = texture(uNoise, vec3(xz/163.0, 0.11)).r;
  vec3 alb = mix(vec3(0.050, 0.050, 0.055), vec3(0.030, 0.031, 0.034), road);
  alb = mix(alb, vec3(0.075, 0.075, 0.08), walk);
  alb = mix(alb, vec3(0.045, 0.047, 0.055), plaza);
  alb *= 0.75 + 0.5*n2;
  float fwx = fwidth(xz.x) + fwidth(xz.y) + 1e-5;
  vec2 tl = abs(fract(xz/2.5) - 0.5);
  float tile = smoothstep(0.47, 0.5, max(tl.x, tl.y))*(1.0 - smoothstep(0.1, 0.6, fwx/2.5));
  alb *= 1.0 - 0.5*tile*max(walk, plaza);
  // road markings
  float fl = fwidth(lat) + 1e-5;
  float ni = (1.0 - inter)*road;
  float al = abs(lat);
  float centre = (lineAA(al - 0.28, 0.09, fl))*ni;
  float dash = step(fract(along/9.0), 0.45);
  float lanes = (lineAA(al - 3.6, 0.08, fl) + lineAA(al - 7.2, 0.08, fl))*dash*ni;
  float zebra = step(16.5, dO)*step(dO, 20.5)*step(0.5, fract(lat/1.3))*road*(1.0 - smoothstep(0.3, 1.3, fl));
  alb = mix(alb, vec3(0.42, 0.30, 0.06), centre*0.9);
  alb = mix(alb, vec3(0.40), clamp(lanes + zebra, 0.0, 1.0)*0.85);
  vec3 emis = vec3(0.0);
  vec4 l4 = lightMap4(xz, 0.0);
  vec3 lampC = mix(vec3(0.55, 0.85, 1.0), vec3(1.0, 0.55, 0.22), step(0.5, l4.a));
  // LED studs along the kerb
  float studs = lineAA(al - 10.1, 0.10, fl)*step(fract(along/3.0), 0.35)*(1.0 - inter)*(1.0 - plaza);
  emis += mix(vec3(0.1, 0.9, 1.0), vec3(1.0, 0.45, 0.1), step(0.5, l4.a))*studs*1.4;
  // plaza: projector rings
  float pr = length(pz);
  float fr_ = fwidth(pr) + 1e-5;
  float rings = lineAA(abs(fract(pr/11.0) - 0.5)*11.0 - 5.5, 0.16, fr_) * step(pr, 80.0);
  float ang = atan(pz.y, pz.x);
  float spokes = lineAA((abs(fract(ang/0.5236) - 0.5) - 0.5)*0.5236*pr, 0.12, fr_)*step(22.0, pr)*step(pr, 80.0);
  float pulse = 0.55 + 0.45*sin(pr*0.35 - uTime*3.0);
  emis += plaza*(vec3(0.1, 0.85, 1.0)*rings*pulse*2.2 + vec3(1.0, 0.1, 0.6)*spokes*0.9);
  emis += plaza*vec3(0.2, 0.9, 1.0)*smoothstep(24.0, 0.0, pr)*(0.35 + 0.25*sin(pr*1.2 - uTime*5.0));
  // wetness
  float pn = n1*0.62 + n3*0.38;
  float puddle = smoothstep(0.42, 0.52, pn)*max(road, 0.5*walk);
  puddle = max(puddle, plaza*(0.55 + 0.45*smoothstep(0.4, 0.6, pn)));
  float rough = mix(mix(0.50, 0.30, walk), 0.025, puddle);
  rough = mix(rough, 0.6, (1.0 - street)*(1.0 - plaza));
  vec2 rp = ripple(xz*0.9, uTime)*puddle*uRain*(1.0 - smoothstep(60.0, 180.0, dist));
  // planar reflection
  vec2 suv = gl_FragCoord.xy/uRes;
  vec4 c0 = uVP*vec4(vW, 1.0);
  vec4 c1 = uVP*vec4(vW + vec3(0.0, max(dist*0.01, 0.02), 0.0), 1.0);
  vec2 upS = (c1.xy/c1.w - c0.xy/c0.w)*vec2(uRes.x/uRes.y, 1.0);
  upS = upS/max(length(upS), 1e-6);
  vec2 upUV = upS*vec2(uRes.y/uRes.x, 1.0);
  vec2 rtUV = vec2(upS.y, -upS.x)*vec2(uRes.y/uRes.x, 1.0);
  vec3 refl = vec3(0.0);
  if (uReflOn > 0.5) {
    float stretch = rough*0.36;
    vec2 duv = (rtUV*rp.x + upUV*rp.y)*0.02;
    float j = hash21(gl_FragCoord.xy + uTime*61.0);
    float ws = 0.0;
    for (int i = 0; i < 8; i++) {
      float o = (float(i) + j)/8.0*2.0 - 1.0;
      float w = 1.0 - 0.8*abs(o);
      float hx = hash21(gl_FragCoord.xy + float(i)*7.3 + uTime*13.0) - 0.5;
      vec2 off = upUV*(o*abs(o)*stretch) + rtUV*(hx*rough*0.05);
      refl += textureLod(uRefl, clamp(suv + duv + off, 0.001, 0.999), 0.3 + rough*5.5).rgb*w;
      ws += w;
    }
    refl /= ws;
  } else {
    refl = fogColAt(vW + reflect(-V, vec3(0.0, 1.0, 0.0))*200.0);
  }
  float F = 0.06 + 0.94*POW(1.0 - max(V.y, 0.0), 5.0);
  float spec = mix(0.80, 1.0, puddle);
  float pool = lampPool(q.x, mod(xz.y, 100.0))*step(ad.x, 30.0) + lampPool(q.y, mod(xz.x, 100.0))*step(ad.y, 30.0);
  vec3 light = vec3(0.012, 0.016, 0.026) + lampC*pool*0.85*(1.0 - plaza) + l4.rgb*10.0;
  light += plaza*vec3(0.05, 0.25, 0.32)*(0.4 + smoothstep(90.0, 10.0, pr));
  vec3 col = alb*light*(1.0 - F*spec)*mix(1.0, 0.55, puddle) + refl*F*spec + emis;
  col = applyFog(col, vW);
  fragColor = vec4(col, 1.0);
}
'''

# ------------------------------------------------------------------ signs
SIGN_VS = COMMON + r'''
in vec2 in_pos;
in vec3 i_c; in vec3 i_R; in vec3 i_U; in float i_layer; in vec3 i_tint; in vec4 i_k;
out vec3 vW; out vec2 vQ; flat out vec3 vNrm; flat out float vLayer; flat out vec3 vTint; flat out vec4 vK; flat out vec2 vSize;
void main(){
  vec3 n = normalize(cross(i_R, i_U));
  vec3 c = i_c;
  float dist = length(c - uCam);
  c += n*sign(dot(uCam - c, n))*dist*dist*2.5e-7;
  vec3 w = c + i_R*in_pos.x + i_U*in_pos.y;
  vW = w; vQ = in_pos; vNrm = n; vLayer = i_layer; vTint = i_tint; vK = i_k;
  vSize = vec2(length(i_R), length(i_U));
  gl_Position = uVP*vec4(w, 1.0);
}
'''

SIGN_FS = COMMON + r'''
in vec3 vW; in vec2 vQ; flat in vec3 vNrm; flat in float vLayer; flat in vec3 vTint; flat in vec4 vK; flat in vec2 vSize;
out vec4 fragColor;
uniform sampler2DArray uAtlas;
uniform float uHolo;
void main(){
  if (uReflect > 0.5 && vW.y < 0.0) discard;
  float kind = vK.x; float phase = vK.y; float inten = vK.z;
  vec2 uv = vQ*0.5 + 0.5;
  float facing = dot(vNrm, uCam - vW);
  uv.x = mix(1.0 - uv.x, uv.x, step(0.0, facing));
  uv.y = 1.0 - uv.y;
  float aspect = vSize.x/vSize.y;
  vec3 col;
  if (kind < 0.5) {
    vec2 tuv = uv;
    float isGlyph = step(19.5, vLayer)*step(vLayer, 35.5);
    float reps = max(1.0, floor(0.25/aspect + 0.5));
    tuv.y = mix(tuv.y, tuv.y*reps, isGlyph);
    float v = texture(uAtlas, vec3(tuv, vLayer)).r;
    float fl = 1.0 - 0.65*step(0.90, hash11(floor(uTime*17.0) + phase*3.3))*step(0.72, hash11(phase*7.7));
    fl *= 0.92 + 0.08*sin(uTime*40.0 + phase);
    vec3 em = (vTint*v*2.0 + vec3(1.0)*POW(v, 3.0)*1.2)*inten*fl;
    vec2 b = abs(vQ);
    vec3 lm = lightMap(vW.xz, 2.0);
    vec3 board = vec3(0.010, 0.011, 0.015) + lm*0.15 + vTint*0.02;
    col = board + em;
    col = applyFog(col, vW);
  } else if (kind < 1.5) {
    float n = max(vK.w, 1.0);
    float tt = uTime*0.21 + phase;
    float idx = floor(tt); float ft = fract(tt);
    float layer = 48.0 + mod(vLayer - 48.0 + mod(idx, n), 16.0);
    vec2 tuv = uv;
    float ta = 0.6667;
    float sx = min(1.0, aspect/ta), sy = min(1.0, ta/aspect);
    tuv = 0.5 + (tuv - 0.5)*vec2(sx, sy);
    float gl = (1.0 - smoothstep(0.0, 0.05, ft))*step(1.5, n);
    tuv.x += (hash21(vec2(floor(uv.y*36.0), idx)) - 0.5)*0.35*gl;
    vec3 t = texture(uAtlas, vec3(tuv, layer)).rgb;
    vec2 px = uv*vSize*2.0/0.30;
    float fwp = max(fwidth(px.x), fwidth(px.y)) + 1e-5;
    float dots = mix(smoothstep(0.50, 0.18, length(fract(px) - 0.5))*1.7, 1.0, smoothstep(0.25, 0.8, fwp));
    float scan = 1.0 + 0.6*smoothstep(0.04, 0.0, abs(fract(uv.y - uTime*0.23 + phase) - 0.5));
    col = t*1.25*inten*dots*scan + vec3(0.004);
    col = applyFog(col, vW);
  } else {
    vec2 tuv = uv;
    float v = texture(uAtlas, vec3(tuv, vLayer)).r;
    float scan = 0.62 + 0.38*sin(vW.y*7.0 - uTime*8.0);
    float fl = 0.78 + 0.22*hash11(floor(uTime*24.0) + phase);
    vec2 b = abs(vQ);
    float edge = (1.0 - POW(b.x, 8.0))*(1.0 - POW(b.y, 8.0));
    float frame = smoothstep(0.90, 0.96, max(b.x, b.y))*0.35;
    col = vTint*(v*2.0 + 0.07 + frame)*scan*fl*edge*inten;
    col *= exp(-fogTau(vW));
  }
  fragColor = vec4(col, mix(1.0, 0.0, uHolo));
}
'''

# ------------------------------------------------------------------ sprites (lamps, traffic lights, beacons, glows)
SPRITE_VS = COMMON + r'''
in vec2 in_pos;
in vec3 i_p; in vec3 i_d; in vec4 i_m; in vec3 i_col; in vec3 i_k;
uniform vec3 uCamR; uniform vec3 uCamU; uniform float uPix;
out vec2 vQ; out vec3 vCol; out float vY; flat out float vCore;
void main(){
  vec3 p = i_p + i_d*mod(i_m.z + i_m.x*uTime, i_m.y);
  float kind = i_k.x;
  vec3 tc = uCam - p; float dist = length(tc); tc /= dist;
  float b = 1.0;
  float dd = dot(tc, i_d);
  b *= mix(1.0, smoothstep(-0.25, 0.5, dd), step(2.5, kind)*step(kind, 3.5));
  b *= mix(1.0, smoothstep(-0.25, 0.5, -dd), step(3.5, kind)*step(kind, 4.5));
  b *= mix(1.0, 0.06 + 0.94*step(0.70, fract(uTime*0.62 + i_k.y)), step(0.5, kind)*step(kind, 1.5));
  float glow = step(4.5, kind);
  float halo = i_m.w*(1.0 + min(dist, 1500.0)*mix(0.0035, 0.0, glow)*(1.0 - 0.8*smoothstep(600.0, 800.0, p.y)));
  float mins = uPix*dist*1.7;
  float s = max(halo, mins);
  b *= (halo*halo)/(s*s);
  vec3 pc = p + tc*min(min(i_m.w*1.2, 4.0), dist*0.5);
  vec3 w = pc + (uCamR*in_pos.x + uCamU*in_pos.y)*s;
  vQ = in_pos; vY = w.y; vCore = 1.0 - glow;
  vCol = i_col*b*exp(-fogTau(p));
  gl_Position = uVP*vec4(w, 1.0);
}
'''

SPRITE_FS = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
in vec2 vQ; in vec3 vCol; in float vY; flat in float vCore;
uniform float uReflect;
out vec4 fragColor;
void main(){
  if (uReflect > 0.5 && vY < 0.0) discard;
  float r2 = dot(vQ, vQ);
  if (r2 > 1.0) discard;
  float g = max(exp(-r2*4.5) - 0.0111, 0.0)*0.55 + vCore*(exp(-r2*38.0)*2.2 + exp(-r2*300.0)*7.0);
  fragColor = vec4(vCol*g, 0.0);
}
'''

# ------------------------------------------------------------------ hero car
MESH_VS = COMMON + r'''
in vec3 in_pos; in vec3 in_nrm; in float in_mat;
uniform mat4 uModel;
out vec3 vW; out vec3 vN; out vec3 vLp; flat out float vMat;
void main(){
  vec4 w = uModel*vec4(in_pos, 1.0);
  vW = w.xyz; vN = mat3(uModel)*in_nrm; vMat = in_mat; vLp = in_pos;
  gl_Position = uVP*w;
}
'''

MESH_FS = COMMON + r'''
in vec3 vW; in vec3 vN; in vec3 vLp; flat in float vMat;
uniform vec3 uFwd; uniform vec3 uRight; uniform float uThrottle;
out vec4 fragColor;
vec3 envMap(vec3 P, vec3 R){
  float above = smoothstep(CT - 40.0, CT + 40.0, P.y);
  vec3 e = fogColAt(P + R*90.0)*3.5;
  e += lightMap(P.xz + R.xz*40.0, 2.5)*(7.0*smoothstep(0.35, -0.5, R.y))*exp(-P.y/90.0);
  float s = dot(P, uFwd)*0.035;
  float band = POW(0.5 + 0.5*sin(s*6.2831 + R.x*3.0 + R.z*2.0 + R.y*4.0), 10.0);
  float side = smoothstep(0.1, 0.7, abs(dot(R, uRight)));
  e += (lightMap(P.xz, 3.0)*55.0 + vec3(0.03, 0.04, 0.07))*band*side*(1.0 - above);
  // above the clouds: moon and deep blue sky
  e += above*(vec3(0.030, 0.050, 0.10)*(0.4 + 0.6*smoothstep(-0.2, 0.5, R.y))
       + vec3(0.9, 0.95, 1.0)*(POW(max(dot(R, uMoonDir), 0.0), 90.0)*9.0 + POW(max(dot(R, uMoonDir), 0.0), 6.0)*0.35));
  return e;
}
void main(){
  if (uReflect > 0.5 && vW.y < 0.0) discard;
  vec3 V = normalize(uCam - vW);
  vec3 N = normalize(vN);
  N *= sign(dot(N, V) + 1e-5);
  vec3 R = reflect(-V, N);
  float nv = max(dot(N, V), 0.0);
  float fr = 0.05 + 0.95*POW(1.0 - nv, 5.0);
  float above = smoothstep(CT - 40.0, CT + 40.0, vW.y);
  vec3 amb = fogColAt(vW)*5.0 + lightMap(vW.xz, 2.5)*exp(-vW.y/60.0)*(5.0 + 4.0*max(-N.y, 0.0));
  amb += above*(vec3(0.010, 0.016, 0.034) + vec3(0.30, 0.36, 0.5)*max(dot(N, uMoonDir), 0.0));
  amb += (vec3(0.070, 0.078, 0.100) + vec3(0.075, 0.082, 0.105)*nv*nv)*(1.0 - 0.8*above);
  vec3 col;
  float m = vMat;
  if (m < 0.5) {
    vec3 base = vec3(0.80, 0.82, 0.86);
    float stripe = step(abs(vLp.x), 0.15)*step(0.62, vLp.y)*step(-2.25, vLp.z);
    base = mix(base, vec3(0.95, 0.22, 0.04), stripe);
    base = mix(base, vec3(0.06, 0.065, 0.08), 1.0 - smoothstep(0.30, 0.36, vLp.y));
    col = base*amb*(1.0 - fr) + envMap(vW, R)*(fr*0.75 + 0.035);
  } else if (m < 1.5) {
    col = envMap(vW, R)*(0.10 + 0.90*fr) + vec3(0.003, 0.004, 0.006);
  } else if (m < 2.5) {
    col = vec3(3.2, 0.10, 0.06);
  } else if (m < 3.5) {
    col = vec3(5.0, 4.6, 4.0);
  } else if (m < 4.5) {
    col = mix(vec3(0.10, 0.9, 2.4), vec3(3.0, 4.5, 6.0), smoothstep(0.16, 0.0, length(vLp.xy - vec2(sign(vLp.x)*1.36, 0.44))))*(0.16 + 0.26*uThrottle);
  } else if (m < 5.5) {
    col = vec3(0.10, 0.11, 0.13)*amb + envMap(vW, R)*(fr*0.8 + 0.04);
  } else {
    col = vec3(0.15, 1.7, 2.3);
  }
  col = applyFog(col, vW);
  fragColor = vec4(col, 0.0);
}
'''

# ------------------------------------------------------------------ hologram meshes
HOLO_VS = COMMON + r'''
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in float in_part;
uniform mat4 uModel; uniform float uType;
out vec3 vW; out vec3 vN; out vec2 vUV; out vec3 vLp; flat out float vPart;
void main(){
  vec3 p = in_pos;
  if (uType > 1.5) {
    float sw = sin(p.z*6.5 - uTime*4.2);
    p.x += sw*0.075*(0.75 - p.z)*(0.75 - p.z);
  }
  vec4 w = uModel*vec4(p, 1.0);
  vW = w.xyz; vN = mat3(uModel)*in_nrm; vUV = in_uv; vLp = in_pos; vPart = in_part;
  gl_Position = uVP*w;
}
'''

HOLO_FS = COMMON + r'''
in vec3 vW; in vec3 vN; in vec2 vUV; in vec3 vLp; flat in float vPart;
uniform float uType; uniform vec3 uTintA; uniform vec3 uTintB; uniform float uLayer; uniform float uGain;
uniform sampler2DArray uAtlas; uniform sampler3D uNoise;
out vec4 fragColor;
void main(){
  if (uReflect > 0.5 && vW.y < 0.0) discard;
  vec3 V = normalize(uCam - vW);
  vec3 N = normalize(vN);
  float rim = POW(1.0 - abs(dot(N, V)), 2.2);
  vec3 col;
  if (uType < 0.5) {
    vec2 g = vUV*vec2(36.0, 18.0);
    vec2 fg = fwidth(g) + 1e-5;
    vec2 gl = abs(fract(g) - 0.5);
    float lines = max(smoothstep(0.5 - fg.x*1.5, 0.5, gl.x), smoothstep(0.5 - fg.y*1.5, 0.5, gl.y));
    float land = smoothstep(0.50, 0.56, texture(uNoise, normalize(vLp)*0.55 + 0.5).r);
    vec2 dg = fract(vUV*vec2(150.0, 75.0)) - 0.5;
    float fd = fwidth(vUV.x*150.0) + 1e-5;
    float dotm = mix(smoothstep(0.42, 0.2, length(dg))*1.6, 0.6, smoothstep(0.3, 1.0, fd));
    col = uTintA*(lines*0.55 + land*dotm*1.5 + 0.03) + uTintB*rim*1.3;
  } else if (uType < 1.5) {
    float v = texture(uAtlas, vec3(vUV.x*9.0 + uTime*0.035, vUV.y, uLayer)).r;
    col = uTintA*(v*2.4 + 0.06);
  } else {
    vec2 s = vUV*vec2(26.0, 20.0);
    s.y += 0.5*floor(s.x);
    vec2 sf = fract(s) - vec2(0.0, 0.5);
    float sc = smoothstep(0.10, 0.0, abs(length(sf) - 0.48));
    float patch_ = smoothstep(0.50, 0.58, texture(uNoise, vLp*2.2 + 0.3).r);
    vec3 tint = mix(uTintA, uTintB, patch_);
    float finl = smoothstep(0.35, 0.5, abs(fract(vUV.y*7.0) - 0.5));
    float body = mix(sc*0.9 + 0.10 + patch_*0.35, finl*0.9 + 0.1, step(0.5, vPart));
    col = tint*body*1.5 + mix(uTintA, vec3(1.0), 0.3)*rim*1.2;
    col += vec3(1.0)*smoothstep(0.03, 0.0, length(vec2((vUV.x - 0.93)*3.0, abs(fract(vUV.y*2.0 + 0.25) - 0.5) - 0.26)))*2.0;
  }
  float scan = 0.66 + 0.34*sin(vW.y*5.0 - uTime*7.0);
  float fl = 0.82 + 0.18*hash11(floor(uTime*20.0) + uType*5.0);
  col *= scan*fl*uGain*exp(-fogTau(vW));
  fragColor = vec4(col, 0.0);
}
'''

# ------------------------------------------------------------------ engine trails
TRAIL_VS = COMMON + r'''
in vec3 in_pos; in vec4 in_col;
out vec4 vCol; out vec3 vW;
void main(){ vCol = in_col; vW = in_pos; gl_Position = uVP*vec4(in_pos, 1.0); }
'''
TRAIL_FS = COMMON + r'''
in vec4 vCol; in vec3 vW; out vec4 fragColor;
void main(){
  if (uReflect > 0.5 && vW.y < 0.0) discard;
  float u = vCol.a;
  float p = exp(-u*u*5.0) - 0.0067;
  fragColor = vec4(vCol.rgb*max(p, 0.0)*exp(-fogTau(vW)), 0.0);
}
'''

# ------------------------------------------------------------------ accumulate: sub-interval motion blur + volumetric clouds
ACC_FS = COMMON + r'''
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uScene; uniform sampler2D uDepth; uniform sampler3D uNoise;
uniform mat4 uInvVP; uniform mat4 uVPnext;
uniform float uW; uniform float uSeed; uniform float uCloudOn;
const float SIG = 0.028;
float cloudBase(vec3 p){
  vec3 q = vec3(p.x*0.8 + p.z*0.6, p.y*1.25, -p.x*0.6 + p.z*0.8);
  float a = texture(uNoise, q/1870.0 + vec3(0.0, 0.0, uTime*0.0012)).r;
  float b = texture(uNoise, p/613.0 + vec3(0.37, 0.11, 0.59)).r;
  return a*0.62 + b*0.38;
}
float cloudDens(vec3 p, float detail){
  detail *= 1.0/(1.0 + length(p - uCam)/700.0);
  float d = cloudBase(p);
  float hb = smoothstep(690.0, 905.0, p.y);
  float thr = 0.28 + 0.66*hb;
  float dn = texture(uNoise, p/139.0 + vec3(0.0, uTime*0.004, 0.0)).g;
  d -= (dn - 0.5)*0.22*detail*(0.4 + hb);
  return smoothstep(0.0, 1.0, clamp((d - thr)/0.16, 0.0, 1.0))*smoothstep(CB - 5.0, CB + 50.0, p.y + (dn - 0.5)*40.0)*(1.0 - smoothstep(CT - 5.0, CT + 22.0, p.y));
}
void main(){
  float d = texture(uDepth, vUV).r;
  vec4 wp = uInvVP*vec4(vUV*2.0 - 1.0, d*2.0 - 1.0, 1.0);
  vec3 P = wp.xyz/wp.w;
  vec4 cn = uVPnext*vec4(P, 1.0);
  vec2 vel = (cn.xy/max(cn.w, 1e-4)*0.5 + 0.5 - vUV)*step(0.01, cn.w);
  float vl = length(vel);
  vel *= min(1.0, 0.06/max(vl, 1e-6));
  vec4 c0 = texture(uScene, vUV);
  float jit = hash21(gl_FragCoord.xy + uSeed*17.13);
  vec3 col = vec3(0.0);
  for (int i = 0; i < 6; i++) {
    vec2 uv = vUV + vel*((float(i) + jit)/6.0);
    vec4 s = textureLod(uScene, uv, 0.0);
    col += mix(c0.rgb, s.rgb, step(0.5, s.a)*step(0.5, c0.a));
  }
  col /= 6.0;
  if (uCloudOn > 0.5) {
    vec3 rd = normalize(P - uCam);
    float Ls = length(P - uCam);
    Ls = mix(Ls, 1e9, step(0.99999, d));
    float rdy = rd.y + (step(0.0, rd.y)*2.0 - 1.0)*1e-5;
    float ta = (CB - uCam.y)/rdy, tb = (CT + 25.0 - uCam.y)/rdy;
    float t0 = max(min(ta, tb), 0.0), t1 = min(max(ta, tb), min(Ls, 14000.0));
    if (t1 > t0) {
      float T = 1.0; vec3 C = vec3(0.0);
      float ds = 5.0*(1.0 + t0/1200.0);
      float jit2 = hash21(gl_FragCoord.yx + uSeed*5.71 + 3.3);
      float t = t0;
      float cosm = dot(rd, uMoonDir);
      float g = 0.6;
      float hgp = (1.0 - g*g)/POW(1.0 + g*g - 2.0*g*cosm, 1.5);
      float ph = 0.60 + 0.40*min(hgp, 3.6);
      for (int i = 0; i < 72; i++) {
        if (t > t1 || T < 0.012) break;
        vec3 p = uCam + rd*(t + ds*jit2);
        float dens = cloudDens(p, 1.0);
        if (dens > 0.002) {
          float l1 = cloudDens(p + uMoonDir*35.0, 0.0);
          float l2 = cloudDens(p + uMoonDir*110.0 + vec3(0.0, 8.0, 0.0), 0.0);
          float moonT = exp(-(l1*45.0 + l2*90.0)*SIG*0.55);
          float hf = clamp((p.y - CB)/(CT - CB), 0.0, 1.0);
          vec3 L = vec3(0.50, 0.64, 0.95)*0.115*moonT*ph*smoothstep(0.35, 0.9, hf + 0.25);
          L += vec3(0.0045, 0.0075, 0.016)*(0.25 + 0.75*hf*hf);
          L += (lightMap(p.xz, 6.0)*2.2 + vec3(0.010, 0.007, 0.014))*exp(-(p.y - CB)/85.0);
          vec3 fv = p - vec3(uFlash.x, 770.0, uFlash.y);
          L += uFlash.z*vec3(0.6, 0.7, 1.0)*(0.40*exp(-dot(fv, fv)/(240.0*240.0))*(0.5 + dens) + 0.035*exp(-length(fv.xz)/1500.0));
          float a = 1.0 - exp(-dens*SIG*ds);
          C += T*a*L; T *= 1.0 - a;
        }
        t += ds; ds *= 1.07;
      }
      vec3 pe = uCam + rd*t0;
      float Tf = exp(-fogTau(pe));
      vec3 fc = fogColAt(uCam + rd*(min(t0, 700.0)*0.5));
      col = col*T + C*Tf + (1.0 - T)*fc*(1.0 - Tf);
    }
  }
  fragColor = vec4(SAN(col*uW), 1.0);
}
'''

# ------------------------------------------------------------------ rain
RAIN_VS = COMMON + r'''
in vec2 in_pos;            // x: -1..1 across, y: 0..1 along
in vec4 i_p;
uniform mat4 uVPnext; uniform float uDt; uniform vec2 uRes; uniform float uBox; uniform float uRain;
out vec2 vQ; out float vA; out vec3 vP;
void main(){
  vec3 vr = vec3(1.6, -9.6, 0.9) + vec3(0.6*sin(i_p.w*40.0), -1.2*i_p.w, 0.6*cos(i_p.w*23.0));
  vec3 w = i_p.xyz + vr*uTime;
  vec3 rel = mod(w - uCam + uBox*0.5, uBox) - uBox*0.5;
  vec3 P = uCam + rel;
  vec4 A = uVP*vec4(P, 1.0);
  vec4 B = uVPnext*vec4(P + vr*uDt, 1.0);
  float ok = step(0.7, A.w)*step(0.7, B.w)*step(i_p.w, uRain)*step(P.y, CB - 10.0);
  vec2 a = A.xy/A.w, b = B.xy/B.w;
  vec2 dpx = (b - a)*uRes*0.5;
  float len = length(dpx);
  vec2 dir = dpx/max(len, 1e-4);
  // keep a minimum visible length
  float ext = max(2.5 - len, 0.0)*0.5;
  vec2 perp = vec2(-dir.y, dir.x);
  float dist = length(rel);
  float wpx = clamp(0.012/max(A.w, 0.5)*uRes.y*1.1, 0.9, 3.0);
  vec2 ppx = mix(-dir*ext, dpx + dir*ext, in_pos.y) + perp*in_pos.x*wpx;
  vec2 ndc = a + ppx/(uRes*0.5);
  float zndc = mix(A.z/A.w, B.z/B.w, in_pos.y);
  gl_Position = vec4(ndc, zndc, 1.0);
  if (ok < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  vQ = in_pos; vP = P;
  float fade = smoothstep(uBox*0.5, uBox*0.32, dist)*smoothstep(0.8, 2.5, dist);
  vA = fade*clamp(7.0/max(len, 2.5), 0.10, 1.0)*clamp(0.012/max(A.w, 0.5)*uRes.y/wpx, 0.15, 1.0);
}
'''
RAIN_FS = COMMON + r'''
in vec2 vQ; in float vA; in vec3 vP; out vec4 fragColor;
uniform sampler2D uScene; uniform sampler2D uDepth; uniform vec2 uRes; uniform float uW;
void main(){
  vec2 uv = gl_FragCoord.xy/uRes;
  float sd = texture(uDepth, uv).r;
  if (gl_FragCoord.z > sd) discard;
  vec3 tint = textureLod(uScene, uv, 4.0).rgb*1.4 + textureLod(uScene, uv, 6.5).rgb*1.2 + fogColAt(vP)*1.6 + vec3(0.004, 0.005, 0.007);
  float prof = 1.0 - vQ.x*vQ.x;
  fragColor = vec4(SAN(tint*prof*vA*uW*0.62), 0.0);
}
'''

# ------------------------------------------------------------------ volumetric beams
BEAM_VS = COMMON + r'''
in vec2 in_pos;
in vec3 i_o; in vec3 i_d; in vec3 i_lr; in vec3 i_col;
out vec2 vQ; out vec3 vCol; out vec3 vW; out vec2 vR; out float vLen; out vec3 vD;
void main(){
  vD = i_d;
  vec3 ax = i_o + i_d*(i_lr.x*in_pos.y);
  float r = mix(i_lr.y, i_lr.z, in_pos.y);
  vec3 side = normalize(cross(i_d, ax - uCam));
  vec3 w = ax + side*r*in_pos.x;
  vQ = in_pos; vCol = i_col; vW = w; vR = vec2(i_lr.y, r); vLen = i_lr.x;
  gl_Position = uVP*vec4(w, 1.0);
}
'''
BEAM_FS = COMMON + r'''
in vec2 vQ; in vec3 vCol; in vec3 vW; in vec2 vR; in float vLen; in vec3 vD; out vec4 fragColor;
uniform sampler2D uDepth; uniform vec2 uRes; uniform float uW; uniform vec2 uNF;
float lin(float d){ float z = d*2.0 - 1.0; return 2.0*uNF.x*uNF.y/(uNF.y + uNF.x - z*(uNF.y - uNF.x)); }
void main(){
  vec2 uv = gl_FragCoord.xy/uRes;
  float sd = lin(texture(uDepth, uv).r), fd = lin(gl_FragCoord.z);
  float soft = clamp((sd - fd)/(vR.y*1.2 + 0.4), 0.0, 1.0);
  float prof = POW(max(1.0 - vQ.x*vQ.x, 0.0), 1.6);
  float along = POW(1.0 - vQ.y, 1.2)*smoothstep(0.0, 0.015, vQ.y);
  float spread = POW(vR.x/vR.y, 0.55);
  float dens = clamp((0.00085*exp(-max(vW.y, 0.0)/300.0) + 0.00013)/0.0009, 0.0, 1.3)*(1.0 - smoothstep(CB - 60.0, CB + 30.0, vW.y));
  float n = 0.8 + 0.4*hash21(floor(gl_FragCoord.xy*0.5) + uTime*37.0);
  float headon = 1.0 - smoothstep(0.78, 0.96, abs(dot(normalize(vW - uCam), normalize(vD))));
  fragColor = vec4(SAN(vCol*prof*along*spread*dens*soft*n*headon*exp(-fogTau(vW))*uW), 0.0);
}
'''

# ------------------------------------------------------------------ post
DOWN_FS = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uTex; uniform vec2 uTexel; uniform float uFirst;
void main(){
  vec3 c = vec3(0.0);
  c += texture(uTex, vUV + uTexel*vec2(-1.0, -1.0)).rgb;
  c += texture(uTex, vUV + uTexel*vec2( 1.0, -1.0)).rgb;
  c += texture(uTex, vUV + uTexel*vec2(-1.0,  1.0)).rgb;
  c += texture(uTex, vUV + uTexel*vec2( 1.0,  1.0)).rgb;
  c *= 0.25;
  if (any(isnan(c)) || any(isinf(c))) c = vec3(0.0);
  if (uFirst > 0.5) { float l = max(c.r, max(c.g, c.b)); c *= 1.0/(1.0 + l*0.04); }
  fragColor = vec4(c, 1.0);
}
'''
UP_FS = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uLow; uniform sampler2D uCur; uniform vec2 uTexel; uniform float uWt;
void main(){
  vec3 c = vec3(0.0);
  c += texture(uLow, vUV + uTexel*vec2(-1.0, -1.0)).rgb + texture(uLow, vUV + uTexel*vec2(1.0, -1.0)).rgb
     + texture(uLow, vUV + uTexel*vec2(-1.0, 1.0)).rgb + texture(uLow, vUV + uTexel*vec2(1.0, 1.0)).rgb;
  c += 2.0*(texture(uLow, vUV + uTexel*vec2(-1.0, 0.0)).rgb + texture(uLow, vUV + uTexel*vec2(1.0, 0.0)).rgb
     + texture(uLow, vUV + uTexel*vec2(0.0, -1.0)).rgb + texture(uLow, vUV + uTexel*vec2(0.0, 1.0)).rgb);
  c += 4.0*texture(uLow, vUV).rgb;
  c /= 16.0;
  fragColor = vec4(c + texture(uCur, vUV).rgb*uWt, 1.0);
}
'''
STREAK_FS = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uTex; uniform vec2 uStep; uniform float uThresh;
void main(){
  vec3 c = vec3(0.0); float ws = 0.0;
  for (int i = -8; i <= 8; i++) {
    float w = exp(-float(i*i)/22.0);
    vec3 s = texture(uTex, vUV + uStep*float(i)).rgb;
    if (uThresh > 0.0) { float l = max(s.r, max(s.g, s.b)); s *= smoothstep(uThresh, uThresh*2.5, l); }
    c += s*w; ws += w;
  }
  fragColor = vec4(c/ws, 1.0);
}
'''
FINAL_FS = r'''
#version 330 core
#define POW(x, y) pow(max((x), 0.0), (y))
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uAcc; uniform sampler2D uBloom; uniform sampler2D uStreak; uniform sampler2D uTitle;
uniform float uExpo; uniform float uFade; uniform float uFrame; uniform float uTitleA; uniform vec2 uRes;
float hash21(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y)*p3.z); }
vec3 aces(vec3 x){ return clamp((x*(2.51*x + 0.03))/(x*(2.43*x + 0.59) + 0.14), 0.0, 1.0); }
void main(){
  vec2 uv = vec2(vUV.x, 1.0 - vUV.y);
  vec2 c = uv - 0.5;
  float r2 = dot(c*vec2(1.0, 0.5625), c*vec2(1.0, 0.5625));
  float ca = 0.010*r2;
  vec3 hdr;
  hdr.r = texture(uAcc, 0.5 + c*(1.0 + ca)).r;
  hdr.g = texture(uAcc, uv).g;
  hdr.b = texture(uAcc, 0.5 + c*(1.0 - ca)).b;
  if (any(isnan(hdr)) || any(isinf(hdr))) hdr = vec3(0.0);
  vec3 bl = texture(uBloom, uv).rgb;
  vec3 st = texture(uStreak, uv).rgb;
  hdr = hdr + bl*(0.50/8.5) + st*vec3(0.35, 0.55, 1.0)*0.06;
  hdr *= uExpo;
  hdr *= 1.0 - 0.42*smoothstep(0.08, 0.42, r2);
  vec3 col = aces(hdr*0.9);
  // grade: cool shadows, warm highlights, slight saturation lift
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(l), col, 1.12);
  col += vec3(-0.004, 0.004, 0.016)*(1.0 - smoothstep(0.0, 0.35, l));
  col = POW(max(col, 0.0), vec3(1.0/2.2));
  col = mix(col, col*col*(3.0 - 2.0*col), 0.25);
  float tt = texture(uTitle, vUV).r*uTitleA;
  col = mix(col, vec3(0.92, 0.97, 1.0), tt*0.92);
  col += (hash21(gl_FragCoord.xy + uFrame*7.31) - 0.5)*0.020;
  col *= uFade;
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
'''
