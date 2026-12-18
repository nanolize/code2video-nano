uniform float t; // local seconds, including transition handles
uniform int act;
uniform vec3 eye, rightV, upV, forwardV;
uniform float lens;
uniform vec2 res;
uniform sampler2D noiseTex;
const float PI=3.14159265, TAU=6.28318531;
float sat(float f){return clamp(f,0.,1.);}
float sq(float x){return x*x;}
float hash(float x){
    vec3 p = fract(vec3(x)*vec3(.1031,.1030,.0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}
float h2(vec2 p) {
    vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
}
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
vec4 rand4(vec2 p){return textureLod(noiseTex,(p+.5)/512.,0.);}
vec4 noise4(vec2 p){
    vec2 f=fract(p);return rand4(floor(p)+f*f*(3.-2.*f));}
float n2(vec2 p){return noise4(p).x;}
float n3(vec3 p){
    vec3 f=fract(p);f=f*f*(3.-2.*f);
    vec2 v=floor(p.xy)+floor(p.z)*vec2(37,17)+f.xy;
    return mix(rand4(v).r,rand4(v+vec2(37,17)).r,f.z);
}
float fb(vec3 p){return n3(p)*.54+n3(p*2.1)*.26+n3(p*4.22)*.13+n3(p*8.79)*.07;}
vec4 project(vec3 p){
    vec3 v=p-eye;float d=dot(v,forwardV);
    return vec4(dot(v,rightV)*lens*res.y/res.x,dot(v,upV)*lens,d*1.002-.16016,d);
}
vec3 getRay(vec2 coord){
    vec2 s=(coord*2.-res)/res.y;
    return normalize(forwardV*lens+rightV*s.x+upV*s.y);
}
float depthAt(vec3 p){return 1.001-.08008/dot(p-eye,forwardV);}
vec3 sunDir(){return normalize(act==0?vec3(.31,.59,1.):act==1?vec3(-.32,.7,.86):vec3(.01,.6,.95));}
vec3 water(vec3 rd){
    float l=max(0.,dot(rd,sunDir()));
    float h=sat(.52+.78*rd.y);
    if(act==1) return mix(vec3(.001,.001,.016),vec3(.002,.024,.106),h*h)+vec3(.003,.057,.21)*pow(l,12.);
    if(act==2) return mix(vec3(.0007,.003,.011),vec3(.002,.046,.098),h*h)+vec3(.008,.26,.35)*pow(l,10.);
    return mix(vec3(.001,.029,.056),vec3(.008,.39,.52),h*h)+vec3(.14,.74,.73)*pow(l,9.);
}
vec3 absorb(float d){
    return exp(-(act==0?vec3(.126,.084,.067):act==1?vec3(.071,.052,.043):vec3(.081,.056,.06))*d);
}
vec3 mist(vec3 c,vec3 p){
    vec3 v=p-eye; float d=length(v);vec3 rd=v/d;vec3 tr=absorb(d);
    vec3 farCol=water(rd);
    return c*tr+farCol*(1.-tr)*smoothstep(0.,act==0?22.:34.,d);
}
float caustic(vec3 p){
    vec2 u=(p.xz+p.y*vec2(.37,.94))*1.24;
    u+=.54*(noise4(u*1.24+t*.38).xy-.5);
    vec3 q=vec3(u*.83,t*.16);
    mat3 m=mat3(-2,-1,2, 3,-2,1, 1,2,2);
    vec3 s=q*m;vec3 a=s*m*.46; vec3 b=a*m*.42;
    float v=min(min(length(.5-fract(s)),length(.5-fract(a))),length(.5-fract(b)));
    return pow(sat(v*1.79),6.);
}
// A medusa's local frame pitches into its stroke. The rim is shared
// between the bell distance field and every attached filament.
float phase(vec4 s){return t*s.z+s.x;}
float pulse(vec4 s){return sin(phase(s))*.78+.22*sin(phase(s)*2.+.72);}
vec3 centerJ(vec4 o,vec4 s){
    float a=phase(s);
    return o.xyz+vec3(.28*sin(a*.63)+.22*t,s.w*t-.089*cos(a),.17*cos(a*.52))*o.w;
}
mat3 frameJ(vec4 s){
    float a=s.y+.109*sin(phase(s)*.55),b=.16+.137*sin(phase(s)*.74);
    return mat3(cos(a),sin(a),0,-sin(a),cos(a),0,0,0,1)*mat3(1,0,0,0,cos(b),sin(b),0,-sin(b),cos(b));
}
float rimJ(float a,vec4 s){return -.065+.042*sin(12.*a+phase(s))+.015*sin(24.*a-1.3)+.025*sin(5.*a+phase(s));}
float radiusJ(float a,vec4 s){return .95-.105*pulse(s)+.031*sin(12.*a+phase(s)*.58)+.012*sin(24.*a);}
