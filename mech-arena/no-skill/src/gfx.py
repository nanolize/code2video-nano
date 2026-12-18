"""Deferred PBR renderer (moderngl / headless EGL): instanced primitives with procedural
materials, sun shadow map, SSAO, point lights, procedural dusk sky + fog, particles, beams,
shield bubbles, shock rings, bloom, filmic grade.  Output: 1920x1080 RGB bytes, top row first.
"""
import math
import numpy as np
import moderngl

NOISE = r'''
float hash13(vec3 p){ p = fract(p*0.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*.1031); p3 += dot(p3, p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float vnoise(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  float a=hash13(i), b=hash13(i+vec3(1,0,0)), c=hash13(i+vec3(0,1,0)), d=hash13(i+vec3(1,1,0));
  float e=hash13(i+vec3(0,0,1)), g=hash13(i+vec3(1,0,1)), h=hash13(i+vec3(0,1,1)), k=hash13(i+vec3(1,1,1));
  return mix(mix(mix(a,b,f.x),mix(c,d,f.x),f.y), mix(mix(e,g,f.x),mix(h,k,f.x),f.y), f.z); }
float fbm(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p=p*2.03+vec3(17.1,3.7,9.2); a*=.5;} return s; }
float fbm2(vec3 p){ return .6*vnoise(p)+.4*vnoise(p*2.1+vec3(5.2,1.3,8.1)); }
'''

SKY = r'''
uniform vec3 u_sun;
uniform float u_time;
vec3 skyBaseG(vec3 d, float glow){
  float h = clamp(d.y, 0.0, 1.0);
  vec2 dh = normalize(d.xz + vec2(1e-5)); vec2 sh = normalize(u_sun.xz);
  float az = max(dot(dh, sh)*0.5+0.5, 0.0);
  vec3 zen = vec3(0.030,0.075,0.17), mid = mix(vec3(0.10,0.15,0.25), vec3(0.42,0.26,0.30), az*az);
  vec3 hor = mix(vec3(0.20,0.18,0.24), vec3(1.25,0.56,0.20), az*az*az);
  vec3 c = mix(hor, mid, smoothstep(0.0, 0.22, h));
  c = mix(c, zen, smoothstep(0.12, 0.8, h));
  float sd = max(dot(d,u_sun),0.);
  c += vec3(1.0,0.46,0.16)*(pow(sd, 5.)*0.7 + pow(sd,32.)*1.6)*glow;
  c = mix(vec3(0.16,0.115,0.09), c, smoothstep(-0.22, 0.0, d.y));
  return c;
}
vec3 skyBase(vec3 d){ return skyBaseG(d, 1.0); }
vec3 skyFull(vec3 d){
  vec3 c = skyBase(d);
  float sd = max(dot(d,u_sun),0.);
  float dy = max(d.y, 0.0);
  vec2 uv = d.xz/(dy+0.10);
  uv = vec2(uv.x*0.45 + uv.y*0.25, uv.y - uv.x*0.2);
  float cl = fbm(vec3(uv*0.42 + vec2(u_time*0.004, 0.), 2.0)) ;
  float cl2 = fbm(vec3(uv*1.5 + vec2(u_time*0.007, 3.), 5.0));
  float cov = smoothstep(0.40, 0.62, cl*0.72+cl2*0.28) * smoothstep(0.01, 0.12, dy);
  vec2 dh2 = normalize(d.xz + vec2(1e-5)); float az2 = max(dot(dh2, normalize(u_sun.xz))*0.5+0.5, 0.0);
  vec3 lit = mix(vec3(0.13,0.14,0.20), vec3(1.5,0.60,0.30), az2*az2*(1.0 - smoothstep(0.0, 0.5, dy)) + pow(sd,3.)*0.6);
  lit = mix(lit, vec3(0.07,0.08,0.12), smoothstep(0.5,0.8,cl)*0.7);
  c = mix(c, lit, cov*0.9);
  c += vec3(1.0,0.72,0.42)*smoothstep(0.9990,0.9996,sd)*14.0*(1.-cov);
  return c;
}
'''

VS_INST = r'''
#version 330
uniform mat4 u_vp;
in vec3 in_pos; in vec3 in_nrm;
in mat4 i_model; in vec4 i_color; in vec4 i_param;
out vec3 v_wpos; out vec3 v_lpos; out vec3 v_ln;
flat out vec3 v_size; flat out vec4 v_color; flat out vec4 v_param; flat out mat3 v_rot; flat out float v_seed;
void main(){
  vec4 wp = i_model*vec4(in_pos,1.);
  v_wpos = wp.xyz; v_lpos = in_pos; v_ln = in_nrm;
  vec3 sc = vec3(length(i_model[0].xyz), length(i_model[1].xyz), length(i_model[2].xyz));
  v_size = sc;
  v_rot = mat3(i_model[0].xyz/sc.x, i_model[1].xyz/sc.y, i_model[2].xyz/sc.z);
  v_color = i_color; v_param = i_param;
  v_seed = fract(dot(i_model[3].xyz, vec3(0.137,0.291,0.173)) + i_color.a*0.37);
  gl_Position = u_vp*wp;
}
'''

