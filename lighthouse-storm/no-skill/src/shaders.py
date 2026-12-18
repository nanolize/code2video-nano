"""GLSL sources."""

COMMON = r"""
#version 430 core
#define PI 3.14159265359
uniform float uTime;
uniform vec3 uCamPos;
uniform mat4 uVP;
uniform vec3 uCamR, uCamU, uCamF;
uniform vec2 uTanFov;
uniform vec2 uJitter;
uniform sampler2D uEnv;
uniform sampler3D uNoise3;
uniform vec3 uLampPos, uBeamDir1, uBeamDir2;
uniform float uBeamI, uLampGlow;
uniform vec4 uFlash[3];
uniform float uDawn, uStorm;
uniform vec3 uSunDir, uMoonDir;
uniform float uSubJit;
const vec3 FLASHCOL = vec3(0.74, 0.82, 1.0);
const vec3 LAMPCOL = vec3(1.0, 0.80, 0.48);
const float SKYDIST = 60000.0;
const float BEAM_W2 = 0.0011;
const float BEAM_RC = 45.0;

vec2 envUV(vec3 d){
    float az = (abs(d.x) + abs(d.z) > 1e-5) ? atan(d.x, d.z) : 0.0;
    float el = asin(clamp(d.y, -1.0, 1.0));
    return vec2(az / (2.0 * PI) + 0.5, (el + 0.15) / (0.5 * PI + 0.15));
}
vec3 envLookup(vec3 d, float lod){
    return textureLod(uEnv, envUV(d), lod).rgb;
}
float beamAng(vec3 n){
    float a1 = 1.0 - dot(n, uBeamDir1);
    float a2 = 1.0 - dot(n, uBeamDir2);
    return exp(-a1 / BEAM_W2) + exp(-a2 / BEAM_W2);
}
float beamFall(float r){ return 1.0 / pow(1.0 + r / BEAM_RC, 1.7); }
// irradiance-like factor from the rotating beam at world point p
float beamAt(vec3 p){
    vec3 d = p - uLampPos; float r = length(d);
    return uBeamI * beamAng(d / r) * beamFall(r);
}
float lampGlowAt(vec3 p){
    vec3 d = p - uLampPos; float r2 = dot(d, d);
    return uLampGlow / (1.0 + r2 / 150.0);
}
float flashSum(vec3 p, vec3 N, float wrap){
    float s = 0.0;
    for(int j = 0; j < 3; j++){
        vec3 L = normalize(uFlash[j].xyz - p);
        s += uFlash[j].w * max((dot(N, L) + wrap) / (1.0 + wrap), 0.0);
    }
    return s;
}
float flashTotal(){ return uFlash[0].w + uFlash[1].w + uFlash[2].w; }
vec3 safeNorm(vec3 v){ float l = length(v); if(l > 1e-6) return v / l; return vec3(0.0, 1.0, 0.0); }   // interpolated normals can cancel on a sharp ridge
float sstep(float a, float b, float x){
    float t = clamp((x - a) / (b - a), 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
}
float hash12(vec2 p){
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
vec3 viewRay(vec2 uv){
    vec2 ndc = uv * 2.0 - 1.0 - uJitter;
    return normalize(uCamF + ndc.x * uTanFov.x * uCamR + ndc.y * uTanFov.y * uCamU);
}
"""

FS_VERT = COMMON + r"""
in vec2 in_pos;
out vec2 v_uv;
uniform float uFlipY;
void main(){
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos.x, in_pos.y * (uFlipY > 0.5 ? -1.0 : 1.0), 0.0, 1.0);
}
"""

