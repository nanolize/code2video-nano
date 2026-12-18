// ---------------------------------------------------------------------------
// ACT 1 -- "Sunlit Coral Canyon": tiered reef canyon, corals, god-rays, caustics
// ---------------------------------------------------------------------------
const float SURF = 9.0;
const vec3  SUN = vec3(0.3002, 0.9382, 0.1727);
const float FLOORY = -5.0, RUN = 1.9, RISE = 1.45, HALFW = 1.7, NTIER = 6.0;
const float CS = 2.1;

float gM, gAux, gT;   // material id, material aux, current march distance
vec4  gH;             // per-coral hash
vec3  gQ;             // coral-local position

float canyonX(float z){ return 2.2*sin(z*0.09) + 1.0*sin(z*0.21 + 1.3); }
float lateral(vec3 p){
    float dx = p.x - canyonX(p.z);
    float sd = sign(dx);
    return abs(dx) - HALFW + 0.5*sin(p.z*0.31 + sd*1.9) + 0.28*sin(p.z*0.83 + sd*4.0);
}
float tierTop(float w){ return FLOORY + RISE*clamp(floor(w/RUN) + 1.0, 0.0, NTIER); }
float sdStairs(float w, float y){
    float k = clamp(floor(w/RUN) + 1.0, 0.0, NTIER);
    float d = 1e9;
    for(int j=0;j<2;j++){
        float kk = min(k + float(j), NTIER);
        float a = (kk < 0.5) ? -1e3 : (kk - 1.0)*RUN - w;
        float b = y - (FLOORY + kk*RISE);
        d = min(d, length(max(vec2(a, b), 0.0)) + min(max(a, b), 0.0));
    }
    return d;
}
float terrDisp(vec3 p){ return 0.50*(vnoise(p*0.55) - 0.5) + 0.09*vnoise(p*2.3) + 0.022*vnoise(p*8.0); }

float map(vec3 p){
    float w = lateral(p);
    float d = (sdStairs(w, p.y) - 0.28 - terrDisp(p))*0.72;
    gM = 0.0; gAux = 0.0;

    vec2 cid = floor(p.xz/CS);
    vec4 h = hash43(vec3(cid, 5.0));
    vec2 cc = (cid + 0.5 + 0.30*(h.xy - 0.5))*CS;
    float wc = lateral(vec3(cc.x, 0.0, cc.y));
    float yb = tierTop(wc) + 0.28;
    yb += 0.50*(vnoise(vec3(cc.x, yb, cc.y)*0.55) - 0.5) - 0.03;
    vec3 q = p - vec3(cc.x, yb, cc.y);
    float typ = h.z;
    if(q.y > -0.9 && q.y < 2.6 && typ < 0.86){
        float d0;
        float m, aux = 0.0;
        if(typ < 0.30){
            // brain coral: squashed dome with labyrinthine gyroid grooves
            float R = 0.52 + 0.30*h.w;
            vec3 e = (q - vec3(0.0, 0.22*R, 0.0))/vec3(R, 0.74*R, R);
            d0 = (length(e) - 1.0)*0.74*R;
            if(d0 < 0.2){
                vec3 g = q*(11.0 + 4.0*h.x) + 1.6*sin(q.zxy*5.0 + h.y*9.0);
                float lab = abs(dot(sin(g), cos(g.yzx)));
                aux = smoothstep(0.0, 0.55, lab);
                d0 -= 0.045*aux - 0.02;
            }
            d0 *= 0.7; m = 1.0;
        } else if(typ < 0.56){
            // anemone dome: swaying nodular tentacle tips
            float R = 0.42 + 0.22*h.w;
            vec3 c = q - vec3(0.0, 0.12*R, 0.0);
            float rr = length(c);
            d0 = rr - R;
            if(d0 < 0.4){
                vec3 n = c/rr;
                n += 0.05*sin(uTime*2.1 + c.yzx*7.0 + h.x*20.0);
                float f = 13.0 + 5.0*h.x;
                float b = sin(n.x*f)*sin(n.y*f + 1.0)*sin(n.z*f + 2.0);
                aux = smoothstep(0.02, 0.55, abs(b));
                d0 -= 0.30*R*aux*aux;
            }
            d0 *= 0.5; m = 2.0;
        } else {
            // sea fan: thin swaying lattice of bifurcating branches
            float Rf = 0.95 + 0.45*h.w;
            vec3 f = q;
            f.xz = rot(h.x*TAU)*f.xz;
            float fy = f.y + 0.2;
            float bend = fy*fy;
            f.x += 0.07*sin(uTime*1.5 + cid.x*1.7 + cid.y*0.9)*bend;
            f.z += 0.05*sin(uTime*1.15 + cid.y*2.3)*bend + 0.07*sin(f.x*4.0 + h.y*6.0);
            float r2 = length(vec2(f.x, fy));
            float pie = max(r2 - Rf, dot(vec2(abs(f.x), fy), vec2(0.5, -0.866)));
            d0 = max(pie, abs(f.z) - 0.016);
            if(d0 < 0.15){
                float phi = atan(f.x, fy);
                float N = r2 < 0.30*Rf ? 7.0 : (r2 < 0.62*Rf ? 14.0 : 28.0);
                float thick = 0.0050 + 0.0009*gT;
                float dB = abs(sin(phi*N + 0.9*sin(r2*7.0)))/N*r2 - thick*(1.0 + 1.5*(1.0 - r2/Rf));
                float dR = abs(sin(r2*24.0 + 2.0*sin(phi*9.0)))/24.0 - thick*0.55;
                aux = smoothstep(0.02, 0.0, dB);
                d0 = max(d0, min(dB, dR));
            }
            d0 *= 0.8; m = 3.0;
        }
        if(d0 < d){ d = d0; gM = m; gAux = aux; gH = h; gQ = q; }
    }
    return d;
}