FS_INST = r'''
#version 330
''' + NOISE + r'''
in vec3 v_wpos; in vec3 v_lpos; in vec3 v_ln;
flat in vec3 v_size; flat in vec4 v_color; flat in vec4 v_param; flat in mat3 v_rot; flat in float v_seed;
uniform int u_shape;
uniform float u_time;
layout(location=0) out vec4 o_alb; layout(location=1) out vec4 o_nrm; layout(location=2) out vec4 o_emi;
void main(){
  int mat = int(v_color.a + 0.5);
  vec3 base = v_color.rgb;
  vec3 nl = normalize(v_ln);
  vec3 lp = clamp(v_lpos, vec3(-0.5), vec3(0.5));
  vec3 pm = lp*v_size;
  float edge = 10.0;
  vec3 n = nl;
  float bw = min(0.045, 0.2*min(v_size.x, min(v_size.y, v_size.z)));
  if(u_shape == 0){
    vec3 de = (0.5 - abs(lp))*v_size + abs(nl)*100.0;
    edge = min(de.x, min(de.y, de.z));
    vec3 w = 1.0 - smoothstep(vec3(0.0), vec3(bw), de);
    n = normalize(nl + 0.85*sign(lp)*w);
  } else if(u_shape == 1){
    float cap = step(0.5, abs(nl.y));
    float rr = length(lp.xz);
    float de_side = (0.5 - abs(lp.y))*v_size.y;
    float de_cap = (0.5 - rr)*v_size.x;
    edge = mix(de_side, de_cap, cap);
    float w = 1.0 - smoothstep(0.0, bw, edge);
    vec3 radial = vec3(lp.x, 0., lp.z)/max(rr, 1e-4);
    vec3 other = mix(vec3(0., sign(lp.y), 0.), radial, cap);
    n = normalize(nl/ v_size * v_size.x + 0.85*other*w);
  } else {
    n = normalize(nl / v_size);
  }
  vec3 tp = pm + v_seed*vec3(13.7, 7.3, 21.1);
  float n1 = fbm(tp*1.6), n2 = fbm(tp*6.5 + 3.3);
  float wear = 1.0 - smoothstep(0.0, 0.035 + 0.07*n2, edge);
  vec3 alb = base; float metal = v_param.x, rough = v_param.y; vec3 emi = vec3(0.);
  if(mat == 0 || mat == 5){
    if(mat == 5){
      float s = step(0.5, fract((pm.x + pm.y + pm.z)/0.7));
      alb = mix(vec3(0.035), vec3(0.95,0.62,0.04), s);
    }
    vec3 gl = abs(fract(tp/0.8 + 0.5) - 0.5)*0.8 + abs(nl)*10.0;
    float pl = min(gl.x, min(gl.y, gl.z));
    float line = 1.0 - smoothstep(0.008, 0.022, pl);
    alb *= (0.78 + 0.4*n1);
    alb *= 1.0 - 0.65*line;
    float scr = smoothstep(0.64, 0.70, n2)*smoothstep(0.45,0.6,n1);
    float w = clamp(wear*1.1 + scr*0.8, 0., 1.);
    alb = mix(alb, vec3(0.60,0.58,0.56), w);
    metal = mix(metal, 1.0, w); rough = mix(rough + 0.25*line, 0.30, w);
    float dirt = smoothstep(0.45, 0.8, fbm(tp*0.8 + 9.1));
    alb *= 1.0 - 0.45*dirt; rough = mix(rough, 0.8, dirt*0.6*(1.-w));
  } else if(mat == 1){
    alb = base*(0.65 + 0.7*n2);
    alb = mix(alb, vec3(0.45), wear*0.55);
    rough = clamp(rough + 0.25*(n1-0.5), 0.2, 1.0);
  } else if(mat == 2){
    alb = base*(0.62 + 0.6*n1)*(0.88 + 0.24*n2);
    float c = abs(fbm(tp*1.1 + 7.7) - 0.5);
    alb *= 0.55 + 0.45*smoothstep(0.0, 0.018, c);
    float streak = fbm(vec3(tp.x*2.5, tp.y*0.25, tp.z*2.5));
    alb *= 0.70 + 0.45*streak;
    alb = mix(alb, base*1.3, wear*0.6);
    alb *= mix(0.55, 1.0, smoothstep(0.0, 1.4, v_wpos.y));
    n = normalize(n + 0.10*(vec3(n2, fbm(tp*6.5+11.), fbm(tp*6.5+23.)) - 0.5)*(1.-abs(nl)));
    metal = 0.0; rough = 0.93;
  } else if(mat == 3){
    float side = 1.0 - step(0.5, abs(nl.y));
    float u = mix(pm.x, pm.z, step(0.5, abs(nl.x)));
    float ph = u*6.2831853/0.30;
    vec3 tang = mix(vec3(1.,0.,0.), vec3(0.,0.,1.), step(0.5, abs(nl.x)));
    n = normalize(n + tang*cos(ph)*0.55*side);
    float low = 1.0 - smoothstep(0.0, 0.9, pm.y + 0.5*v_size.y);
    float r = smoothstep(0.50, 0.68, fbm(tp*0.9) + 0.25*wear + 0.18*low);
    alb = mix(base*(0.75 + 0.4*n2)*(0.85 + 0.15*sin(ph)*side), vec3(0.30,0.125,0.05)*(0.5 + 1.0*n2), r);
    metal = mix(0.35, 0.05, r); rough = mix(0.48, 0.92, r);
  } else if(mat == 4 || mat == 8){
    alb = base*0.15; emi = base*v_param.z;
  } else if(mat == 6){
    alb = vec3(0.92,0.63,0.26); metal = 1.0; rough = 0.3;
  } else if(mat == 9){
    alb = base*(0.75 + 0.5*n1);
    float streak = smoothstep(0.5, 0.75, fbm(vec3(tp.x*3., tp.y*0.4, tp.z*3.)));
    alb = mix(alb, vec3(0.33,0.16,0.07), streak*0.7);
    rough = mix(rough, 0.85, streak); metal = mix(metal, 0.2, streak);
    alb = mix(alb, vec3(0.6), wear*0.4);
  }
  if(mat != 4 && mat != 8) emi += vec3(1.0,0.8,0.6)*v_param.z;
  float burn = v_param.w;
  if(burn > 0.0){
    float soot = clamp(burn*(0.6 + 0.8*n1), 0., 1.);
    alb = mix(alb, vec3(0.018,0.016,0.015), soot*0.93);
    rough = mix(rough, 0.95, soot); metal *= 1.0 - 0.6*soot;
    emi *= 1.0 - min(burn, 1.0);
    float e = smoothstep(0.50, 0.66, fbm(tp*2.2 + vec3(0., u_time*0.12, 0.)))*smoothstep(0.3,0.6,n2);
    emi += vec3(1.0,0.22,0.03)*e*4.0*max(burn - 1.0, 0.0);
  }
  vec3 wn = normalize(v_rot*n);
  o_alb = vec4(alb, metal);
  o_nrm = vec4(wn, clamp(rough, 0.04, 1.0));
  o_emi = vec4(emi, 1.0);
}
'''

VS_GROUND = r'''
#version 330
uniform mat4 u_vp;
in vec3 in_pos;
out vec3 v_wpos;
void main(){ v_wpos = in_pos; gl_Position = u_vp*vec4(in_pos,1.); }
'''

FS_GROUND = r'''
#version 330
''' + NOISE + r'''
in vec3 v_wpos;
uniform vec4 u_scorch[24];
uniform int u_nscorch;
uniform vec3 u_teamcol[2];
layout(location=0) out vec4 o_alb; layout(location=1) out vec4 o_nrm; layout(location=2) out vec4 o_emi;
float height(vec2 p){ return fbm(vec3(p*2.2, 4.))*0.6 + fbm(vec3(p*9., 7.))*0.25; }
void main(){
  vec2 p = v_wpos.xz;
  float inside = step(max(abs(p.x),abs(p.y)), 43.0);
  vec2 sl = p/6.0; vec2 sid = floor(sl); vec2 sf = fract(sl);
  float seam = min(min(sf.x,1.-sf.x), min(sf.y,1.-sf.y))*6.0;
  float hs = hash12(sid);
  float n1 = fbm(vec3(p*0.3, 1.)), n2 = fbm(vec3(p*2.2, 4.)), n3 = fbm(vec3(p*9., 7.));
  vec3 alb = vec3(0.235,0.225,0.215)*(0.75 + 0.4*hs);
  alb *= 0.7 + 0.6*n2; alb *= 0.88 + 0.24*n3;
  alb *= 0.4 + 0.6*smoothstep(0.0, 0.06, seam);
  float cr = abs(fbm(vec3(p*0.7, 9.)) - 0.5);
  alb *= 0.5 + 0.5*smoothstep(0.0, 0.014, cr);
  float st = smoothstep(0.52, 0.75, fbm(vec3(p*0.17, 3.)));
  alb *= 1.0 - 0.5*st;
  float rough = 0.86;
  // painted markings (worn)
  float wornp = smoothstep(0.35, 0.6, n2 + 0.3*n3);
  float r0 = length(p);
  float ring = (1.0 - smoothstep(0.0, 0.06, abs(r0 - 10.0) - 0.22));
  ring = max(ring, 1.0 - smoothstep(0.0, 0.06, abs(p.y) - 0.16));
  ring *= step(4.6, r0);
  alb = mix(alb, vec3(0.62,0.60,0.55), ring*wornp*0.75*inside);
  for(int k=0;k<2;k++){
    float sg = float(k)*2.0 - 1.0;
    for(int j=0;j<2;j++){
      vec2 c = vec2((float(j)*2.0-1.0)*9.0, sg*33.0);
      float d = length(p - c);
      float pad = (1.0 - smoothstep(0.0, 0.06, abs(d - 3.6) - 0.20)) + (1.0 - smoothstep(0.0,0.06, d - 1.1))*0.8;
      alb = mix(alb, u_teamcol[k]*0.75, clamp(pad,0.,1.)*wornp*0.85);
    }
  }
  float bd = max(abs(p.x), abs(p.y));
  float haz = (1.0 - smoothstep(0.0, 0.08, abs(bd - 39.0) - 0.7));
  float stripe = step(0.5, fract((p.x + p.y)/1.6));
  alb = mix(alb, mix(vec3(0.05), vec3(0.80,0.56,0.05), stripe), haz*wornp*0.8*inside);
  // dust drifts near the walls / outside
  float drift = smoothstep(33.0, 43.0, bd + (n1-0.5)*10.0);
  alb = mix(alb, vec3(0.30,0.24,0.18)*(0.8+0.4*n2), drift*0.7);
  alb = mix(vec3(0.20,0.165,0.13)*(0.7+0.6*n2), alb, inside);
  // puddles
  float pud = smoothstep(0.585, 0.615, fbm(vec3(p*0.11, 5.)) - 0.10*drift)*inside;
  alb = mix(alb, alb*0.35, pud);
  rough = mix(rough, 0.045, pud);
  // scorch marks
  float sc = 1.0;
  for(int i=0;i<u_nscorch;i++){
    float d = length(p - u_scorch[i].xy)/u_scorch[i].z;
    sc *= mix(1.0, smoothstep(0.25, 1.0, d + (n2-0.5)*0.6), u_scorch[i].w);
  }
  alb *= 0.12 + 0.88*sc;
  rough = mix(0.95, rough, sc);
  float e = 0.05;
  float h0 = height(p), hx = height(p + vec2(e,0.)), hz = height(p + vec2(0.,e));
  vec3 n = normalize(vec3(-(hx-h0)/e*0.05, 1.0, -(hz-h0)/e*0.05));
  n = normalize(mix(n, vec3(0.,1.,0.), pud));
  o_alb = vec4(alb, 0.0);
  o_nrm = vec4(n, rough);
  o_emi = vec4(0.,0.,0.,1.);
}
'''

