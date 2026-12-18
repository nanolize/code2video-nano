// PASS 0 height map (top-down depth), 1 scene, 2 accumulate, 3 depth of field, 4 bloom source, 5 grade
#ifdef VERT
#if PASS < 2
in vec3 p, n, c; uniform mat4 M, VP; out vec3 wp, wn, lp, mc;
void main() {
  vec4 w = M * vec4(p, 1); wp = w.xyz; wn = mat3(M) * n; lp = p; mc = c;
#if PASS == 0
  gl_Position = vec4(w.xy / 19., (6. - w.z) / 7. * 2. - 1., 1);
#else
  gl_Position = VP * w;
#endif
}
#else
in vec2 p; out vec2 uv; void main() { uv = p * .5 + .5; gl_Position = vec4(p, 0, 1); }
#endif
#elif PASS == 0
void main() {}
#elif PASS == 1
in vec3 wp, wn, lp, mc; uniform vec3 eye; uniform mat4 M; uniform sampler2D hm, txt; uniform float alpha, seed, la; out vec4 o;
float h1(float x) { return fract(sin(x * 127.1) * 43758.5453); }
float n1(float x) { float i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(h1(i), h1(i + 1.), f); }
float box(vec3 d, vec3 c, vec2 s, float e) {  // soft rectangular light around direction c
  vec3 u = normalize(cross(vec3(0, 0, 1), c)), v = cross(c, u); float k = dot(d, c);
  vec2 q = abs(vec2(dot(d, u), dot(d, v))) / max(k, 1e-3);
  return step(0., k) * smoothstep(s.x + e, s.x - e, q.x) * smoothstep(s.y + e, s.y - e, q.y);
}
const vec3 LK = vec3(-.5, .55, .67);
vec3 env(vec3 d) {  // studio: soft boxes, strips and pin lights, slowly turning about the watch axis
  d.xy = mat2(cos(la), sin(la), -sin(la), cos(la)) * d.xy;
  vec3 c = mix(vec3(.012), vec3(.05, .055, .07), smoothstep(-.3, .7, d.z));
  c += vec3(1, .93, .82) * 4.5 * box(d, normalize(LK), vec2(.5, .3), .1);
  c += vec3(.9, .95, 1) * .55 * box(d, normalize(vec3(.15, -.2, 1)), vec2(1.1, .8), .6);
  c += vec3(.6, .78, 1) * 7. * box(d, normalize(vec3(.8, -.35, .4)), vec2(.1, .7), .06);
  c += vec3(1, .8, .6) * 5. * box(d, normalize(vec3(.35, .9, .22)), vec2(.9, .06), .04);
  c += vec3(1, .95, .9) * 70. * (box(d, normalize(vec3(-.2, -.75, .6)), vec2(.035), .015) + box(d, normalize(vec3(.6, .3, .7)), vec2(.03), .015) + box(d, normalize(vec3(-.8, -.1, .55)), vec2(.03), .015));
  return c;
}
float occ(vec3 p, vec3 d, float tm) {  // soft visibility along d through the height field
  float v = 1.;
  for (int i = 1; i <= 8; i++) {
    float t = tm * float(i * i) / 64.; vec3 q = p + d * t;
    v = min(v, clamp(.5 + (q.z - 6. + 7. * texture(hm, q.xy / 38. + .5).r) / (.3 * t + .02), 0., 1.));
  }
  return v;
}
void main() {
  float m = mc.x, px = h1(gl_FragCoord.x + h1(gl_FragCoord.y) * 91.7);
  if (alpha < 1. && fract(px + seed * .618034) >= alpha) discard;
  vec3 N = normalize(wn), V = normalize(eye - wp), F0 = vec3(.6, .62, .66), Tl = vec3(0), col;
  vec2 rd = lp.xy - mc.yz; float ab = .1, q = length(rd), fq = 45., mul = 1.;
  Tl = vec3(-rd.y, rd.x, 0);
  if (m < .5) {  // main plate: perlage
    vec2 a = vec2(0); float best = -1e9;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {  // overlapping spots: later rows cover earlier ones
      vec2 c = (floor(lp.xy / 1.1) + vec2(i, j) + .5) * 1.1; float pr = c.y * 64. + c.x;
      if (distance(lp.xy, c) < .82 && pr > best) { best = pr; a = c; }
    }
    rd = lp.xy - a; q = length(rd); Tl = vec3(-rd.y, rd.x, 0); F0 = vec3(.2, .21, .25); ab = .22; mul = .65 + .35 * smoothstep(.82, .7, q);
  } else if (m < 1.5) {  // rhodium bridge: Geneva stripes
    float f = fract(dot(lp.xy, vec2(.8, .6)) / 1.4) - .5;
    Tl = vec3(-.6 * cos(f) - .8 * sin(f), .8 * cos(f) - .6 * sin(f), 0); q = dot(lp.xy, vec2(.8, .6)) + f * f; F0 = vec3(.62, .62, .65); ab = .2; mul = 1. - .4 * smoothstep(.4, .5, abs(f));
  } else if (m < 2.5) { F0 = vec3(1, .74, .34); ab = .26; }  // brass wheel, circular grain
  else if (m < 3.5) { ab = .09; }  // steel
  else if (m < 4.5) { F0 = vec3(.56, .58, .62); ab = 0.; }  // black-polished steel
  else if (m < 5.5) { F0 = mix(vec3(.04, .1, .62), vec3(.4, .12, .65), pow(1. - max(dot(N, V), 0.), 2.)) * 1.3; ab = 0.; }  // blued steel
  else if (m < 7.5) { F0 = vec3(1, .76, .36); ab = 0.; }  // 6 ruby (below), 7 polished gold
  else if (m < 8.5) { Tl = vec3(rd, 0); q = atan(rd.y, rd.x) * 9.; F0 = vec3(.02, .06, .26); ab = .3; }  // sunburst dial
  else if (m < 9.5) { F0 = vec3(.42, .47, .6); ab = 0.; }  // mainspring
  else if (m < 10.5) { ab = .22; }  // case
  vec3 p0 = wp + N * .03, R = reflect(-V, N);
  float ro = occ(p0, normalize(R + N * .2), 3.), ao = 0., nv = max(dot(N, V), 0.);
  for (int i = 0; i < 4; i++) { float a = (float(i) + px + seed * .618) * 1.5708; ao += .25 * occ(p0, normalize(N + .9 * vec3(cos(a), sin(a), .3)), 1.3); }
  vec3 L = normalize(vec3(mat2(cos(la), -sin(la), sin(la), cos(la)) * LK.xy, LK.z));
  float sh = occ(p0, L, 4.) * max(dot(N, L), 0.);
  vec3 sp = env(R);
  if (ab > 0.) {  // brushed metal: reflection lobe stretched across the grain
    vec3 T = mat3(M) * Tl; T = normalize(T - N * dot(T, N) + 1e-5); vec3 B = cross(N, T);
    float g = mix(.5, .6 * n1(q * fq) + .4 * n1(q * fq * 3.7), clamp(.4 / (fwidth(q) * fq), 0., 1.)), ws = 0.; sp = vec3(0);
    for (int i = -4; i <= 4; i++) {
      float w = exp(-.18 * float(i * i)); vec3 H = normalize(N + B * ab * (float(i) * .55 + (g - .5) * 1.6));
      sp += w * env(reflect(-V, H)); ws += w;
    }
    sp *= (.7 + .6 * g) * mul / ws;
  }
  col = sp * (F0 + (1. - F0) * pow(1. - nv, 5.)) * mix(.06, 1., ro * (.4 + .6 * ao));
  vec2 tx = texture(txt, wp.xy * vec2(1, -1) / 33.2 + .5).rg * step(.9, N.z);
  if (m < .5) col = mix(col, vec3(1, .74, .34) * (env(R) * ro + .04), tx.g);  // gilt engraving
  if (m > 5.5 && m < 6.5) {  // ruby: red body lit from the seat below + clear coat
    vec3 I = env(reflect(refract(-V, N, .57), vec3(0, 0, 1)));
    col = vec3(.8, .015, .06) * (min(I, 2.) * .55 + sh * .9 + .1 * ao) + env(R) * (.05 + .95 * pow(1. - nv, 5.)) * ro;
  } else if (m > 7.5 && m < 8.5) {  // dial: lacquer coat, printed text
    col += env(R) * (.04 + .96 * pow(1. - nv, 5.)) * ro + vec3(.01, .02, .06) * (sh * 2. + ao);
    col = mix(col, vec3(.85, .82, .72) * (sh * 2.2 + .3 * ao), tx.r);
  } else if (m > 10.5) col = vec3(.85, .84, .8) * (sh * 2.2 + .3 * ao) + env(R) * .04 * ro;  // white lacquer
  if (any(isnan(col))) col = vec3(0);
  o = vec4(min(col, 14.), distance(eye, wp));
}
#else
in vec2 uv; uniform sampler2D src, blm, cap; uniform float wgt, focus, apert, fade, capA, seed; out vec4 o;
float coc(float d) { return clamp(apert * (d - focus) / d, -22., 22.); }
void main() {
#if PASS == 2
  o = texture(src, uv) * wgt;
#elif PASS == 3
  vec4 c = texture(src, uv); float r0 = abs(coc(c.a)), tot = 1., rad = 1.2; vec3 col = c.rgb;
  for (float a = 0.; rad < 22.; a += 2.39996) {  // golden-angle gather
    vec4 s = texture(src, uv + vec2(cos(a), sin(a)) * rad / vec2(1920, 1080)); float sr = abs(coc(s.a));
    if (s.a > c.a) sr = clamp(sr, 0., r0 * 2.);
    col += mix(col / tot, s.rgb, smoothstep(rad - .5, rad + .5, sr)); tot += 1.; rad += 1.2 / rad;
  }
  o = vec4(col / tot, 1);
#elif PASS == 4
  o = vec4(max(texture(src, uv).rgb - .8, 0.), 1);
#else
  vec3 c = texture(src, uv).rgb, b = vec3(0); vec2 q = uv - .5;
  for (int i = 1; i < 6; i++) b += textureLod(blm, uv, float(i)).rgb;
  c = (c + b * .05) * (1. - .9 * dot(q, q)) * fade * .95;
  c = clamp(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0., 1.);
  c = pow(c, vec3(.47, .455, .44)); c = mix(c, c * c * (3. - 2. * c), .35);
  c += (fract(sin(dot(gl_FragCoord.xy + seed * 17.3, vec2(12.9898, 78.233))) * 43758.5453) - .5) * .018;
  q = vec2(uv.x, 1. - uv.y); c *= 1. - .6 * capA * min(1., 2.5 * textureLod(cap, q, 4.).r);  // soft dark backing under captions
  o = vec4(mix(c, vec3(.93, .9, .82), texture(cap, q).r * capA), 1);
#endif
}
#endif