vec3 calcNormal(vec3 p, float e){
    vec2 k = vec2(1.0, -1.0);
    return normalize(k.xyy*map(p + k.xyy*e) + k.yyx*map(p + k.yyx*e) + k.yxy*map(p + k.yxy*e) + k.xxx*map(p + k.xxx*e));
}
float shadow(vec3 p){
    float res = 1.0, t = 0.06;
    for(int i=0;i<22;i++){
        float h = map(p + SUN*t);
        res = min(res, 7.0*h/t);
        t += clamp(h, 0.05, 0.6);
        if(res < 0.02 || t > 7.0) break;
    }
    return clamp(res, 0.0, 1.0);
}
float calcAO(vec3 p, vec3 n){
    float o = 0.0, s = 1.0;
    for(int i=1;i<=4;i++){
        float h = 0.09*float(i);
        o += (h - map(p + n*h))*s;
        s *= 0.7;
    }
    return clamp(1.0 - 2.2*o, 0.0, 1.0);
}
vec3 palette3(float h, vec3 a, vec3 b, vec3 c){ return h < 0.34 ? a : (h < 0.67 ? b : c); }

// sunlight field in the water column (shafts) evaluated at the surface footprint of a point
float beams(vec3 pos){
    vec2 q = pos.xz + SUN.xz*(SURF - pos.y)/SUN.y;
    float a = vnoise(q*0.40 + vec2(uTime*0.13, -uTime*0.08));
    float b = vnoise(q*1.25 - vec2(uTime*0.22, uTime*0.16));
    float c = vnoise(q*3.1 + vec2(uTime*0.35, 0.0));
    return smoothstep(0.40, 0.74, a)*(0.15 + 0.85*b*b*1.6)*(0.55 + 0.9*c);
}
vec3 fogColor(vec3 rd){
    return mix(vec3(0.004, 0.060, 0.115), vec3(0.030, 0.330, 0.470), smoothstep(-0.55, 0.75, rd.y));
}