# ------------------------------------------------------------------ sky
SKY_FRAG = COMMON + r"""
in vec2 v_uv;
out vec4 fragColor;
uniform int uMode;
uniform int uSteps;
uniform float uCloudCov, uEdgeX;
uniform vec3 uCloudOff;
const float CB = 520.0, CT = 2150.0;

float cloudDens(vec3 p){
    if(p.y < CB - 480.0 || p.y > CT) return 0.0;
    vec3 q = p + uCloudOff;
    float n0 = texture(uNoise3, q / 7400.0).r;
    float base = CB - (n0 - 0.5) * 1000.0;            // bulging underside
    float hp = sstep(base, base + 220.0, p.y) * (1.0 - sstep(CT - 800.0, CT, p.y));
    if(hp <= 0.0) return 0.0;
    float n = n0 * 0.60 + texture(uNoise3, q / 2350.0 + 0.37).g * 0.27 + texture(uNoise3, q / 760.0 + 0.11).b * 0.13;
    float cov = uCloudCov - 0.62 * sstep(uEdgeX - 9000.0, uEdgeX + 2500.0, p.x);
    return max((n - (1.0 - cov)) * 3.2, 0.0) * hp;
}
vec3 atmosphere(vec3 rd, float sunK){
    float e = max(rd.y, 0.0);
    vec2 h = normalize(rd.xz + vec2(1e-5));
    vec2 sh = normalize(uSunDir.xz);
    float cs = max(dot(h, sh), 0.0);
    float ca = dot(h, sh) * 0.5 + 0.5;
    vec3 zen = mix(vec3(0.0030, 0.0048, 0.0100), vec3(0.030, 0.062, 0.150), uDawn);
    vec3 horN = vec3(0.0085, 0.0120, 0.0190);
    vec3 horD = mix(vec3(0.085, 0.115, 0.215), vec3(0.36, 0.20, 0.19), ca * ca * ca * ca);
    horD = mix(horD, vec3(1.15, 0.42, 0.115), pow(cs, 3.0));
    vec3 hor = mix(horN, horD, uDawn);
    float k = 1.0 - exp(-e * mix(5.5, 3.6, uDawn));
    vec3 c = mix(hor, zen, pow(k, 0.75));
    // band of orange hugging the horizon near the sun
    c += uDawn * vec3(0.95, 0.27, 0.05) * exp(-e * 26.0) * pow(cs, 6.0);
    float sd = max(dot(rd, uSunDir), 0.0);
    c += uDawn * uDawn * (sunK * (vec3(3.4, 1.35, 0.32) * pow(sd, 320.0) + vec3(14.0, 6.5, 1.8) * pow(sd, 5000.0)) + vec3(0.55, 0.20, 0.05) * pow(sd, 22.0));
    return c;
}
vec3 hazeCol(vec3 rd, vec3 ro){
    vec3 c = atmosphere(normalize(vec3(rd.x, 0.02, rd.z)), 0.0);
    c = mix(c * 1.25 + vec3(0.004, 0.005, 0.007) * uStorm, c, uDawn);
    for(int j = 0; j < 3; j++){
        vec3 L = normalize(uFlash[j].xyz - ro);
        c += FLASHCOL * uFlash[j].w * (0.02 + 0.14 * pow(max(dot(rd, L), 0.0), 6.0));
    }
    return c;
}
void main(){
    vec3 rd; vec3 ro = uCamPos;
    float jit;
    if(uMode == 1){
        float az = (v_uv.x - 0.5) * 2.0 * PI;
        float el = v_uv.y * (0.5 * PI + 0.15) - 0.15;
        rd = vec3(sin(az) * cos(el), sin(el), cos(az) * cos(el));
        jit = 0.5;
    } else {
        rd = viewRay(v_uv);
        jit = fract(ign(gl_FragCoord.xy) + uSubJit);
    }
    vec3 bg = atmosphere(rd, 1.0);
    vec3 haze = hazeCol(rd, ro);
    vec3 col = vec3(0.0); float T = 1.0;
    if(rd.y > 0.008){
        float tb = (CB - 480.0 - ro.y) / rd.y, tt = (CT - ro.y) / rd.y;
        tt = min(tt, tb + 26000.0);
        int N = (uMode == 0 && flashTotal() > 0.004) ? uSteps * 3 / 2 : uSteps;
        float dt = (tt - tb) / float(N);
        float t = tb + dt * jit;
        float mu = max(dot(rd, uMoonDir), 0.0);
        float moonPh = 0.22 + 1.6 * pow(mu, 5.0) + 10.0 * pow(mu, 48.0);
        vec3 moonCol = vec3(0.050, 0.066, 0.095) * (1.0 - 0.85 * uDawn);
        vec2 sunH = normalize(uSunDir.xz);
        for(int i = 0; i < N; i++){
            vec3 p = ro + rd * t;
            float d = cloudDens(p);
            if(d > 0.003){
                float dl = cloudDens(p + uMoonDir * 240.0);
                float hf = clamp((p.y - CB) / (CT - CB), 0.0, 1.0);
                vec3 L = moonCol * moonPh * exp(-dl * 2.6 - d * 1.2) * (0.35 + 0.65 * hf);
                L += vec3(0.0052, 0.0066, 0.0100) * (0.55 + 0.45 * hf) * (1.0 + 1.2 * exp(-d * 3.0));
                // dawn: warm light sneaking under the cloud deck + cool daylight from above
                float sf = max(dot(normalize(p.xz - ro.xz + vec2(1e-3)), sunH), 0.0);
                float sp = max(dot(rd, uSunDir), 0.0);
                float dS = uDawn > 0.01 ? cloudDens(p + vec3(sunH.x, -0.20, sunH.y) * 330.0) : 0.0;
                vec3 warm = vec3(1.35, 0.42, 0.14) * exp(-max(p.y - CB + 300.0, 0.0) / 420.0) * (0.05 + 0.95 * pow(sf, 6.0)) * exp(-dS * 2.4) * mix(1.0, 0.30, sstep(0.10, 0.55, rd.y));
                warm += vec3(1.5, 0.60, 0.22) * pow(sp, 8.0) * exp(-d * 2.0) * 0.5;
                vec3 cool = vec3(0.030, 0.046, 0.088) * (0.30 + 0.70 * hf) * exp(-dl * 1.5);
                L += uDawn * (warm * (0.15 + 0.85 * uDawn) + cool);
                for(int j = 0; j < 3; j++){
                    if(uFlash[j].w < 0.003) continue;
                    vec3 v = p - uFlash[j].xyz; float r2 = dot(v, v); float r = sqrt(r2);
                    float dF = cloudDens(p - v / max(r, 1.0) * min(280.0, r * 0.5));     // cloud between here and the channel
                    L += FLASHCOL * uFlash[j].w * 10.0 / (1.0 + r2 / (430.0 * 430.0)) * exp(-r / 5200.0)
                         * exp(-dF * 1.9) * (0.35 + 0.65 * exp(-d * 1.2));
                }
                L = mix(haze, L, exp(-t / 24000.0));
                float a = 1.0 - exp(-d * dt * 0.0075);
                col += T * a * L; T *= 1.0 - a;
                if(T < 0.015) break;
            }
            t += dt;
        }
    }
    vec3 c = bg * T + col;
    float hz = exp(-max(rd.y, 0.0) * mix(16.0, 30.0, uDawn));
    c = mix(c, haze, hz * mix(0.96, 0.55, uDawn));
    fragColor = vec4(c, 1.0);
}
"""

BLIT_FRAG = r"""
#version 430 core
in vec2 v_uv; out vec4 fragColor;
uniform sampler2D uTex; uniform float uAlpha;
void main(){ fragColor = vec4(texture(uTex, v_uv).rgb, uAlpha); }
"""
SKYBLIT_FRAG = r"""
#version 430 core
in vec2 v_uv; out vec4 fragColor;
uniform sampler2D uTex; uniform float uAlpha; uniform vec2 uTexel;
void main(){
    vec3 c = vec3(0.0);
    for(int j = -1; j <= 1; j++) for(int i = -1; i <= 1; i++) c += texture(uTex, v_uv + vec2(float(i), float(j)) * uTexel).rgb;
    fragColor = vec4(c / 9.0, uAlpha);
}
"""

# ------------------------------------------------------------------ ocean
OCEAN_VERT = COMMON + r"""
in vec2 in_uv;
uniform sampler2D uA0, uA1, uA2;
uniform vec3 uL, uAmp;
uniform float uChop, uYaw, uHalfAz, uR0, uLnQ, uNR, uNA;
out vec2 v_xz; out vec3 v_wpos;
void main(){
    float i = in_uv.x * (uNR - 1.0);
    float r = uR0 * (exp(uLnQ * i) - 1.0);
    if(i > uNR - 1.5) r = 180000.0;
    float az = uYaw + (in_uv.y * 2.0 - 1.0) * uHalfAz;
    vec2 xz = uCamPos.xz + r * vec2(sin(az), cos(az));
    float sp = max((r + uR0) * uLnQ, r * 2.0 * uHalfAz / (uNA - 1.0));
    vec3 l = max(log2(sp / (uL / 512.0)), vec3(0.0));
    vec4 a0 = textureLod(uA0, xz / uL.x, l.x);
    vec4 a1 = textureLod(uA1, xz / uL.y, l.y);
    vec4 a2 = textureLod(uA2, xz / uL.z, l.z);
    vec3 disp = uAmp.x * vec3(uChop * a0.x, a0.y, uChop * a0.z)
              + uAmp.y * vec3(uChop * a1.x, a1.y, uChop * a1.z)
              + uAmp.z * vec3(uChop * a2.x, a2.y, uChop * a2.z);
    disp *= 1.0 - sstep(7000.0, 12000.0, r);
    vec3 wp = vec3(xz.x, 0.0, xz.y) + disp;
    v_xz = xz; v_wpos = wp;
    gl_Position = uVP * vec4(wp - uCamPos, 1.0);
}
"""

