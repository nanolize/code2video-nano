uniform sampler2D source,depthMap;
in vec2 uv;
out vec4 color;
// Integrate sun shafts in the water column up to the first opaque hit.
// The coordinates transverse to the sun sample a drifting wave lens.
vec3 shafts(vec3 v,float end) {
    vec3 L=sunDir();
    float height=act==0?8.2:17.;
    vec2 tilt=L.xz/L.y;
    vec2 startX=eye.xz+(height-eye.y)*tilt;
    vec2 slope=v.xz-v.y*tilt;
    float stop=min(end,min((height-eye.y)/max(.01,v.y),31.));
    float haze=0.;
    float jitter=h2(gl_FragCoord.xy);
    vec2 drift=vec2(.143,-.084)*t;
    vec2 k=vec2(.93,-.36);
    for(int j=0;j<88;j++){
        float d=stop*(float(j)+jitter)/88.;
        vec2 p=(startX+d*slope)*.78;
        float field=dot(p,k);
        float w=n2(p*.74+drift);
        float x=field+.34*w;
        float b=n2(vec2(x*2.2+.15*t,.18*p.y+.13*t));
        float streak=n2(vec2(8.7*x-.34*t,.46*p.y+.15*t));
        float flux=pow(b,4.)*(.32+.85*streak)+.45*pow(streak,7.);
        float y=eye.y+d*v.y;
        haze+=flux*exp(-.086*d+(.19*y-1.2)*(act==0?1.:.58));
    }
    float sc=haze*stop/88.;
    float l=max(.0,dot(v,L));
    float phase=.06+pow(l,4.)+.66*pow(l,19.);
    vec3 beam=act==0?vec3(.49,1.,.83):act==1?vec3(.072,.23,.6):vec3(.14,.83,.75);
    return beam*sc*phase*(act==0?.63:act==1?.095:.082);
}
void main(){
    vec3 rd=getRay(gl_FragCoord.xy);
    float d=.08008/(1.001-texture(depthMap,uv).r)/dot(rd,forwardV);
    vec3 c=texture(source,uv).rgb;
    // Expose for the shaft of light in the center of the canyon
    if(act==0){
        vec3 world=eye+rd*min(d,28.);
        float pool=smoothstep(.1,.84,n2(world.xz*.68+world.y*.32+t*.12));
        float h=smoothstep(-1.,5.,world.y);
        float att=mix(.27+.86*h*pool,1.,smoothstep(8.,27.,d));
        c*=mix(vec3(.52,.62,.78),vec3(1.),att)*att;
        c+=vec3(.001,.03,.05)*smoothstep(1.,11.,d);
    }
    c+=shafts(rd,d);
    color=vec4(c/3.,1.);
}
