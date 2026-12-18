// CYBER HARBOR BRIDGE — 100% procedural Three.js night film.
// Every frame is a pure function of its frame index, so frames can be rendered
// in any order / by any number of parallel workers and still be deterministic.
import * as THREE from '/three/build/three.module.js';

const W = 1280, H = 720, FPS = 24, TOTAL = 288;
const RW = 640, RH = 360;                       // planar reflection buffer
const qs = new URLSearchParams(location.search);
const WORKER = +(qs.get('w') || 0), NWORK = +(qs.get('n') || 1);
const MODE = qs.get('mode') || 'render';

const V3 = THREE.Vector3;
const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const easeIO = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ------------------------------------------------------------------ renderer
THREE.ColorManagement.enabled = false;
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
renderer.setClearColor(0x000000, 1);
const gl = renderer.getContext();

// ------------------------------------------------------------------ world constants
const DECK_Y = 22.5;          // roadway surface
const DECK_HW = 15;           // deck half width
const PYLON_X = 150, PYLON_H = 165;
const CABLE_Z = 16.5;
const CYAN = [0.08, 0.85, 1.0], MAGENTA = [1.0, 0.10, 0.72], AMBER = [1.0, 0.62, 0.22], WHITE = [1.0, 0.95, 0.9];

// ------------------------------------------------------------------ procedural noise texture
function makeNoiseTexture(size) {
  const rnd = mulberry32(1337);
  const mk = (period) => { const g = new Float32Array(period * period); for (let i = 0; i < g.length; i++) g[i] = rnd(); return { p: period, g }; };
  const sample = (L, x, y) => {
    const p = L.p, fx = x * p, fy = y * p; const ix = Math.floor(fx), iy = Math.floor(fy);
    const tx = fx - ix, ty = fy - iy, sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
    const x0 = ix % p, x1 = (ix + 1) % p, y0 = iy % p, y1 = (iy + 1) % p;
    return lerp(lerp(L.g[y0 * p + x0], L.g[y0 * p + x1], sx), lerp(L.g[y1 * p + x0], L.g[y1 * p + x1], sx), sy);
  };
  const LA = [4, 8, 16, 32, 64].map(mk), LB = [3, 7, 13, 29, 61].map(mk);
  const hA = new Float32Array(size * size), hB = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let a = 0, b = 0, w = 1, tw = 0;
    for (let k = 0; k < 5; k++) { a += w * sample(LA[k], x / size, y / size); b += w * sample(LB[k], x / size, y / size); tw += w; w *= 0.55; }
    hA[y * size + x] = a / tw; hB[y * size + x] = b / tw;
  }
  const data = new Uint8Array(size * size * 4);
  const at = (h, x, y) => h[((y + size) % size) * size + ((x + size) % size)];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = (y * size + x) * 4;
    const gx = (at(hA, x + 1, y) - at(hA, x - 1, y)) + 0.6 * (at(hB, x + 1, y) - at(hB, x - 1, y));
    const gy = (at(hA, x, y + 1) - at(hA, x, y - 1)) + 0.6 * (at(hB, x, y + 1) - at(hB, x, y - 1));
    data[i] = clamp(hA[y * size + x] * 255, 0, 255);
    data[i + 1] = clamp(hB[y * size + x] * 255, 0, 255);
    data[i + 2] = clamp((0.5 + gx * 7.0) * 255, 0, 255);
    data[i + 3] = clamp((0.5 + gy * 7.0) * 255, 0, 255);
  }
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}

// ------------------------------------------------------------------ shared uniforms
const G = {
  uTime: { value: 0 },
  uRes: { value: new THREE.Vector2(W, H) },
  uFogColor: { value: new V3(0.018, 0.030, 0.055) },
  uFogDensity: { value: 0.0012 },
  uBeat: { value: 0 },
  uShow: { value: 0 },
  uNoise: { value: makeNoiseTexture(256) },
};
const FOG_GLSL = `
uniform vec3 uFogColor; uniform float uFogDensity;
float fogFactor(vec3 wp){ float x = distance(wp, cameraPosition) * uFogDensity; return 1.0 - exp(-x*x); }
`;
const COMMON_GLSL = `
uniform float uTime; uniform float uBeat; uniform float uShow; uniform sampler2D uNoise;
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec3 hash32(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); p3 += dot(p3, p3.yxz+33.33); return fract((p3.xxy+p3.yzz)*p3.zyx); }
const vec3 CYAN = vec3(0.08,0.85,1.0); const vec3 MAGENTA = vec3(1.0,0.10,0.72); const vec3 AMBER = vec3(1.0,0.62,0.22);
`;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(55, W / H, 0.3, 7000);
const mirrorCam = new THREE.PerspectiveCamera(55, W / H, 0.3, 7000);

// ------------------------------------------------------------------ sky dome
{
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...G },
    depthWrite: false, side: THREE.BackSide,
    vertexShader: `varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = vec4(p.xy, p.w*0.99995, p.w); }`,
    fragmentShader: COMMON_GLSL + FOG_GLSL + `
varying vec3 vDir;
void main(){
  vec3 d = normalize(vDir); float h = d.y; float hh = max(h, 0.0);
  vec3 zen = vec3(0.0030,0.0045,0.012);
  vec3 col = mix(zen, uFogColor, exp(-hh*5.5));
  vec2 dz = normalize(d.xz + vec2(1e-5));
  float az1 = max(dot(dz, normalize(vec2(0.25,-1.0))), 0.0);
  float az2 = max(dot(dz, vec2(1.0, 0.0)), 0.0);
  col += vec3(0.085,0.018,0.075) * pow(az1, 3.0) * exp(-hh*7.0);
  col += vec3(0.015,0.060,0.085) * pow(az2, 4.0) * exp(-hh*8.0);
  vec2 cuv = d.xz/(hh+0.14);
  float c = texture2D(uNoise, cuv*0.030 + uTime*vec2(0.0035,0.0018)).r*0.62 + texture2D(uNoise, cuv*0.083 - uTime*vec2(0.006,0.003)).g*0.38;
  c = smoothstep(0.40, 0.80, c);
  vec3 ccol = mix(vec3(0.022,0.030,0.052), vec3(0.075,0.026,0.070), az1) + vec3(0.02,0.05,0.07)*uShow;
  col += ccol * c * smoothstep(0.015,0.22,h) * exp(-hh*2.0);
  if (h < 0.0) col = uFogColor;
  gl_FragColor = vec4(col, 1.0);
}`,
  });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), mat);
  sky.frustumCulled = false; sky.renderOrder = -10;
  scene.add(sky);
}

// ------------------------------------------------------------------ water (planar reflection + rain ripples)
const HDR_TYPE = qs.get('ldr') ? THREE.UnsignedByteType : THREE.HalfFloatType;
const reflRT = new THREE.WebGLRenderTarget(RW, RH, { type: qs.get('ldrR') ? THREE.UnsignedByteType : HDR_TYPE, depthBuffer: true, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
let water;
{
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...G, uRefl: { value: reflRT.texture }, uResFull: { value: new THREE.Vector2(W, H) } },
    vertexShader: `varying vec3 vW; void main(){ vec4 wp = modelMatrix*vec4(position,1.0); vW = wp.xyz; gl_Position = projectionMatrix*viewMatrix*wp; }`,
    fragmentShader: COMMON_GLSL + FOG_GLSL + `
uniform sampler2D uRefl; uniform vec2 uResFull; varying vec3 vW;
vec2 ripple(vec2 p, float t){
  vec2 ip = floor(p), fp = fract(p) - 0.5;
  vec3 h = hash32(ip);
  float tt = fract(t*(0.75+0.5*h.z) + h.z*7.0);
  vec2 d = fp - (h.xy-0.5)*0.5;
  float r = length(d), R = tt*0.42;
  float w = exp(-pow((r-R)*20.0, 2.0)) * (1.0-tt)*(1.0-tt);
  return d/(r+1e-3) * w * sin((r-R)*46.0 + 1.57);
}
void main(){
  vec3 toC = cameraPosition - vW; float dist = length(toC); vec3 V = toC/dist;
  vec2 p = vW.xz;
  vec2 n1 = texture2D(uNoise, p*0.0042 + uTime*vec2(0.011,0.006)).ba - 0.5;
  vec2 n2 = texture2D(uNoise, p*0.019 + uTime*vec2(-0.028,0.021)).ba - 0.5;
  vec2 n3 = texture2D(uNoise, p*0.097 + uTime*vec2(0.05,-0.07)).ba - 0.5;
  float near = exp(-dist*0.010);
  vec2 nn = n1*1.3 + n2*1.0 + n3*0.8*(0.25+0.75*near);
  float rf = exp(-dist*0.022);
  if (rf > 0.03) nn += (ripple(p*0.42, uTime) + ripple(p*0.83+7.3, uTime*1.2+3.1)) * 1.1 * rf;
  vec3 N = normalize(vec3(nn.x*0.55, 1.0, nn.y*0.55));
  float cosT = max(dot(V,N), 0.0);
  float fres = 0.04 + 0.96*pow(1.0-cosT, 5.0);
  vec2 suv = gl_FragCoord.xy / uResFull; suv.y = 1.0 - suv.y;
  vec2 f = normalize(V.xz + vec2(1e-5));
  float along = dot(nn, f), across = dot(nn, vec2(-f.y, f.x));
  vec2 off = vec2(across*0.008, along*0.085*(1.0-0.5*V.y));
  vec3 refl = texture2D(uRefl, suv + off).rgb;
  refl += texture2D(uRefl, suv + off*vec2(0.6,1.7) + vec2(0.0,0.002)).rgb;
  refl += texture2D(uRefl, suv + off*vec2(-0.8,-0.7) - vec2(0.0,0.003)).rgb;
  refl *= 0.3333;
  vec3 deep = vec3(0.0025,0.0065,0.012);
  float glint = pow(max(nn.x*0.9+nn.y*0.6+0.5, 0.0), 6.0);
  vec3 col = deep + refl * (0.95 + 0.75*fres) * (0.85 + 0.9*glint);
  col = mix(col, uFogColor, fogFactor(vW));
  gl_FragColor = vec4(col, 1.0);
}`,
  });
  const geo = new THREE.PlaneGeometry(12000, 12000);
  geo.rotateX(-Math.PI / 2);
  water = new THREE.Mesh(geo, mat);
  water.frustumCulled = false;
  scene.add(water);
}