OCEAN_FRAG = COMMON + r"""
in vec2 v_xz; in vec3 v_wpos;
out vec4 fragColor;
uniform sampler2D uA0, uA1, uB0, uB1, uB2, uFoam0, uFoamTex, uTerrain;
uniform vec3 uL, uAmp, uSlopeVar, uWindDir;
uniform float uChop, uTerOrg, uTerSize;

void main(){
    vec3 toCam = uCamPos - v_wpos; float dist = length(toCam); vec3 V = toCam / dist;
    vec2 uv0 = v_xz / uL.x, uv1 = v_xz / uL.y, uv2 = v_xz / uL.z;
    vec4 b0 = texture(uB0, uv0), b1 = texture(uB1, uv1), b2 = texture(uB2, uv2);
    vec4 a0 = texture(uA0, uv0), a1 = texture(uA1, uv1);
    // pixel footprint -> slope variance that filtering removed -> roughness
    vec2 dx = dFdx(v_xz), dy = dFdy(v_xz);
    float pa = length(dx), pb = length(dy);
    float foot = sqrt(max(min(pa, pb), max(pa, pb) / 8.0) * max(pa, pb));
    vec3 lod = log2(max(vec3(foot) / (uL / 512.0), vec3(1e-3)));
    vec3 lostF = clamp((lod - vec3(1.2, 1.2, 0.2)) / vec3(3.2, 3.2, 4.3), 0.0, 1.0);
    vec3 a2v = uAmp * uAmp;
    float lost = dot(uSlopeVar * a2v, lostF);
    float sig = sqrt(lost + 0.0009);

    vec2 slope = uAmp.x * b0.xy + uAmp.y * b1.xy + uAmp.z * b2.xy;
    float jxx = 1.0 + uChop * (uAmp.x * b0.z + uAmp.y * b1.z);
    float jzz = 1.0 + uChop * (uAmp.x * b0.w + uAmp.y * b1.w);
    float jxz = uChop * (uAmp.x * a0.w + uAmp.y * a1.w);
    float J = jxx * jzz - jxz * jxz;
    vec3 N = normalize(vec3(-slope.x / max(jxx, 0.35), 1.0, -slope.y / max(jzz, 0.35)));
    float ndv = dot(N, V);
    if(ndv < 0.03) { N = normalize(N + V * (0.03 - ndv)); ndv = dot(N, V); }
    ndv = clamp(ndv, 0.0, 1.0);

    // ---- foam
    float fAcc = texture(uFoam0, uv0).r;
    float white = sstep(0.82, 0.50, J);
    vec2 tuv = (v_xz - uTerOrg) / uTerSize;
    float th = -30.0;
    if(tuv.x > 0.0 && tuv.x < 1.0 && tuv.y > 0.0 && tuv.y < 1.0) th = texture(uTerrain, tuv).r;
    float depth = v_wpos.y - th;
    float surge = 0.5 + 0.5 * sin(uTime * 0.9 + v_xz.x * 0.05 + v_xz.y * 0.08);
    float shore = sstep(7.0 + 3.0 * surge, 0.4, depth);
    vec2 wperp = vec2(-uWindDir.z, uWindDir.x);
    vec2 ws = vec2(dot(v_xz, uWindDir.xz), dot(v_xz, wperp));
    vec4 ft = texture(uFoamTex, v_xz * 0.043 + uWindDir.xz * uTime * 0.02);
    vec4 ft2 = texture(uFoamTex, v_xz * 0.0117 + vec2(0.37, 0.11));
    float streak = texture(uFoamTex, vec2(ws.x * 0.0031, ws.y * 0.021)).b;
    float streak2 = texture(uFoamTex, vec2(ws.x * 0.0009, ws.y * 0.0061) + 0.5).b;
    float cover = max(fAcc * 0.95, white * 0.9);
    cover = max(cover, shore);
    cover += uStorm * uStorm * (0.27 * sstep(0.50, 0.78, streak * 0.6 + streak2 * 0.4) * (0.35 + 0.65 * ft2.g) + 0.10 * fAcc);
    cover = clamp(cover, 0.0, 1.0);
    float lace = ft.r * 0.62 + ft2.r * 0.26 + ft.a * 0.12;
    float foam = sstep(1.0 - cover, 1.0 - cover + 0.42, lace + 0.08);
    float farF = sstep(0.15, 1.6, foot);
    foam = mix(foam, cover * 0.36, farF);
    foam = clamp(foam + white * 0.5 + sstep(0.75, 1.0, shore) * 0.6, 0.0, 1.0);

    // ---- lighting
    vec3 Eamb = envLookup(normalize(N * 0.5 + vec3(0.0, 1.0, 0.0)), 5.4);
    vec3 Lp = uLampPos - v_wpos; float rl = length(Lp); vec3 Ll = Lp / rl;
    float lampE = uBeamI * beamAng(-Ll) * beamFall(rl) + uLampGlow / (1.0 + rl * rl / 150.0);
    float fl = flashSum(v_wpos, N, 0.6);

    // reflection
    vec3 R = reflect(-V, N);
    if(R.y < 0.0) R.y = -R.y * 0.4;
    R = normalize(mix(R, vec3(0.0, 1.0, 0.0), clamp(sig * 0.9, 0.0, 0.35)));
    float lodE = clamp(log2(max(2.0 * sig / 0.0061, 1.0)), 0.0, 7.0);
    vec3 refl = envLookup(R, lodE);
    float F = 0.02 + 0.98 * pow(clamp(1.0 - ndv, 0.0, 1.0), 5.0 * exp(-2.69 * sig)) / (1.0 + 22.7 * pow(sig, 1.5));

    // water body (scattered light), a touch brighter/greener in the crests
    float crest = clamp(v_wpos.y * 0.10 + 0.35, 0.0, 1.0);
    vec3 scat = mix(vec3(0.010, 0.035, 0.050), vec3(0.030, 0.110, 0.115), crest * crest);
    vec3 body = scat * (Eamb * 2.2 + FLASHCOL * fl * 1.5 + LAMPCOL * lampE * 0.4);
    // back-lit translucency of wave faces under lightning / dawn sun
    float sss = pow(clamp(1.0 - ndv, 0.0, 1.0), 2.0) * crest;
    body += vec3(0.03, 0.14, 0.13) * sss * (FLASHCOL * flashTotal() * 1.4 + uDawn * vec3(0.5, 0.35, 0.2) * max(dot(-V, uSunDir), 0.0));
    vec3 col = mix(body, refl, F);

    // specular from lamp and lightning (GGX)
    float al2 = max(2.0 * (lost + 0.0009), 0.004); al2 = al2 * al2 * 0.25 + al2 * 0.5;
    {
        vec3 H = normalize(Ll + V); float nh = max(dot(N, H), 0.0);
        float D = al2 / (PI * pow(nh * nh * (al2 - 1.0) + 1.0, 2.0));
        col += LAMPCOL * lampE * F * min(D, 60.0) * 0.25 / max(ndv, 0.08) * step(0.0, dot(N, Ll));
    }
    for(int j = 0; j < 3; j++){
        vec3 Lf = normalize(uFlash[j].xyz - v_wpos);
        vec3 H = normalize(Lf + V); float nh = max(dot(N, H), 0.0);
        float af = max(al2, 0.022);
        float D = af / (PI * pow(nh * nh * (af - 1.0) + 1.0, 2.0));
        col += FLASHCOL * uFlash[j].w * F * min(D, 14.0) * 0.5 / max(ndv, 0.08) * step(0.0, dot(N, Lf));
    }
    {
        float sunUp = sstep(-0.035, 0.012, uSunDir.y) * uDawn * uDawn;
        vec3 H = normalize(uSunDir + V); float nh = max(dot(N, H), 0.0);
        float D = al2 / (PI * pow(nh * nh * (al2 - 1.0) + 1.0, 2.0));
        col += vec3(2.8, 1.15, 0.30) * sunUp * F * min(D, 90.0) * 0.10 / max(ndv, 0.08);
    }
    // foam
    vec3 foamLit = vec3(0.80, 0.84, 0.86) * (Eamb * 3.0 + FLASHCOL * fl * 2.6 + LAMPCOL * lampE * max(dot(N, Ll) * 0.7 + 0.3, 0.0) * 0.8);
    col = mix(col, foamLit, foam * 0.92);
    fragColor = vec4(col, min(dist, 50000.0));
}
"""