void main(){
    vec2 px = gl_FragCoord.xy;
    vec2 uv = (px - 0.5*uRes)/uRes.y;
    float s = uLocal;
    float z = -4.0 + 3.3*s;
    float y = mix(5.7, -1.7, smoothstep(-0.9, 4.9, s));
    vec3 ro = vec3(canyonX(z)*0.85 + 0.45*sin(s*0.7 + 0.5), y + 0.08*sin(uTime*1.4), z);
    float zt = z + 7.0;
    vec3 ta = vec3(canyonX(zt)*0.9 - 0.4*sin(s*0.6), y - 1.25 + 0.55*smoothstep(1.0, 4.6, s), zt);
    vec3 rd = camRay(ro, ta, 0.05*sin(s*0.9 + 0.3), 1.12, uv);

    // ---- primary march
    float t = 0.02, tmax = 46.0;
    bool hit = false;
    for(int i=0;i<140;i++){
        gT = t;
        float d = map(ro + rd*t);
        if(d < 0.0009*t){ hit = true; break; }
        t += d;
        if(t > tmax) break;
    }

    vec3 col;
    vec3 fogC = fogColor(rd);
    float tEnd = tmax;
    if(hit){
        tEnd = t;
        vec3 p = ro + rd*t;
        gT = t;
        float d0 = map(p);
        float m = gM, aux = gAux; vec4 h = gH; vec3 q = gQ;
        vec3 n = calcNormal(p, 0.0015 + 0.0006*t);
        float depth = SURF - p.y;
        vec3 sunC = vec3(3.6, 3.1, 2.5)*exp(-depth*vec3(0.050, 0.024, 0.022));
        vec3 alb, emi = vec3(0.0);
        float trans = 0.0;
        if(m < 0.5){
            // reef rock crusted with coralline colour patches; pale sand in the canyon bed
            float n1 = fbm3(p*0.95 + 3.0), n2 = fbm3(p*1.7 + 11.0), n3 = vnoise(p*11.0);
            alb = mix(vec3(0.40, 0.33, 0.26), vec3(0.58, 0.50, 0.38), n3);
            alb = mix(alb, vec3(0.90, 0.40, 0.42), smoothstep(0.50, 0.58, n1)*0.85);
            alb = mix(alb, vec3(0.95, 0.62, 0.20), smoothstep(0.54, 0.62, n2)*0.85);
            alb = mix(alb, vec3(0.58, 0.36, 0.78), smoothstep(0.34, 0.27, n1)*0.8);
            alb = mix(alb, vec3(0.36, 0.52, 0.24), smoothstep(0.33, 0.25, n2)*0.7);
            alb *= 0.60 + 0.55*n3*vnoise(p*31.0)*1.6;
            float sand = smoothstep(FLOORY + 0.95, FLOORY + 0.45, p.y)*smoothstep(0.6, 0.9, n.y);
            float rip = 0.5 + 0.5*sin(p.z*9.0 + 2.5*sin(p.x*1.7) + 3.0*n1);
            alb = mix(alb, vec3(0.80, 0.72, 0.52)*(0.8 + 0.2*rip), sand);
            // tiny fluorescent polyps
            float pol = smoothstep(0.86, 0.95, vnoise(p*17.0))*smoothstep(0.46, 0.54, n1);
            emi += vec3(0.2, 1.0, 0.6)*pol*0.35;
        } else if(m < 1.5){
            vec3 base = palette3(h.y, vec3(0.90, 0.56, 0.30), vec3(0.92, 0.38, 0.48), vec3(0.50, 0.78, 0.36));
            alb = base*(0.30 + 0.80*aux);
            emi += base*vec3(0.5, 1.0, 0.7)*(1.0 - aux)*0.10;       // glow seeps from the grooves
        } else if(m < 2.5){
            vec3 body = palette3(h.y, vec3(0.72, 0.16, 0.62), vec3(0.95, 0.35, 0.20), vec3(0.20, 0.55, 0.75));
            vec3 tip  = palette3(h.y, vec3(0.55, 1.00, 0.45), vec3(1.00, 0.85, 0.30), vec3(0.95, 0.45, 0.90));
            alb = mix(body*0.7, tip, aux*aux);
            emi += tip*aux*aux*aux*(0.55 + 0.25*sin(uTime*3.0 + h.x*30.0));   // bioluminescent tips
            trans = 0.25;
        } else {
            vec3 base = palette3(h.y, vec3(0.70, 0.20, 0.85), vec3(1.00, 0.28, 0.16), vec3(1.00, 0.72, 0.15));
            alb = base*(0.55 + 0.45*aux);
            trans = 0.65;
        }
        float ndl = max(dot(n, SUN), 0.0);
        float sh = shadow(p + n*0.02);
        float ao = calcAO(p, n);
        vec2 cq = p.xz + SUN.xz*depth/SUN.y;
        float ca = causticWeb(cq*0.85, uTime*1.6);
        float bm = 0.55 + 0.9*smoothstep(0.3, 0.75, vnoise(cq*0.40 + vec2(uTime*0.13, -uTime*0.08)));
        vec3 direct = sunC*(ndl*sh + trans*(0.25 + 0.5*sh)*max(dot(-n, SUN)*0.5 + 0.5, 0.0))*(0.30 + 1.9*ca)*bm;
        vec3 amb = vec3(0.075, 0.190, 0.250)*(0.40 + 0.60*n.y)*exp(-depth*0.035)*1.5
                 + vec3(0.10, 0.09, 0.06)*max(-n.y, 0.0)*0.3;
        col = alb*(direct + amb*ao) + emi;
        float fr = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);
        col += fr*vec3(0.03, 0.20, 0.26)*ao*0.6;
        vec3 T = exp(-t*vec3(0.058, 0.030, 0.026));
        col = col*T + fogC*(1.0 - T);
    } else {
        col = fogC;
        if(rd.y > 0.01){
            // rippled ocean surface from below: Snell's window + internal reflection
            float ts = (SURF - ro.y)/rd.y;
            vec3 ps = ro + rd*ts;
            float wv = causticWeb(ps.xz*0.45, uTime*1.3);
            float rip = vnoise(ps.xz*0.8 + uTime*0.4);
            float win = smoothstep(0.42, 0.74, rd.y + 0.16*(rip - 0.5) + 0.05*wv);
            vec3 sc = mix(vec3(0.015, 0.20, 0.30), vec3(0.50, 0.95, 1.05)*1.7, win);
            sc += vec3(1.0, 0.97, 0.85)*wv*(0.25 + 1.4*win);
            vec3 T = exp(-ts*vec3(0.080, 0.034, 0.028));
            col = sc*T + fogC*(1.0 - T);
            tEnd = min(ts, tmax);
        }
    }

    // ---- volumetric god-rays
    float sd = max(dot(rd, SUN), 0.0);
    float tv = min(tEnd, 34.0);
    const int NV = 40;
    float dtv = tv/float(NV);
    float acc = 0.0;
    float jit = ign(px);
    for(int i=0;i<NV;i++){
        float ti = (float(i) + jit)*dtv;
        vec3 pos = ro + rd*ti;
        acc += beams(pos)*exp(-(SURF - pos.y)*0.085)*exp(-ti*0.050);
    }
    acc *= dtv;
    col += vec3(0.50, 0.98, 0.86)*acc*(0.17 + 0.40*pow(sd, 4.0));
    col += vec3(0.30, 0.75, 0.70)*0.25*pow(sd, 10.0);             // diffuse sun glow through the water

    // ---- drifting plankton motes catching the light
    float mo = motes(ro, rd, tEnd, uTime, 1.0, 8);
    col += vec3(0.85, 1.0, 0.85)*mo*1.3;

    fragColor = vec4(col*uWeight, 1.0);
}