// ------------------------------------------------------------------ structural material (dark wet steel + neon emission)
function structMat(emis, opts = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { ...G, uBase: { value: new V3(...(opts.base || [0.011, 0.014, 0.021])) } },
    side: opts.side || THREE.FrontSide,
    vertexShader: `
uniform float uTime;
${opts.attrs || ''}
varying vec3 vW; varying vec3 vN; varying vec2 vUv; varying vec3 vL; ${opts.varys || ''}
void main(){
  vec3 P = position; vec3 Nn = normal; vL = position; vUv = uv;
  ${opts.vert || ''}
  vec4 wp = modelMatrix * vec4(P,1.0); vW = wp.xyz; vN = Nn;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`,
    fragmentShader: COMMON_GLSL + FOG_GLSL + `
uniform vec3 uBase; varying vec3 vW; varying vec3 vN; varying vec2 vUv; varying vec3 vL; ${opts.varys || ''}
void main(){
  vec3 N = normalize(vN); vec3 V = normalize(cameraPosition - vW);
  float up = N.y*0.5+0.5;
  float rim = pow(1.0 - max(dot(N,V),0.0), 3.0);
  vec3 col = uBase*(0.45+0.75*up) + rim*uFogColor*0.55;
  vec3 emis = vec3(0.0);
  ${emis}
  float fg = fogFactor(vW);
  col = mix(col, uFogColor, fg) + emis*(1.0 - fg*0.8);
  gl_FragColor = vec4(col, 1.0);
}`,
  });
}

// SwiftShader runs instanced draws one instance at a time, so everything repeated is
// baked into single merged vertex buffers instead of using GPU instancing.
function mergeGeos(geos, extra) {
  // geos: array of indexed BufferGeometries with position/normal/uv. extra: {name: {size, values: [arr per geo]}}
  let nv = 0, ni = 0;
  for (const g of geos) { nv += g.attributes.position.count; ni += g.index.count; }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint32Array(ni);
  const ex = {};
  for (const k in (extra || {})) ex[k] = new Float32Array(nv * extra[k].size);
  let vo = 0, io = 0;
  geos.forEach((g, gi) => {
    const c = g.attributes.position.count;
    pos.set(g.attributes.position.array, vo * 3); nor.set(g.attributes.normal.array, vo * 3); uv.set(g.attributes.uv.array, vo * 2);
    for (let i = 0; i < g.index.count; i++) idx[io + i] = g.index.array[i] + vo;
    for (const k in ex) { const sz = extra[k].size, v = extra[k].values[gi]; for (let i = 0; i < c; i++) for (let j = 0; j < sz; j++) ex[k][(vo + i) * sz + j] = v[j]; }
    vo += c; io += g.index.count;
  });
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3)); out.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); out.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  for (const k in ex) out.setAttribute(k, new THREE.BufferAttribute(ex[k], extra[k].size));
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  return out;
}
function addMerged(geos, mat, extra) { const m = new THREE.Mesh(mergeGeos(geos, extra), mat); m.frustumCulled = false; scene.add(m); return m; }

function taperedBox(wb, db, wt, dt, h, x0, z0, x1, z1) {
  const g = new THREE.BoxGeometry(1, h, 1);
  g.translate(0, h / 2, 0);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const s = p.getY(i) / h;
    p.setX(i, p.getX(i) * lerp(wb, wt, s) + lerp(x0, x1, s));
    p.setZ(i, p.getZ(i) * lerp(db, dt, s) + lerp(z0, z1, s));
  }
  g.computeVertexNormals();
  return g;
}

// ------------------------------------------------------------------ bridge: deck
{
  const deckMat = structMat(`
  float z = vW.z, x = vW.x, az = abs(z);
  if (N.y > 0.5) {
    float wet = texture2D(uNoise, vW.xz*0.035).r;
    float wet2 = texture2D(uNoise, vW.xz*vec2(0.004,0.11)).g;
    col = vec3(0.010,0.012,0.016) * (0.6 + 0.9*wet);
    float aa = fwidth(z) + 1e-4;
    float lw = 0.11;
    float fadeL = clamp(lw/aa, 0.0, 1.0);
    float dash = smoothstep(0.48,0.52, fract(x/14.0));
    float l1 = (1.0 - smoothstep(lw, lw+aa, abs(az-5.2))) * dash;
    float l2 = (1.0 - smoothstep(lw, lw+aa, abs(az-8.8))) * dash;
    float l3 = (1.0 - smoothstep(lw, lw+aa, abs(az-12.6)));
    float l0 = (1.0 - smoothstep(lw, lw+aa, abs(az-1.0)));
    emis += (vec3(0.55,0.60,0.66)*(l1+l2+l3) + AMBER*0.8*l0) * 0.13 * fadeL;
    float xa = (fract(x/40.0+0.5)-0.5)*40.0; float da = xa*xa + (z-11.5)*(z-11.5)*1.6;
    float xb = (fract((x-20.0)/40.0+0.5)-0.5)*40.0; float db = xb*xb + (z+11.5)*(z+11.5)*1.6;
    float pool = exp(-da/110.0) + exp(-db/110.0);
    emis += vec3(1.0,0.66,0.36) * pool * (0.030 + 0.10*wet2*wet2);
    emis += CYAN * exp(-(15.0-az)*0.50) * (0.030 + 0.07*wet2);
    emis += mix(CYAN, MAGENTA, 0.5+0.5*sin(x*0.01+uTime)) * wet2*wet2*wet2 * 0.035;
  } else if (N.y < -0.5) {
    emis += MAGENTA * (0.018 + 0.05*exp(-(15.0-az)*0.35));
  }
`);
  const deck = new THREE.Mesh(new THREE.BoxGeometry(1240, 2.4, DECK_HW * 2), deckMat);
  deck.position.set(0, DECK_Y - 1.2, 0);
  scene.add(deck);
  // median barrier + edge parapets
  const plain = structMat('');
  const median = new THREE.Mesh(new THREE.BoxGeometry(1240, 0.8, 0.5), plain); median.position.set(0, DECK_Y + 0.4, 0); scene.add(median);
  for (const s of [-1, 1]) {
    const par = new THREE.Mesh(new THREE.BoxGeometry(1240, 1.0, 0.4), plain); par.position.set(0, DECK_Y + 0.5, s * (DECK_HW - 0.2)); scene.add(par);
    const gird = new THREE.Mesh(new THREE.BoxGeometry(1240, 3.2, 1.2), plain); gird.position.set(0, DECK_Y - 3.6, s * 9); scene.add(gird);
  }
  // approach piers
  const xs = []; for (let x = 240; x <= 600; x += 60) { xs.push(x, -x); }
  addMerged(xs.map((x) => { const g = new THREE.BoxGeometry(5, DECK_Y - 2, 22); g.translate(x, (DECK_Y - 2) / 2, 0); return g; }), plain);
  // shore land masses
  const land = structMat('', { base: [0.006, 0.008, 0.012] });
  const mk = (sx, sz, x, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(sx, 5, sz), land); b.position.set(x, 2.5, z); scene.add(b); };
  mk(4200, 900, 0, -1130); mk(900, 3000, 1050, 0); mk(900, 3000, -1050, 0);
}

// ------------------------------------------------------------------ bridge: pylons
{
  const legMat = structMat(`
  float side = 1.0 - step(0.5, abs(N.y));
  float eu = abs(vUv.x-0.5)*2.0; float aa = fwidth(eu)+1e-4;
  float strip = smoothstep(0.84-aa, 0.84+aa, eu);
  float bc = vW.y/11.0; float fb = abs(fract(bc)-0.5)*2.0; float ab = fwidth(fb)+1e-4;
  float band = 1.0 - smoothstep(0.16, 0.16+ab, fb);
  float chase = pow(0.5+0.5*sin(floor(bc)*0.75 - uTime*6.2832), 3.0);
  float pulse = 0.22 + 1.1*chase + 1.3*uBeat;
  emis += side * (CYAN * strip * (0.85 + 0.35*uBeat) + MAGENTA * band * (1.0-strip) * pulse * 1.25);
  emis += side * CYAN * pow(eu, 3.0) * 0.05;
  emis += side * MAGENTA * exp(-fb*5.0) * 0.05 * pulse;
`);
  const beamMat = structMat(`
  float fx = step(0.5, abs(N.x));
  float ev = abs(vUv.y-0.5)*2.0; float aa = fwidth(ev)+1e-4;
  float line = 1.0 - smoothstep(0.22, 0.22+aa, ev);
  float sweep = 0.5+0.5*sin(vW.z*0.35 - uTime*6.2832*0.5);
  emis += fx * mix(MAGENTA, CYAN, sweep) * line * (1.1 + 1.6*uBeat);
  emis += fx * MAGENTA * exp(-ev*3.0) * 0.06;
`);
  const plain = structMat('');
  for (const px of [-PYLON_X, PYLON_X]) {
    for (const s of [-1, 1]) {
      scene.add(new THREE.Mesh(taperedBox(7.0, 5.6, 4.2, 3.4, PYLON_H, px, s * 20, px, s * CABLE_Z), legMat));
      const base = new THREE.Mesh(new THREE.BoxGeometry(12, 7, 10), plain); base.position.set(px, 3.5, s * 20); scene.add(base);
      const spire = new THREE.Mesh(taperedBox(1.6, 1.6, 0.3, 0.3, 16, px, s * CABLE_Z, px, s * CABLE_Z), plain); spire.position.y = PYLON_H; scene.add(spire);
    }
    for (const [y, hgt] of [[11, 5.5], [72, 4.2], [118, 3.6], [158, 5.0]]) {
      const zc = lerp(20, CABLE_Z, y / PYLON_H);
      const beam = new THREE.Mesh(new THREE.BoxGeometry(3.6, hgt, zc * 2), beamMat); beam.position.set(px, y, 0); scene.add(beam);
    }
  }
}