VS_SHADOW = r'''
#version 330
uniform mat4 u_vp;
in vec3 in_pos; in mat4 i_model;
void main(){ gl_Position = u_vp*(i_model*vec4(in_pos,1.)); }
'''
FS_SHADOW = r'''
#version 330
void main(){}
'''

VS_FS = r'''
#version 330
in vec2 in_pos; out vec2 v_uv;
void main(){ v_uv = in_pos*0.5+0.5; gl_Position = vec4(in_pos,0.,1.); }
'''

FS_AO = r'''
#version 330
in vec2 v_uv; out float o_ao;
uniform sampler2D t_depth; uniform sampler2D t_nrm;
uniform mat4 u_proj; uniform mat4 u_iproj; uniform mat4 u_view;
vec3 vpos(vec2 uv){ float z = texture(t_depth, uv).r; vec4 c = u_iproj*vec4(uv*2.-1., z*2.-1., 1.); return c.xyz/c.w; }
void main(){
  float z = texture(t_depth, v_uv).r;
  if(z >= 1.0){ o_ao = 1.0; return; }
  vec3 P = vpos(v_uv);
  vec3 N = normalize(mat3(u_view)*texture(t_nrm, v_uv).xyz);
  float rot = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056,0.00583715))))*6.2831853;
  vec3 up = mix(vec3(0.,1.,0.), vec3(1.,0.,0.), step(0.9, abs(N.y)));
  vec3 T = normalize(cross(up, N)); vec3 B = cross(N, T);
  float occ = 0.0;
  const int NS = 14;
  float radius = 1.1;
  for(int i=0;i<NS;i++){
    float fi = (float(i)+0.5)/float(NS);
    float a = float(i)*2.39996 + rot; float r = sqrt(fi);
    vec3 h = vec3(cos(a)*r, sin(a)*r, sqrt(max(1.0 - r*r, 0.0)));
    vec3 sp = P + (T*h.x + B*h.y + N*h.z)*radius*mix(0.15, 1.0, fi*fi);
    vec4 c = u_proj*vec4(sp,1.); vec2 suv = c.xy/c.w*0.5+0.5;
    float sz = vpos(suv).z;
    float range = smoothstep(0.0, 1.0, radius/max(abs(P.z - sz), 1e-3));
    occ += step(sp.z + 0.05, sz)*range;
  }
  o_ao = 1.0 - occ/float(NS);
}
'''

