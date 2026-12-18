out vec4 frag;
uniform sampler2D rnd,land,screen,caption;
uniform int id;
uniform float time,alpha;
uniform vec3 accent;
#define S smoothstep
#define sat(x) clamp(x,0.,1.)
const mat2 R=mat2(.8,.6,-.6,.8);
float sq(float x){return x*x;}
vec2 hash(uvec2 p){
    uvec2 h=p*uvec2(1664525,22695477)+1013904223u;
    h^=h.yx>>13u;h*=1103515245u;
    h^=h.yx>>15u;h*=2246822519u;
    return vec2(h^(h>>16u))/4294967295.;
}
float n(vec2 p){return textureLod(rnd,(p+.5)/1024.,0.).x;}
float noise(vec3 p){
    vec3 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    vec2 r=textureLod(rnd,(i.xy+f.xy+i.z*vec2(37,17)+.5)/1024.,0.).rg;
    return mix(r.x,r.y,f.z);
}
float fb(vec2 p){
    float h=0.,a=.5;
    for(int i=0;i<6;i++){h+=a*n(p);p=2.09*R*p+13.;a*=.51;}
    return h;
}
float rough(vec3 p){
    return .54*noise(p)+.27*noise(p*2.17)+.135*noise(p*4.73)+.07*noise(p*10.6);
}
#if SCENE==-1
void main(){
    uvec2 p=uvec2(gl_FragCoord.xy);
    frag=vec4(hash(p).x,hash((p+uvec2(37,17))%1024u).x,0,1);
}
#elif SCENE==0
vec2 q;
vec4 obj=vec4(200);
void rock(float x,float z,float w,float d,float h,float slope){
    vec2 v=(q-vec2(x,z))/vec2(w,d);
    float r=length(v)*min(w,d)-min(w,d);
    if(r<obj.x)obj=vec4(r,h,slope,0);
}
float peak(vec2 p,float x,float z,float h,float w,float d){
    return h-length((p-vec2(x,z))*vec2(w,d));
}
vec2 column(vec2 p){
    vec2 near=vec2(0);
    float k=9.;
    for(int i=-1;i<2;i++)for(int j=-1;j<2;j++){
        vec2 a=floor(p)+vec2(i,j);
        vec2 b=a+hash(uvec2(ivec2(a)))*.79;
        float d=dot(p-b,p-b);
        if(d<k){k=d;near=b;}
    }
    return near;
}
void main(){
    vec2 p=gl_FragCoord.xy*(96./4096.)-vec2(48,16);
    vec2 v=vec2(fb(p*.46),fb(p*.48+71))-.5;
    if(id==1){
        q=p+1.15*v;
        float m=max(peak(q,.3,18,11.8,1.21,1.06),peak(q,-4,21,9.,.98,1.4));
        m=max(m,peak(q,5,20,8.,.89,1.5));
        m=max(m,peak(q,11,28,10.,1.1,.95));
        m=max(m,peak(q,-13,24,10.8,1.05,1.25));
        m=max(m,peak(q,-6,6,6.2,.78,1.48));
        m=max(m,peak(q,8,8,5.5,.72,1.56));
        m=max(m,peak(q,1,5,3.65,.37,1.74));
        m=max(m,2.6+S(19.,41.,p.y)*(3.+5.*n(p*.13)));
        float h=0.,a=1.84,weight=1.;
        vec2 b=q*vec2(.41,.28);
        for(int i=0;i<9;i++){
            float r=1.-abs(2.*n(b)-1.);
            h+=a*weight*(r-.55);
            weight=mix(weight,.28+r,.61);
            a*=.53;b=R*b*2.11+31.;
        }
        frag=vec4(m+h+v.x*1.32,h,v);
    }else{
        q=p+v*(id==0?1.35:.67);
        if(id==0){
            rock(-8.,3.,5.,5.6,7.,.13); rock(8.,6.,4.6,6.,5.7,.18);
            rock(-9.,14.,3.6,4.,7.9,.12);rock(9.,14.,4.,6.,6.,.16);
            rock(-11.,26.,5.,5.,6.,.11);rock(-2.,26.,1.65,2.,4.24,.11);
            rock(11.,34.,4.,6.,6.8,.12);rock(15.,37.,3.,5.,8.,.08);
            rock(0.,49.,7.,6.,5.2,.1);rock(-14.,46.,5.,6.,9.,.14);
            obj.x+=.25*(fb(p*2.8)-.5);
            float river=abs(p.x-1.12*sin(p.y*.48+.6)-.062*p.y);
            float floorH=.58*fb(p*.34)+.12*fb(p*4.)+.034*fb(p*14.)-.06-.57*(1.-S(.45,1.7,river+.46*v.x));
            frag=vec4(obj.xyz,floorH);
        }else{
            vec2 cells=column(p*3.36)/3.36;
            q=mix(p,cells,.73)+v*1.21;
            float crack=n(cells*9.);
            rock(-4.7,16.,3.25,3.6,6.72,.246);rock(-7.85,17.,1.8,2.,4.5,.29);
            rock(-1.8,15.,1.,1.8,3.35,.137);rock(-3.6,12.9,1.6,1.6,2.1,.43);
            rock(-.05,18.,.49,.79,1.94,.22);rock(.68,19.,.5,.75,1.35,.26);
            rock(8.5,21.,3.4,3.,4.93,.34);rock(5.7,20.,1.1,1.3,3.,.28);
            rock(11.,23.,2.,3.,6.6,.25);rock(4.,24.,.83,1.3,2.06,.32);
            rock(4.9,9.3,1.58,2.,1.46,.65);rock(3.2,10.,.75,.75,.83,.65);
            rock(-2.9,6.7,1.15,1.34,.95,.75);rock(-1.65,6.,.47,.65,.4,.61);
            rock(-17.,37.,8.,6.,5.,1.);rock(21.,43.,11.,7.,6.,1.25);
            rock(0.,57.,10.,7.,2.95,2.);
            obj.x+=.31*(crack-.5);
            obj.y*=.74+.5*crack;
            frag=vec4(obj.xyz,v.x);
        }
    }
}
#elif SCENE==4
vec3 aces(vec3 x){return sat((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14));}
vec3 img(vec2 uv,float l){return textureLod(screen,uv,l).rgb;}
void main(){
    vec2 p=gl_FragCoord.xy,uv=p/vec2(1280,720);
    vec3 c=img(uv,1);
    vec3 glow=img(uv,3)*.26+img(uv,5)*.37+img(uv,7)*.37;
    c=c*.94+glow*.044;
    c*=1.-.74*dot(uv-.5,uv-.5);
    c=pow(aces(c),vec3(.485));
    c+=.012*(hash(uvec2(p)).x-.5);
    float t=mod(time,4.),a=S(.06,.64,t)*(1.-S(3.04,3.59,t));
    c*=1.-.76*a*(1.-S(.10,.42,uv.y))*(1.-S(.19,.61,uv.x));
    vec2 q=p-vec2(72,62.-10.*(1.-a));
    float ink=abs(textureLod(caption,q/vec2(600,120),2.).x);
    float line=1.-S(.55,1.25,abs(q.y-94.5));
    ink=max(ink,line*step(42.,q.x)*step(q.x,90.));
    c=mix(c,q.y>79.?accent:vec3(1,.99,.958),a*sat(ink));
    frag=vec4(c*(1.-S(11.4,11.958,time)),1.);
}
#else
vec3 sun,eye;
vec4 map(vec2 p){return textureLod(land,(p+vec2(48,16))/96.,0.);}
float star(vec2 p){
    vec2 h=hash(uvec2(ivec2(floor(p))));
    float r=length(fract(p)-(.18+.64*h));
    return (1.-S(.01,.055+.081*h.y,r))*S(.957,1.,h.x);
}
vec3 sky(vec3 d){
    float y=max(d.y,0.),r=length(d-sun);
    vec2 u=d.xy/d.z;
    vec2 p=d.xz/(y+.075);
    float a=fb(p*vec2(1.45,3.6)+vec2(time*.074,7));
    float b=fb(p*vec2(3.,11.)-vec2(time*.16,9));
    float w=S(.45,.73,a*.74+b*.32)*S(.0,.14,y);
#if SCENE==1
    vec3 c=mix(vec3(2.25,.56,.115),vec3(.15,.099,.23),S(.08,.63,y));
    c=mix(c,vec3(.88,.18,.09)+1.62*b*vec3(1,.45,.2),w*.85);
    c+=vec3(1.,.48,.096)*(.084/(.018+r*r)+19.*(1.-S(.033,.035,r)));
#elif SCENE==2
    vec3 c=mix(vec3(1.6,1.76,1.94),vec3(.018,.125,.358),1.-exp(-y*10.));
    c=mix(c,vec3(1.05,1.23,1.5)*(.23+1.2*b),w*.81);
    c+=vec3(1,.74,.45)*.125/(.014+r*r);
#else
    vec3 c=mix(vec3(.44,.132,.16),vec3(.046,.09,.205),S(0.,.17,y));
    c=mix(c,vec3(.002,.005,.035),S(.07,.54,y));
    c+=vec3(.75,.87,1.)*(star(u*87.)*.61+star(u*151.)*.22)*S(.08,.36,y);
    c=mix(c,vec3(.018,.026,.069)*(.45+b)+vec3(.27,.055,.056)*exp(-21.*y),w);
    c+=vec3(.4,.71,1.)*.006/(.014+r*r);
    float disk=1.-S(.057,.0585,r);
    c+=vec3(.74,.935,1.)*disk*(.79+2.35*fb(100.*u))*(1.-w*.59);
#endif
    return c;
}
#if SCENE==2
float height(vec2 p){return map(p).x;}
float march(vec3 d){
    float t=.1;
    for(int i=0;i<165;i++){
        vec3 p=eye+d*t;
        float h=p.y-height(p.xz);
        if(h<.002+t*.00031)break;
        t+=max(.019,.38*h);
        if(t>61.||p.y>14.)return 65.;
    }
    return t;
}
vec3 mountain(vec3 p,float t){
    vec2 e=vec2(.024+t*.00062,0);
    vec3 normal=normalize(vec3(height(p.xz-e)-height(p.xz+e),2.*e.x,height(p.xz-e.yx)-height(p.xz+e.yx)));
    float cavity=0.,shade=1.;
    for(float s=.046;s<15.;s*=1.42){
        vec3 q=p+sun*s;
        shade=min(shade,S(-.09,.15,(q.y+.048-height(q.xz))/s));
        cavity+=sat((height(p.xz+vec2(s,0))+height(p.xz-vec2(s,0))-2.*p.y)/s);
    }
    vec3 q=p*vec3(9,14,9);
    float grit=rough(q),snow=S(.45,.65,normal.y+.56*(grit-.5)+.046*(p.y-7.)+.13*map(p.xz).y);
    vec3 rock=vec3(.097,.102,.112)*(.27+grit)*(.72+.56*noise(q*4.));
    vec3 base=mix(rock,vec3(.91,.95,1.),snow);
    float diff=max(0.,dot(normal,sun));
    return base*(vec3(.143,.28,.48)*(.36+normal.y*.62)*exp(-.21*cavity)+vec3(2.55,1.65,.86)*shade*diff);
}
vec3 scene(vec3 d){
    float t=march(d);
    vec3 c=t>61.?sky(d):mountain(eye+d*t,t);
    if(t<61.)c=mix(c,vec3(.41,.61,.93),1.-exp(-.017*max(0.,t-5.)));
    vec3 fog=vec3(0);
    float tr=1.,stepL=min(t,42.)/35.;
    for(int i=0;i<35;i++){
        vec3 p=eye+d*stepL*(float(i)+.55);
        vec3 q=p*vec3(.38,.87,.38)+vec3(.245*time,0,0);
        float f=rough(q);
        float density=.46*S(.0,1.3,4.51-p.y+4.2*(f-.4))+.18*S(.62,.88,f)*S(0.,4.,10.-p.y);
        float k=exp(-stepL*density);
        vec3 l=p+sun*3.;
        float lit=S(-2.,1.3,l.y-height(l.xz));
        fog+=tr*(1.-k)*mix(vec3(.17,.31,.57),vec3(1.27,1.105,.97),lit);
        tr*=k;
    }
    return fog+c*tr;
}
#else
float sd(vec3 p){
    vec4 f=map(p.xz);
#if SCENE==1
    float z=p.y+.18*sin(p.x*.87+p.z*.51)+.09*sin(p.z*1.77);
    float ribs=.182*n(vec2(z*3.,1.))+.076*n(vec2(z*11.,11.))-.147;
    ribs+=.19*(n(p.xz*2.73+z*.23)-.5)+.18*(noise(p*vec3(2.,.38,2.))-.5);
    float mesa=max(f.x+min(p.y*.54,.93)+f.z*p.y+ribs,p.y-f.y+1.3*(n(p.xz*.57)-.5));
    vec3 a=p-vec3(1.32,0,14.);
    a.z+=.24*a.x+.31*sin(.84*a.x)+.35*sin(.87*a.y);
    a.x+=.5*sin(.88*a.y)+.4;
    float top=7.47-.049*sq(a.x)+.39*sin(a.x*1.36);
    float shell=max(max(abs(a.z)-2.28+.13*p.y,abs(a.x)-6.34+.085*p.y),a.y-top);
    float hole=4.14-length(vec2(a.x,.81*(a.y-.66)));
    float arch=max(shell,hole)+ribs+.41*(noise(p*1.26)-.51);
    return min(p.y-f.w,min(arch,mesa));
#else
    float r=f.x+f.z*p.y+.34*min(1.,p.y*1.28)+.071*sin(4.*p.x+3.*p.z+p.y*.85)
        +.19*(noise(p*vec3(4.,1.65,4.))-.5)+.054*(n(p.xz*14.)-.5);
    float cut=p.y-f.y+f.w*1.7+.27*sin(9.*p.x+2.*p.z);
    return max(r,cut*.21);
#endif
}
float march(vec3 o,vec3 d,float farT){
    float t=.02;
    for(int i=0;i<192;i++){
        vec3 p=o+d*t;
        float h=sd(p);
        if(h<.001+t*.00043)return t;
        t+=max(.004,h*(SCENE==3 ? .31 : .53));
        if(t>farT||p.y>10.)break;
    }
    return farT;
}
float shadow(vec3 p){
    float t=.045,k=1.;
    for(int i=0;i<37;i++){
        float h=sd(p+t*sun);
        k=min(k,12.*h/t);
        t+=clamp(h*.69,.043,1.5);
        if(t>23.||k<.01)break;
    }
    return sat(k);
}
vec3 normal(vec3 p,float e){
    vec2 d=vec2(e,0);
    return normalize(vec3(sd(p+d.xyy)-sd(p-d.xyy),sd(p+d.yxy)-sd(p-d.yxy),sd(p+d.yyx)-sd(p-d.yyx)));
}
#if SCENE==1
vec3 stone(vec3 p,vec3 d,float t){
    vec3 N=normal(p,.009+t*.0007);
    float f=rough(p*2.7);
    float z=p.y+.18*sin(p.x*.87+p.z*.51)+.09*sin(p.z*1.77)+.089*f;
    float bands=.57*n(vec2(z*3.,1.))+.26*n(vec2(z*13.,2.))+.17*n(vec2(z*51.,5.));
    vec3 base=mix(vec3(.189,.026,.021),vec3(.95,.383,.129),S(.08,.97,bands));
    base=mix(base,vec3(.79,.34,.133),.57*S(.45,.95,N.y));
    base*=(.25+f*1.21)*(.38+1.24*rough(p*vec3(13,29,13)));
    base*=.72+.51*n(vec2(.96*z,2.))+.23*n(p.xz*56.);
    float ao=.25+.38*sat(sd(p+N*.31)/.31)+.37*sat(sd(p+N*1.25)/1.25);
    float k=shadow(p+N*.035);
    float rim=pow(sat(1.+dot(d,N)),4.);
    return base*(ao*(vec3(.24,.21,.32)*(.67+.52*N.y)+vec3(.37,.081,.02)*(.5-.46*N.y))
        +vec3(4.6,2.27,.94)*k*(max(dot(N,sun),0.)+.18*rim));
}
vec3 scene(vec3 d){
    float plane=d.y<0.?-eye.y/d.y:90.,end=min(58.,plane);
    float t=march(eye,d,end);
    vec3 p=eye+t*d;
    vec3 c;
    if(t<end)c=stone(p,d,t);
    else if(plane<58.){
        vec2 q=p.xz*vec2(3,11)+time;
        vec3 r=reflect(d,normalize(vec3(.03*(n(q)-.5),1.,.066*(fb(q+5.)-.5))));
        float m=march(p,r,36.);
        c=mix(vec3(.16,.066,.026),m<36.?stone(p+r*m,r,m):sky(r),.15+.7*pow(1.+d.y,5.));
    }else return sky(d);
    float beam=0.;
    for(int i=0;i<16;i++){
        vec3 a=eye+d*t*(float(i)+.5)/16.;
        beam+=S(-.37,.34,sd(a+sun*max(0.,(14.-a.z)/sun.z)))/16.;
    }
    vec3 haze=vec3(.93,.232,.106)+vec3(2.7,1.06,.19)*beam*exp(-5.*length(d-sun));
    return mix(c,haze,1.-exp(-t*(.009+beam*.021)));
}
#else
float waves(vec2 p,int count){
    vec2 u=p*vec2(.86,1.42);
    float h=0.,a=.162,w=1.13;
    for(int i=0;i<count;i++){
        vec2 q=u+vec2(.51,.81)*w*time;
        float r=n(floor(q)+S(vec2(0),vec2(1),fract(q)));
        h+=a*(r*r-.312);
        u=2.03*R*u+.39*r+11.;a*=.53;w*=1.41;
    }
    return h;
}
vec3 air(vec3 c,float t){
    return mix(c,vec3(.094,.11,.216),1.-exp(-.016*t));
}
vec3 basalt(vec3 p,vec3 d,float t){
    vec3 N=normal(p,.014+.00076*t);
    float r=rough(p*vec3(11,4,11));
    float k=shadow(p+N*.038);
    float light=pow(sat(dot(reflect(d,N),sun)),22.);
    vec3 c=vec3(.037,.079,.163)*(.04+sat(N.y+.21*N.x))*(.16+r*r)
        +vec3(.087,.21,.34)*k*(.69*max(0.,dot(N,sun))+2.*light);
    return c+vec3(.0,.26,.33)*exp(-6.*abs(p.y))*r;
}
vec3 scene(vec3 d){
    float end=d.y<0.?min(56.,-eye.y/d.y):56.;
    float t=march(eye,d,end);
    if(t<end)return air(basalt(eye+t*d,d,t),t);
    if(d.y>=0.||t>=56.)return sky(d);
    for(int i=0;i<5;i++)t=mix(t,(waves(eye.xz+d.xz*t,5)-eye.y)/d.y,.76);
    vec3 p=eye+d*t;
    vec2 e=vec2(.005+.0013*t,0),q=p.xz;
    vec3 N=normalize(vec3(waves(q-e,8)-waves(q+e,8),2.*e.x,waves(q-e.yx,8)-waves(q+e.yx,8)));
    vec3 r=reflect(d,N);
    r.y=max(.012,r.y);
    float m=march(p+.074*vec3(0,1,0),r,37.);
    vec3 c=m<37.?air(basalt(p+r*m,r,m),m):sky(r)+vec3(1.36,2.2,2.93)*exp(-144.*sq(length(r-sun)));
    c=mix(vec3(.002,.026,.044)*(.73+.47*N.z),c,.116+.81*pow(1.-sat(dot(N,-d)),5.));
    float dist=max(0.,map(q).x);
    float f=.72*fb(q*5.-time*.37)+.28*fb(q*22.+time*.57);
    float stripe=.5+.5*sin(15.*dist+3.4*time+13.*f);
    float foam=S(.53,.761,f+.173*stripe-.108*dist);
    float surf=exp(-1.46*dist)*(.089+foam*2.1+.23*stripe);
    c+=vec3(.001,1.27,1.73)*surf+vec3(.34,.8,.91)*sq(foam)*exp(-3.*dist);
    return air(c,t*.55);
}
#endif
#endif
void main(){
    vec2 uv=(gl_FragCoord.xy-vec2(1280,720))/1440.;
    float u=time*.25;
    vec3 dir;
#if SCENE==1
    eye=vec3(-.93+1.38*u,1.42+.48*u,6.28*u);
    dir=vec3(.13-.142*u,.092+.034*u,1.);
    sun=normalize(vec3(.158,.193,1));
#elif SCENE==2
    eye=vec3(-4.25+7.8*u,7.49+.61*u,-1.+5.46*u);
    dir=vec3(.286-.63*u,-.119+.062*u,1.);
    sun=normalize(vec3(-.87,.53,.32));
    uv=mat2(cos(.06-.108*u),sin(.06-.108*u),-sin(.06-.108*u),cos(.06-.108*u))*uv;
#else
    eye=vec3(.55-.86*u,.94+.075*cos(time*2.4),5.32*u);
    dir=vec3(.032-.141*u,.058+.059*u,1.);
    sun=normalize(vec3(.135,.327,1.));
#endif
    dir=normalize(dir);
    vec3 right=normalize(cross(vec3(0,1,0),dir));
    vec3 d=normalize(dir+uv.x*right+uv.y*cross(dir,right));
    frag=vec4(scene(d),alpha);
}
#endif