# ------------------------------------------------------------------ terrain
TERRAIN_VERT = COMMON + r"""
in vec3 in_pos; in vec3 in_nrm;
out vec3 v_wpos; out vec3 v_n;
void main(){ v_wpos = in_pos; v_n = in_nrm; gl_Position = uVP * vec4(in_pos - uCamPos, 1.0); }
"""
TERRAIN_FRAG = COMMON + r"""
in vec3 v_wpos; in vec3 v_n;
out vec4 fragColor;
float bump(vec3 p){
    return texture(uNoise3, p * 0.09).b * 0.55 + texture(uNoise3, p * 0.33).g * 0.30 + texture(uNoise3, p * 1.1).a * 0.15;
}
void main(){
    vec3 N = safeNorm(v_n);
    vec3 toCam = uCamPos - v_wpos; float dist = length(toCam); vec3 V = toCam / dist;
    float e = 0.12 + dist * 0.0006;
    float b0 = bump(v_wpos);
    vec3 g = vec3(bump(v_wpos + vec3(e, 0, 0)) - b0, bump(v_wpos + vec3(0, e, 0)) - b0, bump(v_wpos + vec3(0, 0, e)) - b0) / e;
    g -= N * dot(g, N);
    float rockiness = sstep(0.97, 0.80, N.y);
    N = normalize(N - g * (0.30 + 0.5 * rockiness) * sstep(900.0, 80.0, dist));
    float n3 = texture(uNoise3, v_wpos * 0.017).r;
    vec3 rock = mix(vec3(0.040, 0.038, 0.037), vec3(0.105, 0.092, 0.080), n3) * (0.55 + 0.9 * b0);
    rock *= 0.82 + 0.30 * sin(v_wpos.y * 1.35 + n3 * 11.0);
    vec3 grass = mix(vec3(0.020, 0.034, 0.014), vec3(0.050, 0.056, 0.022), b0);
    float gm = sstep(0.78, 0.93, safeNorm(v_n).y) * sstep(20.0, 30.0, v_wpos.y);
    vec3 alb = mix(rock, grass, gm);
    float wet = sstep(11.0, 1.5, v_wpos.y);
    alb *= mix(1.0, 0.42, wet);
    alb = mix(alb, vec3(0.012, 0.018, 0.012), sstep(3.5, 0.5, v_wpos.y) * 0.6);
    float ao = (0.45 + 0.55 * sstep(-2.0, 30.0, v_wpos.y)) * (0.55 + 0.6 * b0);
    vec3 E = envLookup(normalize(N + vec3(0.0, 0.35, 0.0)), 5.0) * (0.66 + 0.34 * N.y) * ao * 4.6;
    float fl = flashSum(v_wpos, N, 0.25);
    vec3 Lp = uLampPos - v_wpos; float rl = length(Lp); vec3 Ll = Lp / rl;
    float lampE = lampGlowAt(v_wpos) * max(dot(N, Ll), 0.0) + 0.10 * beamAt(v_wpos) * max(dot(N, Ll), 0.0);
    vec3 col = alb * (E + FLASHCOL * fl * 3.2 + LAMPCOL * lampE * 3.0);
    // wet sheen
    vec3 R = reflect(-V, N);
    float F = 0.02 + 0.30 * pow(clamp(1.0 - dot(N, V), 0.0, 1.0), 4.0);
    col += envLookup(normalize(vec3(R.x, abs(R.y), R.z)), 4.8) * F * (0.12 + 0.88 * wet) * ao * (1.0 - 0.6 * gm);
    fragColor = vec4(col, min(dist, 50000.0));
}
"""

