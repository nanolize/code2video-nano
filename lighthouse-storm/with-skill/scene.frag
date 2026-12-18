uniform sampler2DArray uA, uB;
uniform sampler3D uN;
uniform sampler2D uF, uO, uH, uZ, uK, uX;
uniform mat3 uCam;
uniform vec3 uRo, uBeam;
uniform vec4 uFl, uSun;
uniform vec2 uRes, uTit;
uniform float uT, uFoc, uStorm, uFade, uBd;
uniform int uNb;
const vec3 PL = vec3(0, 71.9, 0), WIND = vec3(-.8, 0, -.6), FLC = vec3(.7, .82, 1), SUNC = vec3(1, .52, .22), LAMP = vec3(1, .82, .55);
const vec4 LS = vec4(1800, 420, 97, 23);
const float TAU = 6.2831853;
#define sat(x) clamp(x, 0., 1.)
#define fall(a, b, x) (1. - smoothstep(a, b, x))
#define AMB mix(vec3(.017, .025, .04), vec3(.06, .07, .11), uSun.w)

float h21(vec2 p){ vec3 q = fract(p.xyx*.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y)*q.z); }
vec4 proj(vec3 w){ vec3 v = (w - uRo)*uCam; return vec4(v.x*uFoc*uRes.y/uRes.x, v.y*uFoc, v.z*1.00002 - .6, v.z); }
float flashAt(vec3 p){ p -= uFl.xyz; return uFl.w/(1. + dot(p, p)/4e6); }
vec3 beamAt(vec3 p){
  vec3 d = p - PL; float a = dot(d, uBeam), w = .8 + abs(a)*.014;
  return LAMP*350.*exp(-(dot(d, d) - a*a)/(w*w) - abs(a)/800.)/(w*w);
}
vec3 skyBase(vec3 rd){
  float h = sat(rd.y), sd = sat(dot(rd, uSun.xyz));
  vec3 hz = vec3(.09, .12, .2) + vec3(.3, .12, .1)*sd*sd + vec3(1.2, .45, .08)*pow(sd, 8.);
  vec3 dawn = mix(hz, vec3(.025, .05, .13), pow(h, .35)) + SUNC*(pow(sd, 3000.)*30. + pow(sd, 150.)*.5);
  return mix(AMB*mix(2.6, .9, pow(h, .4)), dawn, uSun.w) + FLC*uFl.w*(.03 + .3*pow(sat(dot(rd, normalize(uFl.xyz - uRo))), 6.));
}
vec3 skyLow(vec3 ro, vec3 rd){
  vec3 p = ro + rd*(700. - ro.y)/max(rd.y, .03), f = p - uFl.xyz;
  float n = textureLod(uN, vec3(p.xz*2e-4, .37) + WIND*uT*.003, 1.).r;
  vec3 cl = AMB*(.5 + n) + FLC*uFl.w*2.5/(1. + dot(f, f)/9e5) + SUNC*uSun.w*.2*n;
  return mix(skyBase(rd), cl, sat(n*3. - .9)*smoothstep(0., .25, rd.y)*(1. - .6*uSun.w));
}
vec3 fog(vec3 c, vec3 ro, vec3 rd, float t){
  float k = rd.y/15.; k += step(abs(k), 1e-4)*2e-4;
  float od = (t/2600. + exp(-max(ro.y, 0.)/15.)*(1. - exp(-k*t))/k/420.)*(.12 + .88*uStorm);
  return mix(skyBase(normalize(vec3(rd.x, abs(rd.y) + .02, rd.z))) + FLC*flashAt(ro + rd*min(t, 600.))*.12, c, exp(-od));
}
vec2 foot(vec2 p){ vec2 a = vec2(0, -8), b = vec2(420, -170); float u = sat(dot(p - a, b)/dot(b, b)); return vec2(length(p - a - b*u) - 22. - 60.*u - 10.*cos(9.*u), u); }
float reef(vec3 p){
  float d = length((p - vec3(20, 0, 62))*vec3(1, .8, 1.2)) - 10.;
  d = min(d, length((p - vec3(48, -1, 34))*vec3(1, 1.1, .8)) - 7.);
  d = min(d, length((p - vec3(-40, -1, 50))*vec3(.8, 1, 1)) - 8.);
  d = min(d, length((p - vec3(-8, -2, 84))*vec3(1, 1.3, 1)) - 5.);
  return min(d, length(p - vec3(-30, -2, 92)) - 6.);
}

