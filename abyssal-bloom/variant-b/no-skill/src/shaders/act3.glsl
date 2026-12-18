// ---------------------------------------------------------------------------
// ACT 3 -- "Abyssal Cathedral": dark reef floor, pulsing vents, glowing kelp spires,
//          rock-rib cathedral with a turquoise light shaft and ascending jellyfish
// ---------------------------------------------------------------------------
const float VC = 3.0;     // vent cell
const float KC = 4.2;     // kelp cell
const vec3  TURQ = vec3(0.10, 0.92, 0.78);

float gM, gT;
vec4  gH;
vec3  gQ;
float gDK, gPK, gDV, gPV;   // kelp / vent glow distance + pulse (for volumetric glow)

float floorH(vec2 x){
    return 0.9*vnoise(x*0.17 + 4.0) + 0.30*vnoise(x*0.6) + 1.3*exp(-dot(x, x)/26.0) - 0.6;
}

float sdJelly(vec3 l, float ph, float thick){
    float pulse = sin(ph);
    float R = 1.0 + 0.13*pulse, Hh = 0.80 - 0.10*pulse;
    float kr = smoothstep(0.5, -0.05, l.y/Hh);
    R *= 1.0 + 0.15*kr*sin(ph - 1.1);
    float k0 = length(l/vec3(R, Hh, R));
    float dE = (k0 - 1.0)*min(R, Hh);
    float bell = max(abs(dE + 0.05) - 0.05, -l.y - 0.03);
    float a = atan(l.z, l.x);
    float sa = TAU/8.0;
    float sid = floor(a/sa + 0.5);
    float aa = a - sid*sa;
    float r = length(l.xz);
    float s = -l.y;
    float L = 2.4 + 0.7*sin(sid*2.1 + 1.0);
    float sw = clamp(s, 0.0, L);
    float rt = 0.86*R*(1.0 - 0.10*sw) + 0.06*sw*sin(sw*1.8 - ph + sid);
    float dT = length(vec3(r*cos(aa) - rt, r*sin(aa) - 0.05*sw*sin(sw*1.4 - ph*0.8 + sid*2.0), s - sw))
             - thick*(1.0 - 0.5*sw/L);
    float sA = clamp(s, 0.0, 1.5);
    float dA = length(vec3(l.x - 0.09*sin(s*3.0 + ph), l.z - 0.09*cos(s*2.6 + ph), s - sA)) - 0.17*(1.0 - sA/1.65);
    return min(bell, min(dT, dA))*0.8;
}