# ------------------------------------------------------------------ lighthouse
LH_VERT = COMMON + r"""
in vec3 in_pos; in vec3 in_nrm; in vec2 in_mat;
out vec3 v_wpos; out vec3 v_n; out vec2 v_mat;
void main(){ v_wpos = in_pos; v_n = in_nrm; v_mat = in_mat; gl_Position = uVP * vec4(in_pos - uCamPos, 1.0); }
"""
LH_FRAG = COMMON + r"""
in vec3 v_wpos; in vec3 v_n; in vec2 v_mat;
out vec4 fragColor;
uniform vec2 uLhXZ;
void main(){
    vec3 N = safeNorm(v_n);
    vec3 toCam = uCamPos - v_wpos; float dist = length(toCam); vec3 V = toCam / dist;
    if(dot(N, V) < 0.0) N = -N;
    int m = int(v_mat.x + 0.5);
    float v = v_mat.y;
    vec3 alb = vec3(0.2); vec3 emis = vec3(0.0); float spec = 0.04;
    float n1 = texture(uNoise3, v_wpos * vec3(0.9, 0.06, 0.9)).g;
    float n2 = texture(uNoise3, v_wpos * 0.45).a;
    if(m == 0){ alb = vec3(0.16, 0.15, 0.14) * (0.6 + 0.8 * n2); }
    else if(m == 1){
        float band = sstep(0.0, 0.06, sin((v - 1.8) / 22.4 * 2.0 * PI * 2.5 - 1.2));
        alb = mix(vec3(0.60, 0.60, 0.58), vec3(0.42, 0.045, 0.035), band);
        alb *= 0.62 + 0.55 * n1;
        alb *= 0.75 + 0.25 * sstep(0.0, 6.0, v);
        float ang = atan(v_wpos.z - uLhXZ.y, v_wpos.x - uLhXZ.x);
        float w = step(abs(ang - 1.25), 0.11);
        float wy = max(step(abs(v - 9.2), 0.75), step(abs(v - 17.0), 0.75));
        float door = step(abs(ang - 1.25), 0.20) * step(v, 4.3) * step(1.9, v);
        if(w * wy > 0.5){ alb = vec3(0.01); emis = vec3(1.0, 0.62, 0.25) * (abs(v - 9.2) < 1.0 ? 0.55 : 0.0); }
        if(door > 0.5){ alb = vec3(0.02, 0.035, 0.03); }
        spec = 0.06;
    }
    else if(m == 2){ alb = vec3(0.022, 0.024, 0.026); spec = 0.35; }
    else if(m == 3){
        vec3 tc = normalize(uCamPos - uLampPos);
        float al = exp(-(1.0 - dot(uBeamDir1, tc)) / 0.004) + exp(-(1.0 - dot(uBeamDir2, tc)) / 0.004);
        float al2 = exp(-(1.0 - dot(uBeamDir1, tc)) / 0.05) + exp(-(1.0 - dot(uBeamDir2, tc)) / 0.05);
        // the lens seen through the panes: brighter toward the middle of the lantern
        float core = 0.35 + 0.65 * pow(max(dot(N, V), 0.0), 1.5);
        emis = LAMPCOL * (uLampGlow * 0.35 + uBeamI * (0.30 * al + 0.012 * al2)) * core;
        alb = vec3(0.02); spec = 0.5;
    }
    else if(m == 4){ alb = vec3(0.02); emis = vec3(1.0, 0.60, 0.22) * 0.9 * (0.6 + 0.4 * n2); }
    else if(m == 5){ alb = vec3(0.035, 0.037, 0.042) * (0.6 + 0.8 * n2); spec = 0.2; }
    else { alb = vec3(0.42, 0.41, 0.38) * (0.6 + 0.6 * n1); }
    vec3 E = envLookup(normalize(N + vec3(0.0, 0.3, 0.0)), 5.0) * (0.62 + 0.38 * N.y) * 3.0;
    float fl = flashSum(v_wpos, N, 0.2);
    vec3 Lp = uLampPos - v_wpos; float rl = length(Lp); vec3 Ll = Lp / rl;
    float lampE = uLampGlow * 2.2 / (1.0 + rl * rl / 40.0) * max(dot(N, Ll) * 0.8 + 0.2, 0.0);
    vec3 col = alb * (E + FLASHCOL * fl * 3.2 + LAMPCOL * lampE * 3.0) + emis;
    vec3 R = reflect(-V, N);
    float F = spec + (1.0 - spec) * pow(clamp(1.0 - dot(N, V), 0.0, 1.0), 5.0);
    col += envLookup(normalize(vec3(R.x, abs(R.y), R.z)), 3.5) * F * 0.6;
    fragColor = vec4(col, min(dist, 50000.0));
}
"""

# ------------------------------------------------------------------ composite: fog + volumetric beams + flare
COMP_FRAG = COMMON + r"""
in vec2 v_uv;
out vec4 fragColor;
uniform sampler2D uScene;
uniform float uFogDens, uRain, uAspect, uFlareI, uLampDist, uSprayDens;
uniform vec2 uLampUV;
uniform vec3 uRainDir, uWindVel;

float medium(vec3 p){
    vec3 q = p * 0.011 + uWindVel * uTime * 0.011 * 0.5;
    float n = texture(uNoise3, q).r * 0.65 + texture(uNoise3, q * 3.1).g * 0.35;
    float d = 0.35 + 1.3 * sstep(0.32, 0.72, n);
    return d * exp(-max(p.y, 0.0) / 260.0);
}
vec3 beamScatter(vec3 ro, vec3 rd, float maxT, vec3 bd, float jit){
    vec3 w0 = ro - uLampPos;
    float b = dot(rd, bd), d = dot(rd, w0), e = dot(bd, w0), ww = dot(w0, w0);
    // exact stretch of the ray inside the cone where the beam profile is above 1e-4 (1 - cos = 9.21 * BEAM_W2);
    // this stays correct when the ray runs almost along the beam, e.g. when the beam sweeps through the camera
    const float C2 = 0.979841;
    const float TFAR = 40000.0;
    float A = b * b - C2, B = 2.0 * (e * b - C2 * d), Cc = e * e - C2 * ww;
    if(abs(A) < 1e-6){ if(A < 0.0) A = -1e-6; else A = 1e-6; }
    float disc = B * B - 4.0 * A * Cc;
    float t0, t1;
    if(disc < 0.0){
        if(A < 0.0) return vec3(0.0);
        if(b > 0.0){ t0 = -e / b; t1 = TFAR; } else { t0 = 0.0; t1 = -e / b; }
    } else {
        float sq = sqrt(disc);
        float ra = (-B - sq) / (2.0 * A), rb = (-B + sq) / (2.0 * A);
        float r1 = min(ra, rb), r2 = max(ra, rb);
        if(A < 0.0){
            if(e + b * 0.5 * (r1 + r2) <= 0.0) return vec3(0.0);
            t0 = r1; t1 = r2;
        } else if(b > 0.0){ t0 = r2; t1 = TFAR; }
        else { t0 = 0.0; t1 = r1; }
    }
    t0 = max(t0, 0.0); t1 = min(t1, min(maxT, TFAR));
    if(t1 <= t0) return vec3(0.0);
    // sample warp concentrating near the lamp
    float tl = dot(uLampPos - ro, rd);
    const float C = 20.0;
    float u0 = asinh((t0 - tl) / C), u1 = asinh((t1 - tl) / C);
    const int N = 40;
    float du = (u1 - u0) / float(N);
    float acc = 0.0;
    for(int i = 0; i < N; i++){
        float u = u0 + (float(i) + jit) * du;
        float t = tl + C * sinh(u);
        float dt = C * cosh(u) * du;
        vec3 p = ro + rd * t;
        vec3 dv = p - uLampPos; float r = length(dv); vec3 n = dv / max(r, 1e-3);
        float prof = exp(-(1.0 - dot(n, bd)) / BEAM_W2);
        if(prof < 1e-4) continue;
        float cs = dot(n, -rd);
        float g = 0.60;
        float ph = 0.45 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * cs, 1.5) + 0.30;
        float tr = exp(-(r + t) * uFogDens * 0.55);
        acc += prof * beamFall(r) * medium(p) * ph * tr * dt;
    }
    return LAMPCOL * uBeamI * acc * uFogDens * 1.7;
}
void main(){
    vec4 s = texelFetch(uScene, ivec2(gl_FragCoord.xy), 0);
    vec3 rd = viewRay(v_uv);
    float dist = s.a; vec3 col = s.rgb;
    float maxT = dist;
    if(dist < 55000.0){
        float y0 = uCamPos.y, y1 = uCamPos.y + rd.y * dist;
        const float bh = 1.0 / 140.0;
        float dy = bh * (y1 - y0);
        float f = abs(dy) < 1e-3 ? exp(-bh * y0) : (exp(-bh * y0) - exp(-bh * y1)) / dy;
        float od = uFogDens * dist * f;
        // wind-blown spume hugging the surface (thick in the first few metres above the water)
        const float b2 = 1.0 / 4.0;
        float ya = max(y0, -2.0), yb = max(y1, -2.0);
        float dy2 = b2 * (yb - ya);
        float f2 = abs(dy2) < 1e-3 ? exp(-b2 * ya) : (exp(-b2 * ya) - exp(-b2 * yb)) / dy2;
        vec3 sp = vec3((uCamPos.xz + rd.xz * min(dist, 500.0) * 0.5) * 0.0031, 0.21).xzy + uWindVel * uTime * 0.0031 * 0.6;
        float sn = texture(uNoise3, sp).g;
        od += uSprayDens * dist * f2 * (0.35 + 1.3 * sn);
        vec3 fogCol = envLookup(normalize(vec3(rd.x, max(rd.y, 0.0) + 0.045, rd.z)), 4.6);
        col = mix(fogCol, col, exp(-od));
    } else {
        // the same spume layer in front of the sky just above the horizon
        const float b2 = 1.0 / 4.0;
        float od = uSprayDens * exp(-b2 * max(uCamPos.y, -2.0)) / (b2 * max(rd.y, 2e-4));
        vec3 fogCol = envLookup(normalize(vec3(rd.x, max(rd.y, 0.0) + 0.045, rd.z)), 4.6);
        col = mix(fogCol, col, exp(-min(od, 8.0)));
    }
    float jit = fract(ign(gl_FragCoord.xy) + uSubJit);
    col += beamScatter(uCamPos, rd, maxT, uBeamDir1, jit);
    col += beamScatter(uCamPos, rd, maxT, uBeamDir2, jit);
    // near-lamp halo in the wet air
    {
        vec3 w0 = uLampPos - uCamPos; float tl = clamp(dot(w0, rd), 0.0, maxT);
        float dmin = length(w0 - rd * tl);
        col += LAMPCOL * uLampGlow * 0.9 * uFogDens * 60.0 / (1.0 + dmin * dmin / 9.0) * exp(-tl * uFogDens * 0.5);
    }
    // lens flare when the beam swings through the camera
    if(uLampDist > 0.0 && uFlareI > 0.0){
        float sd = texture(uScene, clamp(uLampUV, 0.0, 1.0)).a;
        float vis = sstep(uLampDist - 6.0, uLampDist - 2.0, sd);
        vec2 dd = (v_uv - uLampUV) * vec2(uAspect, 1.0);
        float r2 = dot(dd, dd);
        float glow = 0.00006 / (r2 + 0.00004) + 0.0030 / (r2 + 0.012) + 0.025 * exp(-r2 * 6.0);
        float streak = 0.05 * exp(-abs(dd.y) * 260.0) / (1.0 + dd.x * dd.x * 30.0) + 0.012 * exp(-abs(dd.y) * 40.0) / (1.0 + dd.x * dd.x * 8.0);
        col += vis * uFlareI * (LAMPCOL * glow + vec3(0.55, 0.70, 1.0) * streak);
    }
    fragColor = vec4(col, dist);
}
"""