FS_LIGHT = r'''
#version 330
''' + NOISE + SKY + r'''
in vec2 v_uv; out vec4 o_col;
uniform sampler2D t_alb; uniform sampler2D t_nrm; uniform sampler2D t_emi; uniform sampler2D t_depth; uniform sampler2D t_ao;
uniform sampler2DShadow t_shadow;
uniform mat4 u_ivp; uniform mat4 u_lvp; uniform vec3 u_cam; uniform vec3 u_suncol;
uniform vec4 u_lpos[64]; uniform vec4 u_lcol[64]; uniform int u_nl;
uniform float u_fog;
const float PI = 3.14159265;
float D_GGX(float nh, float a){ float a2=a*a; float d = nh*nh*(a2-1.)+1.; return a2/(PI*d*d + 1e-7); }
float V_Smith(float nv, float nl, float a){ float k = a*0.5 + 1e-4; return 1.0/((nv*(1.-k)+k)*(nl*(1.-k)+k)*4.0 + 1e-5); }
vec3 F_Schlick(float c, vec3 F0){ float f = pow(clamp(1.-c,0.,1.), 5.); return F0 + (1.-F0)*f; }
vec3 brdf(vec3 N, vec3 V, vec3 L, vec3 alb, float metal, float rough, vec3 F0){
  vec3 H = normalize(V+L);
  float nl = max(dot(N,L),0.), nv = max(dot(N,V),1e-3), nh = max(dot(N,H),0.), vh = max(dot(V,H),0.);
  float a = rough*rough;
  vec3 F = F_Schlick(vh, F0);
  vec3 spec = F*min(D_GGX(nh, a)*V_Smith(nv, nl, a), 60.0);
  vec3 dif = alb*(1.-metal)/PI;
  return (dif*(1.-F) + spec)*nl;
}
float shadow(vec3 wp, vec3 N){
  vec4 lc = u_lvp*vec4(wp + N*0.06, 1.);
  vec3 s = lc.xyz/lc.w*0.5+0.5;
  if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.) return 1.0;
  float rot = hash12(gl_FragCoord.xy)*6.2831853;
  float acc = 0.0;
  float bias = 0.0007 + 0.002*(1.0 - max(dot(N,u_sun),0.));
  for(int i=0;i<12;i++){
    float fi = (float(i)+0.5)/12.0; float a = float(i)*2.39996 + rot; float r = sqrt(fi)*2.2/4096.0;
    acc += texture(t_shadow, vec3(s.xy + vec2(cos(a),sin(a))*r, s.z - bias));
  }
  return acc/12.0;
}
void main(){
  float z = texture(t_depth, v_uv).r;
  vec4 wp4 = u_ivp*vec4(v_uv*2.-1., z*2.-1., 1.);
  vec3 wp = wp4.xyz/wp4.w;
  vec3 V = normalize(u_cam - wp);
  vec3 col;
  float dist = length(u_cam - wp);
  if(z >= 1.0){
    col = skyFull(-V);
    dist = 2000.0;
  } else {
    vec4 A = texture(t_alb, v_uv); vec4 Nn = texture(t_nrm, v_uv); vec3 E = texture(t_emi, v_uv).rgb;
    vec3 N = normalize(Nn.xyz); float rough = Nn.a; float metal = A.a; vec3 alb = A.rgb;
    float ao = 0.0;
    vec2 ts = 1.0/vec2(textureSize(t_ao,0));
    for(int i=-1;i<=2;i++) for(int j=-1;j<=2;j++) ao += texture(t_ao, v_uv + (vec2(i,j)-0.5)*ts).r;
    ao = pow(ao/16.0, 1.5);
    vec3 F0 = mix(vec3(0.04), alb, metal);
    float sh = shadow(wp, N);
    col = brdf(N, V, u_sun, alb, metal, rough, F0)*u_suncol*sh;
    // sky / bounce ambient
    float up = N.y*0.5+0.5;
    vec3 amb = mix(vec3(0.085,0.060,0.045), vec3(0.11,0.15,0.23), up) + vec3(0.30,0.16,0.08)*pow(max(dot(N, normalize(vec3(u_sun.x,0.25,u_sun.z))),0.),2.)*0.35;
    col += alb*(1.-metal)*amb*ao*1.25;
    // environment reflection (analytic sky, blurred by roughness)
    vec3 R = reflect(-V, N);
    vec3 env = mix(skyBase(R), vec3(0.20,0.18,0.19), rough*0.75);
    float nv = max(dot(N,V), 0.0);
    vec3 Fe = F0 + (max(vec3(1.0-rough), F0) - F0)*pow(1.0-nv, 5.0);
    float hor = clamp(1.0 + R.y*2.0, 0.0, 1.0);
    col += env*Fe*ao*mix(1.0, 0.35, rough)*mix(0.25,1.0,hor)*0.9;
    // point lights
    for(int i=0;i<u_nl;i++){
      vec3 Lv = u_lpos[i].xyz - wp; float d2 = dot(Lv,Lv); float rad = u_lpos[i].w;
      if(d2 < rad*rad){
        float d = sqrt(d2); vec3 L = Lv/max(d,1e-3);
        float w = 1.0 - d/rad; float att = w*w/(1.0 + d2*0.08);
        col += brdf(N, V, L, alb, metal, max(rough,0.12), F0)*u_lcol[i].rgb*att*mix(0.4, 1.0, ao);
      }
    }
    col += E;
  }
  // fog / aerial perspective
  vec3 fd = -V;
  float hfall = exp(-max(wp.y, 0.0)*0.012);
  float dd = min(dist, 900.0);
  float fa = 1.0 - exp(-(dd*u_fog + max(dd - 70.0, 0.0)*u_fog*2.6)*mix(0.35, 1.0, hfall));
  if(z >= 1.0) fa = 0.0;
  vec3 fcol = skyBaseG(normalize(vec3(fd.x, max(fd.y,0.0)*0.3+0.03, fd.z)), 0.3)*0.55;
  col = mix(col, fcol, fa);
  o_col = vec4(col, 1.0);
}
'''

# ---------------- FX shaders ----------------
DEPTHLIN = r'''
uniform sampler2D t_depth; uniform vec2 u_res; uniform vec2 u_nf;
float linz(float z){ float n=u_nf.x, f=u_nf.y; return 2.0*n*f/(f+n-(z*2.-1.)*(f-n)); }
float softfade(float soft){
  float sz = linz(texture(t_depth, gl_FragCoord.xy/u_res).r);
  float fz = linz(gl_FragCoord.z);
  return clamp((sz - fz)/soft, 0.0, 1.0);
}
'''

VS_PART = r'''
#version 330
uniform mat4 u_vp; uniform vec3 u_right; uniform vec3 u_up; uniform vec3 u_cam;
uniform mat4 u_lvp; uniform sampler2DShadow t_shadow;
in vec2 in_pos;
in vec4 i_ps; in vec4 i_col; in vec4 i_misc; in vec4 i_vel;
out vec2 v_uv; flat out vec4 v_col; flat out vec4 v_misc; out vec3 v_wn; flat out float v_sh; flat out float v_near;
void main(){
  vec3 c = i_ps.xyz; float s = i_ps.w; float kind = i_misc.x;
  vec4 lc = u_lvp*vec4(c, 1.); vec3 ls = lc.xyz/lc.w*0.5+0.5;
  float sh = 0.0;
  for(int k=0;k<4;k++){ vec2 o = vec2(float(k&1)-0.5, float(k>>1)-0.5)*s*0.004; sh += texture(t_shadow, vec3(ls.xy + o, ls.z - 0.002)); }
  v_sh = sh*0.25;
  float cd = length(c - u_cam);
  v_near = clamp((cd - 0.6*s - 0.5)/(0.8*s + 2.5), 0.0, 1.0);
  vec3 wp;
  if(kind > 1.5 && kind < 2.5){
    vec3 ax = i_vel.xyz; float l = length(ax);
    vec3 side = normalize(cross(ax, u_cam - c) + vec3(1e-5));
    wp = c + side*in_pos.x*s + ax*in_pos.y*0.5;
    v_wn = vec3(0.,1.,0.);
  } else {
    float cr = cos(i_misc.w), sr = sin(i_misc.w);
    vec2 q = vec2(in_pos.x*cr - in_pos.y*sr, in_pos.x*sr + in_pos.y*cr);
    wp = c + (u_right*q.x + u_up*q.y)*s;
    v_wn = u_right*q.x + u_up*q.y;
  }
  v_uv = in_pos; v_col = i_col; v_misc = i_misc;
  gl_Position = u_vp*vec4(wp,1.);
}
'''
FS_PART = r'''
#version 330
''' + NOISE + DEPTHLIN + r'''
in vec2 v_uv; flat in vec4 v_col; flat in vec4 v_misc; in vec3 v_wn; flat in float v_sh; flat in float v_near;
uniform vec3 u_sun; uniform vec3 u_suncol; uniform vec3 u_cam;
out vec4 o_col;
void main(){
  float kind = v_misc.x, seed = v_misc.y, age = v_misc.z;
  float d = length(v_uv);
  if(d > 1.0) discard;
  float sf = softfade(kind < 0.5 || (kind > 2.5 && kind < 3.5) ? 1.2 : 0.4);
  if(sf <= 0.0) discard;
  if(kind < 0.5 || (kind > 2.5 && kind < 3.5)){            // smoke / dust : alpha
    float n = fbm(vec3(v_uv*1.4 + seed*17.0, seed*5.0 + age*0.8));
    float a = 1.0 - smoothstep(0.15, 1.0, d + (n-0.5)*1.1);
    vec3 N = normalize(v_wn + normalize(u_cam)*0.0 + vec3(0.,0.35,0.));
    float l = 0.5 + 0.5*dot(N, u_sun);
    vec3 lit = vec3(0.15,0.18,0.25) + u_suncol*0.15*l*l*v_sh;
    vec3 c = v_col.rgb*lit*(0.7 + 0.6*n);
    float al = v_col.a*a*sf*v_near;
    o_col = vec4(c*al, al);
  } else if(kind < 1.5){                                    // fire : additive, noise-eroded
    float n = fbm(vec3(v_uv*1.8 + seed*31.0, seed*9.0 + age*2.5));
    float a = 1.0 - smoothstep(0.1, 0.95, d + (n-0.5)*1.2 + age*0.25);
    o_col = vec4(v_col.rgb*v_col.a*a*a*sf*mix(0.35, 1.0, v_near), 0.0);
  } else if(kind < 2.5){                                    // spark streak
    float a = pow(1.0 - abs(v_uv.x), 2.0)*(1.0 - abs(v_uv.y));
    o_col = vec4(v_col.rgb*v_col.a*a*sf, 0.0);
  } else {                                                  // glow / flash
    float a = exp(-d*d*5.0) - 0.0067;
    o_col = vec4(v_col.rgb*v_col.a*max(a,0.)*sf, 0.0);
  }
}
'''