float map(vec3 p){
    float r = length(p.xz);
    float nz = vnoise(p*1.3);
    // ---- reef floor
    float d = (p.y - floorH(p.xz) - 0.09*vnoise(p*2.6) - 0.03*vnoise(p*7.0))*0.72;
    gM = 0.0;

    // ---- cathedral ribs (polar repetition) leaning inward to a crown ring / oculus
    {
        float a = atan(p.z, p.x);
        float sa = TAU/9.0;
        float sid = floor(a/sa + 0.5);
        float aa = a - sid*sa;
        float hr = hash11(sid + 3.3);
        float top = hr < 0.24 ? 6.5 + 20.0*hr : 14.0;        // a couple of ribs are broken stumps
        float y = clamp(p.y, -1.5, top);
        float rho = 9.5 - 0.031*y*y;
        float th = (0.95 - 0.036*y)*(0.85 + 0.3*hr);
        float dr = length(vec3(r*cos(aa) - rho, p.y - y, r*sin(aa))) - th;
        dr = (dr - 0.34*(nz - 0.5) - 0.10*vnoise(p*3.7) - 0.03*vnoise(p*9.0))*0.60;
        float dc = (length(vec2(r - 3.45, p.y - 14.0)) - 0.42 - 0.18*(nz - 0.5))*0.8;
        dr = smin(dr, dc, 0.35);
        if(dr < d) gM = 1.0;
        d = smin(d, dr, 0.5);
    }

    // ---- coral vents (chimneys with glowing throats)
    {
        vec2 vid = floor(p.xz/VC);
        vec4 hv = hash43(vec3(vid, 9.0));
        gDV = 10.0; gPV = 0.0;
        vec2 vc = (vid + 0.5 + 0.38*(hv.xy - 0.5))*VC;
        if(hv.z < mix(0.50, 0.16, smoothstep(9.0, 16.0, length(vc)))){
            vec3 q = p - vec3(vc.x, floorH(vc) - 0.12, vc.y);
            float hgt = 0.45 + 1.25*hv.w*hv.w;
            float rr = length(q.xz);
            float u = clamp(q.y/hgt, 0.0, 1.0);
            float prof = mix(0.58, 0.20 + 0.08*hv.x, sqrt(u)) + 0.04*sin(q.y*9.0 + hv.x*6.0) + 0.16*(nz - 0.5);
            float dv = max(rr - prof, q.y - hgt);
            dv = max(dv, -(length(q - vec3(0.0, hgt, 0.0)) - 0.16))*0.7;
            gDV = length(q - vec3(0.0, hgt + 0.02, 0.0));
            gPV = 0.35 + 0.65*pow(0.5 + 0.5*sin(uTime*2.4 - length(vc)*0.55 + hv.x*2.0), 2.0);
            if(dv < d){ gM = 2.0; gQ = vec3(rr, q.y - hgt, u); gH = hv; }
            d = smin(d, dv, 0.40);
        }
    }

    // ---- glowing kelp spires (twisted tapering ribbons)
    {
        vec2 kid = floor((p.xz + 1.7)/KC);
        vec4 hk = hash43(vec3(kid, 21.0));
        vec2 kc = (kid + 0.5 + 0.28*(hk.xy - 0.5))*KC - 1.7;
        float rc = length(kc);
        gDK = 10.0; gPK = 0.0;
        if(hk.z < 0.70 && rc > 3.9 && rc < 8.9){
            vec3 q = p - vec3(kc.x, floorH(kc) - 0.25, kc.y);
            float Hk = 5.5 + 6.5*hk.w;
            float yy = clamp(q.y, 0.0, Hk);
            float u = yy/Hk;
            vec2 off = 0.05*yy*vec2(sin(yy*0.45 + uTime*0.9 + hk.x*20.0), cos(yy*0.37 + uTime*0.7 + hk.y*20.0));
            vec2 l = rot(yy*0.55 + hk.x*6.0 + 0.3*sin(uTime*0.6 + hk.y*9.0))*(q.xz - off);
            float wid = 0.36*pow(1.0 - u, 0.55)*(0.8 + 0.2*sin(yy*4.0 + hk.y*10.0)) + 0.012;
            vec2 bx = abs(l) - vec2(wid, 0.028);
            float d2 = length(max(bx, 0.0)) + min(max(bx.x, bx.y), 0.0);
            float dk = (length(vec2(max(d2, 0.0), q.y - yy)) + min(d2, 0.0))*0.55;
            gDK = dk;
            gPK = (0.30 + 0.70*pow(0.5 + 0.5*sin(yy*1.3 - uTime*3.2 + hk.x*30.0), 3.0))*(0.4 + 0.6*u);
            if(dk < d){ d = dk; gM = 3.0; gQ = vec3(l.x/wid, u, yy); gH = hk; }
        }
    }

    // ---- ascending jellyfish in the light shaft (bounded by a cylinder for speed)
    if(r > 5.2) d = min(d, r - 4.6);
    else for(int j=0;j<9;j++){
        float fj = float(j);
        vec3 hj = hash33(vec3(fj, 7.0, 3.0));
        float ang = fj*2.39996 + 0.25*sin(uTime*0.3 + fj);
        float rad = 0.5 + 2.5*sqrt(hj.x);
        vec3 c = vec3(rad*cos(ang), 2.6 + 1.55*fj + (0.7 + 0.6*hj.y)*uLocal, rad*sin(ang));
        float sc = 0.62 + 0.5*hj.z;
        vec3 l = (p - c)/sc;
        float bs = length(l + vec3(0.0, 1.0, 0.0));
        float dj;
        if(bs > 3.0) dj = (bs - 2.5)*sc;
        else {
            float ph = uTime*(2.2 + hj.z) + fj*1.7;
            l.y -= 0.12*sin(ph - 1.4);
            dj = sdJelly(l, ph, (0.022 + 0.0011*gT)/sc)*sc;
        }
        if(dj < d){ d = dj; gM = 4.0; gH = vec4(hj, fj); }
    }
    return d;
}

vec3 calcNormal(vec3 p, float e){
    vec2 k = vec2(1.0, -1.0);
    return normalize(k.xyy*map(p + k.xyy*e) + k.yyx*map(p + k.yyx*e) + k.yxy*map(p + k.yxy*e) + k.xxx*map(p + k.xxx*e));
}
float calcAO(vec3 p, vec3 n){
    float o = 0.0, s = 1.0;
    for(int i=1;i<=4;i++){
        float h = 0.12*float(i);
        o += (h - map(p + n*h))*s;
        s *= 0.7;
    }
    return clamp(1.0 - 1.8*o, 0.0, 1.0);
}

