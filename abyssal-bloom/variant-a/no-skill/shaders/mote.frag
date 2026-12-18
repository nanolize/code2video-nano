in vec4 pigment;
out vec4 color;
void main(){
    vec2 p=2.*gl_PointCoord-1.;
    float r=dot(p,p);
    float a=mix(exp(-r*5.)+.16*exp(-r*2.),.33*(1.-smoothstep(.62,.93,r)),pigment.a);
    color=vec4(pigment.rgb*a,0.);
}