#ifdef VERT
#if SCENE == 0
in vec3 p; out vec3 vW; out vec2 vQ;
void main(){  // p.z = 0: screen-projected grid, 1: fine patch around the camera
  vec3 rd = uCam*normalize(vec3(p.x*uRes.x/uRes.y, p.y, uFoc));
  float h = max(uRo.y, 6.), t = min(h/max(-rd.y, 1e-4), 12000.), f = mix(8.*t/(uFoc*uRes.y)*sqrt(t/h), .1, p.z);
  vQ = uRo.xz + mix(rd.xz*t, p.xy, p.z); vec3 d = vec3(0);
  for(int c = 0; c < 3; c++) d += textureLod(uA, vec3(vQ/LS[c], c), log2(f*256./LS[c])).xyz;
  vW = vec3(vQ.x, 0, vQ.y) + d; gl_Position = proj(vW);
}
#elif SCENE == 2
in vec4 a, b; in vec3 c; out vec3 vP; out float vA;
void main(){
  float tau = uT - a.w, l = tau/c.y; vec3 vt = WIND*11. + vec3(0, -mix(9.81, 2., step(1., b.w))/b.w, 0);
  vP = a.xyz + vt*tau + (b.xyz - vt)*(1. - exp(-b.w*tau))/b.w;
  gl_Position = proj(vP);
  float s = c.x*(1. + tau*(b.w - .45)*.7)*uFoc*uRes.y*.5/max(gl_Position.w, .5);
  vA = step(0., tau)*step(l, 1.)*step(-1., vP.y)*smoothstep(0., .06, l)*fall(.4, 1., l)*c.z*min(1., s*s/9.);
  gl_PointSize = clamp(s, 3., 400.);
  if(vA <= 0.) gl_Position = vec4(2, 2, 2, 1);
}
#else
in vec2 p;
void main(){ gl_Position = vec4(p, 0, 1); }
#endif

#elif SCENE == 0
in vec3 vW; in vec2 vQ; out vec4 O;
float spc(vec3 n, vec3 v, vec3 l, float a){ float d = sat(dot(n, normalize(l + v))), k = d*d*(a*a - 1.) + 1.; return a*a/(3.1416*k*k); }
void main(){
  vec3 rd = vW - uRo; float t = length(rd); rd /= t;
  vec4 s = vec4(0), fo = vec4(0);
  for(int c = 0; c < 4; c++){ vec3 uv = vec3(vQ/LS[c], c); s += texture(uB, uv); fo[c] = texture(uA, uv).a; }
  float J = (1. + s.z)*(1. + s.w), rough = .05 + .2*sat(t/1200.), fl = flashAt(vW), sunI = uSun.w*sat(uSun.y*30. + .4);
  vec3 n = normalize(vec3(-s.x/max(1. + s.z, .3), 1, -s.y/max(1. + s.w, .3))), R = reflect(rd, n), ll = PL - vW;
  float fr = .02 + .98*pow(1. - sat(dot(n, -rd)), 5.);
  R.y = abs(R.y) + .015;
  vec3 E = AMB*3. + FLC*fl*5. + SUNC*sunI + beamAt(vW)*.3;
  vec3 c = mix(vec3(.012, .05, .058)*E*(1. + 2.*sat(vW.y*.12 + .2)), skyLow(vW, normalize(R)), fr);
  c += fr*(FLC*fl*8.*spc(n, -rd, normalize(uFl.xyz - vW), rough + .1) + SUNC*sunI*4.*spc(n, -rd, uSun.xyz, rough) + LAMP*5e3/(dot(ll, ll) + 400.)*spc(n, -rd, normalize(ll), rough));
  float sh = min(foot(vW.xz).x, reef(vec3(vW.x, 0, vW.z)));
  float fm = fo.x + (fo.y*.8 + fo.z*.6)*sat(1.7 - J*1.3) + sat((.5 - J)*2.) + fall(0., 12., sh)*(.6 + .4*sin(sh*.8 - uT*2.));
  float fd = texture(uF, vQ*.06).r*.6 + texture(uF, vQ*.013).g*.4;
  fm += .5*uStorm*smoothstep(.62, .85, texture(uF, vec2(dot(vQ, vec2(.6, -.8))*.035, dot(vQ, WIND.xz)*.0035)).g)*(.5 + fd);
  c = mix(c, vec3(.8, .86, .9)*E*(.3 + .15*fd), smoothstep(.3, .9, fm*.9 + (fd - .5)*.8));
  O = vec4(c, t);
}