// turquoise surface light pouring through the oculus
float shaft(vec3 p){
    float r = length(p.xz);
    float core = smoothstep(4.6, 0.7, r);
    vec2 q = p.xz*(1.0 + 0.012*(14.0 - p.y));
    float st = vnoise(q*0.85 + vec2(uTime*0.16, 0.0))*(0.25 + vnoise(q*2.6 - vec2(0.0, uTime*0.22)))*(0.5 + vnoise(q*6.0 + uTime*0.3))*2.6;
    float hgt = 0.28 + 0.72*smoothstep(-1.0, 15.0, p.y);
    return core*(0.22 + st)*hgt;
}
vec3 background(vec3 rd){
    float up = rd.y;
    vec3 c = mix(vec3(0.0012, 0.0050, 0.0085), vec3(0.004, 0.050, 0.058), smoothstep(-0.15, 0.95, up));
    vec2 q = rd.xz/(abs(rd.y) + 0.30);
    float sh = vnoise(q*2.6 + vec2(uTime*0.05, 0.0))*(0.4 + vnoise(q*7.5 - vec2(uTime*0.08, 0.0)));
    c += vec3(0.008, 0.115, 0.105)*smoothstep(0.22, 0.85, sh)*smoothstep(0.0, 0.55, up);
    return c;
}

