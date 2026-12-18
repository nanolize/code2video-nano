// Sandstone bridge, fluted abutments and distant buttes.
const vec3 sun=vec3(.111,.151,.98228);
float bluff(vec3 p,vec3 c,vec2 r){
    vec2 v=abs(p.xz-c.xz)/r;
    float d=pow(dot(v*v,v*v),.25)-1.;
    return smax(d*min(r.x,r.y)+.103*(p.y-c.y)-2.3*exp(-.68*max(p.y,0.)),p.y-c.y,.48);
}
float form(vec3 p){
    vec3 a=p-vec3(-2.,0.,15.);
    a.z+=a.x*.13;
    float h=8.18+.033*a.x*a.x+.35*sin(1.4*a.x);
    float b=smax(abs(a.z)-1.26-.021*a.x*a.x,p.y-h,.49);
    float hole=(length(vec2(a.x*.875,(p.y+.65)*.80))-6.20);
    b=smax(b,-hole,.42);
    b=max(b,abs(a.x)-8.);
    b=smin(b,bluff(p,vec3(-9.7,10.75,16.),vec2(2.2,3.4)),.83);
    b=smin(b,bluff(p,vec3(5.65,9.85,14.),vec2(1.38,2.)),.88);
    b=min(b,bluff(p,vec3(9.1,13.25,16.),vec2(2.96,3.8)));
    b=min(b,bluff(p,vec3(-12.6,13.2,9.5),vec2(3.4,3.2)));
    b=min(b,bluff(p,vec3(-8.8,8.1,4.),vec2(2.35,2.9)));
    b=min(b,bluff(p,vec3(10.,9.4,4.8),vec2(3.3,3.25)));
    b=min(b,bluff(p,vec3(14.,8.3,23.),vec2(5.,7.5)));
    b=min(b,bluff(p,vec3(-14.,10.,28.),vec2(8.,5.)));
    b=min(b,bluff(p,vec3(-4.75,8.45,39.),vec2(3.15,4.)));
    b=min(b,bluff(p,vec3(-.7,7.3,38.),vec2(.64,1.45)));
    b=min(b,bluff(p,vec3(11.,8.2,40.),vec2(2.45,3.)));
    b=min(b,bluff(p,vec3(6.8,4.,31.),vec2(1.,1.5)));
    b=min(b,bluff(p,vec3(3.5,6.5,64.),vec2(4.5,5.)));
    return b;
}
float strata(vec3 p){return p.y+.105*sin(p.x*.9+p.z*.4)+.15*n3(p*.67)+.025*n3(p*4.);}
float bank(vec2 p){return abs(p.x-1.5*sin(p.y*.36+.1)-.45*sin(p.y*.92))-.83;}
float sand(vec2 p){
    return -.042+min(1.,bank(p)*.18)+.29*(fb(p*.85)-.43)+.074*n2(p*8.);
}
float map(vec3 p){
    float b=form(p);
    if(b<1.35){
        float y=strata(p);
        b+=.50*(n3(p*vec3(1.35,.31,1.35))-.5)+.16*(n3(p*vec3(4.,.75,4.))-.5);
        b+=.24*(n2(vec2(y*1.85,32.1))-.5)+.155*(n3(p*2.3)-.5);
        b+=.071*(n3(vec3(p.xz*3.,y*16.))-.5);
    }
    return smin(b,p.y<2.?p.y-sand(p.xz):p.y-1.,1.15);
}
float detail(vec3 p){
    return map(p)+.026*n3(p*vec3(16.,34.,16.))+.013*n3(p*42.)+.012*n2(vec2(strata(p)*57.,.4));
}
vec3 normal(vec3 p,float e){
    vec2 h=vec2(e,0);
    return normalize(vec3(detail(p+h.xyy)-detail(p-h.xyy),detail(p+h.yxy)-detail(p-h.yxy),detail(p+h.yyx)-detail(p-h.yyx)));
}
float shadow(vec3 p,vec3 l){
    float s=1.,t=.063;
    for(int j=0;j<48;j++){
        vec3 q=p+l*t;
        float h=map(q);
        s=min(s,19.*h/t);
        if(s<.025 || t>46. || q.y>14.) break;
        t+=max(.045,h*.85);
    }
    return sat(s);
}
vec3 sky(vec3 d){
    float h=max(d.y,0.), a=length(d-sun);
    vec3 c=mix(vec3(1.57,.46,.12),vec3(.075,.213,.42),smoothstep(.0,.59,h));
    vec2 q=d.xz/max(.018,h+.035)*vec2(1.45,5.35);
    q*=1.62;
    float vapor=fb(q+vec2(.03*T,0.)+1.8*fb(q*.8));
    vapor+=.23*(fb(q*6.+vapor)-.45);
    c=mix(c,vec3(1.95,.78,.37)*(.73+.4*vapor),smoothstep(.445,.72,vapor)*smoothstep(.03,.22,h)*.79);
    c+=vec3(1.,.5,.135)*(.082/(a+.03)+1.26*exp(-a*11.));
    c+=vec3(24.,19.,10.)*(1.-smoothstep(.030,.032,a));
    return c;
}
// Integrate forward scattering through the projected opening of the bridge.
float shafts(vec3 ro,vec3 rd,float t){
    float span=min(t,(14.-ro.z)/rd.z);
    float sum=0.;
    for(int i=0;i<12;i++){
        vec3 p=ro+rd*(span*(float(i)+.5)/12.);
        float l=(13.7-p.z)/sun.z;
        vec3 q=p+l*sun;
        float d=length(vec2((q.x+2.)*.875,(q.y+.65)*.8));
        float through=1.-smoothstep(5.25,6.25,d+.39*n3(q*1.4));
        sum+=through*exp(-p.y*.31);
    }
    return span*sum/12.;
}
vec3 scene(vec2 st){
    vec3 ro=vec3(-1.85+.79*T,1.57+.12*T+.14*sin(T*1.2),-3.1+1.96*T);
    vec3 rd=view(st,vec3(.077-.039*T,.16+.017*T,1.),.92,.012-.006*T);
    float t=.12, h=1.;
    for(int i=0;i<200;i++){
        vec3 p=ro+t*rd;
        h=min(map(p),p.y);
        if(h<.00052*t || t>82.)break;
        t+=.75*h;
    }
    float a=length(rd-sun);
    vec3 c;
    if(t>82. || h>.00052*t){
        c=sky(rd);
        float ridge=.019+.088*fb(vec2(rd.x*32.,1.7))-.032;
        if(rd.y<ridge)c=mix(vec3(.54,.17,.095),c,.47);
    } else {
        vec3 p=ro+rd*t;
        vec3 n=normal(p,.002+t*.00064);
        float ao=.5*sat(map(p+.35*n)/.35)+.5*sat(map(p+1.5*n)/1.5);
        float y=strata(p);
        float band=.54*n2(vec2(y*2.85,.5))+.29*n2(vec2(y*12.5,2.4))+.17*n2(vec2(y*64.,1.2));
        float grain=fb3(p*17.);
        float ground=1.-smoothstep(.1,.58,p.y);
        vec3 al=mix(vec3(.27,.054,.029),vec3(.96,.46,.185),smoothstep(.23,.89,band));
        al=mix(al,vec3(.66,.305,.136),ground*.85);
        al*=.43+.72*grain+.42*fb3(p*vec3(4.,1.,4.));
        al*=.74+.26*smoothstep(.07,.14,p.y);
        float sh=shadow(p+n*.032,sun);
        float dif=sat(dot(n,sun));
        vec3 ambient=mix(vec3(.176,.077,.069),vec3(.21,.31,.59),.5+.5*n.y);
        ambient+=vec3(.19,.047,.012)*sat(-n.z)*(.5+.5*sin(p.x));
        c=al*(ambient*(.22+.78*ao)+vec3(3.6,2.18,.92)*sh*dif);
        if(p.y<.00056*t){
            vec2 q=p.xz*vec2(6.,30.)+vec2(0.,T);
            n=normalize(vec3(.09*(fb(q)-.5),1.,.13*(fb(q+23.)-.5)));
            vec3 r=reflect(rd,n);
            float k=shadow(p+vec3(0,.035,0),r);
            c=mix(vec3(.123,.043,.024),sky(r),k*.82)*(.5+.5*pow(1.+rd.y,3.));
            c+=vec3(.045,.029,.013);
        }
        float extinction=1.-exp(-t*(.006+.007*exp(-p.y*.33)));
        vec3 mist=vec3(.67,.243,.115)+vec3(1.26,.561,.14)*exp(-a*7.);
        c=mix(c,mist,extinction);
    }
    c+=vec3(.065,.029,.006)*shafts(ro,rd,t)*exp(-a*3.2);
    c+=vec3(.34,.151,.039)*exp(-a*9.);
    return pow(c*.75,vec3(1.12,1.045,.964));
}