// ------------------------------------------------------------------ fat screen-space lines (cables, neon tubes, light trails)
class FatLines {
  constructor(max, body, minPx = 0.9) {
    this.max = max; this.n = 0;
    this.A = new Float32Array(max * 12); this.B = new Float32Array(max * 12); this.C = new Float32Array(max * 12); this.P = new Float32Array(max * 16);
    const corner = new Float32Array(max * 12), idx = new Uint32Array(max * 6);
    const Q = [0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0];
    for (let i = 0; i < max; i++) { corner.set(Q, i * 12); idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6); }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(corner, 3));
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    this.aA = new THREE.BufferAttribute(this.A, 3); this.aB = new THREE.BufferAttribute(this.B, 3);
    this.aC = new THREE.BufferAttribute(this.C, 3); this.aP = new THREE.BufferAttribute(this.P, 4);
    g.setAttribute('iA', this.aA); g.setAttribute('iB', this.aB); g.setAttribute('iC', this.aC); g.setAttribute('iP', this.aP);
    this.geo = g;
    const mat = new THREE.ShaderMaterial({
      uniforms: { ...G, uMinPx: { value: minPx } },
      transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: `
attribute vec3 iA; attribute vec3 iB; attribute vec3 iC; attribute vec4 iP;
uniform vec2 uRes; uniform float uMinPx;
varying float vS; varying float vHW; varying float vAl; varying float vD; varying float vT; varying vec3 vC; varying vec2 vP; varying vec3 vWp;
void main(){
  vec4 a = viewMatrix * vec4(iA,1.0); vec4 b = viewMatrix * vec4(iB,1.0);
  float nz = -0.35; float ta = 0.0; float tb = 1.0;
  vS = 0.0; vHW = 1.0; vAl = 0.0; vD = 0.0; vT = 0.0; vC = iC; vP = iP.zw; vWp = iA;
  if (a.z > nz && b.z > nz) { gl_Position = vec4(0.0,0.0,-2.0,1.0); return; }
  if (a.z > nz) { ta = (nz - a.z)/(b.z - a.z); a = a + (b-a)*ta; }
  else if (b.z > nz) { tb = (nz - a.z)/(b.z - a.z); b = a + (b-a)*tb; }
  vec4 ca = projectionMatrix*a; vec4 cb = projectionMatrix*b;
  vec2 sa = ca.xy/ca.w*uRes*0.5; vec2 sb = cb.xy/cb.w*uRes*0.5;
  vec2 dir = sb - sa; float l = length(dir); dir = l > 1e-5 ? dir/l : vec2(1.0,0.0);
  vec2 nrm = vec2(-dir.y, dir.x);
  float e = position.x;
  vec4 v = mix(a,b,e); vec4 c = mix(ca,cb,e);
  float ppu = projectionMatrix[1][1]*uRes.y*0.5/(-v.z);
  float rpx = iP.x*ppu; float hw = max(rpx, uMinPx);
  vAl = clamp(rpx/uMinPx, 0.0, 1.0);
  float ext = hw + 1.0;
  c.xy += nrm * position.y * ext * 2.0/uRes * c.w;
  gl_Position = c;
  vS = position.y*ext; vHW = hw;
  float t = mix(ta,tb,e); vT = t; vD = iP.y + t*distance(iA,iB); vWp = mix(iA,iB,t);
}`,
      fragmentShader: COMMON_GLSL + FOG_GLSL + `
varying float vS; varying float vHW; varying float vAl; varying float vD; varying float vT; varying vec3 vC; varying vec2 vP; varying vec3 vWp;
void main(){
  float edge = 1.0 - smoothstep(vHW-0.5, vHW+0.5, abs(vS));
  float core = 1.0 - 0.45*abs(vS)/vHW;
  vec3 col = vC; float a = 1.0;
  ${body}
  float fg = fogFactor(vWp);
  gl_FragColor = vec4(col * (a * edge * core * vAl * (1.0 - fg*0.85)), 1.0);
}`,
    });
    this.mesh = new THREE.Mesh(g, mat);
    this.mesh.frustumCulled = false;
    scene.add(this.mesh);
  }
  add(ax, ay, az, bx, by, bz, r, col, d0 = 0, p1 = 0, p2 = 0) {
    const i = this.n++;
    this.set(i, ax, ay, az, bx, by, bz, r, col, d0, p1, p2);
    return i;
  }
  set(i, ax, ay, az, bx, by, bz, r, col, d0 = 0, p1 = 0, p2 = 0) {
    const A = this.A, B = this.B, C = this.C, P = this.P;
    for (let k = 0; k < 4; k++) {
      const o = (i * 4 + k) * 3, q = (i * 4 + k) * 4;
      A[o] = ax; A[o + 1] = ay; A[o + 2] = az; B[o] = bx; B[o + 1] = by; B[o + 2] = bz; C[o] = col[0]; C[o + 1] = col[1]; C[o + 2] = col[2];
      P[q] = r; P[q + 1] = d0; P[q + 2] = p1; P[q + 3] = p2;
    }
  }
  commit() { this.geo.setDrawRange(0, this.n * 6); this.aA.needsUpdate = this.aB.needsUpdate = this.aC.needsUpdate = this.aP.needsUpdate = true; }
}

// ------------------------------------------------------------------ billboard glow sprites (drones, lamps, beacons, headlights)
class Sprites {
  constructor(max, minPx = 1.7) {
    this.max = max; this.n = 0;
    this.Pos = new Float32Array(max * 12); this.Col = new Float32Array(max * 16);
    const corner = new Float32Array(max * 8), idx = new Uint32Array(max * 6);
    const Q = [-1, -1, 1, -1, 1, 1, -1, 1];
    for (let i = 0; i < max; i++) { corner.set(Q, i * 8); idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6); }
    const g = new THREE.BufferGeometry();
    this.aPos = new THREE.BufferAttribute(this.Pos, 3); this.aCol = new THREE.BufferAttribute(this.Col, 4);
    g.setAttribute('position', this.aPos); g.setAttribute('iCol', this.aCol); g.setAttribute('aCorner', new THREE.BufferAttribute(corner, 2));
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    this.geo = g;
    const mat = new THREE.ShaderMaterial({
      uniforms: { ...G, uMinPx: { value: minPx } },
      transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
      vertexShader: `
attribute vec4 iCol; attribute vec2 aCorner; uniform vec2 uRes; uniform float uMinPx;
varying vec2 vUv; varying vec3 vC;
${FOG_GLSL}
void main(){
  vec4 mv = viewMatrix * vec4(position,1.0);
  vUv = aCorner; vC = iCol.rgb;
  if (mv.z > -0.35 || iCol.a <= 0.0) { gl_Position = vec4(0.0,0.0,-2.0,1.0); return; }
  float ppu = projectionMatrix[1][1]*uRes.y*0.5/(-mv.z);
  float rpx = iCol.a*ppu; float r = max(rpx, uMinPx);
  vC *= max(clamp(rpx/uMinPx, 0.0, 1.0), 0.12) * (1.0 - fogFactor(position)*0.8);
  mv.xy += aCorner * (r/ppu);
  gl_Position = projectionMatrix * mv;
}`,
      fragmentShader: `
varying vec2 vUv; varying vec3 vC;
void main(){
  float d2 = dot(vUv,vUv);
  float a = (exp(-d2*16.0) + 0.30*exp(-d2*3.6)) * smoothstep(1.0, 0.55, d2);
  gl_FragColor = vec4(vC * a, 1.0);
}`,
    });
    this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5;
    scene.add(this.mesh);
  }
  set(i, x, y, z, r, g, b, rad) {
    const P = this.Pos, C = this.Col;
    for (let k = 0; k < 4; k++) { const o = (i * 4 + k) * 3, q = (i * 4 + k) * 4; P[o] = x; P[o + 1] = y; P[o + 2] = z; C[q] = r; C[q + 1] = g; C[q + 2] = b; C[q + 3] = rad; }
  }
  add(x, y, z, col, k, rad) { const i = this.n++; this.set(i, x, y, z, col[0] * k, col[1] * k, col[2] * k, rad); return i; }
  commit() { this.geo.setDrawRange(0, this.n * 6); this.aPos.needsUpdate = this.aCol.needsUpdate = true; }
}