# ------------------------------------------------------------------ lightning bolt
BOLT_VERT = COMMON + r"""
in vec2 in_c;
in vec3 in_p0; in vec3 in_p1; in float in_b;
uniform float uAspect, uPx;
out float v_x; out float v_b; out float v_dist; out float v_y;
void main(){
    vec4 c0 = uVP * vec4(in_p0 - uCamPos, 1.0), c1 = uVP * vec4(in_p1 - uCamPos, 1.0);
    if(c0.w < 1.0 || c1.w < 1.0){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
    vec2 s0 = c0.xy / c0.w, s1 = c1.xy / c1.w;
    vec2 d = (s1 - s0) * vec2(uAspect, 1.0);
    vec2 dir = d / max(length(d), 1e-6); vec2 n = vec2(-dir.y, dir.x);
    float w = (1.6 + 4.2 * in_b) * uPx;
    vec4 c = mix(c0, c1, in_c.y);
    vec2 s = mix(s0, s1, in_c.y) + (n * in_c.x * w + dir * (in_c.y * 2.0 - 1.0) * w * 0.5) / vec2(uAspect, 1.0);
    gl_Position = vec4(s * c.w, c.z, c.w);
    v_x = in_c.x; v_b = in_b;
    vec3 p = mix(in_p0, in_p1, in_c.y);
    v_dist = length(p - uCamPos); v_y = p.y;
}
"""
BOLT_FRAG = COMMON + r"""
in float v_x; in float v_b; in float v_dist; in float v_y;
out vec4 fragColor;
uniform sampler2D uScene;
uniform float uBoltMain, uBoltBranch, uFogDens;
void main(){
    float sd = texelFetch(uScene, ivec2(gl_FragCoord.xy), 0).a;
    if(v_dist > sd) discard;
    float prof = exp(-v_x * v_x * 5.0) * 0.5 + exp(-v_x * v_x * 40.0);
    float I = v_b > 0.5 ? uBoltMain : uBoltBranch;
    float fade = sstep(770.0, 600.0, v_y) * exp(-v_dist * uFogDens * 0.35);
    fragColor = vec4(FLASHCOL * I * v_b * prof * fade * 28.0, 0.0);
}
"""

# ------------------------------------------------------------------ rain
RAIN_VERT = COMMON + r"""
in vec2 in_c;
in vec4 in_seed;
uniform vec3 uBox, uRainVel;
uniform float uShutter, uRainAmt, uAspect, uMinW, uDropR, uFocal, uRainI;
out float v_x; out vec3 v_col; out float v_dist;
void main(){
    if(in_seed.w > uRainAmt){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
    float sp = 0.78 + 0.44 * fract(in_seed.w * 37.0);
    vec3 vel = uRainVel * sp;
    vec3 p = in_seed.xyz * uBox + vel * uTime;
    p = uCamPos + (fract((p - uCamPos) / uBox + 0.5) - 0.5) * uBox;
    vec3 p1 = p - vel * uShutter;
    vec4 c0 = uVP * vec4(p - uCamPos, 1.0), c1 = uVP * vec4(p1 - uCamPos, 1.0);
    if(c0.w < 0.7 || c1.w < 0.7){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
    vec2 s0 = c0.xy / c0.w, s1 = c1.xy / c1.w;
    vec2 d = (s1 - s0) * vec2(uAspect, 1.0);
    vec2 dir = d / max(length(d), 1e-6); vec2 n = vec2(-dir.y, dir.x);
    float dist = c0.w;
    float wt = uDropR * uFocal / dist;
    float w = max(wt, uMinW);
    vec4 c = mix(c0, c1, in_c.y);
    vec2 s = mix(s0, s1, in_c.y) + n * in_c.x * w / vec2(uAspect, 1.0);
    gl_Position = vec4(s * c.w, c.z, c.w);
    vec3 E = envLookup(vec3(0.02, 1.0, 0.02), 6.5) * 1.6;
    vec3 dl = p - uLampPos; float rl = length(dl); vec3 nl = dl / rl;
    vec3 vdir = normalize(p - uCamPos);
    float cs = dot(nl, vdir);
    float ph = 0.35 + 5.0 * pow(max(cs, 0.0), 6.0);
    E += LAMPCOL * (uBeamI * beamAng(nl) * beamFall(rl) * ph * 9.0 + uLampGlow * 2.0 / (1.0 + rl * rl / 60.0));
    E += FLASHCOL * flashTotal() * 0.75;
    float edge = sstep(0.5, 0.36, max(abs(fract((p.x - uCamPos.x) / uBox.x + 0.5) - 0.5), abs(fract((p.z - uCamPos.z) / uBox.z + 0.5) - 0.5)));
    v_col = E * uRainI * min(1.0, wt / w) * edge * sstep(0.7, 2.5, dist);
    v_x = in_c.x; v_dist = dist;
}
"""
RAIN_FRAG = COMMON + r"""
in float v_x; in vec3 v_col; in float v_dist;
out vec4 fragColor;
uniform sampler2D uScene;
void main(){
    float sd = texelFetch(uScene, ivec2(gl_FragCoord.xy), 0).a;
    if(v_dist > sd) discard;
    float a = 1.0 - v_x * v_x;
    fragColor = vec4(v_col * a, 0.0);
}
"""