VS_BEAM = r'''
#version 330
uniform mat4 u_vp; uniform vec3 u_cam;
in vec2 in_pos;
in vec3 i_p0; in vec3 i_p1; in vec4 i_w; in vec4 i_col;
out vec2 v_uv; flat out vec4 v_col; flat out vec4 v_w;
void main(){
  float t = in_pos.y*0.5+0.5;
  vec3 c = mix(i_p0, i_p1, t);
  vec3 side = normalize(cross(i_p1 - i_p0, u_cam - c) + vec3(1e-6));
  vec3 wp = c + side*in_pos.x*mix(i_w.x, i_w.y, t);
  v_uv = vec2(in_pos.x, t); v_col = i_col; v_w = i_w;
  gl_Position = u_vp*vec4(wp,1.);
}
'''
FS_BEAM = r'''
#version 330
''' + NOISE + DEPTHLIN + r'''
in vec2 v_uv; flat in vec4 v_col; flat in vec4 v_w;
uniform float u_time;
out vec4 o_col;
void main(){
  float sf = softfade(0.3);
  if(sf <= 0.0) discard;
  float x = abs(v_uv.x), t = v_uv.y;
  float kind = v_w.z;
  float a;
  if(kind < 0.5){            // tracer / bolt: hot core, soft halo, fades to the tail (t=0)
    a = (exp(-x*x*14.0) + 0.3*exp(-x*x*2.5))*smoothstep(0.0, 0.7, t)*(1.0 - smoothstep(0.93, 1.0, t));
  } else {                   // flame: turbulent, fades to the tip (t=1)
    float n = fbm(vec3(v_uv.x*2.0, t*3.0 - u_time*9.0, v_w.w*7.0));
    float w = 1.0 - smoothstep(0.0, 1.0, x + (n-0.5)*0.9 + t*0.5);
    a = w*(1.0 - smoothstep(0.35, 1.0, t + (n-0.5)*0.4))*smoothstep(0.0, 0.05, t);
    a *= 1.0 + 1.5*exp(-x*x*10.0)*(1.0 - t);
  }
  o_col = vec4(v_col.rgb*v_col.a*a*sf, 0.0);
}
'''

VS_SHIELD = r'''
#version 330
uniform mat4 u_vp;
in vec3 in_pos;
in vec4 i_cr; in vec4 i_col; in vec4 i_hit;
out vec3 v_n; out vec3 v_wp; flat out vec4 v_col; flat out vec4 v_hit;
void main(){
  vec3 wp = i_cr.xyz + in_pos*2.0*i_cr.w*vec3(1.0,1.25,1.0);
  v_n = normalize(in_pos/vec3(1.0,1.25,1.0)); v_wp = wp; v_col = i_col; v_hit = i_hit;
  gl_Position = u_vp*vec4(wp,1.);
}
'''
FS_SHIELD = r'''
#version 330
''' + NOISE + DEPTHLIN + r'''
in vec3 v_n; in vec3 v_wp; flat in vec4 v_col; flat in vec4 v_hit;
uniform vec3 u_cam; uniform float u_time;
out vec4 o_col;
float hexd(vec2 p){ p = abs(p); return max(dot(p, vec2(0.5, 0.8660254)), p.x); }
float hexgrid(vec2 p){
  vec2 r = vec2(1.0, 1.7320508); vec2 h = r*0.5;
  vec2 a = mod(p, r) - h; vec2 b = mod(p - h, r) - h;
  vec2 g = mix(b, a, step(dot(a,a), dot(b,b)));
  return 0.5 - hexd(g);
}
void main(){
  float sf = softfade(0.5);
  if(sf <= 0.0) discard;
  vec3 N = normalize(v_n); vec3 V = normalize(u_cam - v_wp);
  float fr = pow(1.0 - abs(dot(N,V)), 2.2);
  vec3 an = abs(N);
  vec2 uv = mix(mix(N.xy, N.zy, step(an.z, an.x)), N.xz, step(max(an.x,an.z), an.y));
  float hx = 1.0 - smoothstep(0.0, 0.05, hexgrid(uv*7.0));
  float ang = acos(clamp(dot(N, normalize(v_hit.xyz)), -1.0, 1.0));
  float age = v_hit.w;
  float ringp = (ang - age*5.0)*5.0;
  float ring = exp(-ringp*ringp)*exp(-age*5.0);
  float core = exp(-ang*ang*7.0)*exp(-age*9.0);
  float flick = 0.85 + 0.15*vnoise(vec3(uv*9.0, u_time*14.0));
  float a = v_col.a*(fr*0.55 + hx*(0.03 + 0.28*fr) + 0.012)*flick + ring*1.5*(0.35+hx) + core*2.2;
  o_col = vec4(v_col.rgb*a*sf, 0.0);
}
'''

VS_RING = r'''
#version 330
uniform mat4 u_vp;
in vec2 in_pos;
in vec4 i_cr; in vec4 i_col; in vec4 i_par;
out vec2 v_uv; flat out vec4 v_col; flat out vec4 v_par;
void main(){
  float R = i_par.x + i_par.y*3.0;
  vec3 wp = i_cr.xyz + vec3(in_pos.x, 0., in_pos.y)*R;
  v_uv = in_pos*R; v_col = i_col; v_par = i_par;
  gl_Position = u_vp*vec4(wp,1.);
}
'''
FS_RING = r'''
#version 330
''' + DEPTHLIN + r'''
in vec2 v_uv; flat in vec4 v_col; flat in vec4 v_par;
out vec4 o_col;
void main(){
  float sf = softfade(0.6);
  float d = length(v_uv);
  float x = (d - v_par.x)/v_par.y;
  float a = exp(-x*x)*mix(1.0, 0.3, step(0.0, x));
  o_col = vec4(v_col.rgb*v_col.a*a*sf, 0.0);
}
'''

FS_DOWN = r'''
#version 330
in vec2 v_uv; out vec4 o_col;
uniform sampler2D t_src; uniform float u_first;
void main(){
  vec2 ts = 1.0/vec2(textureSize(t_src,0));
  vec3 c = vec3(0.); float wsum = 0.;
  for(int i=0;i<4;i++){
    vec2 o = vec2(float(i&1)*2.-1., float(i>>1)*2.-1.)*ts*mix(0.5, 1.0, u_first);
    vec3 s = min(texture(t_src, v_uv + o).rgb, vec3(60.0));
    float l = dot(s, vec3(0.2126,0.7152,0.0722));
    float w = mix(1.0, 1.0/(1.0 + l), u_first);
    if(u_first > 0.5){ s *= smoothstep(0.75, 2.2, l)*0.9 + 0.012; }
    c += s*w; wsum += w;
  }
  o_col = vec4(c/wsum, 1.0);
}
'''
FS_UP = r'''
#version 330
in vec2 v_uv; out vec4 o_col;
uniform sampler2D t_src;
void main(){
  vec2 ts = 1.0/vec2(textureSize(t_src,0));
  vec3 c = vec3(0.);
  c += texture(t_src, v_uv + vec2(-1.,-1.)*ts).rgb + texture(t_src, v_uv + vec2(1.,-1.)*ts).rgb;
  c += texture(t_src, v_uv + vec2(-1.,1.)*ts).rgb + texture(t_src, v_uv + vec2(1.,1.)*ts).rgb;
  c += 2.0*(texture(t_src, v_uv + vec2(-1.,0.)*ts).rgb + texture(t_src, v_uv + vec2(1.,0.)*ts).rgb
          + texture(t_src, v_uv + vec2(0.,-1.)*ts).rgb + texture(t_src, v_uv + vec2(0.,1.)*ts).rgb);
  c += 4.0*texture(t_src, v_uv).rgb;
  o_col = vec4(c/16.0, 1.0);
}
'''