// ------------------------------------------------------------------ cables
function mainCableY(x) {
  const ax = Math.abs(x);
  if (ax <= PYLON_X) return 50 + (PYLON_H + 1 - 50) * Math.pow(ax / PYLON_X, 2);
  const s = clamp((ax - PYLON_X) / 180, 0, 1);
  return (PYLON_H + 1) + (DECK_Y + 1.5 - (PYLON_H + 1)) * s - 40 * s * (1 - s);
}
{
  const rnd = mulberry32(99);
  // stay cables: cool glow with light pulses racing up toward the pylon heads
  const stays = new FatLines(160, `
  float pulse = pow(0.5+0.5*sin(vD*0.085 - uTime*7.0 + vP.x*6.2832), 10.0);
  float glow = 0.07 + 0.13*vT*vT;
  col = mix(vC, vec3(1.0), pulse*0.5) * (glow + 1.1*pulse + 0.18*uBeat*vT);
`);
  // hangers: LED strings with waves sweeping the span
  const hang = new FatLines(260, `
  float q = vD/2.2; float fq = fwidth(q);
  float dots = mix(smoothstep(0.34,0.12,abs(fract(q)-0.5)), 0.42, smoothstep(0.25,0.8,fq));
  float w1 = pow(0.5+0.5*sin(vWp.x*0.024 - uTime*3.1416 + vWp.y*0.03), 4.0);
  float w2 = 0.5+0.5*sin(vWp.x*0.011 + uTime*1.3);
  col = mix(CYAN, MAGENTA, w2) * dots * (0.16 + 1.3*w1 + 0.4*uBeat) + vec3(0.012,0.02,0.03);
`);
  // main suspension cable: bright bead line
  const mainc = new FatLines(400, `
  float q = vD/3.0; float fq = fwidth(q);
  float beads = mix(smoothstep(0.30,0.08,abs(fract(q)-0.5)), 0.4, smoothstep(0.25,0.8,fq));
  float run = pow(0.5+0.5*sin(vD*0.05 - uTime*6.2832), 6.0);
  col = vC*0.16 + mix(vec3(0.75,0.95,1.0), MAGENTA, run*0.6) * beads * (0.6 + 1.2*run + 0.45*uBeat);
`);
  // neon tubes along deck edges
  const tubes = new FatLines(260, `
  float fl = 0.88 + 0.12*sin(vD*0.3 + uTime*9.0);
  col = vC * fl * (1.0 + 0.45*uBeat*vP.x);
`, 1.0);
  for (const s of [-1, 1]) {
    const z = s * CABLE_Z;
    // main cable polyline
    let d = 0, px = -330, py = mainCableY(-330);
    const NS = 132;
    for (let i = 1; i <= NS; i++) {
      const x = -330 + 660 * i / NS, y = mainCableY(x);
      mainc.add(px, py, z, x, y, z, 0.42, [0.35, 0.75, 0.95], d);
      d += Math.hypot(x - px, y - py); px = x; py = y;
    }
    // hangers
    for (let x = -324; x <= 324.01; x += 12) {
      if (Math.abs(Math.abs(x) - PYLON_X) < 7) continue;
      const y = mainCableY(x); if (y - DECK_Y < 4) continue;
      hang.add(x, DECK_Y + 0.6, z, x, y, z, 0.13, [1, 1, 1], 0, rnd());
    }
    // stays (fan)
    for (const tx of [-PYLON_X, PYLON_X]) for (const dir of [-1, 1]) for (let k = 0; k < 7; k++) {
      const yTop = 98 + k * 9.2, zTop = s * lerp(20, CABLE_Z, yTop / PYLON_H);
      const xd = tx + dir * (24 + k * 17.5);
      stays.add(xd, DECK_Y + 0.6, z, tx, yTop, zTop, 0.15, [0.35, 0.78, 1.0], 0, rnd());
    }
    // deck neon tubes (segmented so fog varies along their length)
    for (let x = -620; x < 620; x += 62) {
      tubes.add(x, DECK_Y + 1.25, s * (DECK_HW + 0.1), x + 62, DECK_Y + 1.25, s * (DECK_HW + 0.1), 0.17, [CYAN[0] * 2.4, CYAN[1] * 2.4, CYAN[2] * 2.4], x + 620, 1);
      tubes.add(x, DECK_Y - 2.3, s * (DECK_HW + 0.15), x + 62, DECK_Y - 2.3, s * (DECK_HW + 0.15), 0.20, [MAGENTA[0] * 2.0, MAGENTA[1] * 2.0, MAGENTA[2] * 2.0], x + 620, 1);
      tubes.add(x, DECK_Y + 0.95, s * 0.32, x + 62, DECK_Y + 0.95, s * 0.32, 0.05, [AMBER[0] * 0.8, AMBER[1] * 0.8, AMBER[2] * 0.8], x + 620, 0);
    }
  }
  stays.commit(); hang.commit(); mainc.commit(); tubes.commit();
}

// ------------------------------------------------------------------ skyline
const heroLines = new FatLines(700, `
  col = vC * (0.75 + 0.25*sin(uTime*2.0 + vP.x*40.0));
`, 0.9);
const staticSprites = new Sprites(1400);
const blinkers = [];   // {i (index in dynSprites), x,y,z,col,rad,phase,rate}
{
  const rnd = mulberry32(2024);
  const list = [];
  const cluster = (cx, cz, sx, sz, n, hmin, hmax, axis) => {
    for (let i = 0; i < n; i++) {
      const u = rnd() * 2 - 1, v = rnd() * 2 - 1;
      const x = cx + u * sx * 0.5, z = cz + v * sz * 0.5;
      const centr = Math.exp(-Math.pow((axis === 'x' ? u : v) * 1.5, 2));
      const h = hmin + (hmax - hmin) * Math.pow(rnd(), 2.4) * (0.35 + 0.65 * centr);
      const w = 24 + rnd() * 38, d = 24 + rnd() * 38;
      list.push({ x, z, w, d, h, seed: rnd(), lit: 0.12 + rnd() * 0.42, pal: rnd(), hero: h > 150 && rnd() < 0.55 });
    }
  };
  cluster(60, -960, 2700, 420, 190, 26, 290, 'x');
  cluster(930, -120, 420, 1500, 90, 26, 330, 'z');
  cluster(-930, -120, 420, 1500, 60, 26, 220, 'z');
  const mat = structMat(`
  float sideF = 1.0 - step(0.5, abs(N.y));
  float isX = step(0.5, abs(N.x));
  float horiz = mix(vLm.x, vLm.z, isX);
  float cs = mix(3.6, 6.4, fract(vSeed.x*23.7));
  vec2 cell = vec2(horiz/cs, vLm.y/(cs*1.15));
  vec2 ic = floor(cell); vec2 fc = fract(cell);
  float r1 = hash12(ic + vSeed.x*91.7 + isX*17.0);
  float r2 = hash12(ic*1.31 + vSeed.x*47.3 + 5.0);
  float floorLit = step(0.90, hash12(vec2(ic.y, vSeed.x*31.0)));
  float lit = max(step(vSeed.y, r1), floorLit*step(0.25, r1));
  float win = smoothstep(0.10,0.20,fc.x)*smoothstep(0.90,0.80,fc.x)*smoothstep(0.18,0.30,fc.y)*smoothstep(0.86,0.74,fc.y);
  float fw = max(fwidth(cell.x), fwidth(cell.y));
  win = mix(win, 0.38, smoothstep(0.25, 0.9, fw));
  vec3 warm = vec3(1.0,0.66,0.34), cool = vec3(0.45,0.80,1.0), pink = vec3(1.0,0.30,0.70);
  vec3 wc = mix(warm, cool, step(0.55, vSeed.z));
  wc = mix(wc, pink, step(0.88, r2));
  wc = mix(wc, vec3(1.0,0.9,0.8), step(0.6, r2)*0.5);
  emis += sideF * wc * win * lit * (0.2 + 0.8*r2*r2) * 0.60;
  float fins = step(0.78, fract(vSeed.x*13.3)) * (1.0 - smoothstep(0.04, 0.10, abs(fract(horiz/9.0)-0.5)));
  emis += sideF * fins * mix(CYAN, MAGENTA, step(0.5, fract(vSeed.x*5.0))) * 0.35 * smoothstep(0.0, 0.6, vLm.y/vSeed.w);
  float crown = smoothstep(vSeed.w-3.0, vSeed.w-1.0, vLm.y);
  emis += sideF * crown * mix(CYAN, MAGENTA, step(0.5, fract(vSeed.x*7.0))) * step(120.0, vSeed.w) * 1.2;
  col *= 0.7;
`, {
    attrs: 'attribute vec4 iSeed; attribute vec3 aBase;', varys: 'varying vec3 vLm; varying vec4 vSeed;',
    vert: `vLm = position - aBase; vSeed = iSeed;`,
  });
  addMerged(list.map((b) => { const g = new THREE.BoxGeometry(b.w, b.h, b.d); g.translate(b.x, 4 + b.h / 2, b.z); return g; }), mat,
    { iSeed: { size: 4, values: list.map((b) => [b.seed, 1 - b.lit, b.pal, b.h]) }, aBase: { size: 3, values: list.map((b) => [b.x, 4, b.z]) } });
  list.forEach((b, i) => {
    const top = 4 + b.h;
    if (b.hero) {
      const c = b.pal < 0.4 ? CYAN : b.pal < 0.8 ? MAGENTA : AMBER; const col = [c[0] * 1.5, c[1] * 1.5, c[2] * 1.5];
      const hx = b.w / 2 + 0.5, hz = b.d / 2 + 0.5;
      for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) heroLines.add(b.x + sx * hx, 8, b.z + sz * hz, b.x + sx * hx, top, b.z + sz * hz, 0.5, col, 0, b.seed);
      heroLines.add(b.x, top, b.z, b.x, top + 28 + 30 * b.seed, b.z, 0.45, [0.5, 0.55, 0.65], 0, b.seed);
      blinkers.push({ x: b.x, y: top + 29 + 30 * b.seed, z: b.z, col: [1, 0.08, 0.05], k: 3.0, rad: 3.2, phase: b.seed, rate: 1.0 });
    } else if (b.h > 90) {
      blinkers.push({ x: b.x, y: top + 2, z: b.z, col: [1, 0.08, 0.05], k: 2.2, rad: 2.4, phase: b.seed, rate: 1.0 });
    }
  });
  heroLines.commit();
}

