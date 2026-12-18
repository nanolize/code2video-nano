#version 330
// ---------------------------------------------------------------------------
// Abyssal Bloom -- shared GLSL helpers (hashes, noise, camera, plankton)
// ---------------------------------------------------------------------------
uniform vec2  uRes;     // output resolution in pixels
uniform float uTime;    // global film time, seconds
uniform float uLocal;   // act-local time, seconds (may run slightly <0 / >4 in crossfades)
uniform float uWeight;  // crossfade weight of this act (scene FBO is additively blended)
out vec4 fragColor;

#define PI 3.14159265359
#define TAU 6.28318530718

float hash11(float p){ p = fract(p*0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p){ vec3 q = fract(vec3(p.xyx)*0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x+q.y)*q.z); }
float hash13(vec3 p){ p = fract(p*0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x+p.y)*p.z); }
vec2  hash22(vec2 p){ vec3 q = fract(vec3(p.xyx)*vec3(0.1031,0.1030,0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx+q.yz)*q.zy); }
vec3  hash33(vec3 p){ p = fract(p*vec3(0.1031,0.1030,0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy+p.yxx)*p.zyx); }
vec4  hash43(vec3 p){ vec4 q = fract(vec4(p.xyzx)*vec4(0.1031,0.1030,0.0973,0.1099)); q += dot(q, q.wzxy + 33.33); return fract((q.xxyz+q.yzzw)*q.zywx); }

float vnoise(vec2 x){
    vec2 i = floor(x), f = fract(x);
    f = f*f*(3.0-2.0*f);
    float a = hash12(i), b = hash12(i+vec2(1,0)), c = hash12(i+vec2(0,1)), d = hash12(i+vec2(1,1));
    return mix(mix(a,b,f.x), mix(c,d,f.x), f.y);
}
float vnoise(vec3 x){
    vec3 i = floor(x), f = fract(x);
    f = f*f*(3.0-2.0*f);
    float n = dot(i, vec3(1.0, 57.0, 113.0));
    return mix(mix(mix(hash11(n      ), hash11(n+  1.0), f.x),
                   mix(hash11(n+ 57.0), hash11(n+ 58.0), f.x), f.y),
               mix(mix(hash11(n+113.0), hash11(n+114.0), f.x),
                   mix(hash11(n+170.0), hash11(n+171.0), f.x), f.y), f.z);
}
float fbm2(vec2 p){ float a = 0.5, s = 0.0; for(int i=0;i<4;i++){ s += a*vnoise(p); p = p*2.03 + 17.1; a *= 0.5; } return s; }
float fbm3(vec3 p){ float a = 0.5, s = 0.0; for(int i=0;i<3;i++){ s += a*vnoise(p); p = p*2.03 + 17.1; a *= 0.5; } return s; }

mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k){ float h = clamp(0.5+0.5*(b-a)/k, 0.0, 1.0); return mix(b,a,h) - k*h*(1.0-h); }
float smax(float a, float b, float k){ return -smin(-a,-b,k); }

// interleaved-gradient dither, stable per pixel (keeps the encode clean)
float ign(vec2 px){ return fract(52.9829189*fract(dot(px, vec2(0.06711056, 0.00583715)))); }

// camera ray with roll
vec3 camRay(vec3 ro, vec3 ta, float roll, float fl, vec2 uv){
    vec3 f = normalize(ta-ro);
    vec3 r = normalize(cross(f, vec3(sin(roll), cos(roll), 0.0)));
    vec3 u = cross(r, f);
    return normalize(uv.x*r + uv.y*u + fl*f);
}

// animated caustic web: bright filaments along zero-contours of a warped sine field
float causticWeb(vec2 p, float t){
    p += 0.38*vec2(sin(p.y*1.7+t*0.9), cos(p.x*1.9-t*0.7));
    p += 0.21*vec2(sin(p.y*3.3-t*1.3), cos(p.x*2.9+t*1.1));
    float a = sin(p.x*2.0+t*0.5) + sin(p.y*2.0-t*0.4) + sin((p.x+p.y)*1.4+t*0.3) + sin((p.x-p.y)*1.4-t*0.2);
    float b = sin(p.x*3.7-t*0.6) + sin(p.y*3.3+t*0.5) + sin((p.x-p.y)*2.6+t*0.7);
    float c = pow(max(1.0-abs(a)*0.42, 0.0), 5.0) + 0.6*pow(max(1.0-abs(b)*0.5, 0.0), 6.0);
    return c;
}

// Suspended plankton motes: world-anchored points on jittered 3D cells sampled on
// view-distance shells; each mote fades in/out as shells sweep past (twinkle).
float motes(vec3 ro, vec3 rd, float tmax, float t, float cs, int shells){
    float acc = 0.0;
    for(int k=0;k<shells;k++){
        float tk = 0.9 + 1.35*float(k)*cs;
        if(tk > tmax) break;
        vec3 P = ro + rd*tk;
        vec3 id = floor(P/cs);
        vec3 h = hash33(id);
        vec3 pp = (id + 0.3 + 0.4*h)*cs;
        pp += 0.05*cs*vec3(sin(t*0.7+h.x*40.0), sin(t*0.9+h.y*40.0), cos(t*0.6+h.z*40.0));
        vec3 v = pp - ro;
        float al = dot(v, rd);
        float perp2 = max(dot(v,v) - al*al, 0.0);
        float r = 0.0035 + 0.0016*al;
        float g = r*r/(perp2 + r*r);
        g *= g;
        float fade = smoothstep(0.42*cs, 0.12*cs, abs(al-tk)) * step(al, tmax);
        float tw = 0.55 + 0.45*sin(t*3.0 + h.x*60.0);
        acc += g*fade*tw*(0.4+0.6*h.y)*exp(-0.07*al);
    }
    return acc;
}
