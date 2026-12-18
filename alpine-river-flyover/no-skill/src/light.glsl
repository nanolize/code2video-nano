out vec2 sunAO;
float elev(vec2 p,float lod){return textureLod(surface,uv(p),lod).x;}
void main(){
    vec2 p=at(gl_FragCoord.xy);
    float h=max(0.,elev(p,0.));
    float obsc=-2.;
    vec2 v=normalize(sun.xz);
    float slope=sun.y/length(sun.xz);
    float t=2.;
    for(int i=0;i<88;i++){
        float level=max(0.,log2(t/grid)-4.15);
        float z=elev(p+v*t,level);
        obsc=max(obsc,(z-h-1.05-t*slope)/(t+9.));
        t=t*1.086+1.3;
    }
    float cavity=0.;
    for(int i=1;i<=9;i++){
        float s=grid*exp2(float(i));
        float rise=(elev(p,float(i))-h)/s;
        cavity+=clamp(rise,-.22,.47)*.49;
    }
    sunAO=vec2(1.-ss(-.028,.032,obsc),clamp(1.-cavity,.12,1.34));
}