// ------------------------------------------------------------------ street lamps, beacons, harbor props
{
  const plain = structMat('');
  const xs = [];
  for (let x = -600; x <= 600; x += 40) { xs.push([x, 1]); xs.push([x + 20, -1]); }
  const small = [];
  xs.forEach(([x, s]) => {
    const pg = new THREE.BoxGeometry(0.28, 9.5, 0.28); pg.translate(x, DECK_Y + 4.75, s * 13.9); small.push(pg);
    const ag = new THREE.BoxGeometry(0.2, 0.2, 2.6); ag.translate(x, DECK_Y + 9.4, s * 12.7); small.push(ag);
    staticSprites.add(x, DECK_Y + 9.1, s * 11.6, [1.0, 0.70, 0.40], 1.9, 0.8);
  });
  // pylon aviation beacons + crossbeam lights
  for (const px of [-PYLON_X, PYLON_X]) for (const s of [-1, 1]) {
    blinkers.push({ x: px, y: PYLON_H + 16.5, z: s * CABLE_Z, col: [1, 0.06, 0.04], k: 5.0, rad: 2.6, phase: 0, rate: 2.0 });
    for (const y of [40, 95, 140]) staticSprites.add(px, y, s * (lerp(20, CABLE_Z, y / PYLON_H) + 3.2), [1, 1, 1], 1.4, 0.9);
  }
  // harbor buoys & boats
  const rnd = mulberry32(555);
  const buoys = [[-235, 430, 0], [-150, 345, 1], [-255, 250, 1], [-95, 215, 0], [-330, 540, 1], [60, 260, 0], [210, 330, 1], [-420, 300, 0], [330, 520, 0], [120, 470, 1], [-40, 520, 0], [-520, 520, 1]];
  buoys.forEach(([x, z, c]) => {
    small.push(taperedBox(1.6, 1.6, 0.4, 0.4, 3.2, x, z, x, z));
    blinkers.push({ x, y: 3.7, z, col: c ? [0.1, 1.0, 0.35] : [1.0, 0.08, 0.05], k: 3.2, rad: 0.8, phase: rnd(), rate: 1.0, duty: 0.55 });
  });
  addMerged(small, plain);
  const boats = [[-150, 300, 0.3], [150, 420, -0.5], [-420, 180, 1.2], [380, 200, 0.2], [-30, -260, 0.1], [260, -330, 2.0], [-300, -420, -0.4]];
  boats.forEach(([x, z, rot]) => {
    const grp = new THREE.Group(); grp.position.set(x, 0, z); grp.rotation.y = rot;
    const hull = new THREE.Mesh(taperedBox(22, 6, 26, 7.5, 3.2, 0, 0, 0, 0), plain); grp.add(hull);
    const cab = new THREE.Mesh(new THREE.BoxGeometry(7, 4.5, 5), plain); cab.position.set(-5, 5.4, 0); grp.add(cab);
    scene.add(grp);
    const c = Math.cos(rot), s = Math.sin(rot);
    const P = (lx, ly, lz) => [x + lx * c + lz * s, ly, z - lx * s + lz * c];
    staticSprites.add(...P(-5, 9.2, 0), [1, 0.95, 0.85], 2.2, 0.8);
    staticSprites.add(...P(-1.4, 5.6, 2.6), [1.0, 0.72, 0.4], 1.6, 0.9);
    staticSprites.add(...P(-1.4, 5.6, -2.6), [1.0, 0.72, 0.4], 1.6, 0.9);
    staticSprites.add(...P(11, 3.8, 0), [0.1, 1.0, 0.4], 1.6, 0.6);
    staticSprites.add(...P(-11, 3.8, 0), [1.0, 0.1, 0.06], 1.6, 0.6);
  });
  // far shore dock lights
  for (let i = 0; i < 150; i++) {
    const side = rnd();
    let x, z;
    if (side < 0.6) { x = (rnd() * 2 - 1) * 1500; z = -682 - rnd() * 14; }
    else if (side < 0.85) { x = 602 + rnd() * 12; z = (rnd() * 2 - 1) * 1300; }
    else { x = -602 - rnd() * 12; z = (rnd() * 2 - 1) * 1300; }
    const c = rnd() < 0.6 ? [1.0, 0.68, 0.38] : rnd() < 0.5 ? CYAN : MAGENTA;
    staticSprites.add(x, 7 + rnd() * 9, z, c, 1.8 + rnd() * 1.4, 1.6 + rnd() * 1.6);
  }
  // street-level city glow scattered over the shore districts
  for (let i = 0; i < 420; i++) {
    const side = rnd();
    let x, z;
    if (side < 0.62) { x = (rnd() * 2 - 1) * 1500; z = -700 - rnd() * 520; }
    else if (side < 0.86) { x = 620 + rnd() * 420; z = (rnd() * 2 - 1) * 1100; }
    else { x = -620 - rnd() * 420; z = (rnd() * 2 - 1) * 1100; }
    const c = rnd() < 0.7 ? [1.0, 0.62, 0.32] : rnd() < 0.5 ? CYAN : MAGENTA;
    staticSprites.add(x, 6.5 + rnd() * 3, z, c, 0.9 + rnd() * 0.9, 1.4 + rnd() * 1.4);
  }
  staticSprites.commit();
}

// ------------------------------------------------------------------ vehicles (bodies + light trails)
const LANES = [
  { z: 3.3, dir: 1, v: 39 }, { z: 7.0, dir: 1, v: 33 }, { z: 10.7, dir: 1, v: 27 },
  { z: -3.3, dir: -1, v: 39 }, { z: -7.0, dir: -1, v: 33 }, { z: -10.7, dir: -1, v: 27 },
];
const vehicles = [];
{
  const rnd = mulberry32(4242);
  for (const L of LANES) {
    const n = 15;
    for (let i = 0; i < n; i++) {
      const sp = rnd();
      let col;
      if (sp < 0.12) col = [CYAN[0] * 2.4, CYAN[1] * 2.4, CYAN[2] * 2.4];
      else if (sp < 0.24) col = [MAGENTA[0] * 2.4, MAGENTA[1] * 2.4, MAGENTA[2] * 2.4];
      else if (sp < 0.30) col = [AMBER[0] * 2.4, AMBER[1] * 2.4, AMBER[2] * 2.4];
      else col = L.dir > 0 ? [2.6, 0.14, 0.10] : [1.9, 2.1, 2.4];
      vehicles.push({ lane: L, x0: (i + rnd() * 0.7) * (1240 / n), v: L.v * (0.9 + rnd() * 0.22), col, len: 0.5 + rnd() * 0.25, special: sp < 0.30 });
    }
  }
}
const NV = vehicles.length;
const trails = new FatLines(NV * 2, `
  float t = vT;
  a = t*t*(0.25 + 0.75*t*t);
  col = mix(vC, vec3(1.0), 0.35*t*t*t*t) * 1.25;
`, 0.8);
trails.n = NV * 2;
{
  const VEH_GLSL = `float vx = mod(aVeh.x + aVeh.y*(uTime+60.0), 1240.0) - 620.0; float vdir = sign(aVeh.y);`;
  const cars = [], vehAttr = [], colAttr = [];
  vehicles.forEach((v) => {
    const g1 = new THREE.BoxGeometry(4.6, 0.85, 1.9); g1.translate(0, 0.72, 0);
    const g2 = taperedBox(3.0, 1.75, 1.9, 1.5, 0.62, -0.25, 0, -0.35, 0); g2.translate(0, 1.14, 0);
    for (const g of [g1, g2]) { cars.push(g); vehAttr.push([v.x0, v.lane.dir * v.v, v.lane.z, 0]); colAttr.push(v.col); }
  });
  const mat = structMat(`
  float sideZ = step(0.5, abs(N.z));
  float stripe = (1.0 - smoothstep(0.05, 0.09, abs(vL.y-0.52))) * sideZ;
  emis += vCol * stripe * 0.55;
  emis += vec3(0.5,0.75,1.0) * 0.03 * step(1.16, vL.y) * (1.0-step(0.5,N.y));
  col += rim * vec3(0.05,0.07,0.10);
`, { attrs: 'attribute vec3 iCol; attribute vec4 aVeh;', varys: 'varying vec3 vCol;', base: [0.016, 0.018, 0.024],
    vert: VEH_GLSL + `vCol = iCol; P = vec3(vx + position.x*vdir, ${DECK_Y.toFixed(2)} + position.y, aVeh.z + position.z*vdir); Nn = vec3(normal.x*vdir, normal.y, normal.z*vdir);` });
  addMerged(cars, mat, { aVeh: { size: 4, values: vehAttr }, iCol: { size: 3, values: colAttr } });
  // light pools on the wet asphalt: headlight throw ahead + coloured wash under the trail
  const pools = [], pVeh = [], pCol = [];
  vehicles.forEach((v) => {
    const tl = v.v * v.len;
    const h = new THREE.PlaneGeometry(17, 4.0); h.rotateX(-Math.PI / 2); h.translate(2.35 + 7, 0.06, 0);
    const t = new THREE.PlaneGeometry(tl * 1.3, 3.6); t.rotateX(-Math.PI / 2); t.translate(-(2.35 + tl * 0.45), 0.05, 0);
    pools.push(h, t); pVeh.push([v.x0, v.lane.dir * v.v, v.lane.z, 0], [v.x0, v.lane.dir * v.v, v.lane.z, 0]);
    pCol.push([0.055, 0.058, 0.066], [v.col[0] * 0.07, v.col[1] * 0.07, v.col[2] * 0.07]);
  });
  const pm = new THREE.ShaderMaterial({
    uniforms: { ...G }, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
    vertexShader: `uniform float uTime; attribute vec3 iCol; attribute vec4 aVeh; varying vec2 vUv; varying vec3 vC; varying vec3 vW;
void main(){ ${VEH_GLSL} vUv = uv*2.0-1.0; vC = iCol; vec3 P = vec3(vx + position.x*vdir, ${DECK_Y.toFixed(2)} + position.y, aVeh.z + position.z*vdir); vW = P; gl_Position = projectionMatrix*viewMatrix*vec4(P,1.0); }`,
    fragmentShader: COMMON_GLSL + FOG_GLSL + `varying vec2 vUv; varying vec3 vC; varying vec3 vW; void main(){ float d2 = dot(vUv,vUv); float a = exp(-d2*3.2)*smoothstep(1.0,0.6,d2); gl_FragColor = vec4(vC*a*(1.0-fogFactor(vW)), 1.0); }`,
  });
  const pmesh = addMerged(pools, pm, { aVeh: { size: 4, values: pVeh }, iCol: { size: 3, values: pCol } });
  pmesh.renderOrder = 2;
}

