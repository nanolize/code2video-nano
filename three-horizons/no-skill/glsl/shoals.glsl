// Luminous surf on a basalt coast.
const vec3 moon=vec3(.228,.302,.92565);
const vec3 aqua=vec3(.009,1.12,1.58);
float needle(vec3 p,vec2 center,float h,float r,float lean){
    vec2 v=p.xz-center;
    float y=max(0.,p.y);
    v.x+=lean*y;
    v.y*=.85;
    float side=max(abs(v.x)*.89+abs(v.y)*.41,abs(v.y)*.94+abs(v.x)*.32);
    float cut=side-r*(1.-.69*y/h)-.55*exp(-y*1.36);
    return max(cut,.71*(p.y-h)+.52*v.x);
}
float shoal(vec3 p){
    float d=needle(p,vec2(-4.7,14.),7.85,2.27,-.074);
    d=min(d,needle(p,vec2(-2.6,13.6),6.3,.94,.052));
    d=min(d,needle(p,vec2(-6.7,14.8),4.85,1.22,-.015));
    d=min(d,needle(p,vec2(-8.2,17.5),5.9,1.13,-.04));
    d=min(d,needle(p,vec2(-3.5,10.),2.1,1.,.08));
    d=min(d,needle(p,vec2(-1.75,17.),3.45,.83,-.05));
    d=min(d,needle(p,vec2(8.3,16.),6.7,1.57,-.108));
    d=min(d,needle(p,vec2(6.53,15.),4.6,.71,-.035));
    d=min(d,needle(p,vec2(10.,14.75),3.45,1.55,.128));
    d=min(d,needle(p,vec2(12.6,17.7),4.35,1.02,-.065));
    d=min(d,needle(p,vec2(3.6,8.2),1.13,.76,-.05));
    d=min(d,needle(p,vec2(5.3,8.9),2.3,.83,-.24));
    d=min(d,needle(p,vec2(-2.55,5.2),.89,.48,.08));
    d=min(d,needle(p,vec2(1.6,25.),2.58,.65,.019));
    d=min(d,needle(p,vec2(-1.44,29.),5.37,1.34,-.089));
    d=min(d,needle(p,vec2(11.,33.),4.45,1.25,-.087));
    return d;
}
float basalt(vec3 p){
    float d=shoal(p);
    if(d<.86){
        vec3 q=p;
        q.x+=.057*p.y;
        d+=.441*(n3(p*vec3(1.35,.9,1.35))-.5)
           +.178*(n3(q*vec3(5.,.55,5.))-.5)+.052*(n3(p*8.)-.5);
    }
    return d;
}
float etched(vec3 p){
    return basalt(p)+.036*n3(p*vec3(21.,4.,21.))+.018*n3(p*39.);
}
vec3 normal(vec3 p,float e){
    vec2 h=vec2(e,0);
    return normalize(vec3(etched(p+h.xyy)-etched(p-h.xyy),etched(p+h.yxy)-etched(p-h.yxy),etched(p+h.yyx)-etched(p-h.yyx)));
}
// Lateral advection by the larger waves sharpens crests and widens troughs.
float swell(vec2 p,int count){
    float amp=.115, freq=1.51, speed=1.52, total=0.;
    vec2 dir=vec2(.37,.929);
    for(int i=0;i<11;i++){
        if(i==count)break;
        float phase=dot(dir,p)*freq+T*speed+float(i)*5.3;
        float wave=exp(sin(phase)-1.);
        total+=(wave-.46)*amp;
        p-=dir*wave*cos(phase)*amp*.85;
        dir=mat2(-.737,.676,-.676,-.737)*dir;
        freq*=1.71;
        speed*=1.265;
        amp*=.564;
    }
    return total;
}
vec3 waveNormal(vec2 p,float t){
    float e=.003+t*.00048;
    vec2 h=vec2(e,0.);
    return normalize(vec3(swell(p-h.xy,11)-swell(p+h.xy,11),2.*e,swell(p-h.yx,11)-swell(p+h.yx,11)));
}
vec3 evening(vec3 rd){
    float h=max(0.,rd.y);
    vec3 c=mix(vec3(.32,.139,.205),vec3(.048,.073,.181),1.-exp(-h*12.));
    c=mix(c,vec3(.002,.006,.037),smoothstep(.045,.55,h));
    float a=length(rd-moon);
    return c+vec3(.36,.65,1.)*(.004/(a+.005)+.095*exp(-a*5.)+.52*exp(-a*29.));
}
vec3 sky(vec3 rd){
    vec3 c=evening(rd);
    float a=length(rd-moon);
    vec2 coords=rd.xy/rd.z;
    vec2 s=coords*331.;
    vec2 id=floor(s);
    vec2 rand=textureLod(noiseTex,(id+.5)/1024.,0.).rg;
    float r=length(fract(s)-.15-rand*.7);
    float stars=exp(-r*r*56.)*pow(n2(id+vec2(3.,8.)),120.)*1.7;
    c+=stars*smoothstep(.08,.47,rd.y)*vec3(.85,.94,1.);
    if(a<.073){
        vec2 pt=vec2(dot(rd-moon,normalize(cross(vec3(0,1,0),moon))),dot(rd-moon,normalize(cross(moon,vec3(1,0,0)))))/.072;
        vec3 sphere=vec3(pt,sqrt(sat(1.-dot(pt,pt))));
        float spots=fb3(sphere*3.5+vec3(5.4,1.2,0.));
        float maria=smoothstep(.33,.58,spots);
        vec3 disc=vec3(1.11,1.39,1.63)*(.66+1.62*maria)*(.74+.36*sphere.z-.22*pt.x);
        c=mix(c,disc,1.-smoothstep(.071,.073,a));
    }
    vec2 q=rd.xz*vec2(1.5,4.)/max(.012,rd.y+.07)+vec2(.038*T,0.);
    float cloud=fb(q+2.*fb(q*.62));
    vec3 vap=mix(vec3(.045,.042,.107),vec3(.201,.128,.167),exp(-8.*max(0.,rd.y)));
    vap+=vec3(.41,.56,.86)*exp(-a*6.)*(1.2-cloud);
    c=mix(c,vap,smoothstep(.465,.74,cloud)*.84);
    for(int i=0;i<3;i++){
        float f=float(i);
        float h=(.18+.72*fb(vec2(coords.x*14.+f*37.,f*11.)))*(1.-.22*f);
        h*=.145*(1.-.72*exp(-sq((coords.x-.24)*5.)));
        if(rd.y<h)c=mix(vec3(.023,.029,.068),evening(rd),.45-.16*f+.24*exp(-24.*max(.0,rd.y+.025)));
    }
    return c;
}
float reflectedRock(vec3 p,vec3 d){
    float t=.15;
    for(int i=0;i<30;i++){
        vec3 q=p+t*d;
        float h=shoal(q);
        if(h<.075) return .045;
        if(t>36. || q.y>10.)break;
        t+=max(.075,h*.82);
    }
    return 1.;
}
vec3 ocean(vec3 p,vec3 rd,float t){
    vec3 n=waveNormal(p.xz,t);
    vec3 r=reflect(rd,n);
    float a=length(r-moon);
    float fr=.047+.953*pow(1.-sat(dot(n,-rd)),4.);
    float occ=reflectedRock(p+vec3(0,.09,0),r);
    vec3 c=mix(vec3(.002,.021,.04),evening(r)*occ,fr*.76);
    c+=vec3(.62,.845,1.)*occ*(.73*exp(-a*14.)+3.3*(1.-smoothstep(.044,.096,a)))*(.12+.88*fr);
    c+=vec3(.001,.025,.041)*sat(4.4*p.y+.32);
    float d=max(.0,basalt(vec3(p.x,0,p.z)));
    vec2 q=p.xz+vec2(0.,T*.16)+n.xz*.23;
    float ripple=fb(q*3.8+fb(q*2.2+T*.27));
    float lace=fb(q*18.+3.*ripple);
    float surf=exp(-d*1.62);
    float pulse=.68+.32*sin(d*10.+p.z*1.63+T*3.3+4.*ripple);
    float froth=smoothstep(.515,.72,ripple+.8*(lace-.464)-.085*d+.105*pulse);
    float glow=surf*(.14+4.15*froth*pulse)+.61*exp(-sq(d-.78)*4.)*froth;
    glow+=smoothstep(.081,.147,p.y)*smoothstep(.44,.66,lace)*.45;
    c+=aqua*glow;
    return c;
}
vec3 scene(vec2 st){
    vec3 ro=vec3(-.78+.355*T,1.23+.082*sin(1.86*T),-3.85+1.57*T);
    vec3 rd=view(st,vec3(.042-.021*T,.044+.008*T,1.),.961,.005*sin(T));
    float t=.2;
    int hit=0;
    for(int i=0;i<160;i++){
        vec3 p=ro+t*rd;
        if(p.y>11. || t>62.)break;
        float d=basalt(p);
        if(d<.00044*t){hit=1;break;}
        if(p.y<.2){
            float h=p.y-swell(p.xz,7);
            if(h<.00016*t){hit=2;break;}
            d=min(d,h/(.46-rd.y));
        } else if(rd.y<0.) d=min(d,(p.y-.17)/-rd.y);
        t+=max(.0024,d*.77);
    }
    vec3 p=ro+t*rd;
    vec3 c;
    if(hit==1){
        vec3 n=normal(p,.003+.00055*t);
        float rim=sat(dot(n,moon));
        float ao=sat(basalt(p+.52*n)*1.92);
        float variation=.44+fb3(p*vec3(11.,3.,11.));
        c=vec3(.011,.018,.034)*(.22+.78*ao)*variation*(.73+.52*n.y);
        c+=vec3(.067,.108,.169)*sq(rim)*ao;
        c+=vec3(.51,.73,1.)*pow(sat(dot(reflect(rd,n),moon)),23.)*rim;
        c+=aqua*exp(-max(0.,p.y)*4.25)*(.11+.18*sat(-n.y))*ao;
    } else if(hit==2)c=ocean(p,rd,t);
    else c=sky(rd);
    if(hit>0) {
        float haze=1.-exp(-max(0.,t-5.)*(.007+.009*exp(-max(0.,p.y)*1.6)));
        c=mix(c,evening(rd)*.71,haze);
    }
    return c;
}