# ------------------------------------------------------------------ spray bursts
SPRAY_VERT = COMMON + r"""
in vec2 in_c;
in vec4 in_s1; in vec4 in_s2;
uniform vec3 uOrigin, uAlong, uWave, uWind;
uniform float uT0, uStrength, uWidth, uKind, uAlphaK, uFogDens, uStretch, uTerOrg, uTerSize;
uniform sampler2D uTerrain;
out vec2 v_c; out float v_alpha; out vec3 v_col; out float v_dist;
float flashLit(vec3 p){
    float s = 0.0;
    for(int j = 0; j < 3; j++){
        if(uFlash[j].w < 0.002) continue;
        vec3 d = uFlash[j].xyz - p; d /= max(length(d.xz), 1.0);
        float vis = 1.0;
        for(int i = 1; i <= 7; i++){
            vec3 q = p + d * (float(i) * 20.0 - 8.0);
            vec2 tuv = (q.xz - uTerOrg) / uTerSize;
            if(tuv.x > 0.0 && tuv.x < 1.0 && tuv.y > 0.0 && tuv.y < 1.0)
                vis = min(vis, clamp((q.y - textureLod(uTerrain, tuv, 0.0).r) / 8.0 + 0.5, 0.0, 1.0));
        }
        s += uFlash[j].w * vis;
    }
    return s;
}
float h1(float x){ return fract(sin(x * 127.1 + uT0 * 31.7) * 43758.5453); }
void main(){
    float str = sqrt(uStrength);
    // particles belong to jets ("fingers"): same direction, a spread of speeds along it
    const float NJ = 34.0;
    float jet = floor(in_s1.x * NJ);
    float jc = (jet + 0.5) / NJ;                      // jet centre across the rock face
    float j1 = h1(jet + 1.0), j2 = h1(jet + 51.0), j3 = h1(jet + 97.0), j4 = h1(jet + 143.0);
    bool loose = in_s1.z > 0.72;                      // part of the water is just thrown around
    float xw = loose ? in_s1.x : jc + (fract(in_s1.x * NJ) - 0.5) / NJ * 0.7;
    float edge = abs(xw - 0.5) * 2.0;
    float delay = (uKind > 0.5 ? in_s1.w * 1.0 : in_s1.w * in_s1.w * 0.55 + j4 * 0.25) + edge * 0.30;
    float age = uTime - uT0 - delay;
    float life = uKind > 0.5 ? 6.0 + 2.5 * in_s2.w : 3.4 + 2.4 * in_s2.w;
    if(age < 0.0 || age > life){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
    vec3 p0 = uOrigin + uAlong * (xw - 0.5) * uWidth + uWave * (in_s1.y - 0.5) * 4.0 + vec3(0.0, in_s2.x * 1.2 - 0.4, 0.0);
    float up, k, grav; vec3 v0;
    float shape = 1.0 - 0.60 * edge * edge;
    if(uKind > 0.5){
        up = (4.0 + 12.0 * in_s2.y) * str * shape;
        v0 = vec3(0.0, up, 0.0) + uWave * (1.0 + 5.0 * in_s2.z) + uAlong * ((xw - 0.5) * 9.0 + (in_s1.y - 0.5) * 3.0);
        k = 1.2 + 1.5 * in_s2.w; grav = 2.0;
    } else if(loose){
        up = (6.0 + 22.0 * pow(in_s2.y, 0.7)) * str * shape;
        v0 = vec3(0.0, up, 0.0) + uWave * (1.0 + 7.0 * in_s2.z * in_s2.z) + uAlong * ((xw - 0.5) * 11.0 + (in_s1.y - 0.5) * 5.0);
        k = 0.5 + 1.3 * in_s2.w; grav = 9.81;
    } else {
        float sp = 0.30 + 0.70 * pow(in_s2.y, 0.8);     // position along the finger
        vec3 jd = normalize(vec3(0.0, 1.0, 0.0) + uAlong * ((jc - 0.5) * 1.1 + (j2 - 0.5) * 0.5) + uWave * (0.10 + 0.45 * j3));
        float vj = (15.0 + 19.0 * j1) * str * shape;
        v0 = jd * vj * sp + (vec3(in_s2.z, in_s2.x, in_s1.y) - 0.5) * 2.2;
        k = 0.40 + 0.55 * j4 + 0.5 * in_s2.w; grav = 9.81;
    }
    vec3 vt = uWind * 0.7 + vec3(0.0, -grav / k, 0.0);
    float ek = exp(-k * age);
    vec3 p = p0 + vt * age + (v0 - vt) * (1.0 - ek) / k;
    vec3 vel = vt + (v0 - vt) * ek;
    float rad, alpha;
    if(uKind > 0.5){
        rad = (0.8 + 1.3 * in_s1.z) * (1.0 + age * 0.60) * str;
        alpha = 0.036 * sstep(0.0, 0.6, age) * (1.0 - sstep(life * 0.16, life * 0.62, age));
    } else {
        rad = (0.07 + 0.30 * in_s2.x * in_s2.x) * (1.0 + age * 1.4);
        alpha = 0.34 / (1.0 + age * age * 0.8) * (1.0 - sstep(life * 0.6, life, age)) * sstep(0.0, 0.05, age);
    }
    alpha *= sstep(-1.5, 0.3, p.y);
    vec2 vs = vec2(dot(vel, uCamR), dot(vel, uCamU));
    float sl = length(vs) * uStretch * (uKind > 0.5 ? 0.0 : 1.0);
    vec2 dir = vs / max(length(vs), 1e-4);
    vec2 o = in_c * rad;
    o += dir * sign(dot(o, dir)) * sl;
    vec3 wp = p + uCamR * o.x + uCamU * o.y;
    gl_Position = uVP * vec4(wp - uCamPos, 1.0);
    v_c = in_c; v_dist = length(p - uCamPos);
    // lighting: sky light with a soft top-down gradient, lightning, lamp
    float shade = (0.50 + 0.50 * clamp((p.y - 1.0) / (10.0 * str + 4.0), 0.0, 1.0)) * (0.62 + 0.38 * in_s1.y);
    vec3 E = envLookup(normalize(normalize(uCamPos - p) + vec3(0.0, 0.8, 0.0)), 5.6) * 2.6 * shade;
    float fT = flashTotal(), fL = flashLit(p);
    E *= 1.0 - 0.55 * (1.0 - fL / max(fT, 1e-4)) * clamp(fT * 12.0, 0.0, 1.0);      // in the island's flash shadow the sky light is weaker too
    E += FLASHCOL * (0.18 * fT + 0.82 * fL) * 2.6 * (0.55 + 0.45 * shade);
    vec3 dl = p - uLampPos; float rl = length(dl);
    E += LAMPCOL * (beamAt(p) * 3.0 + uLampGlow * 0.5 / (1.0 + rl * rl / 400.0) * (uKind > 0.5 ? 0.35 : 1.0));
    vec3 c = E * vec3(0.86, 0.90, 0.93);
    vec3 vd = normalize(p - uCamPos);
    float T = exp(-v_dist * uFogDens * 0.8);
    v_col = mix(envLookup(normalize(vec3(vd.x, max(vd.y, 0.0) + 0.045, vd.z)), 4.6), c, T);
    v_alpha = alpha * uAlphaK;
}
"""
SPRAY_FRAG = COMMON + r"""
in vec2 v_c; in float v_alpha; in vec3 v_col; in float v_dist;
out vec4 fragColor;
uniform sampler2D uScene;
uniform float uSoft;
void main(){
    float r2 = dot(v_c, v_c);
    if(r2 > 1.0) discard;
    float sd = texelFetch(uScene, ivec2(gl_FragCoord.xy), 0).a;
    float soft = clamp((sd - v_dist) / uSoft + 0.5, 0.0, 1.0);
    float a = v_alpha * exp(-r2 * 2.6) * soft;
    fragColor = vec4(v_col * a, a);
}
"""