// ------------------------------------------------------------------ drones
const ND = 520;
const N_RING = 190, N_OUT = 120, N_DIA = 168, N_CORE = ND - N_RING - N_OUT - N_DIA;
const drones = [];
{
  const rnd = mulberry32(777);
  for (let i = 0; i < ND; i++) {
    const d = { u: rnd(), strand: i % 2, s1: rnd(), s2: rnd(), s3: rnd() };
    if (i < N_RING) { d.grp = 0; d.k = i / N_RING; }
    else if (i < N_RING + N_OUT) { const j = i - N_RING; d.grp = 1; d.dash = Math.floor(j / 10); d.j = j % 10; d.k = j / N_OUT; }
    else if (i < N_RING + N_OUT + N_DIA) { const j = i - N_RING - N_OUT; d.grp = 2; d.edge = Math.floor(j / 14); d.j = j % 14; d.k = j / N_DIA; }
    else { const j = i - N_RING - N_OUT - N_DIA; d.grp = 3; d.j = j; d.k = j / N_CORE; }
    drones.push(d);
  }
}
const N_DYN = ND + NV * 4 + blinkers.length;
const dyn = new Sprites(N_DYN, 1.8);
dyn.n = N_DYN;
const FORM_C = new V3(0, 262, 0);
const _a = new V3(), _b = new V3(), _c = new V3();
function helixPos(d, t, x0, x1, out) {
  const x = lerp(x0, x1, d.u);
  const ph = x * 0.024 + d.strand * Math.PI + t * 0.9;
  const rad = 25 + 5 * Math.sin(x * 0.045 + t * 1.3);
  out.set(x, 196 + 12 * Math.sin(x * 0.012 + t * 0.8) + rad * Math.sin(ph), rad * Math.cos(ph));
}
const DIA_EDGES = [[0, 2], [0, 3], [0, 4], [0, 5], [1, 2], [1, 3], [1, 4], [1, 5], [2, 3], [3, 4], [4, 5], [5, 2]];
function formationPos(d, t, out) {
  const tau = t - 8, pulse = Math.exp(-((t * 2) % 1) * 4.0);
  if (d.grp === 0) {
    const a = d.k * Math.PI * 2 + tau * 0.22, R = 84 * (1 + 0.035 * pulse);
    out.set(R * Math.cos(a), R * Math.sin(a), 0);
  } else if (d.grp === 1) {
    const a = ((d.dash + 0.64 * d.j / 9) / 12) * Math.PI * 2 - tau * 0.30, R = 106 * (1 + 0.02 * pulse);
    out.set(R * Math.cos(a), R * Math.sin(a), 0);
  } else if (d.grp === 2) {
    const phi = 0.5 + tau * 0.55, sc = 1 + 0.05 * pulse;
    const vert = (k, o) => {
      if (k === 0) o.set(0, 64, 0); else if (k === 1) o.set(0, -64, 0);
      else { const a = phi + (k - 2) * Math.PI / 2; o.set(43 * Math.cos(a), 0, 43 * Math.sin(a)); }
    };
    const e = DIA_EDGES[d.edge]; vert(e[0], _a); vert(e[1], _b);
    out.lerpVectors(_a, _b, d.j / 14).multiplyScalar(sc);
  } else {
    const y = 1 - 2 * (d.j + 0.5) / N_CORE, r = Math.sqrt(1 - y * y), a = d.j * 2.39996 + tau * 1.4, R = 8 + 6 * pulse;
    out.set(R * r * Math.cos(a), R * y, R * r * Math.sin(a));
  }
  out.add(FORM_C);
}
function updateDrones(t, beat) {
  const p = _c, q = new V3();
  for (let i = 0; i < ND; i++) {
    const d = drones[i];
    let r = 0, g = 0, b = 0, rad = 1.1;
    const tw = 0.75 + 0.25 * Math.sin(t * 9 + d.s1 * 40);
    if (t < 8) {
      // Act 1: docked on the deck edge.  Act 2: staggered launch into a double helix above the cables.
      const x = lerp(-110, 430, d.u);
      const side = d.strand ? 1 : -1;
      const hx = x, hy = DECK_Y + 2.2, hz = side * (DECK_HW + 2.4);
      const tl = 4.05 + (x + 110) / 540 * 2.2 + d.s2 * 0.35;
      const e = clamp((t - tl) / 1.7, 0, 1);
      if (e <= 0) {
        p.set(hx, hy, hz);
        const arm = t < 4 ? 0.10 + 0.25 * sstep(2.6, 4.0, t) * (0.5 + 0.5 * Math.sin(t * 12 + x * 0.05)) : 0.5;
        const c = d.strand ? MAGENTA : CYAN; r = c[0] * arm; g = c[1] * arm; b = c[2] * arm; rad = 0.6;
      } else {
        helixPos(d, t, -110, 430, q);
        const ev = 1 - Math.pow(1 - e, 3), eh = easeIO(e);
        const sw = 13 * Math.sin(Math.PI * e), ang = d.s1 * 6.283 + 9 * e;
        p.set(lerp(hx, q.x, eh) + sw * Math.cos(ang), lerp(hy, q.y, ev), lerp(hz, q.z, eh) + sw * Math.sin(ang));
        const c = d.strand ? MAGENTA : CYAN;
        const hot = Math.sin(Math.PI * e), k = (1.5 + 1.6 * hot + 0.8 * beat) * tw;
        r = lerp(c[0], 1, hot * 0.6) * k; g = lerp(c[1], 1, hot * 0.6) * k; b = lerp(c[2], 1, hot * 0.6) * k;
        rad = 1.0 + 0.5 * hot;
      }
    } else {
      const tau = t - 8;
      helixPos(d, t, -250, 250, q);
      formationPos(d, t, p);
      const st = 0.22 + 0.55 * (d.grp === 3 ? 0.9 : d.grp === 2 ? 0.25 + 0.6 * d.k : d.grp === 1 ? 0.15 + 0.7 * d.k : d.k * 0.8) + d.s2 * 0.12;
      const e = easeIO(clamp((tau - st) / 1.05, 0, 1));
      const arc = Math.sin(Math.PI * e) * 22, ang = d.s1 * 6.283 + 5 * e;
      p.set(lerp(q.x, p.x, e) + arc * Math.cos(ang) * 0.6, lerp(q.y, p.y, e) + arc * Math.sin(ang) * 0.5, lerp(q.z, p.z, e) + arc * Math.sin(ang));
      const c0 = d.strand ? MAGENTA : CYAN;
      let c1, k1;
      if (d.grp === 0) { c1 = CYAN; k1 = 1.5 + 1.4 * Math.pow(0.5 + 0.5 * Math.cos(d.k * Math.PI * 6 - t * 6.2832), 3); }
      else if (d.grp === 1) { c1 = MAGENTA; k1 = 1.5 + 1.0 * Math.pow(0.5 + 0.5 * Math.sin(d.dash * 0.5236 * 2 + t * 6.2832), 2); }
      else if (d.grp === 2) { c1 = [1.0, 0.74, 0.30]; k1 = 2.0 + 1.0 * Math.pow(0.5 + 0.5 * Math.sin(d.j * 0.45 - t * 9), 2); if (d.j === 0) { c1 = WHITE; k1 = 4.0; } }
      else { c1 = WHITE; k1 = 2.6; }
      const k = (lerp(1.7, k1, e) + 1.5 * beat * e + 1.2 * Math.sin(Math.PI * e)) * tw;
      r = lerp(c0[0], c1[0], e) * k; g = lerp(c0[1], c1[1], e) * k; b = lerp(c0[2], c1[2], e) * k;
      rad = d.grp === 2 && d.j === 0 ? 1.9 : 1.15 + 0.25 * beat * e;
    }
    dyn.set(i, p.x, p.y, p.z, r, g, b, rad);
  }
}

function updateVehicles(t) {
  let di = ND;
  for (let i = 0; i < NV; i++) {
    const v = vehicles[i], L = v.lane, dir = L.dir;
    let x = (v.x0 + dir * v.v * (t + 60)) % 1240; if (x < 0) x += 1240; x -= 620;
    const y = DECK_Y, z = L.z;
    const front = x + dir * 2.35, rear = x - dir * 2.35;
    const tl = v.v * v.len;
    // trail: starts at the light source and streams out behind the vehicle
    const hx = dir > 0 ? rear : front;
    const tail = hx - dir * tl;
    for (let k = 0; k < 2; k++) {
      const zz = z + (k ? 0.72 : -0.72);
      trails.set(i * 2 + k, tail, y + 0.66, zz, hx, y + 0.66, zz, 0.15, v.col);
    }
    // head lamps (white) and tail lamps (red / neon)
    const hc = v.special && dir < 0 ? v.col : HEAD_COL, tc = dir > 0 ? v.col : TAIL_COL;
    dyn.set(di++, front + dir * 0.05, y + 0.62, z - 0.72, hc[0], hc[1], hc[2], 0.42);
    dyn.set(di++, front + dir * 0.05, y + 0.62, z + 0.72, hc[0], hc[1], hc[2], 0.42);
    dyn.set(di++, rear - dir * 0.05, y + 0.70, z - 0.72, tc[0], tc[1], tc[2], 0.36);
    dyn.set(di++, rear - dir * 0.05, y + 0.70, z + 0.72, tc[0], tc[1], tc[2], 0.36);
  }
  for (const bl of blinkers) {
    const ph = (t * bl.rate + bl.phase) % 1;
    const on = bl.duty ? (ph < bl.duty ? 1 : 0.04) : Math.exp(-ph * 4.5);
    dyn.set(di++, bl.x, bl.y, bl.z, bl.col[0] * bl.k * on, bl.col[1] * bl.k * on, bl.col[2] * bl.k * on, bl.rad);
  }
  trails.commit();
}
const HEAD_COL = [2.4, 2.5, 2.8], TAIL_COL = [2.2, 0.10, 0.08];

