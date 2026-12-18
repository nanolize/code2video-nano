out vec4 pigment;
void main(){
    float i=float(gl_VertexID+17);
    vec4 r=texelFetch(noiseTex,ivec2(gl_VertexID%512,gl_VertexID/512),0);
    vec4 s=texelFetch(noiseTex,ivec2(gl_VertexID%512,gl_VertexID/512+130),0);
    vec3 p=(r.xyz-.5)*vec3(37,22,39)+vec3(0,3,act==2?-2.:6.);
    p+=vec3(t*.143+.155*cos(t*1.65+i*.4+p.y),t*(s.y-.38)*.34+.084*sin(t+i*1.7),.16*t);
    float d=length(p-eye);
    float size=1.1+2.5*pow(s.x,3.)+10./max(d,1.);
    float defocus=1.-smoothstep(.65,5.,d);
    size+=defocus*11.;
    float flash=.52+.48*sin(t*(.94+3.*s.z)+i);
    vec3 hue=mix(vec3(.28,.83,1.),vec3(1.,.8,.39),smoothstep(.68,.95,s.w));
    float alpha=(.14+flash*flash*1.8)*(.23+pow(s.x,3.))*exp(-d*.089)*(.96-defocus*.78);
    pigment=vec4(hue*alpha*(act==1?1.72:1.63),defocus);
    gl_Position=project(p);
    gl_PointSize=size*res.y/720.;
}