#elif SCENE == 1
layout(location = 0) out vec4 O; layout(location = 1) out float Z;
float cden(vec3 p){
  vec3 q = p*2e-4 + WIND*uT*.003; float y = (p.y - 600.)/1400.;
  float cov = .36 + uSun.w*(.1 + .25*smoothstep(1500., 7000., dot(p.xz - uRo.xz, uSun.xz)));
  return max((textureLod(uN, q, 0.).r*.7 + textureLod(uN, q*3.7, 0.).g*.3)*smoothstep(0., .2, y)*fall(.5, 1., y) - cov, 0.)*.02;
}
vec4 clouds(vec3 ro, vec3 rd, float dth){
  float sd = .04 + .96*pow(sat(dot(rd, uSun.xyz)), 2.);
  float t0 = (600. - ro.y)/rd.y, dt = 1400./rd.y/36., T = 1.; vec3 c = vec3(0), ld = normalize(mix(vec3(0, 1, 0), uSun.xyz + vec3(0, .15, 0), uSun.w));
  for(int i = 0; i < 36 && T > .02; i++){
    vec3 p = ro + rd*(t0 + dt*(float(i) + dth)), f = p - uFl.xyz; float d = cden(p);
    if(d > 0.){
      float sh = exp(-cden(p + ld*220.)*320.), a = 1. - exp(-d*dt);
      c += T*a*(AMB*(.4 + 2.2*sh)*(1. - .55*uSun.w) + FLC*uFl.w*(1.5 + 3.*sh)/(1. + dot(f, f)/9e5) + SUNC*uSun.w*sh*sd*1.8); T *= 1. - a;
    }
  }
  return vec4(c, T);
}
#define M(e, i) if(e < r.x) r = vec2(e, i);
vec2 map(vec3 p){
  vec2 f = foot(p.xz); float n1 = (textureLod(uN, p*vec3(.004, .012, .004), 0.).b - .5)*smoothstep(8., 30., length(p.xz)), n2 = textureLod(uN, p*.031, 0.).a - .5, n3 = textureLod(uN, p*.11, 0.).g - .5;
  float a = f.x + p.y*.2 - 5. + n1*26. + n2*4. + n3*1.2, b = p.y - 38.*(.62 + .38*cos(9.*f.y))*(1. - .35*f.y) - n1*14. - n2*2., h = max(4. - abs(a - b), 0.);
  vec2 r = vec2(min(max(a, b) + h*h/16., reef(p) + n1*4. + n2*4. + n3*2.)*.5, 1);
  vec3 q = p - vec3(0, 37.5, 0); float l = length(q.xz), an = atan(q.z, q.x);
  if(l < 12. && q.y < 46.){
    M(max(l - mix(4.6, 3., sat(q.y/32.)), abs(q.y - 14.) - 18.), 2.)
    M(max(l - 2.1, abs(q.y - 34.4) - 1.9), 3.)
    float a1 = mod(an, TAU/18.) - TAU/36., a2 = mod(an, TAU/8.) - TAU/16.;
    float e = max(l - 4.3, abs(q.y - 32.2) - .22);
    e = min(e, max(length(vec2(l*cos(a1) - 4.05, l*sin(a1))) - .05, abs(q.y - 33.) - .6));
    e = min(e, length(vec2(l - 4.05, q.y - 33.6)) - .06);
    e = min(e, max(length(vec2(l*cos(a2) - 2.13, l*sin(a2))) - .09, abs(q.y - 34.4) - 1.9));
    e = min(e, max((l + (q.y - 36.3)*1.2 - 2.8)*.64, 36.3 - q.y));
    e = min(e, min(length(q - vec3(0, 38.9, 0)) - .3, max(l - .05, abs(q.y - 39.9) - 1.)));
    M(e, 4.)
  } else r.x = min(r.x, max(l - 11., q.y - 45.));
  q = p - vec3(-14, 39.6, -4); vec3 bq = abs(q) - vec3(5.5, 2.4, 3.5), cq = abs(q - vec3(3, 5, 0)) - vec3(.5, 1.6, .5);
  M(min(length(max(bq, 0.)) + min(max(bq.x, max(bq.y, bq.z)), 0.), max(cq.x, max(cq.y, cq.z))), 5.)
  M(max(max(abs(q.z)*.6 + (q.y - 2.4)*.8 - 2.4, abs(q.x) - 6.), 2.3 - q.y), 6.)
  return r;
}
vec3 shade(vec3 p, vec3 rd, float t, float m){
  vec3 n = vec3(0), kv = uFl.xyz - p, ll = PL - p, q = p - vec3(0, 37.5, 0), h = p - vec3(-14, 39.6, -4); float ao = 0., sh = 1., st = .5;
  for(int i = 0; i < 6; i++){
    vec3 e = .5773*(2.*vec3(((i + 3) >> 1) & 1, (i >> 1) & 1, i & 1) - 1.), o = e*max(.02, .001*t);
    if(i == 4) n = normalize(n);
    if(i > 3) o = n*(float(i)*2.3 - 8.5);
    float d = map(p + o).x;
    if(i < 4) n += e*d; else ao += d/(float(i)*2.3 - 8.5);
  }
  float sunI = uSun.w*sat(uSun.y*30. + .4), key = uFl.w*6./(1. + dot(kv, kv)/4e6);
  vec3 kd = normalize(mix(uSun.xyz, normalize(kv), step(.01, uFl.w)));
  if(key + sunI > .01) for(int i = 0; i < 24 && sh > .01; i++){ float d = map(p + n*.15 + kd*st).x; sh = min(sh, 8.*d/st); st += clamp(d, .3, 12.); }
  float nz = textureLod(uN, p*.07, 0.).g, gl = .3;
  vec3 alb = vec3(.07, .065, .06)*(.5 + 1.3*nz), em = vec3(0);
  alb = mix(alb, vec3(.03, .05, .02), smoothstep(.7, .9, n.y)*step(30., p.y));
  alb = mix(alb, vec3(.5, .55, .6), fall(0., 4., p.y)*.6*nz);
  if(m > 1.5){
    float an = atan(q.z, q.x);
    alb = mix(vec3(.62), vec3(.5, .07, .05), step(abs(q.y - 16.), 4.5))*(.7 + .6*nz)*(1. - .9*step(abs(q.y - 1.), 1.4)*step(abs(an - 2.2), .16) - .9*step(abs(q.y - 10.), .8)*step(abs(an - 1.6), .1)); gl = .1;
    em = vec3(1, .6, .25)*2.*step(abs(q.y - 25.), .9)*step(abs(an - 1.95), .13);
  }
  if(m > 2.5) em = LAMP*(5. + 500.*pow(abs(dot(uBeam, rd)), 300.));
  if(m > 3.5){ alb = vec3(.025); gl = .6; em = vec3(0); }
  if(m > 4.5){
    alb = vec3(.42, .4, .36)*(.6 + .8*nz); gl = .05;
    em = vec3(1, .58, .22)*2.5*step(abs(h.y + .1), .75)*(step(abs(abs(h.x) - 2.6), .7)*step(3.4, h.z) + step(abs(h.z), .8)*step(h.x, -5.4));
  }
  if(m > 5.5){ alb = vec3(.06, .055, .06); em = vec3(0); }
  vec3 c = alb*((AMB*4. + FLC*uFl.w*.25)*(.35 + .65*n.y)*sat(.2 + ao*.7) + (FLC*key + SUNC*sunI*1.5)*sat(sh)*(sat(dot(n, kd)) + gl*4.*pow(sat(dot(n, normalize(kd - rd))), 30.))
    + LAMP*60.*sat(dot(n, ll))/(dot(ll, ll) + 9.)/length(ll));
  return c + em;
}
vec3 beamVol(vec3 ro, vec3 rd, float tm, float dth){
  vec3 w0 = ro - PL; float b = dot(rd, uBeam), d = dot(rd, w0), e = dot(uBeam, w0), den = max(1. - b*b, 1e-4);
  float tc = (b*e - d)/den, hw = 3./sqrt(den); hw *= .8 + (abs(e - b*d)/den + hw*2.)*.014;
  float t0 = clamp(tc - hw, 0., tm), t1 = clamp(tc + hw, 0., tm), dl = -d, D = max(length(w0 + rd*dl), .05);
  float ta = atan((t0 - dl)/D), tb = atan((t1 - dl)/D); vec3 s = vec3(0);
  for(int i = 0; i < 24; i++){
    float x = D*tan(mix(ta, tb, (float(i) + dth)/24.)); vec3 p = ro + rd*(dl + x), l = normalize(p - PL);
    float g = .4, ph = .25 + (1. - g*g)/pow(1. + g*g + 2.*g*dot(l, rd), 1.5);
    s += beamAt(p)*ph*(.5 + textureLod(uN, p*.03 + WIND*uT*.05, 0.).g)*(1. + 2.*exp(-max(p.y, 0.)/12.))*(D*D + x*x);
  }
  return s*(tb - ta)/D/24.*.0012*(.3 + .7*uStorm);
}
vec3 rain(vec3 ro, vec3 rd, float tm){
  vec3 v = normalize(WIND - vec3(0, 1.1, 0)), c = vec3(0); vec2 vp = vec2(dot(v, uCam[0]), dot(v, uCam[1])); float vl = length(vp), fp = uFoc*uRes.y*.5, cz = dot(rd, uCam[2]);
  vp /= vl;
  for(int i = 0; i < 6; i++){
    float d = 2.2*exp2(float(i)*.95)/cz, cw = max(.04, d*6./fp), hw = 1.5*d/(fp*cw);
    if(d > tm) break;
    vec3 p = ro + rd*d, ll = PL - p; vec2 q = vec2(dot(p, uCam[0]), dot(p, uCam[1]));
    float u = (q.x*vp.y - q.y*vp.x)/cw, ix = floor(u), s = (dot(q, vp) - 13.*vl*uT*(1. + .3*h21(vec2(ix, i))))/(1.2 + .4*float(i)) + h21(vec2(i, ix))*17., fy = fract(s);
    c += (AMB*2. + FLC*flashAt(p)*2. + beamAt(p)*.6 + LAMP*30./(dot(ll, ll) + 30.))*step(h21(vec2(ix, floor(s)) + float(i)*7.), .55)
      *fall(hw*.4, hw, abs(fract(u) - .5))*smoothstep(0., .05, fy)*fall(.2, .3, fy)*.3/(1. + .35*float(i));
  }
  return c*sat(uStorm*1.4 - .4);
}
void main(){
  vec2 fc = gl_FragCoord.xy; vec3 rd = uCam*normalize(vec3((2.*fc - uRes)/uRes.y, uFoc)), col, lv = PL - uRo;
  float dth = fract(dot(fc, vec2(.7548776662, .569840291)) + uT*3.7), tm = 3e4, m = 0., ts = -1., ld = length(lv);
  vec4 oc = texelFetch(uO, ivec2(fc), 0);
  if(oc.a > 0.) tm = oc.a;
  vec3 sc = uRo - vec3(210, 20, -75); float b = dot(sc, rd), h = b*b - dot(sc, sc) + 16e4;
  if(h > 0.){
    h = sqrt(h); float t = max(-b - h, 0.), te = min(tm, h - b);
    for(int i = 0; i < 120 && t < te; i++){ vec2 d = map(uRo + rd*t); if(d.x < 8e-4*t){ ts = t; m = d.y; break; } t += d.x; }
  }
  if(ts > 0.){ tm = ts; col = fog(shade(uRo + rd*ts, rd, ts, m), uRo, rd, ts); }
  else if(oc.a > 0.) col = fog(oc.rgb, uRo, rd, tm);
  else if(rd.y > .004){
    vec4 cl = clouds(uRo, rd, h21(fc + fract(uT*vec2(3.7, 5.3))*400.)); col = fog(skyBase(rd)*cl.a + cl.rgb, uRo, rd, (600. - uRo.y)/rd.y);
    if(uNb > 0){
      float e = 0.;
      for(int i = 0; i < uNb; i++){
        vec4 s = texelFetch(uK, ivec2(i, 0), 0); vec2 pa = fc - s.xy, ba = s.zw - s.xy; float d = length(pa - ba*sat(dot(pa, ba)/dot(ba, ba)));
        e += texelFetch(uK, ivec2(i, 1), 0).r*(exp(-d*d*.3) + .05/(1. + d*d*.01));
      }
      col += FLC*e*uFl.w*30.*exp(-uBd/4000.);
    }
  } else col = skyBase(normalize(vec3(rd.x, .02, rd.z)));
  col += beamVol(uRo, rd, min(tm, 4000.), dth) + rain(uRo, rd, tm);
  if(tm > ld - 3.) col += LAMP*(.25 + 40.*pow(abs(dot(uBeam, lv/ld)), 300.))/(1. + (1. - dot(rd, lv/ld))*3e4)*exp(-ld/900.);
  O = vec4(col, 1); Z = tm;
}

