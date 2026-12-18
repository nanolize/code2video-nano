in vec2 uv;
out vec4 color;
uniform sampler2D a,b,letters;
uniform float time,blend;
vec3 aces(vec3 v){
    return clamp((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0.,1.);
}
vec3 grade(sampler2D im,vec2 p){
    vec3 hdr=textureLod(im,p,0.).rgb;
    vec3 halo=vec3(0.);
    for(int i=3;i<=6;i++) halo+=max(textureLod(im,p,float(i)).rgb-.58,0.);
    hdr+=halo*.034;
    hdr*=1.-.24*dot(p-.5,p-.5)*2.;
    return pow(aces(hdr),vec3(.46));
}
void main(){
    vec2 p=vec2(uv.x,1.-uv.y);
    vec3 c=grade(a,p);
    if(blend>0.) c=mix(c,grade(b,p),smoothstep(0.,1.,blend));
    float index=floor(time*.25),t=mod(time,4.);
    float fade=smoothstep(.14,.62,t)*(1.-smoothstep(2.85,3.46,t));
    vec2 xy=gl_FragCoord.xy-vec2(70.,550.);
    vec2 q=(xy+vec2(0.,128.*index))/vec2(640.,384.);
    if(fade>0.){
        c*=1.-.53*exp(-dot((xy-vec2(150,67))/vec2(355,136),(xy-vec2(150,67))/vec2(355,136)))*fade;
        if(xy.x>=0. && xy.x<640. && xy.y>=0. && xy.y<128.){
            float mask=abs(textureLod(letters,q,3.).r);
            float shadow=abs(textureLod(letters,q-vec2(1./640.,1./384.),3.).r);
            vec3 accent=mix(vec3(1.,.81,.51),vec3(.66,.93,1.),index*.5);
            if(xy.x>2. && xy.x<47. && abs(xy.y-30.5)<.51) mask=1.;
            c*=1.-.42*shadow*fade;
            c=mix(c,xy.y<42.?accent:vec3(1.,.982,.945),fade*mask);
        }
    }
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy+floor(time*24.)*23.,vec2(.06711056,.00583715))));
    c+=(grain-.5)*.012;
    color=vec4(c*(1.-smoothstep(11.4,287./24.,time)),1.);
}