FS_FINAL = r'''
#version 330
''' + NOISE + r'''
in vec2 v_uv; out vec4 o_col;
uniform sampler2D t_hdr; uniform sampler2D t_bloom;
uniform float u_exposure; uniform float u_ca; uniform float u_sat; uniform float u_fade; uniform float u_bars;
uniform float u_frame; uniform float u_flash; uniform float u_vig; uniform vec3 u_tint; uniform float u_bloom;
vec3 resolve(vec2 uv){
  ivec2 sz = textureSize(t_hdr, 0);
  ivec2 p = ivec2(uv*vec2(sz) - 0.5);
  vec3 c = vec3(0.); float ws = 0.;
  for(int i=0;i<4;i++){
    vec3 s = texelFetch(t_hdr, clamp(p + ivec2(i&1, i>>1), ivec2(0), sz-1), 0).rgb;
    float w = 1.0/(1.0 + dot(s, vec3(0.2126,0.7152,0.0722))*u_exposure);
    c += s*w; ws += w;
  }
  return c/ws;
}
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
void main(){
  vec2 uv = vec2(v_uv.x, 1.0 - v_uv.y);
  vec2 c = uv - 0.5; float r2 = dot(c,c);
  vec3 col;
  if(u_ca > 0.0001){
    col.r = resolve(uv + c*r2*u_ca).r; col.g = resolve(uv).g; col.b = resolve(uv - c*r2*u_ca).b;
  } else col = resolve(uv);
  vec3 bl = texture(t_bloom, uv).rgb;
  col += bl*u_bloom;
  col += u_flash*vec3(1.0,0.9,0.75);
  col *= u_exposure;
  col = aces(col*u_tint);
  float l = dot(col, vec3(0.2126,0.7152,0.0722));
  // split-tone grade: teal shadows, warm highlights
  col += (vec3(-0.012,0.006,0.022)*(1.0 - smoothstep(0.0,0.45,l)) + vec3(0.02,0.006,-0.018)*smoothstep(0.45,1.0,l));
  col = mix(vec3(l), col, u_sat);
  col = mix(col, col*col*(3.0-2.0*col), 0.22);
  col *= 1.0 - u_vig*smoothstep(0.18, 0.85, r2*1.9);
  col = pow(max(col, 0.0), vec3(1.0/2.2));
  float g = hash13(vec3(gl_FragCoord.xy, u_frame)) - 0.5;
  col += g*0.022;
  float bar = step(abs(uv.y - 0.5), 0.5 - u_bars);
  col *= bar*u_fade;
  o_col = vec4(col, 1.0);
}
'''


def perspective(fovy_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy_deg) * 0.5)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1.0
    return m


def ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l)
    m[1, 1] = 2 / (t - b)
    m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l)
    m[1, 3] = -(t + b) / (t - b)
    m[2, 3] = -(f + n) / (f - n)
    return m


def look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, float)
    f = np.asarray(target, float) - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, np.asarray(up, float))
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def cube_mesh():
    v = []
    for ax in range(3):
        for sg in (-1, 1):
            n = [0, 0, 0]
            n[ax] = sg
            a, b = (ax + 1) % 3, (ax + 2) % 3
            quad = []
            for da, db in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0, 0, 0]
                p[ax] = 0.5 * sg
                p[a] = 0.5 * da
                p[b] = 0.5 * db
                quad.append(p)
            if sg < 0:
                quad = quad[::-1]
            for i in (0, 1, 2, 0, 2, 3):
                v.append(quad[i] + n)
    return np.array(v, dtype='f4')


def cyl_mesh(seg=24):
    v = []
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        c0, s0, c1, s1 = math.cos(a0) * 0.5, math.sin(a0) * 0.5, math.cos(a1) * 0.5, math.sin(a1) * 0.5
        n0, n1 = [c0 * 2, 0, s0 * 2], [c1 * 2, 0, s1 * 2]
        q = [([c0, -0.5, s0], n0), ([c0, 0.5, s0], n0), ([c1, 0.5, s1], n1), ([c1, -0.5, s1], n1)]
        for k in (0, 1, 2, 0, 2, 3):
            v.append(q[k][0] + q[k][1])
        v.append([0, 0.5, 0, 0, 1, 0]); v.append([c1, 0.5, s1, 0, 1, 0]); v.append([c0, 0.5, s0, 0, 1, 0])
        v.append([0, -0.5, 0, 0, -1, 0]); v.append([c0, -0.5, s0, 0, -1, 0]); v.append([c1, -0.5, s1, 0, -1, 0])
    return np.array(v, dtype='f4')


def sphere_mesh(nu=24, nv=16):
    v = []

    def pt(i, j):
        th = math.pi * j / nv
        ph = 2 * math.pi * i / nu
        p = [math.sin(th) * math.cos(ph) * 0.5, math.cos(th) * 0.5, math.sin(th) * math.sin(ph) * 0.5]
        return p + [p[0] * 2, p[1] * 2, p[2] * 2]
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
            v += [a, b, c, a, c, d]
    return np.array(v, dtype='f4')