#elif SCENE == 2
in vec3 vP; in float vA; out vec4 O;
void main(){
  vec2 d = gl_PointCoord*2. - 1.; float r = dot(d, d);
  if(r > 1.) discard;
  vec3 rd = vP - uRo, ll = PL - vP; float t = length(rd); rd /= t;
  float a = vA*(1. - r)*(1. - r)*(.25 + 1.5*textureLod(uN, vP*.13, 0.).a)*sat((texelFetch(uZ, ivec2(gl_FragCoord.xy), 0).r - t)*.6 + .3);
  vec3 c = vec3(.75, .8, .85)*(AMB*4.5 + FLC*flashAt(vP)*5. + SUNC*uSun.w*sat(uSun.y*30. + .4) + beamAt(vP)*.3 + LAMP*40./(dot(ll, ll) + 50.));
  O = vec4(fog(c, uRo, rd, t)*a, a);
}

#else
out vec4 O;
void main(){
  vec2 uv = gl_FragCoord.xy/uRes; vec3 c = textureLod(uH, uv, 0.).rgb, b = vec3(0);
  for(int i = 2; i < 8; i++) for(int j = 0; j < 4; j++) b += textureLod(uH, uv + (vec2(j & 1, j >> 1) - .5)*exp2(float(i))*.6/uRes, float(i)).rgb;
  c = (c + b/24.*.12)*uFade*(1. - .7*dot(uv - .5, uv - .5));
  c = pow(sat(c*(2.51*c + .03)/(c*(2.43*c + .59) + .14)), vec3(.4545));
  float l = dot(c, vec3(.3, .6, .1));
  c += vec3(-.006, .002, .01)*(1. - l) + (h21(gl_FragCoord.xy + fract(uT*7.31)*500.) - .5)*.018*(1. - .6*l);
  O = vec4(mix(c, vec3(.9, .94, 1), dot(texture(uX, uv).rg, uTit)), 1);
}
#endif