void main(){
    vec2 px = gl_FragCoord.xy;
    vec2 uv = (px - 0.5*uRes)/uRes.y;
    float s = uLocal;
    float th = 1.153 + 0.185*s;
    float R = 14.3 + 1.75*s + 0.14*s*s;
    vec3 ro = vec3(R*cos(th), 2.7 + 1.50*s + 0.08*sin(uTime*1.2), R*sin(th));
    vec3 ta = vec3(0.0, 4.9 + 0.55*s, 0.0);
    vec3 rd = camRay(ro, ta, 0.035*sin(s*0.8 + 1.0), 1.0, uv);

    float t = 0.05, tmax = 80.0;
    bool hit = false;
    float glowK = 0.0, glowV = 0.0;
    for(int i=0;i<150;i++){
        gT = t;
        float d = map(ro + rd*t);
        if(d < 0.0008*t){ hit = true; break; }
        float fogw = exp(-0.035*t);
        glowK += d*gPK/(gDK*gDK*14.0 + 0.10)*fogw;
        glowV += d*gPV/(gDV*gDV*10.0 + 0.05)*fogw;
        t += d;
        if(t > tmax) break;
    }

    vec3 col = background(rd);
    float tEnd = tmax;
    if(hit){
        tEnd = t;
        vec3 p = ro + rd*t;
        gT = t;
        map(p);
        float m = gM; vec4 h = gH; vec3 q = gQ;
        float dV = gDV, pV = gPV, dK = gDK, pK = gPK;
        vec3 n = calcNormal(p, 0.002 + 0.0007*t);
        float ao = calcAO(p, n);
        float r = length(p.xz);
        float n1 = vnoise(p*2.1), n2 = vnoise(p*6.5);
        vec3 alb = vec3(0.055, 0.065, 0.075)*(0.6 + 0.8*n2);
        vec3 emi = vec3(0.0);
        float wave = 0.5 + 0.5*sin(r*0.75 - uTime*2.6);          // pulse radiating from the mound

        if(m < 0.5){
            // bioluminescent veins + polyp speckle on the reef floor
            float ridge = 1.0 - abs(2.0*vnoise(p.xz*0.8 + 2.0*n1*0.15 + 7.0) - 1.0);
            float veins = pow(ridge, 14.0);
            float mask = smoothstep(26.0, 6.0, r);
            emi += TURQ*veins*mask*(0.25 + 1.4*wave*wave);
            float pol = smoothstep(0.80, 0.93, vnoise(p*9.0))*smoothstep(0.45, 0.65, vnoise(p.xz*0.5 + 13.0));
            emi += mix(TURQ, vec3(0.62, 0.30, 1.0), smoothstep(0.35, 0.65, n1))*pol*(0.30 + 0.6*wave);
        } else if(m < 1.5){
            alb = vec3(0.060, 0.070, 0.085)*(0.6 + 0.9*n2);
            float band = pow(0.5 + 0.5*sin(p.y*1.6 - uTime*2.4 + 2.0*n1), 6.0);
            float rv = 1.0 - abs(2.0*vnoise(p*vec3(1.6, 0.7, 1.6) + 5.0) - 1.0);
            float lich = pow(rv, 16.0) + 0.6*smoothstep(0.86, 0.95, vnoise(p*8.0));
            emi += mix(TURQ, vec3(0.45, 0.55, 1.0), n1*0.6)*lich*(0.10 + 1.1*band);
        } else if(m < 2.5){
            alb = vec3(0.070, 0.060, 0.055)*(0.6 + 0.8*n2);
            float throat = smoothstep(-0.35, 0.02, q.y)*smoothstep(0.55, 0.0, q.x);
            emi += mix(TURQ, vec3(0.55, 1.0, 0.92), 0.3)*throat*(0.25 + 1.5*pV);
            emi += TURQ*pow(0.5 + 0.5*sin(q.z*26.0 - uTime*3.0), 6.0)*0.10*pV;       // glowing growth rings
        } else if(m < 3.5){
            vec3 kc = mix(vec3(0.10, 1.00, 0.42), vec3(0.20, 0.72, 1.00), smoothstep(0.1, 0.95, q.y));
            alb = vec3(0.010, 0.060, 0.045);
            float mid = exp(-abs(q.x)*7.0);
            float edge = smoothstep(0.72, 1.0, abs(q.x));
            float vein = pow(0.5 + 0.5*sin(q.z*7.0 + abs(q.x)*5.0), 4.0);
            emi += kc*(0.035 + 1.1*mid + 0.45*edge + 0.16*vein)*(0.25 + 1.5*pK);
        } else {
            alb = vec3(0.012, 0.022, 0.030);
            float fr = pow(1.0 - abs(dot(n, rd)), 2.5);
            emi += vec3(0.04, 0.32, 0.30)*fr*0.55;
        }

        // lighting: shaft light from above + nearest vent + nearest kelp + faint ambient
        float beamL = smoothstep(4.8, 1.0, r)*(0.35 + 0.65*smoothstep(-1.0, 12.0, p.y));
        float ca = causticWeb(p.xz*0.7, uTime*1.2);
        vec3 lit = vec3(0.10, 0.85, 0.72)*beamL*max(n.y, 0.0)*(0.5 + 1.6*ca)*1.5;
        lit += vec3(0.006, 0.030, 0.034)*(0.45 + 0.55*n.y);
        lit += TURQ*pV*1.6/(dV*dV*3.0 + 0.35)*(1.0 - smoothstep(0.7, 1.45, dV))*step(0.5, 10.0 - dV);
        lit += vec3(0.08, 0.90, 0.62)*pK*1.3/(dK*dK*2.5 + 0.30)*(1.0 - smoothstep(0.6, 1.5, dK));
        col = alb*lit*ao*4.0 + emi;
        float fr = pow(1.0 - max(dot(n, -rd), 0.0), 4.0);
        col += fr*vec3(0.004, 0.035, 0.036)*ao;
        float fogT = exp(-0.030*t);
        col = col*fogT + background(rd)*(1.0 - fogT)*0.6;
    }

    // volumetric glow from kelp and vents
    col += vec3(0.06, 0.95, 0.62)*glowK*0.050 + TURQ*glowV*0.030;

    // ---- volumetric light shaft (analytic bounding cylinder, jittered integration)
    {
        const float RC = 4.7;
        float A = dot(rd.xz, rd.xz), B = dot(ro.xz, rd.xz), C = dot(ro.xz, ro.xz) - RC*RC;
        float disc = B*B - A*C;
        if(disc > 0.0 && A > 1e-6){
            float sq = sqrt(disc);
            float t0 = max((-B - sq)/A, 0.0), t1 = min((-B + sq)/A, tEnd);
            if(t1 > t0){
                const int NV = 44;
                float dt = (t1 - t0)/float(NV);
                float acc = 0.0, jit = ign(px);
                for(int i=0;i<NV;i++){
                    vec3 pos = ro + rd*(t0 + (float(i) + jit)*dt);
                    acc += shaft(pos);
                }
                col += vec3(0.085, 0.80, 0.70)*acc*dt*0.135*exp(-0.02*t0);
            }
        }
    }

    // rising luminous plankton
    float mo = motes(ro + vec3(0.0, -uTime*0.35, 0.0), rd, min(tEnd, 40.0), uTime, 1.3, 9);
    col += vec3(0.35, 1.0, 0.85)*mo*1.6;

    fragColor = vec4(col*uWeight, 1.0);
}
