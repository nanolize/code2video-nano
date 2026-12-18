// ---------------------------------------------------------------------------
// ACT 2 -- "Jellyfish Bloom": translucent emissive volume-marched jellyfish
// ---------------------------------------------------------------------------
const vec3 CELL = vec3(5.2, 9.0, 5.2);
const mat2 LROT = mat2(0.8253, -0.5647, 0.5647, 0.8253);
const float PXA = 0.0016;   // pixel footprint per unit distance

vec3 jellyColor(float h){
    if(h < 0.40) return vec3(0.08, 0.80, 1.00);   // cyan
    if(h < 0.72) return vec3(1.00, 0.10, 0.62);   // magenta
    return vec3(1.00, 0.58, 0.06);                // electric gold
}
vec3 jellyAccent(float h){
    if(h < 0.40) return vec3(0.55, 0.60, 1.00);
    if(h < 0.72) return vec3(1.00, 0.55, 0.35);
    return vec3(1.00, 0.95, 0.55);
}

// rgb: emission per unit length, a: extinction.  d: conservative step distance.
vec4 jellyField(vec3 p, vec3 rdl, float tdist, out float d){
    vec3 q = p; q.xz = LROT*q.xz;
    vec2 colId = floor(q.xz/CELL.xz);
    q.y += hash12(colId + 3.7)*CELL.y;
    vec3 id = vec3(colId.x, floor(q.y/CELL.y), colId.y);
    vec3 lp = q - (id + 0.5)*CELL;
    // exact distance along the ray to the cell exit (so empty cells cost one step)
    vec3 tx = (0.5*CELL*sign(rdl) - lp)/rdl;
    float bd = min(tx.x, min(tx.y, tx.z)) + 0.02;
    d = bd;
    vec4 h = hash43(id);
    if(h.w < 0.26) return vec4(0.0);

    float sz = 0.75 + 0.55*h.z;
    float ph = uTime*(2.0 + 0.9*h.y) + h.x*40.0;
    vec3 c = vec3((h.x-0.5)*1.5, 1.7 + (h.y-0.5)*1.2, (fract(h.x*17.3 + h.z*5.1)-0.5)*1.5);
    c.y += 0.26*sz*sin(ph - 1.5);                       // surges upward as the bell contracts
    c.xz += 0.12*vec2(sin(uTime*0.5 + h.z*30.0), cos(uTime*0.4 + h.y*30.0));
    vec3 l = (lp - c)/sz;
    l.xy = rot((h.z-0.5)*0.7 + 0.08*sin(ph*0.5))*l.xy;
    l.zy = rot((h.w-0.63)*0.6)*l.zy;

    vec3 C = jellyColor(h.y*0.999), C2 = jellyAccent(h.y*0.999);
    vec3 hc = l - vec3(0.0, 0.25, 0.0);
    float hd2 = dot(hc, hc);
    // soft halo: each jelly lights the surrounding water
    vec3 em = C*0.030/(0.30 + hd2)*(1.0 - smoothstep(0.5, 1.45, sqrt(hd2)*sz));

    float bs = length(l + vec3(0.0, 1.3, 0.0));
    if(bs > 3.0){ d = min(bd, (bs - 2.6)*sz*0.75); return vec4(em/sz, 0.0); }

    float pulse = sin(ph), lag = sin(ph - 1.1);
    float Hh = 0.84 - 0.11*pulse;
    float lat = l.y/Hh;                                    // 0 at rim, 1 at apex
    float kr = smoothstep(0.55, -0.05, lat);
    float Rrim = (1.0 + 0.14*pulse)*(1.0 + 0.17*lag);
    float R = (1.0 + 0.14*pulse)*(1.0 + 0.17*kr*lag);
    float r = length(l.xz);
    float a = atan(l.z, l.x);
    float Rs = R*(1.0 + 0.04*kr*cos(a*16.0));              // scalloped margin
    float k0 = length(l/vec3(Rs, Hh, Rs));
    float dE = (k0 - 1.0)*min(Rs, Hh);
    float below = -l.y - 0.05;
    float dShell = max(abs(dE) - 0.010, below);

    float w = (0.022 + PXA*tdist)/sz;                      // glow width grows with distance (AA)
    float ds = max(dShell, 0.0);
    float gS = w/(ds*ds + w*w);
    float veins = pow(0.5 + 0.5*cos(a*16.0), 3.0);
    float latc = clamp(lat, 0.0, 1.0);
    vec3 bellCol = C*(0.22 + 0.9*veins*(1.0 - 0.75*latc)) + mix(C2, vec3(1.0), 0.3)*1.4*exp(-latc*10.0);
    em += bellCol*gS*0.050;

    // translucent mesoglea inside the dome
    float inside = smoothstep(0.02, -0.30, dE)*step(below, 0.0);
    em += C*inside*(0.10 + 0.10*latc);

    // four-lobed glowing gonad ring under the apex
    float rg = 0.30*R*(1.0 + 0.32*cos(4.0*a));
    float dG = max(length(vec2(r - rg, l.y - 0.50*Hh)) - 0.035, 0.0);
    float wG = 0.07 + w;
    em += mix(C2, vec3(1.0, 0.95, 0.9), 0.35)*0.085*wG/(dG*dG + wG*wG)*(0.75 + 0.25*pulse);

    // trailing marginal tentacles (polar repetition)
    float s = -l.y;
    const float NT = 11.0;
    float sa = TAU/NT;
    float sid = floor(a/sa + 0.5);
    float aa = a - sid*sa;
    float hs = hash11(sid*7.31 + h.x*91.0 + 0.5);
    float L = 3.3*(0.55 + 0.45*hs);
    float sw = clamp(s, 0.0, L);
    float rt = 0.93*Rrim*(1.0 - 0.09*sw) + 0.055*sw*sin(sw*1.7 - ph + hs*20.0);
    aa -= 0.24*sa*sin(sw*1.3 - ph*0.8 + hs*30.0)*min(sw, 1.0);
    float dyT = max(max(-s, s - L), 0.0);
    float dT = max(length(vec3(r*cos(aa) - rt, r*sin(aa), dyT)) - 0.006, 0.0);
    float wT = (0.011 + PXA*tdist)/sz;
    float bead = 0.55 + 1.8*pow(0.5 + 0.5*sin(sw*6.0 - uTime*5.0 + hs*40.0), 6.0);
    vec3 tc = mix(C, C2, 0.6*sw/L);
    em += tc*0.034*(1.0 - 0.7*sw/L)*bead*wT/(dT*dT + wT*wT);

    // frilled oral arms
    const float NA = 4.0;
    float sb = TAU/NA;
    float sidA = floor(a/sb + 0.5);
    float ab = a - sidA*sb;
    float La = 1.9;
    float swA = clamp(s, 0.0, La);
    float ra = 0.17*(1.0 - 0.25*swA/La) + 0.05*sin(swA*3.0 + ph + sidA);
    float dyA = max(max(-s - 0.35, s - La), 0.0);
    float dA = max(length(vec3(r*cos(ab) - ra, r*sin(ab) + 0.07*sin(swA*5.0 - ph*1.5 + sidA*2.0), dyA))
                   - 0.03*(1.0 - 0.6*swA/La), 0.0);
    float wA = 0.045*(1.0 + 0.5*sin(swA*14.0 + sidA)) + w;
    em += mix(C2, vec3(1.0), 0.25)*0.050*(1.0 - 0.6*swA/La)*wA/(dA*dA + wA*wA);

    d = min(bd, 0.75*min(min(dShell, dT), min(dA, dG + 0.02))*sz);
    return vec4(em/sz, 0.45*inside);      // normalise so line/shell radiance is size independent
}

