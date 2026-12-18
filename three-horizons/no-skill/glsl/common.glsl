uniform sampler2D noiseTex;
uniform float frameTime;
float T;
in vec2 uv;
const float PI=3.14159265;
const mat2 R=mat2(.8,.6,-.6,.8);
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float n2(vec2 p){
    vec2 f=fract(p);
    return textureLod(noiseTex,(floor(p)+f*f*(3.-2.*f)+.5)/1024.,0.).r;
}
float n3(vec3 p){
    vec3 f=fract(p),i=floor(p);
    f=f*f*(3.-2.*f);
    vec2 a=textureLod(noiseTex,(i.xy+vec2(37,239)*i.z+f.xy+.5)/1024.,0.).rg;
    return mix(a.x,a.y,f.z);
}
float fb(vec2 p){
    float s=.5*n2(p);
    p=R*p*2.03; s+=.25*n2(p);
    p=R*p*2.03; s+=.125*n2(p);
    p=R*p*2.03; s+=.0625*n2(p);
    p=R*p*2.03; s+=.03125*n2(p);
    return s;
}
float fb3(vec3 p){
    float s=.5*n3(p);
    p=p.zxy*2.03; s+=.25*n3(p);
    p=p.zxy*2.03; s+=.125*n3(p);
    p=p.zxy*2.03; s+=.0625*n3(p);
    return s;
}
vec3 view(vec2 st,vec3 f,float lens,float roll){
    f=normalize(f);
    vec3 r=normalize(cross(vec3(0,1,0),f));
    vec3 u=cross(f,r);
    return normalize(f*lens+r*(st.x-roll*st.y)+u*(st.y+roll*st.x));
}
float smin(float a,float b,float k){
    float h=max(0.,k-abs(a-b))/k;
    return min(a,b)-h*h*k*.25;
}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
