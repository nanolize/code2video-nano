uniform sampler2D terrain;
const vec3 sun=vec3(-.936,.316,-.149);
float mountain(vec2 p){
    return textureLod(terrain,(p+vec2(32,8))*(1./64.),0.).r;
}
float rock(vec2 p){
    float h=mountain(p);
    return h+.047*(fb3(vec3(p*48.,h*15.))-.5);
}
vec3 norm(vec2 p,float d){
    vec2 h=vec2(d,0.);
    return normalize(vec3(rock(p-h.xy)-rock(p+h.xy),2.*d,rock(p-h.yx)-rock(p+h.yx)));
}
float light(vec3 p){
    float t=.028,s=1.;
    for(int i=0;i<60;i++){
        vec3 q=p+t*sun;
        float h=q.y-mountain(q.xz);
        s=min(s,14.*h/t);
        if(h<0. || t>18. || q.y>14.)break;
        t+=max(.016+t*.023,h*.38);
    }
    return sat(s);
}
vec3 sky(vec3 rd){
    float h=max(rd.y,0.);
    float glare=pow(sat(dot(rd,sun)),4.);
    vec3 c=mix(vec3(.71,1.02,1.28),vec3(.023,.095,.28),1.-exp(-8.*h));
    vec2 p=rd.xz/(h+.045)*vec2(1.65,3.1)+vec2(.086*T,0.);
    float f=fb(p+fb(p*1.1)*1.7);
    f+=.29*(fb(p*5.+1.51*f)-.42);
    c=mix(c,vec3(.89,1.04,1.22)+glare,smoothstep(.46,.77,f)*.83);
    return c+vec3(1.4,1.,.6)*glare;
}
vec3 air(vec3 c,vec3 ro,vec3 rd,float t,float seed){
    float glow=sat(.32-rd.x);
    vec3 fog=mix(vec3(.36,.61,1.01),vec3(1.18,1.04,.86),glow);
    float depth=0.,lightness=0.;
    float ds=min(t,36.)/46.;
    for(int i=0;i<46;i++){
        vec3 p=ro+rd*((float(i)+seed)*ds);
        float v=abs(p.y-4.98);
        if(v<3.6){
            vec3 q=p*vec3(.43,.84,.43)+vec3(.16*T,-.03*T,.02*T);
            float density=smoothstep(.40,.708,fb3(q)-v*.111);
            depth+=density*ds;
            lightness+=density*ds*smoothstep(3.5,6.6,p.y);
        }
    }
    float k=exp(-depth*.35);
    c=mix(fog*(.54+.53*lightness/(depth+.001)),c,k);
    return mix(fog,c,exp(-max(0.,t-3.)*.008-max(0.,t-21.)*.054));
}
vec3 scene(vec2 st){
    vec3 ro=vec3(-5.7+1.77*T,7.34+.48*T,-4.9+1.63*T);
    vec3 rd=view(st,vec3(.25-.084*T,-.069+.009*T,1.),1.14,.043-.021*T);
    float t=.15,h=0.;
    float seed=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    bool hit=false;
    for(int i=0;i<236;i++){
        vec3 p=ro+t*rd;
        if(p.y>17. || abs(p.x)>31.9 || p.z>55.8)break;
        h=p.y-mountain(p.xz);
        if(h<.001){
            hit=true;
            break;
        }
        t+=max(.003+t*.00064,h*.245);
    }
    vec3 c;
    if(!hit){
        c=sky(rd);
        t=47.;
    }else{
        vec3 p=ro+rd*t;
        vec3 n=norm(p.xz,.006+t*.00044);
        vec3 macro=norm(p.xz,.092);
        float nl=sat(dot(n,sun));
        float occlusion=0.;
        for(int i=0;i<7;i++){
            float a=float(i)*2.4;
            vec2 x=vec2(cos(a),sin(a))*.32;
            occlusion+=sat((mountain(p.xz+x)-p.y)*1.7);
        }
        float ao=1.-.095*occlusion;
        float sh=light(p+vec3(0,.042,0));
        float vein=fb3(p*vec3(6.,18.,6.));
        float fleck=fb3(p*39.);
        float ice=.52*n.y+.39*macro.y+.23*(vein-.48)+.19*(fleck-.43)+.032*(p.y-6.);
        float snow=smoothstep(.49,.58,ice);
        vec3 al=mix(vec3(.089,.095,.118)*(.45+vein+.33*fleck),vec3(.805,.89,1.),snow);
        vec3 warm=vec3(2.52,1.51,.68)*sh*(nl+.05*snow);
        vec3 bounce=vec3(.106,.213,.414)*(.36+.64*n.y)*ao;
        c=al*(bounce+warm)+vec3(.012,.023,.044)*ao;
        c+=vec3(.54,.72,1.)*snow*pow(sat(dot(normalize(sun-rd),n)),32.)*sh;
        c=air(c,ro,rd,t,seed);
    }
    return c*.79;
}
