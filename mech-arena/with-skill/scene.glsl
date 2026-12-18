// P: 0 shadow depth, 1 PBR mesh, 2 sky+AO+fog composite, 3 particles, 4 bloom blur, 5 final grade+HUD
uniform mat4 VP, LVP, IVP; uniform vec3 CAM, SUN, CR, CU; uniform vec2 RES; uniform float T, PRJ;
const float NEAR = .5, FAR = 1500.;
float lin(float d){ return NEAR*FAR/(FAR - d*(FAR - NEAR)); }
float h3(vec3 p){ p = fract(p*.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y)*p.z); }
float vn(vec3 p){
  vec3 i = floor(p), f = fract(p); f = f*f*(3. - 2.*f);
  return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fbm(vec3 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++){ s += a*vn(p); p = p*2.03 + 5.; a *= .5; } return s; }
vec3 sky(vec3 d, float r){
  float s = max(dot(d, SUN), 0.), y = max(d.y, 0.);
  vec3 c = mix(vec3(1., .5, .22), vec3(.07, .17, .36), pow(y, .42));
  if (r < .5) c = mix(c, mix(vec3(.16, .13, .2), vec3(1.3, .55, .3), pow(s, 3.)), .75*smoothstep(.42, .75, fbm(vec3(d.xz/(y + .1)*.9 + T*.004, 3.)))*(1. - r)*smoothstep(0., .12, d.y));
  c += vec3(1., .5, .18)*(pow(s, 6.)*.6 + pow(s, mix(1400., 10., r))*mix(40., .7, r));
  return mix(c, vec3(.11, .09, .085), smoothstep(.02, -.25, d.y));
}
#ifdef VERT
#if P < 2
in vec3 p, nf; in vec4 m0, m1, m2; in vec3 col, par; in vec2 shp;
out vec3 wp, wn, q, ed, vc, vpar; out float rnd;
void main(){
  vec3 l = p, n = nf, ap = abs(p); float tp = 1. - shp.y*(p.y*.5 + .5);
  if (shp.x > 1.5){ l = normalize(p); n = l; ap = vec3(-1e3); }
  else if (shp.x > .5){
    vec2 c = p.xz*max(ap.x, ap.z)/max(length(p.xz), 1e-5); l.xz = c; ap = vec3(length(c), ap.y, -1e3);
    if (nf.y == 0.) n = vec3(c.x, 0, c.y);
  }
  l.xz *= tp;
  vec3 s = vec3(length(vec3(m0.x, m1.x, m2.x)), length(vec3(m0.y, m1.y, m2.y)), length(vec3(m0.z, m1.z, m2.z)));
  wp = vec3(dot(m0, vec4(l, 1)), dot(m1, vec4(l, 1)), dot(m2, vec4(l, 1)));
  n /= s*s; wn = vec3(dot(m0.xyz, n), dot(m1.xyz, n), dot(m2.xyz, n));
  q = l*s; ed = s*(1. - ap); vc = col; vpar = par; rnd = shp.x;
#if P == 0
  gl_Position = LVP*vec4(wp, 1);
#else
  gl_Position = VP*vec4(wp, 1);
#endif
}
#elif P == 3
in vec2 p; in vec4 pc, pv; in vec2 pk; in vec3 col;
out vec2 uv; out vec4 vv; out vec3 vc;
void main(){
  uv = p; vc = col; vv = vec4(pv.w, pk.x, pk.y, pc.w);
  vec3 w = pc.xyz + (CR*p.x + CU*p.y)*pc.w;
  if (pk.x == 5.) w = pc.xyz + vec3(p.x, 0, p.y)*pc.w;
  if (pk.x == 2.) w = pc.xyz - pv.xyz*.03*(p.y*.5 + .5) + normalize(cross(pv.xyz + 1e-3, pc.xyz - CAM))*pc.w*p.x;
  gl_Position = VP*vec4(w, 1);
}
#else
in vec2 p;
void main(){ gl_Position = vec4(p, 0, 1); }
#endif
#else
out vec4 o;
#if P == 0
void main(){}
#elif P == 1
in vec3 wp, wn, q, ed, vc, vpar; in float rnd;
uniform sampler2DShadow SH; uniform vec4 LP[12], LC[12], SC[6]; uniform int NL;
vec3 brdf(vec3 N, vec3 V, vec3 L, vec3 dif, vec3 F0, float r){
  vec3 H = normalize(V + L); float nl = max(dot(N, L), 0.), nv = max(dot(N, V), 1e-3), nh = clamp(dot(N, H), 0., 1.), a = r*r, a2 = a*a, k = (r + 1.)*(r + 1.)/8., q = nh*nh*(a2 - 1.) + 1.;
  float D = a2/(3.1416*q*q), G = .25/((nv*(1. - k) + k)*(nl*(1. - k) + k));
  return (dif/3.1416 + D*G*(F0 + (1. - F0)*pow(clamp(1. - dot(H, V), 0., 1.), 5.)))*nl;
}
void main(){
  vec3 V = normalize(CAM - wp), N = cross(dFdx(wp), dFdy(wp)); if (dot(N, V) < 0.) N = -N;
  N = normalize(N + V*1e-9);
  if (rnd > .5) N = normalize(wn);
  float kind = vpar.x, metal = vpar.y, rough = vpar.z, e = max(min(ed.x, ed.y), min(max(ed.x, ed.y), ed.z));
  float n2 = vn(q*9.), n1 = n2; if (kind < 5.5) n1 = fbm(q*1.7 + 7.);
  float wear = smoothstep(.09, .01, e + (n1 - .5)*.16);
  vec3 alb = vc, em = vec3(0), fm = step(ed, vec3(.002));
  if (kind < .5){
    vec3 g = abs(fract(q*.7 + .25) - .5)/.7 + fm; if (rnd > .5) g.xz = vec2(1);
    alb = mix(alb*(.7 + .6*n1), vec3(.02), .85*smoothstep(.045, .02, min(g.x, min(g.y, g.z))));
    alb = mix(alb, vec3(.62, .6, .57), wear); metal = mix(metal, 1., wear); rough = mix(rough + n2*.12, .3, wear);
  } else if (kind < 1.5){
    alb *= .55 + .9*n1; rough = clamp(rough + (n2 - .5)*.25 - wear*.15, .15, 1.); alb += wear*.25;
  } else if (kind < 2.5){
    alb *= .5 + .8*fbm(q*.55); alb *= 1. - .5*smoothstep(.5, .7, fbm(q*vec3(.5, .09, .5) + 3.));
    alb *= 1. - .45*smoothstep(.012, 0., abs(fbm(q*.8 + 20.) - .5)); alb = mix(alb, vec3(.55, .53, .5), wear*.6);
    vec2 sm = abs(fract(vec2(q.y/2.4, (q.x + q.z)/4.8 + .5*floor(q.y/2.4))) - .5)*vec2(2.4, 4.8); alb *= 1. - .4*smoothstep(.05, .02, min(sm.x, sm.y));
  } else if (kind < 3.5){
    float u = (q.x*(1. - fm.x) + q.z*(1. - fm.z))*(1. - step(.5, rnd)), rs = smoothstep(.55, .75, fbm(q*1.3 + 11.) + .3*smoothstep(1.2, -2.6, q.y) + wear*.5);
    alb *= (.75 + .3*sin(u*6.))*(.7 + .5*n1); alb = mix(alb, vec3(.13, .05, .02)*(.7 + .6*n1), rs); rough = mix(.5, .92, rs); metal = mix(.5, 0., rs);
  } else if (kind < 4.5){
    alb = mix(vec3(.025), vc, step(.5, fract((q.x + q.y + q.z)*.42)))*(.45 + .9*n1); alb = mix(alb, vec3(.3, .29, .28), wear);
  } else if (kind < 5.5){ em = vc; alb = vec3(0); }
  else {
    vec2 g = wp.xz, pg = abs(fract(g/8.) - .5)*8.; float r = length(g), m = max(abs(g.x), abs(g.y)), wn2 = fbm(vec3(g*.8, 5.));
    alb = vec3(.2, .2, .21)*(.45 + .6*vn(vec3(g*.22, 0.)) + .4*vn(vec3(g*.9, 1.)))*(1. - .55*smoothstep(.14, .04, 4. - max(pg.x, pg.y)));
    float mk = max(smoothstep(.45, .3, abs(r - 14.)), max(smoothstep(.35, .2, abs(g.x))*step(14., r), smoothstep(.5, .35, abs(m - 52.))));
    mk = max(mk, step(.5, fract((g.x + g.y)*.18))*step(abs(g.y), 8.)*step(40., abs(g.x))*step(abs(g.x), 51.)*.7);
    alb = mix(alb, mix(vec3(.7, .66, .55), vec3(.75, .5, .05), step(40., abs(g.x))*step(abs(g.y), 8.)), mk*smoothstep(.3, .55, wn2 + .2)*step(m, 56.));
    alb = mix(alb, vec3(.1, .085, .07)*(.6 + wn2), smoothstep(57., 60., m));
    float pd = smoothstep(.56, .64, .65*vn(vec3(g*.06, 9.)) + .35*vn(vec3(g*.17, 4.)))*step(m, 57.); rough = mix(.8 - .3*wn2, .05, pd); alb *= 1. - .6*pd;
    for (int i = 0; i < 6; i++){
      float s = smoothstep(1., .25, length(g - SC[i].xy)/SC[i].z + (n1 - .5)*.6);
      alb *= 1. - .9*s; rough = mix(rough, .95, s); em += vec3(1., .22, .03)*s*s*SC[i].w*wn2*3.;
    }
  }
  vec3 F0 = mix(vec3(.04), alb, metal), dif = alb*(1. - metal);
  vec4 lp = LVP*vec4(wp + N*.12, 1); vec3 sc = lp.xyz*.5 + .5; float sh = 0.;
  for (int i = 0; i < 9; i++) sh += texture(SH, vec3(sc.xy + (vec2(i%3, i/3) - 1.)*1.4/4096., sc.z - .0012));
  sh = mix(sh/9., 1., step(.5, max(abs(sc.x - .5), abs(sc.y - .5))));
  vec3 c = brdf(N, V, SUN, dif, F0, rough)*vec3(9., 5.3, 2.8)*sh + em;
  for (int i = 0; i < NL; i++){
    vec3 d = LP[i].xyz - wp; float l = length(d), at = max(1. - l/LP[i].w, 0.);
    c += brdf(N, V, d/l, dif, F0, max(rough, .25))*LC[i].rgb*at*at;
  }
  float nv = clamp(dot(N, V), 0., 1.);
  c += dif*mix(vec3(.2, .13, .1), vec3(.3, .42, .62), N.y*.5 + .5)*.9;
  c += sky(reflect(-V, N), rough)*(F0 + (max(vec3(1. - rough), F0) - F0)*pow(1. - nv, 5.))*(1. - .6*rough)*(.35 + .65*sh);
  o = vec4(c, 1);
}
#elif P == 2
uniform sampler2D A, D;
void main(){
  vec2 uv = gl_FragCoord.xy/RES; float d = texture(D, uv).r, z = lin(d), ao = 0., a0 = h3(vec3(gl_FragCoord.xy, 1.))*6.283;
  vec4 w = IVP*vec4(uv*2. - 1., d*2. - 1., 1); vec3 rd = normalize(w.xyz/w.w - CAM), fc = sky(normalize(vec3(rd.x, max(rd.y, .03), rd.z)), 1.);
  if (d == 1.){ o = vec4(sky(rd, 0.), 1); return; }
  for (int i = 0; i < 8; i++){
    float a = a0 + float(i)*2.4, rw = 1.5*(float(i) + .5)/8.; vec2 of = vec2(cos(a), sin(a))*rw*PRJ/z/RES;
    float d1 = texture(D, uv + of).r, d2 = texture(D, uv - of).r;
    ao += clamp((d - .5*(d1 + d2))*z*z*(FAR - NEAR)/(FAR*NEAR)/(.45*rw), 0., 1.)*step(abs(lin(d1) - z), 4.)*step(abs(lin(d2) - z), 4.);
  }
  vec3 c = texture(A, uv).rgb*(1. - .8*ao/8.);
  float y = w.y/w.w, fg = 1. - exp(-z*.0013 - .2*exp(-max(y, 0.)*.1)*smoothstep(10., 150., z));
  o = vec4(mix(c, fc, fg), 1);
}
#elif P == 3
in vec2 uv; in vec4 vv; in vec3 vc; uniform sampler2D D;
void main(){
  float r = length(uv), u = vv.x, k = vv.y, a, n = fbm(vec3(uv*1.7, vv.z*37. + u*1.5));
  float zf = lin(gl_FragCoord.z), fade = clamp((lin(texelFetch(D, ivec2(gl_FragCoord.xy), 0).r) - zf)/(k == 2. ? .08 : vv.w*.5), 0., 1.)*clamp(zf*.3 - .3, 0., 1.);
  if (k < .5){ a = smoothstep(1., .15, r + (n - .5)*1.1)*(1. - u); o = vec4(vc*mix(vec3(1.6, 1.1, .5), vec3(1., .2, .02), u)*a*a*2.4, a*.5); }
  else if (k < 1.5){
    a = smoothstep(1., .2, r + (n - .5)*1.2)*(1. - u)*min(1., u*10.)*.75;
    float l = max(dot(normalize(CR*uv.x + CU*uv.y + cross(CR, CU)*.6), SUN), 0.);
    o = vec4(vc*(vec3(.3, .36, .46) + vec3(1.3, .8, .45)*l)*a, a);
  }
  else if (k < 2.5){ a = (1. - abs(uv.x))*(1. - u*u); o = vec4(vc*a, 0); }
  else if (k < 3.5){ a = max(exp(-r*r*5.) - .007, 0.)*(1. - u); o = vec4(vc*a, 0); }
  else if (k < 4.5){
    vec2 h = uv*7.; h.x += .5*floor(h.y); h = abs(fract(h) - .5);
    a = (smoothstep(.6, 1., r)*.8 + smoothstep(.4, .5, max(h.x, h.y))*.35*r)*smoothstep(1., .96, r)*(1. - u); o = vec4(vc*a, 0);
  }
  else if (k < 5.5){ a = smoothstep(.14, 0., abs(r - .15 - .8*u))*(1. - u)*(.5 + n); o = vec4(vc*a, a*.25); }
  else { a = exp(-r*4.)*(.5 + 2.5*pow(abs(cos(atan(uv.y, uv.x)*2.5 + vv.z*6.)), 6.))*(1. - u)*step(r, 1.); o = vec4(vc*a, 0); }
  o *= fade;
}
#elif P == 4
uniform sampler2D A; uniform vec2 DIR; uniform float LOD, TH;
void main(){
  vec3 c = vec3(0); float ws = 0.;
  for (int i = -7; i <= 7; i++){
    vec3 s = textureLod(A, gl_FragCoord.xy/RES + DIR*float(i), LOD).rgb; float w = exp(-float(i*i)/18.);
    c += s*mix(1., smoothstep(1., 5., max(s.r, max(s.g, s.b))), TH)*w; ws += w;
  }
  o = vec4(c/ws, 1);
}
#else
uniform sampler2D A, BL, HUD; uniform vec4 SW[2]; uniform float FADE, CA;
void main(){
  vec2 uv = gl_FragCoord.xy/RES, c = uv - .5;
  for (int i = 0; i < 2; i++){
    vec2 d = (uv - SW[i].xy)*vec2(RES.x/RES.y, 1); float l = length(d) + 1e-4;
    float x = (l - SW[i].z)/.05; uv -= d/l*SW[i].w*exp(-x*x);
  }
  float ca = CA + .004*dot(c, c);
  vec3 col = vec3(texture(A, uv + c*ca).r, texture(A, uv).g, texture(A, uv - c*ca).b), bl = vec3(0);
  for (int i = 0; i < 5; i++) bl += textureLod(BL, uv, float(i)).rgb*(.5 + .25*float(i));
  col = (col + bl*.05)*.85;
  col = col*(2.51*col + .03)/(col*(2.43*col + .59) + .14);
  col = pow(clamp(col, 0., 1.), vec3(.4545)); col = mix(col, col*col*(3. - 2.*col), .35);
  col *= mix(vec3(.94, 1., 1.08), vec3(1.06, 1., .93), dot(col, vec3(.333)));
  col *= 1. - .55*pow(length(c*vec2(1.1, 1.3)), 2.5); col += (h3(vec3(gl_FragCoord.xy, T)) - .5)*.016;
  vec4 h = texture(HUD, vec2(gl_FragCoord.x/RES.x, 1. - gl_FragCoord.y/RES.y));
  o = vec4((col*(1. - h.a) + h.rgb)*FADE, 1);
}
#endif
#endif
