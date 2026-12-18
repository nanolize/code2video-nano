out vec4 color;
void main(){
    vec3 v=getRay(gl_FragCoord.xy);
    vec3 c=water(v);
    float light=max(0.,dot(v,sunDir()));
    if(v.y>.045 && act!=1){
        vec2 p=eye.xz+v.xz*((act==0?8.2:16.)-eye.y)/v.y;
        p*=vec2(1.,1.3);
        vec2 u=p*.96+vec2(t*.36,t*.13);
        vec2 warp=noise4(u*.83).xy+noise4(u*1.93-t*.4).zw*.44;
        vec2 q=u+warp*.95;
        float wave=.56*n2(q*2.)+.27*n2(q*4.3-t*.38)+.17*n2(q*10.7);
        float glints=smoothstep(.53,.8,wave);
        float sh=smoothstep(.1,.53,v.y)*(act==2?.155:.73);
        c*=1.+sh*(wave-.53)*1.32;
        c+=sh*glints*vec3(.86,1.,.92)*(.05+pow(light,11.)*2.)*(act==0?1.:act==1?.054:.38);
        c+=vec3(1,.94,.75)*pow(light,74.)*(1.+glints*3.)*(act==0?3.2:act==1?.015:.68);
    }
    // Fine particulate scattering in the distant water
    vec2 p=(v.xy+eye.xy*.009)*4.;
    c*=.72+.38*n2(p)+.13*n2(p*3.1);
    color=vec4(c,1.);
    gl_FragDepth=.99999;
    if(act!=1 && v.y<-.008){
        float d=(-2.6-eye.y)/v.y;
        if(d<72.){
            vec3 w=eye+v*d;
            float f=fb(w*.74);
            vec3 sand=act==0?vec3(.23,.44,.41)*(.32+f+caustic(w)*2.):vec3(.003,.012,.024)*f;
            c=mix(mist(sand,w),c,smoothstep(16.,42.,d));
            color=vec4(c,1.);
            gl_FragDepth=depthAt(w);
        }
    }
}
