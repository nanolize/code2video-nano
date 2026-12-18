// Generate a fixed, full-resolution relief map in world space. The main
// aretes are explicit, with erosion-like correlated detail along their slopes.
out float height;
float ridge(vec2 p,vec2 a,vec2 b,float ha,float hb,float slope){
    vec2 v=b-a;
    float h=sat(dot(p-a,v)/dot(v,v));
    return mix(ha,hb,h)-slope*length(p-a-h*v);
}
void main(){
    vec2 p=uv*64.-vec2(32,8);
    vec2 q=p+.88*(vec2(fb(p*.66),fb(p*.54+86.))-.5);
    vec2 top=vec2(2.,16.6);
    float h=12.55-length((q-top)*vec2(1.16,1.1));
    h=max(h,ridge(q,top,vec2(-5.,15.),12.3,6.7,1.85));
    h=max(h,ridge(q,top,vec2(9.,18.),11.9,7.,1.56));
    h=max(h,ridge(q,top,vec2(3.7,8.),12.,2.,1.33));
    h=max(h,ridge(q,vec2(6.,16.),vec2(8.,12.),9.65,5.6,1.54));
    h=max(h,ridge(q,vec2(-2.1,16.),vec2(-6.,11.),8.9,3.2,1.37));
    h=max(h,ridge(q,vec2(-8.,5.),vec2(1.,4.),8.4,1.8,1.36));
    h=max(h,ridge(q,vec2(11.,4.),vec2(5.,9.),9.,3.4,1.24));
    h=max(h,ridge(q,vec2(-13.,21.),vec2(-8.,19.),10.6,8.9,1.37));
    h=max(h,ridge(q,vec2(15.,23.),vec2(21.,19.),10.,8.4,1.42));
    float relief=0.,amp=1.,weight=1.;
    vec2 v=p*.38;
    for(int i=0;i<9;i++){
        float r=1.-abs(n2(v)*2.-1.);
        relief+=(r*r-.36)*amp*weight;
        weight=clamp(r*1.63,.43,1.);
        v=R*v*2.09+vec2(12.3,7.6);
        amp*=.49;
    }
    float back=3.+5.3*(1.-abs(n2(q*.205)*2.-1.))+4.2*fb(p*.56);
    h=max(h,mix(.45+fb(q*.6)*3.,back,smoothstep(20.,31.,p.y)));
    height=h+.93*relief;
}