class Renderer:
    def __init__(self, W=1920, H=1080, ss=2):
        self.W, self.H, self.ss = W, H, ss
        self.ctx = ctx = moderngl.create_standalone_context(backend='egl')
        self.SW, self.SH = W * ss, H * ss
        SW, SH = self.SW, self.SH
        P = ctx.program
        self.p_inst = P(vertex_shader=VS_INST, fragment_shader=FS_INST)
        self.p_ground = P(vertex_shader=VS_GROUND, fragment_shader=FS_GROUND)
        self.p_shadow = P(vertex_shader=VS_SHADOW, fragment_shader=FS_SHADOW)
        self.p_ao = P(vertex_shader=VS_FS, fragment_shader=FS_AO)
        self.p_light = P(vertex_shader=VS_FS, fragment_shader=FS_LIGHT)
        self.p_part = P(vertex_shader=VS_PART, fragment_shader=FS_PART)
        self.p_beam = P(vertex_shader=VS_BEAM, fragment_shader=FS_BEAM)
        self.p_shield = P(vertex_shader=VS_SHIELD, fragment_shader=FS_SHIELD)
        self.p_ring = P(vertex_shader=VS_RING, fragment_shader=FS_RING)
        self.p_down = P(vertex_shader=VS_FS, fragment_shader=FS_DOWN)
        self.p_up = P(vertex_shader=VS_FS, fragment_shader=FS_UP)
        self.p_final = P(vertex_shader=VS_FS, fragment_shader=FS_FINAL)
        # meshes
        self.meshes = {}
        for name, data in (('box', cube_mesh()), ('cyl', cyl_mesh()), ('sph', sphere_mesh())):
            self.meshes[name] = ctx.buffer(data.tobytes())
        self.quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1], dtype='f4').tobytes())
        g = 900.0
        self.ground_vbo = ctx.buffer(np.array([-g, 0, -g, g, 0, -g, -g, 0, g, -g, 0, g, g, 0, -g, g, 0, g], dtype='f4').tobytes())
        self.vao_ground = ctx.vertex_array(self.p_ground, [(self.ground_vbo, '3f', 'in_pos')])
        self.MAXI = 6000
        self.inst_buf, self.vao_inst, self.vao_sh = {}, {}, {}
        for name in ('box', 'cyl', 'sph'):
            b = ctx.buffer(reserve=self.MAXI * 96, dynamic=True)
            self.inst_buf[name] = b
            self.vao_inst[name] = ctx.vertex_array(self.p_inst, [(self.meshes[name], '3f 3f', 'in_pos', 'in_nrm'),
                                                                 (b, '16f 4f 4f/i', 'i_model', 'i_color', 'i_param')])
            self.vao_sh[name] = ctx.vertex_array(self.p_shadow, [(self.meshes[name], '3f 12x', 'in_pos'),
                                                                 (b, '16f 32x/i', 'i_model')])
        self.MAXP = 40000
        self.part_buf = ctx.buffer(reserve=self.MAXP * 64, dynamic=True)
        self.vao_part = ctx.vertex_array(self.p_part, [(self.quad, '2f', 'in_pos'),
                                                       (self.part_buf, '4f 4f 4f 4f/i', 'i_ps', 'i_col', 'i_misc', 'i_vel')])
        self.beam_buf = ctx.buffer(reserve=4000 * 56, dynamic=True)
        self.vao_beam = ctx.vertex_array(self.p_beam, [(self.quad, '2f', 'in_pos'),
                                                       (self.beam_buf, '3f 3f 4f 4f/i', 'i_p0', 'i_p1', 'i_w', 'i_col')])
        self.shield_buf = ctx.buffer(reserve=64 * 48, dynamic=True)
        self.vao_shield = ctx.vertex_array(self.p_shield, [(self.meshes['sph'], '3f 12x', 'in_pos'),
                                                           (self.shield_buf, '4f 4f 4f/i', 'i_cr', 'i_col', 'i_hit')])
        self.ring_buf = ctx.buffer(reserve=256 * 48, dynamic=True)
        self.vao_ring = ctx.vertex_array(self.p_ring, [(self.quad, '2f', 'in_pos'),
                                                       (self.ring_buf, '4f 4f 4f/i', 'i_cr', 'i_col', 'i_par')])

        def fsq(prog):
            return ctx.vertex_array(prog, [(self.quad, '2f', 'in_pos')])
        self.q_ao, self.q_light, self.q_down, self.q_up, self.q_final = (fsq(p) for p in
                                                                         (self.p_ao, self.p_light, self.p_down, self.p_up, self.p_final))
        # targets
        self.t_alb = ctx.texture((SW, SH), 4, dtype='f1')
        self.t_nrm = ctx.texture((SW, SH), 4, dtype='f2')
        self.t_emi = ctx.texture((SW, SH), 4, dtype='f2')
        self.t_depth = ctx.depth_texture((SW, SH))
        self.t_depth.compare_func = ''
        for t in (self.t_alb, self.t_nrm, self.t_emi, self.t_depth):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
            t.repeat_x = t.repeat_y = False
        self.f_gbuf = ctx.framebuffer([self.t_alb, self.t_nrm, self.t_emi], self.t_depth)
        self.SM = 4096
        self.t_shadow = ctx.depth_texture((self.SM, self.SM))
        self.t_shadow.compare_func = '<='
        self.t_shadow.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.t_shadow.repeat_x = self.t_shadow.repeat_y = False
        self.f_shadow = ctx.framebuffer(depth_attachment=self.t_shadow)
        self.t_ao = ctx.texture((SW // 2, SH // 2), 1, dtype='f1')
        self.t_ao.repeat_x = self.t_ao.repeat_y = False
        self.f_ao = ctx.framebuffer([self.t_ao])
        self.t_hdr = ctx.texture((SW, SH), 4, dtype='f2')
        self.t_hdr.repeat_x = self.t_hdr.repeat_y = False
        self.f_hdr = ctx.framebuffer([self.t_hdr])
        self.bloom = []
        w, h = W, H
        for i in range(6):
            t = ctx.texture((w, h), 4, dtype='f2')
            t.repeat_x = t.repeat_y = False
            self.bloom.append((t, ctx.framebuffer([t])))
            w, h = max(2, w // 2), max(2, h // 2)
        self.t_out = ctx.texture((W, H), 4, dtype='f1')
        self.f_out = ctx.framebuffer([self.t_out])
        self.static = {'box': np.zeros((0, 24), 'f4'), 'cyl': np.zeros((0, 24), 'f4'), 'sph': np.zeros((0, 24), 'f4')}
        self.sun = np.array([-0.62, 0.36, -0.70])
        self.sun /= np.linalg.norm(self.sun)
        self.suncol = np.array([1.0, 0.58, 0.30]) * 6.2
        up = np.array([0.0, 1.0, 0.0])
        lv = look_at(self.sun * 150.0, (0, 0, 0), up)
        self.lvp = ortho(-66, 66, -66, 66, 40.0, 260.0) @ lv
        self.near, self.far = 0.3, 900.0

    def set_static(self, inst):
        self.static = {k: np.asarray(v, 'f4').reshape(-1, 24) for k, v in inst.items()}

    @staticmethod
    def _m(m):
        return np.asarray(m, 'f4').T.tobytes()

    def render(self, sc):
        """sc: dict(view, fov, cam, dyn={box,cyl,sph: (N,24)}, lights [(pos, radius, color)], particles (N,16),
        beams (N,14), shields (N,12), rings (N,12), scorch [(x,z,r,a)], time, post={...})"""
        ctx = self.ctx
        view = sc['view']
        proj = perspective(sc['fov'], self.W / self.H, self.near, self.far)
        vp = proj @ view
        cam = np.asarray(sc['cam'], float)
        t = float(sc['time'])
        counts = {}
        for name in ('box', 'cyl', 'sph'):
            d = sc['dyn'].get(name)
            arr = self.static[name] if d is None or len(d) == 0 else np.concatenate([self.static[name], np.asarray(d, 'f4').reshape(-1, 24)])
            arr = arr[:self.MAXI]
            counts[name] = len(arr)
            if len(arr):
                self.inst_buf[name].write(arr.tobytes())
        # ---- shadow
        self.f_shadow.use()
        ctx.viewport = (0, 0, self.SM, self.SM)
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.CULL_FACE | moderngl.BLEND)
        self.f_shadow.clear(depth=1.0)
        self.p_shadow['u_vp'].write(self._m(self.lvp))
        for name in ('box', 'cyl', 'sph'):
            if counts[name]:
                self.vao_sh[name].render(instances=counts[name])
        # ---- gbuffer
        self.f_gbuf.use()
        ctx.viewport = (0, 0, self.SW, self.SH)
        self.f_gbuf.clear(0, 0, 0, 0, depth=1.0)
        ctx.enable(moderngl.CULL_FACE)
        self.p_inst['u_vp'].write(self._m(vp))
        self.p_inst['u_time'].value = t
        for i, name in enumerate(('box', 'cyl', 'sph')):
            if counts[name]:
                self.p_inst['u_shape'].value = i
                self.vao_inst[name].render(instances=counts[name])
        ctx.disable(moderngl.CULL_FACE)
        self.p_ground['u_vp'].write(self._m(vp))
        scorch = sc.get('scorch', [])[-24:]
        sarr = np.zeros((24, 4), 'f4')
        if scorch:
            sarr[:len(scorch)] = scorch
        self.p_ground['u_scorch'].write(sarr.tobytes())
        self.p_ground['u_nscorch'].value = len(scorch)
        self.p_ground['u_teamcol'].write(np.asarray(sc['teamcol'], 'f4').tobytes())
        self.vao_ground.render()
        # ---- AO
        ctx.disable(moderngl.DEPTH_TEST)
        self.f_ao.use()
        ctx.viewport = (0, 0, self.SW // 2, self.SH // 2)
        self.t_depth.use(0)
        self.t_nrm.use(1)
        self.p_ao['t_depth'].value = 0
        self.p_ao['t_nrm'].value = 1
        self.p_ao['u_proj'].write(self._m(proj))
        self.p_ao['u_iproj'].write(self._m(np.linalg.inv(proj)))
        self.p_ao['u_view'].write(self._m(view))
        self.q_ao.render()
        # ---- lighting
        self.f_hdr.use()
        ctx.viewport = (0, 0, self.SW, self.SH)
        pl = self.p_light
        for i, (nm, tex) in enumerate((('t_alb', self.t_alb), ('t_nrm', self.t_nrm), ('t_emi', self.t_emi),
                                       ('t_depth', self.t_depth), ('t_ao', self.t_ao), ('t_shadow', self.t_shadow))):
            tex.use(i)
            pl[nm].value = i
        pl['u_ivp'].write(self._m(np.linalg.inv(vp)))
        pl['u_lvp'].write(self._m(self.lvp))
        pl['u_cam'].value = tuple(cam)
        pl['u_sun'].value = tuple(self.sun)
        pl['u_suncol'].value = tuple(self.suncol)
        pl['u_time'].value = t
        pl['u_fog'].value = sc.get('fog', 0.0021)
        lights = sc.get('lights', [])
        if len(lights) > 64:
            lights = sorted(lights, key=lambda L: -(max(L[2]) * L[1] / (1.0 + np.linalg.norm(np.asarray(L[0]) - cam) * 0.05)))[:64]
        lp = np.zeros((64, 4), 'f4')
        lc = np.zeros((64, 4), 'f4')
        for i, (pos, rad, col) in enumerate(lights):
            lp[i, :3] = pos
            lp[i, 3] = rad
            lc[i, :3] = col
        pl['u_lpos'].write(lp.tobytes())
        pl['u_lcol'].write(lc.tobytes())
        pl['u_nl'].value = len(lights)
        self.q_light.render()
        # ---- FX (premultiplied alpha; additive = alpha 0)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
        self.t_depth.use(0)
        right = view[0, :3]
        upv = view[1, :3]
        rings = sc.get('rings')
        if rings is not None and len(rings):
            rings = np.asarray(rings, 'f4').reshape(-1, 12)[:256]
            self.ring_buf.write(rings.tobytes())
            p = self.p_ring
            p['u_vp'].write(self._m(vp)); p['t_depth'].value = 0
            p['u_res'].value = (self.SW, self.SH); p['u_nf'].value = (self.near, self.far)
            self.vao_ring.render(instances=len(rings))
        beams = sc.get('beams')
        if beams is not None and len(beams):
            beams = np.asarray(beams, 'f4').reshape(-1, 14)[:4000]
            self.beam_buf.write(beams.tobytes())
            p = self.p_beam
            p['u_vp'].write(self._m(vp)); p['u_cam'].value = tuple(cam); p['t_depth'].value = 0
            p['u_res'].value = (self.SW, self.SH); p['u_nf'].value = (self.near, self.far); p['u_time'].value = t
            self.vao_beam.render(instances=len(beams))
        parts = sc.get('particles')
        if parts is not None and len(parts):
            parts = np.asarray(parts, 'f4').reshape(-1, 16)
            d = ((parts[:, :3] - cam.astype('f4')) ** 2).sum(axis=1)
            parts = parts[np.argsort(-d, kind='stable')][-self.MAXP:]
            self.part_buf.write(parts.tobytes())
            p = self.p_part
            p['u_vp'].write(self._m(vp)); p['u_cam'].value = tuple(cam); p['t_depth'].value = 0
            p['u_right'].value = tuple(right); p['u_up'].value = tuple(upv)
            p['u_res'].value = (self.SW, self.SH); p['u_nf'].value = (self.near, self.far)
            p['u_sun'].value = tuple(self.sun); p['u_suncol'].value = tuple(self.suncol)
            self.t_shadow.use(1); p['t_shadow'].value = 1; p['u_lvp'].write(self._m(self.lvp))
            self.vao_part.render(instances=len(parts))
        shields = sc.get('shields')
        if shields is not None and len(shields):
            shields = np.asarray(shields, 'f4').reshape(-1, 12)[:64]
            self.shield_buf.write(shields.tobytes())
            p = self.p_shield
            p['u_vp'].write(self._m(vp)); p['u_cam'].value = tuple(cam); p['t_depth'].value = 0
            p['u_res'].value = (self.SW, self.SH); p['u_nf'].value = (self.near, self.far); p['u_time'].value = t
            ctx.enable(moderngl.CULL_FACE)
            self.vao_shield.render(instances=len(shields))
            ctx.disable(moderngl.CULL_FACE)
        ctx.disable(moderngl.BLEND)
        # ---- bloom
        src = self.t_hdr
        for i, (tex, fbo) in enumerate(self.bloom):
            fbo.use()
            ctx.viewport = (0, 0, tex.width, tex.height)
            src.use(0)
            self.p_down['t_src'].value = 0
            self.p_down['u_first'].value = 1.0 if i == 0 else 0.0
            self.q_down.render()
            src = tex
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        for i in range(len(self.bloom) - 1, 0, -1):
            tex, fbo = self.bloom[i - 1]
            fbo.use()
            ctx.viewport = (0, 0, tex.width, tex.height)
            self.bloom[i][0].use(0)
            self.p_up['t_src'].value = 0
            self.q_up.render()
        ctx.disable(moderngl.BLEND)
        # ---- final
        post = sc.get('post', {})
        self.f_out.use()
        ctx.viewport = (0, 0, self.W, self.H)
        self.t_hdr.use(0)
        self.bloom[0][0].use(1)
        pf = self.p_final
        pf['t_hdr'].value = 0
        pf['t_bloom'].value = 1
        pf['u_exposure'].value = post.get('exposure', 0.9)
        pf['u_ca'].value = post.get('ca', 0.012)
        pf['u_sat'].value = post.get('sat', 1.06)
        pf['u_fade'].value = post.get('fade', 1.0)
        pf['u_bars'].value = post.get('bars', 0.0)
        pf['u_frame'].value = float(sc.get('frame', 0) % 1024)
        pf['u_flash'].value = post.get('flash', 0.0)
        pf['u_vig'].value = post.get('vig', 0.55)
        pf['u_tint'].value = tuple(post.get('tint', (1.0, 1.0, 1.0)))
        pf['u_bloom'].value = post.get('bloom', 0.42)
        self.q_final.render()

    def read(self):
        self.ctx.finish()
        return self.f_out.read(components=3)