// ------------------------------------------------------------------ rain
let rain;
{
  const NR = 7000, rnd = mulberry32(31337);
  const base = new Float32Array(NR * 2 * 3), prm = new Float32Array(NR * 2 * 2);
  for (let i = 0; i < NR; i++) {
    const x = rnd(), y = rnd(), z = rnd(), r = rnd();
    for (let k = 0; k < 2; k++) { base.set([x, y, z], (i * 2 + k) * 3); prm.set([k, r], (i * 2 + k) * 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(base, 3));
  g.setAttribute('aPrm', new THREE.BufferAttribute(prm, 2));
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...G, uBox: { value: new V3(64, 44, 64) }, uVel: { value: new V3(5.5, -26, 2.5) }, uStreak: { value: new V3() }, uGain: { value: 1 } },
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
    vertexShader: `
attribute vec2 aPrm; uniform float uTime; uniform vec3 uBox; uniform vec3 uVel; uniform vec3 uStreak; varying float vA;
void main(){
  vec3 p = position*uBox + uVel*uTime*(0.82+0.36*aPrm.y);
  p = mod(p - cameraPosition + uBox*0.5, uBox) - uBox*0.5 + cameraPosition;
  p += uStreak * aPrm.x * (0.7+0.6*aPrm.y);
  vec4 mv = viewMatrix * vec4(p,1.0);
  float d = -mv.z;
  vA = (0.25 + 0.75*aPrm.x) * smoothstep(0.6, 3.0, d) * (1.0 - smoothstep(18.0, 32.0, d)) * (0.5+0.5*aPrm.y);
  gl_Position = projectionMatrix * mv;
}`,
    fragmentShader: `uniform float uGain; varying float vA; void main(){ gl_FragColor = vec4(vec3(0.50,0.66,0.85)*vA*uGain, 1.0); }`,
  });
  rain = new THREE.LineSegments(g, mat);
  rain.frustumCulled = false; rain.renderOrder = 8;
  scene.add(rain);
}