# ------------------------------------------------------------------ post
DOWN_FRAG = r"""
#version 430 core
in vec2 v_uv; out vec4 fragColor;
uniform sampler2D uTex; uniform vec2 uTexel; uniform float uWeight;
// a non-finite sample (one bad pixel in the HDR scene) must not reach the accumulation buffer or the bloom chain
void tap(vec2 o, inout vec3 sum, inout float n){
    vec3 c = texture(uTex, v_uv + uTexel * o).rgb;
    if(any(isnan(c)) || any(isinf(c))) return;
    sum += clamp(c, vec3(0.0), vec3(4000.0)); n += 1.0;
}
void main(){
    vec3 c = vec3(0.0); float n = 0.0;
    tap(vec2(-0.25, -0.25), c, n); tap(vec2(0.25, -0.25), c, n); tap(vec2(-0.25, 0.25), c, n); tap(vec2(0.25, 0.25), c, n);
    c /= max(n, 1.0);
    fragColor = vec4(c * uWeight, 1.0);
}
"""
BLOOM_DOWN = r"""
#version 430 core
in vec2 v_uv; out vec4 fragColor;
uniform sampler2D uTex; uniform vec2 uTexel; uniform float uFirst;
void main(){
    vec3 c = texture(uTex, v_uv).rgb * 4.0;
    c += texture(uTex, v_uv + uTexel * vec2(-1.0, -1.0)).rgb + texture(uTex, v_uv + uTexel * vec2(1.0, -1.0)).rgb
       + texture(uTex, v_uv + uTexel * vec2(-1.0, 1.0)).rgb + texture(uTex, v_uv + uTexel * vec2(1.0, 1.0)).rgb;
    c *= 0.125;
    if(uFirst > 0.5){ float l = max(c.r, max(c.g, c.b)); c *= 1.0 / (1.0 + l * 0.004); }   // tame fireflies
    fragColor = vec4(c, 1.0);
}
"""
BLOOM_UP = r"""
#version 430 core
in vec2 v_uv; out vec4 fragColor;
uniform sampler2D uTex; uniform vec2 uTexel;
void main(){
    vec3 c = texture(uTex, v_uv + uTexel * vec2(-1.0, 0.0)).rgb + texture(uTex, v_uv + uTexel * vec2(1.0, 0.0)).rgb
           + texture(uTex, v_uv + uTexel * vec2(0.0, -1.0)).rgb + texture(uTex, v_uv + uTexel * vec2(0.0, 1.0)).rgb;
    c = c * 2.0 + texture(uTex, v_uv + uTexel * vec2(-1.0, -1.0)).rgb + texture(uTex, v_uv + uTexel * vec2(1.0, -1.0)).rgb
      + texture(uTex, v_uv + uTexel * vec2(-1.0, 1.0)).rgb + texture(uTex, v_uv + uTexel * vec2(1.0, 1.0)).rgb + texture(uTex, v_uv).rgb * 4.0;
    fragColor = vec4(c / 16.0, 1.0);
}
"""
FINAL_FRAG = r"""
#version 430 core
in vec2 v_uv; out vec4 fragColor;
uniform sampler2D uHdr, uBloom;
uniform float uExposure, uFade, uBloomK, uSeed, uDawn, uWhite;
vec3 aces(vec3 x){
    x = max(x, 0.0);
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
float hash12(vec2 p){
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}
void main(){
    vec2 uv = v_uv;
    vec3 hdr = texture(uHdr, uv).rgb;
    vec3 bl = texture(uBloom, uv).rgb;
    vec3 c = mix(hdr, bl, uBloomK) + bl * 0.022;
    c *= uExposure;
    // grade: cool shadows at night, a little warmth held in the highlights
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    vec3 night = vec3(0.86, 0.98, 1.16);
    c = mix(c * mix(night, vec3(1.0), clamp(l * 1.6, 0.0, 1.0)), c, uDawn * 0.8);
    c = mix(vec3(l), c, mix(1.08, 1.16, uDawn));
    c = aces(c * 0.85);
    c = pow(c, vec3(1.0 / 2.2));
    vec2 q = uv - 0.5;
    float vig = 1.0 - dot(q, q) * 0.85;
    c *= mix(1.0, vig, 0.75);
    float g = hash12(gl_FragCoord.xy + vec2(uSeed * 61.7, uSeed * 17.3)) + hash12(gl_FragCoord.yx * 1.31 + vec2(uSeed * 29.1, uSeed * 83.9)) - 1.0;
    float lo = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c += g * (1.8 / 255.0) * (1.0 - 0.5 * lo);
    c = mix(c, vec3(1.0, 0.97, 0.90), uWhite);
    c *= uFade;
    fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""