vec3 waterBg(vec3 rd){
    float up = rd.y;
    vec3 c = mix(vec3(0.0015, 0.006, 0.030), vec3(0.006, 0.040, 0.150), smoothstep(-0.7, 0.6, up));
    c += vec3(0.010, 0.075, 0.200)*pow(max(up, 0.0), 2.2);
    // faint twilight shafts sinking from far above
    vec2 q = rd.xz/(abs(rd.y) + 0.35);
    float sh = vnoise(q*2.4 + vec2(uTime*0.06, -uTime*0.04));
    sh *= vnoise(q*7.0 - vec2(uTime*0.10, 0.0)) + 0.35;
    c += vec3(0.008, 0.050, 0.110)*smoothstep(0.30, 0.95, sh)*smoothstep(-0.15, 0.55, up);
    return c;
}

vec3 camPath(float s){
    return vec3(1.7*sin(s*0.85 + 0.4) + 0.4*sin(s*1.9), 0.6*sin(s*0.6 + 1.0) + 0.25*s, 2.3*s);
}

void main(){
    vec2 px = gl_FragCoord.xy;
    vec2 uv = (px - 0.5*uRes)/uRes.y;
    float s = uLocal;
    vec3 ro = camPath(s) + vec3(0.0, 0.07*sin(uTime*1.3), 0.0);
    vec3 ta = camPath(s + 1.3) + vec3(0.5*sin(s*0.7), 0.35 + 0.25*sin(s*0.5), 0.0);
    float roll = 0.07*sin(s*0.85 + 1.9);
    vec3 rd = camRay(ro, ta, roll, 1.45, uv);

    vec3 col = vec3(0.0);
    float trans = 1.0;
    float t = 0.05 + 0.35*ign(px);
    const float TMAX = 40.0;
    vec3 rdl = rd; rdl.xz = LROT*rdl.xz;
    rdl += step(abs(rdl), vec3(1e-4))*2e-4;
    for(int i=0;i<120;i++){
        float d;
        vec4 e = jellyField(ro + rd*t, rdl, t, d);
        float mn = 0.011 + 0.0011*t;
        float dt = max(d, mn);
        vec3 fog = exp(-t*vec3(0.062, 0.052, 0.042));
        col += trans*e.rgb*dt*fog*smoothstep(0.15, 1.1, t);
        trans *= exp(-e.a*dt);
        t += dt;
        if(t > TMAX || trans < 0.03) break;
    }
    col += trans*waterBg(rd);

    // sparkling plankton
    float m = motes(ro, rd, 30.0, uTime, 1.1, 9);
    float m2 = motes(ro + 31.7, rd, 30.0, uTime*1.1 + 5.0, 1.7, 6);
    col += vec3(0.50, 0.90, 1.00)*m*2.2 + vec3(1.0, 0.80, 0.45)*m2*1.6;

    fragColor = vec4(col*uWeight, 1.0);
}