// ------------------------------------------------------------------ post-processing
const sceneRT = new THREE.WebGLRenderTarget(W, H, { type: qs.get('ldrS') ? THREE.UnsignedByteType : HDR_TYPE, depthBuffer: true, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const fsScene = new THREE.Scene(), fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const fsQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), null); fsQuad.frustumCulled = false; fsScene.add(fsQuad);
const FS_VERT = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
function fsMat(uniforms, frag) { return new THREE.ShaderMaterial({ uniforms, vertexShader: FS_VERT, fragmentShader: frag, depthTest: false, depthWrite: false }); }
function fsPass(mat, target) { fsQuad.material = mat; renderer.setRenderTarget(target); renderer.render(fsScene, fsCam); }
const mkRT = (w, h) => new THREE.WebGLRenderTarget(w, h, { type: qs.get('ldrB') ? THREE.UnsignedByteType : HDR_TYPE, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const LEVELS = 4;                 // 320x180 -> 40x23
const down = [], up = [];
for (let i = 0; i < LEVELS; i++) { const w = Math.max(2, Math.round(W / (4 << i))), h = Math.max(2, Math.round(H / (4 << i))); down.push(mkRT(w, h)); up.push(i < LEVELS - 1 ? mkRT(w, h) : null); }
const streakA = mkRT(160, 90), streakB = mkRT(160, 90);
const preMat = fsMat({ tSrc: { value: null }, uTexel: { value: new THREE.Vector2() } }, `
uniform sampler2D tSrc; uniform vec2 uTexel; varying vec2 vUv;
void main(){
  vec3 c = texture2D(tSrc, vUv + uTexel*vec2(-1.0,-1.0)).rgb + texture2D(tSrc, vUv + uTexel*vec2(1.0,-1.0)).rgb + texture2D(tSrc, vUv + uTexel*vec2(-1.0,1.0)).rgb + texture2D(tSrc, vUv + uTexel*vec2(1.0,1.0)).rgb;
  c = min(c*0.25, vec3(16.0));
  float br = max(c.r, max(c.g, c.b)); float w = smoothstep(0.38, 1.2, br);
  gl_FragColor = vec4(c * w / (1.0 + 0.08*br), 1.0);
}`);
const downMat = fsMat({ tSrc: { value: null }, uTexel: { value: new THREE.Vector2() } }, `
uniform sampler2D tSrc; uniform vec2 uTexel; varying vec2 vUv;
void main(){ vec3 c = texture2D(tSrc, vUv + uTexel*vec2(-1.0,-1.0)).rgb + texture2D(tSrc, vUv + uTexel*vec2(1.0,-1.0)).rgb + texture2D(tSrc, vUv + uTexel*vec2(-1.0,1.0)).rgb + texture2D(tSrc, vUv + uTexel*vec2(1.0,1.0)).rgb; gl_FragColor = vec4(c*0.25, 1.0); }`);
const upMat = fsMat({ tLow: { value: null }, tHigh: { value: null }, uTexel: { value: new THREE.Vector2() }, uW: { value: 1 } }, `
uniform sampler2D tLow; uniform sampler2D tHigh; uniform vec2 uTexel; uniform float uW; varying vec2 vUv;
void main(){
  vec3 c = texture2D(tLow, vUv + uTexel*vec2(-1.0,-1.0)).rgb + texture2D(tLow, vUv + uTexel*vec2(1.0,-1.0)).rgb + texture2D(tLow, vUv + uTexel*vec2(-1.0,1.0)).rgb + texture2D(tLow, vUv + uTexel*vec2(1.0,1.0)).rgb;
  gl_FragColor = vec4(texture2D(tHigh, vUv).rgb + c*0.25*uW, 1.0);
}`);
const streakMat = fsMat({ tSrc: { value: null }, uStep: { value: new THREE.Vector2() } }, `
uniform sampler2D tSrc; uniform vec2 uStep; varying vec2 vUv;
void main(){ vec3 c = texture2D(tSrc, vUv).rgb*0.20; for (int i = 1; i <= 5; i++){ float f = float(i); float w = 0.16*exp(-f*f*0.09); c += (texture2D(tSrc, vUv + uStep*f).rgb + texture2D(tSrc, vUv - uStep*f).rgb)*w; } gl_FragColor = vec4(c, 1.0); }`);

// title card (lower third) drawn with the 2D canvas API
const titleTex = (() => {
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d');
  const FONT = '"URW Gothic", "URW Gothic L", "Nimbus Sans", "Liberation Sans", "DejaVu Sans", sans-serif';
  const X0 = 78, Y0 = 618;
  x.textBaseline = 'alphabetic';
  x.fillStyle = '#ff2bb8'; x.fillRect(X0, Y0 - 36, 5, 68);
  x.shadowColor = 'rgba(40,220,255,0.55)'; x.shadowBlur = 14;
  x.font = `600 40px ${FONT}`; x.letterSpacing = '5px'; x.fillStyle = '#f4fbff';
  const t1 = 'CYBER HARBOR BRIDGE';
  x.fillText(t1, X0 + 22, Y0);
  const w1 = x.measureText(t1).width;
  x.font = `400 26px ${FONT}`; x.letterSpacing = '1.5px'; x.fillStyle = '#7fe9ff';
  const t2 = '— Procedural Three.js';
  x.fillText(t2, X0 + 22 + w1 + 12, Y0 - 2);
  const w2 = x.measureText(t2).width;
  x.shadowBlur = 0;
  const gr = x.createLinearGradient(X0 + 22, 0, X0 + 22 + w1 + w2 + 40, 0);
  gr.addColorStop(0, 'rgba(60,230,255,0.95)'); gr.addColorStop(0.7, 'rgba(255,60,190,0.8)'); gr.addColorStop(1, 'rgba(255,60,190,0)');
  x.fillStyle = gr; x.fillRect(X0 + 22, Y0 + 13, w1 + w2 + 40, 2);
  x.font = `400 13px ${FONT}`; x.letterSpacing = '4.5px'; x.fillStyle = 'rgba(190,215,235,0.82)';
  x.fillText('A NOCTURNAL LIGHT-SHOW FILM  /  RAIN · NEON · DRONES', X0 + 23, Y0 + 36);
  const tex = new THREE.CanvasTexture(c);
  tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.generateMipmaps = false; tex.colorSpace = THREE.NoColorSpace;
  return tex;
})();

const finalMat = fsMat({
  tScene: { value: sceneRT.texture }, tBloom: { value: up[0].texture }, tStreak: { value: streakB.texture }, tTitle: { value: titleTex },
  uFade: { value: 1 }, uFrame: { value: 0 }, uFlip: { value: MODE === 'still' ? 0 : 1 }, uTitle: { value: 0 }, uTitleOut: { value: 1 },
  uExposure: { value: 1.0 }, uBloom: { value: 1.0 }, uTint: { value: new V3(1, 1, 1) }, uFlash: { value: 0 },
}, `
uniform sampler2D tScene; uniform sampler2D tBloom; uniform sampler2D tStreak; uniform sampler2D tTitle;
uniform float uFade; uniform float uFrame; uniform float uFlip; uniform float uTitle; uniform float uTitleOut; uniform float uExposure; uniform float uBloom; uniform vec3 uTint; uniform float uFlash;
varying vec2 vUv;
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
float h12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
void main(){
  vec2 uv = vUv; if (uFlip > 0.5) uv.y = 1.0 - uv.y;
  vec2 cc = uv - 0.5;
  vec3 col = texture2D(tScene, uv).rgb;
  vec3 bl = texture2D(tBloom, uv).rgb;
  vec3 st = texture2D(tStreak, uv).rgb;
  col += bl * uBloom + st * vec3(0.35,0.6,1.0) * 0.5;
  col *= uExposure * (1.0 + uFlash);
  col = aces(col * uTint);
  col = sqrt(col) * (0.94 + 0.06*col);          // ~gamma 2.2 without pow()
  // grade: cool shadows, gentle contrast
  float l = dot(col, vec3(0.299,0.587,0.114));
  col = mix(col, col*vec3(0.90,1.0,1.10) + vec3(0.0,0.006,0.016), 1.0 - smoothstep(0.0,0.5,l));
  col = mix(vec3(l), col, 1.10);
  float vig = 1.0 - dot(cc*vec2(1.0,0.85), cc*vec2(1.0,0.85))*1.25;
  col *= clamp(vig, 0.0, 1.0);
  col += (h12(uv*vec2(1280.0,720.0) + uFrame*vec2(17.13,29.71)) - 0.5) * 0.022;
  // lower-third title
  float tv = uTitle * uTitleOut;
  if (tv > 0.001) {
    float scrim = smoothstep(0.34, 0.06, uv.y) * smoothstep(1.05, 0.25, uv.x);
    col *= 1.0 - 0.50*scrim*tv;
    vec4 tt = texture2D(tTitle, uv);
    float wipe = smoothstep(0.0, 0.10, uTitle*1.15 - uv.x*0.95 - 0.02);
    col = mix(col, tt.rgb, tt.a * wipe * uTitleOut);
  }
  col *= uFade;
  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}`);

// ------------------------------------------------------------------ camera choreography
function camAt(t) {
  const o = { pos: new V3(), tgt: new V3(), fov: 55, fog: 0.0012 };
  if (t < 4) {                      // ACT 1 — Harbor Approach: low dolly skimming the water
    const u = t / 4, e = 1 - Math.pow(1 - u, 1.35);
    o.pos.set(lerp(-330, -128, e), lerp(2.0, 8.5, e * e), lerp(590, 168, e));
    o.tgt.set(lerp(30, -60, e), lerp(58, 96, e), 0);
    o.pos.y += 0.25 * Math.sin(t * 2.1); o.pos.x += 0.6 * Math.sin(t * 1.3);
    o.fov = 56; o.fog = 0.00155;
  } else if (t < 8) {               // ACT 2 — Deck & Cables: high-speed tracking run along the roadway
    const u = (t - 4) / 4;
    const x = -272 + 80 * (t - 4) + 6 * u * u;
    o.pos.set(x, DECK_Y + 3.3 + 0.9 * u + 0.05 * Math.sin(t * 23), 1.2 + 0.5 * Math.sin(t * 1.9));
    o.tgt.set(x + 120, DECK_Y + 16 + 52 * sstep(0.1, 1.0, u), -3 + 3 * Math.sin(t * 0.9));
    o.fov = 70; o.fog = 0.00115;
  } else {                          // ACT 3 — Drone Constellation: elevated pull-back orbit
    const u = (t - 8) / 4, e = 0.45 * u + 0.55 * u * u * (3 - 2 * u);
    const th = lerp(50, 93, e) * Math.PI / 180, R = lerp(400, 585, e), h = lerp(88, 165, e);
    o.pos.set(R * Math.cos(th), h, R * Math.sin(th));
    o.tgt.set(lerp(20, 0, e), lerp(140, 158, e), 0);
    o.fov = 52; o.fog = 0.00092;
  }
  return o;
}

const _vel = new V3();
function setFrame(f) {
  const t = f / FPS;
  G.uTime.value = t;
  const beat = Math.exp(-((t * 2) % 1) * 5.0);
  G.uBeat.value = t < 4 ? beat * 0.45 : beat;
  G.uShow.value = t < 8 ? 0 : sstep(8.6, 10.2, t);
  const c = camAt(t);
  camera.position.copy(c.pos); camera.fov = c.fov; camera.up.set(0, 1, 0); camera.lookAt(c.tgt);
  camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  mirrorCam.position.set(c.pos.x, -c.pos.y, c.pos.z); mirrorCam.fov = c.fov; mirrorCam.up.set(0, 1, 0);
  mirrorCam.lookAt(c.tgt.x, -c.tgt.y, c.tgt.z); mirrorCam.updateProjectionMatrix(); mirrorCam.updateMatrixWorld(true);
  G.uFogDensity.value = c.fog;
  // camera velocity (for rain streak direction)
  const act = Math.min(2, Math.floor(t / 4)), dt = 0.01;
  const t2 = Math.floor((t + dt) / 4) === act ? t + dt : t - dt;
  const c2 = camAt(t2);
  _vel.subVectors(c2.pos, c.pos).multiplyScalar(1 / (t2 - t));
  const ru = rain.material.uniforms, rv = ru.uVel.value;
  const kc = act === 0 ? 0.005 : act === 1 ? 0.013 : 0.002;
  ru.uStreak.value.set(-rv.x * 0.034 + _vel.x * kc, -rv.y * 0.034 + _vel.y * kc, -rv.z * 0.034 + _vel.z * kc);
  ru.uGain.value = act === 0 ? 0.36 : act === 1 ? 0.32 : 0.19;
  updateDrones(t, beat);
  updateVehicles(t);
  dyn.commit();
  const fu = finalMat.uniforms;
  fu.uFrame.value = f;
  fu.uFade.value = sstep(0, 0.45, t) * sstep(0, 1, (TOTAL - 1) / FPS - t > 0 ? ((TOTAL - 1) / FPS - t) / 0.56 : 0);
  fu.uTitle.value = sstep(0.45, 1.35, t); fu.uTitleOut.value = 1 - sstep(3.25, 3.75, t);
  fu.uExposure.value = act === 0 ? 1.25 : act === 1 ? 1.12 : 1.18;
  fu.uBloom.value = act === 0 ? 1.0 : act === 1 ? 0.9 : 1.05;
  const tc = t - act * 4;
  fu.uFlash.value = act > 0 ? 0.9 * Math.exp(-tc * 9.0) : 0;
  if (act === 0) fu.uTint.value.set(0.92, 1.0, 1.08); else if (act === 1) fu.uTint.value.set(1.0, 0.98, 1.04); else fu.uTint.value.set(1.0, 1.0, 1.0);
}

const _px = new Uint8Array(4), _pf = new Float32Array(4);
function mark(name) {
  if (!window.__profile) return;
  if (name === 'final') gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, _px); else gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.FLOAT, _pf);
  const now = performance.now(); (window.__prof = window.__prof || {})[name] = (window.__prof[name] || 0) + now - window.__t; window.__t = now;
}
function renderFrame(f) {
  if (window.__profile) window.__t = performance.now();
  setFrame(f);
  mark('cpu');
  // planar reflection pass
  water.visible = false; rain.visible = false;
  G.uRes.value.set(RW, RH);
  renderer.setRenderTarget(reflRT); renderer.render(scene, mirrorCam);
  mark('reflection');
  // beauty pass
  water.visible = !(window.__hide && window.__hide.water); rain.visible = !(window.__hide && window.__hide.rain);
  G.uRes.value.set(W, H);
  renderer.setRenderTarget(sceneRT); renderer.render(scene, camera);
  mark('beauty');
  // bloom pyramid (dual-filter): quarter-res prefilter, 3 downsamples, 3 upsamples
  preMat.uniforms.tSrc.value = sceneRT.texture; preMat.uniforms.uTexel.value.set(1.0 / W, 1.0 / H);
  fsPass(preMat, down[0]);
  for (let i = 1; i < LEVELS; i++) {
    downMat.uniforms.tSrc.value = down[i - 1].texture; downMat.uniforms.uTexel.value.set(0.5 / down[i - 1].width, 0.5 / down[i - 1].height);
    fsPass(downMat, down[i]);
  }
  const WGT = [0, 0.85, 1.05, 1.35];
  let low = down[LEVELS - 1];
  for (let i = LEVELS - 2; i >= 0; i--) {
    upMat.uniforms.tLow.value = low.texture; upMat.uniforms.tHigh.value = down[i].texture;
    upMat.uniforms.uTexel.value.set(0.5 / low.width, 0.5 / low.height); upMat.uniforms.uW.value = WGT[i + 1];
    fsPass(upMat, up[i]); low = up[i];
  }
  // anamorphic streak (eighth-res, two horizontal blurs)
  streakMat.uniforms.tSrc.value = down[1].texture; streakMat.uniforms.uStep.value.set(1.0 / 160, 0); fsPass(streakMat, streakA);
  streakMat.uniforms.tSrc.value = streakA.texture; streakMat.uniforms.uStep.value.set(3.5 / 160, 0); fsPass(streakMat, streakB);
  mark('bloom');
  fsPass(finalMat, null);
  mark('final');
}
window.renderFrame = renderFrame;
window.__dbg = { scene, rain, water, renderer, THREE, sceneRT, reflRT };

async function run() {
  // Two buffers: the upload of frame N overlaps with the GPU work of frame N+1.
  const bufs = [new Uint8Array(W * H * 4), new Uint8Array(W * H * 4)];
  let prev = null, k = 0;
  for (let f = WORKER; f < TOTAL; f += NWORK) {
    const buf = bufs[k]; k ^= 1;
    renderFrame(f);
    gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
    const up = fetch('/frame?i=' + f, { method: 'POST', body: buf }).then((r) => r.text());
    if (prev) await prev;
    prev = up;
  }
  if (prev) await prev;
  await fetch('/done?w=' + WORKER, { method: 'POST' });
}
window.__ready = true;
if (MODE === 'render') run().catch((e) => fetch('/error', { method: 'POST', body: String(e && e.stack || e) }));
