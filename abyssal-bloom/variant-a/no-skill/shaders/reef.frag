flat in vec4 O,S,C;
out vec4 color;
float field(vec3 p){
    if(O.w>.5){
        float r=length(p);
        if(O.w>1.5) {
            float edge=n3(p*4.+S.w);
            return length(vec3(p.x,p.y+.52-.86*r*r*.65+.29*edge,p.z))- .92-.14*edge;
        }
        return r-.92-.16*n3(p*3.+S.w)-.036*n3(p*12.);
    }
    vec3 q=p+S.w;
    float ledges=sin(15.*p.y+3.*n3(q*2.3));
    float r=length(p.xz)+.11*p.y-.83+.055*ledges;
    float d1=r+.36*(n3(q*2.8)-.5)+.14*(n3(q*7.5)-.5);
    float d2=abs(p.y)-.913+.10*(n3(q*4.)-.5);
    vec2 d=vec2(d1,d2)+.135;
    return min(max(d.x,d.y),0.)+length(max(d,0.))-.135+(n3(q*18.)-.5)*.034;
}
vec3 normalAt(vec3 p,float e){
    vec2 k=vec2(1,-1)*e;
    return normalize((k.xyy*field(p+k.xyy)+k.yyx*field(p+k.yyx)+
        k.yxy*field(p+k.yxy)+k.xxx*field(p+k.xxx))/S.xyz);
}
void main(){
    vec3 rd=getRay(gl_FragCoord.xy), ro=(eye-O.xyz)/S.xyz;
    vec3 dir=rd/S.xyz;
    float speed=length(dir); dir/=speed;
    vec3 a=(-vec3(1.36)-ro)/dir,b=(vec3(1.36)-ro)/dir;
    vec3 mn=min(a,b),mx=max(a,b);
    float d=max(.0,max(mn.x,max(mn.y,mn.z))),end=min(mx.x,min(mx.y,mx.z));
    if(d>=end)discard;
    vec3 p;
    float eps=.0016+.00026*d;
    for(int i=0;i<72;i++){
        p=ro+dir*d;
        float dist=field(p);
        if(dist<eps)break;
        d+=dist*.63;
        if(d>end || i==71)discard;
    }
    vec3 w=p*S.xyz+O.xyz;
    gl_FragDepth=depthAt(w);
    vec3 N=normalAt(p,.005);
    vec3 q=w*2.45+S.w;
    float patches=fb(q), grains=n3(q*26.);
    float porous=fb(q*8.);
    float ao=sat(.51+field(p+.14*N)*3.);
    vec3 L=sunDir();
    float shade=sat(.25+field(p+L*.18)*5.);
    float diffuse=sat(dot(N,L)*.73+.32);
    float back=pow(1.-sat(dot(N,-rd)),3.);
    vec3 albedo=C.rgb;
    float emissive=0.;
    if(O.w<.5){
        albedo*=.22+patches*1.29;
        albedo=mix(albedo,act==0?vec3(.41,.18,.125):vec3(.014,.05,.09),
                    smoothstep(.5,.69,patches)*.8);
        albedo=mix(albedo,vec3(.14,.38,.24),max(N.y,0.)*.65);
        float pits=smoothstep(.43,.67,porous);
        albedo*=.08+1.47*pits;
        if(act==2)emissive=3.*smoothstep(.69,.79,grains)*smoothstep(.50,.68,patches)*(.55+.44*sin(w.z+t*2.+w.x));
    }else if(O.w<1.5){
        // Raised, meandering polyp valleys on brain corals
        vec3 g=w*6.3+p*1.8;
        float folds=n3(g+.62*vec3(n3(g*1.45),n3(g*1.5+28.),n3(g*1.6+46.)));
        float ridge=abs(folds-.5);
        albedo*=(.24+.76*smoothstep(.036,.14,ridge))*(.65+.52*sin(ridge*17.));
        emissive=.45*(1.-smoothstep(.012,.065,ridge));
    }else{
        float ring=sin(111.*length(p.xz)+patches*13.);
        albedo*=.68+.18*ring;
        emissive=.7*smoothstep(.84,.99,length(p.xz))+.08;
    }
    float ca=caustic(w);
    vec3 glow=act==0?C.rgb:vec3(.025,1.,.73);
    vec3 c=albedo*(.5+.87*grains)*ao*(vec3(.12,.25,.31)*(.73+.4*N.y)+
                vec3(1.15,1.21,1.)*shade*diffuse*(.69+ca*2.9));
    c+=back*vec3(.025,.087,.087)*max(N.y+.4,0.);
    if(act==2)c*=.087;
    c+=glow*emissive*(act==2?1.5:.47);
    color=vec4(mist(c,w),1.);
}
