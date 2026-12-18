// A blade, stalk or polyp is grown along each branching skeleton segment.
layout(location=0) in vec4 base;
layout(location=1) in vec4 tip;
layout(location=2) in vec4 pigment;
layout(location=3) in vec4 info;
out vec3 W;
flat out vec4 dye;
out vec3 st;
flat out float species;
uniform int steps;
void main(){
    float u=float(gl_VertexID/2)/float(steps);
    float v=float(2*(gl_VertexID%2)-1);
    float k=info.x; species=k;dye=pigment;
    float seed=info.y, len=distance(base.xyz,tip.xyz);
    vec3 p=mix(base.xyz,tip.xyz,u);
    float a=t*1.23+seed;
    float radius=mix(base.a,tip.a,u);
    float light=0.;
    vec3 off=cross(normalize(tip.xyz-base.xyz),normalize(p-eye));
    off/=max(length(off),.0001);
    if(k<.5){
        p.x+=.046*sin(1.5*p.y+t+sin(p.z))*info.z;
        p.z+=.026*cos(1.4*p.x+t)*info.z;
        radius*=1.+.17*sin(13.*u+seed);
        light=info.w;
    }else if(k<1.5){
        p.xz+=len*u*vec2(.21*sin(4.*u+t*1.68+seed),.14*cos(4.*u+a));
        radius*=1.+.84*smoothstep(.76,.91,u);
        radius*=sqrt(1.-smoothstep(.91,1.,u));
        light=smoothstep(.64,.96,u);
    }else if(k<2.5){
        // Twisted undulating blades
        float phase=p.y*2.23-t*1.22+seed;
        p.xz+=u*len*vec2(.086*sin(phase*.66)+.06*sin(t+p.z),.072*cos(phase*.79));
        radius*=pow(max(.0,sin(PI*u)),.54)*(.71+.26*sin(phase*2.1))+.012;
        off=vec3(cos(phase),.22*sin(phase*.65),sin(phase));
        light=.22+.58*pow(.5+.5*sin(p.y*2.-t*2.+seed),3.);
    }else{
        // Flaring tube sponges with an incandescent lip
        p.x+=.062*len*sin(u*3.2+seed)*u;
        radius*=1.-.16*sin(PI*u)+.21*smoothstep(.8,.95,u);
        if(u>.91){
            p.y-=len*.082*smoothstep(.91,1.,u);
            radius*=1.-smoothstep(.91,1.,u);
        }
        light=smoothstep(.47,.96,u);
    }
    W=p+off*radius*v;
    st=vec3(u,v,light);
    gl_Position=project(W);
}
