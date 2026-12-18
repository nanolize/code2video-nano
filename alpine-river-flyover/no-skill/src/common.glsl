const float PI = 3.14159265359;
const float FAR = 15360.;
const float span = 24576.;
uniform int scene;
uniform float grid;
uniform vec3 sun;
uniform sampler2D randtex;
uniform sampler3D noisevol;
uniform sampler2D ground;
uniform sampler2D surface;
uniform sampler2D lightmap;
uniform sampler2D bounds;
#define sat(x) clamp(x,0.,1.)
#define ss(a,b,x) smoothstep(a,b,x)
float sq(float x){return x*x;}
vec2 uv(vec2 p){return p/span+.5;}
vec2 at(vec2 frag){return frag*grid-.5*span;}
vec2 rot(vec2 p){return vec2(.8*p.x-.6*p.y,.6*p.x+.8*p.y);}
vec2 perp(vec2 p){return vec2(-p.y,p.x);}
uvec3 mixbits(uvec3 a){
    a=a*1664525u+1013904223u;
    a.x+=a.y*a.z; a.y+=a.z*a.x; a.z+=a.x*a.y;
    a^=a>>16u;
    a.x+=a.y*a.z; a.y+=a.z*a.x; a.z+=a.x*a.y;
    return a;
}
vec3 hash(vec2 p){return vec3(mixbits(uvec3(ivec2(p),417u)))*(1./4294967296.);}
float rn(vec2 p){return texelFetch(randtex,ivec2(p)&1023,0).r;}
float noise(vec2 p){
    vec2 f=fract(p);
    return textureLod(randtex,(floor(p)+f*f*(3.-2.*f)+.5)/1024.,0.).r;
}
float ns(vec2 p){return 2.*noise(p)-1.;}
float n3(vec3 p){return textureLod(noisevol,p/128.,0.).r;}
float fbm(vec2 p){
    return ns(p)*.51 + ns(rot(p)*2.08)*.273 + ns(rot(rot(p))*4.23)*.14 + ns(8.61*p)*.071;
}
vec2 warp(vec2 p){return vec2(fbm(p),fbm(p+34.2));}
float lane(float z){
    if(scene==0)return 300.*sin(z*.0011)+.12*z;
    if(scene==1)return 470.*sin(z*.0014+.3)-.055*z;
    if(scene==2)return 1030.*sin(.00096*z+.5)+270.*sin(.0023*z);
    if(scene==4)return 640.*sin(z*.0012);
    return -400.*sin(z*.00075)-.085*z;
}
float stone(vec2 p){return textureLod(ground,uv(p),0.).r;}
float stand(vec2 pos){
    float alt=stone(pos);
    float line=(scene==5||scene==0?305.:scene==3?100.:461.)+102.*fbm(pos/106.);
    float slope=length(vec2(stone(pos+vec2(6,0)),stone(pos+vec2(0,6)))-alt)/6.;
    float f=ss(0.,7.,alt)*(1.-ss(line-103.,line,alt))*(1.-ss(.53,1.08,slope));
    return f*ss(-.48,.1,fbm(pos/156.)+.34*ns(pos/26.));
}

float detail(vec2 p){
    return scene==1?1.-ss(1380.,2080.,length(p-vec2(245.,-3882.))):0.;
}
