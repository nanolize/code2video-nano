layout(binding=0) uniform sampler2D rnd;
layout(binding=1) uniform sampler3D vol;
layout(binding=2) uniform sampler2D land;
layout(binding=3) uniform sampler2D rock;
layout(binding=4) uniform sampler3D density;
layout(binding=5) uniform sampler3D air;
uniform int act;
uniform vec3 sky,hz,light,fill,sun,deck;
uniform float fog,snow,tm,pix;
const vec2 center=vec2(0,6);
const float area=20.48;
#define S smoothstep
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
mat2 turn=mat2(.8,.6,-.6,.8);
vec2 grid(vec2 p){return (p-center)/area+.5;}
vec4 rand(vec2 p){return textureLod(rnd,(p+.5)/1024.,0.);}
vec4 ns(vec2 p){return rand(floor(p)+S(0.,1.,fract(p)));}
float n(vec2 p){return ns(p).r;}
float fb(vec2 p){
    return .5*n(p)+.26*n(turn*p*2.05)+.14*n(p*4.17)+.07*n(turn*p*8.4)+.03*n(p*16.9);
}
#if SCENE<0
layout(local_size_x=8,local_size_y=8,local_size_z=4) in;
layout(binding=0,r16f) uniform image3D base;
layout(binding=1,rg16f) uniform image3D lit;
float vnoise(vec3 p){return textureLod(vol,p,0.).x;}
void main(){
    ivec3 id=ivec3(gl_GlobalInvocationID);
    vec3 p=(vec3(id)+.5)/vec3(imageSize(base));
#if SCENE==-1
    vec3 q=p.xzy*vec3(.15625,deck.y*.009,.15625)+act*.317;
    float z=p.z;
    float f=.37*vnoise(q)+.27*vnoise(q*2.)+.176*vnoise(q*4.)+.103*vnoise(q*8.)+.056*vnoise(q*16.)+.025*vnoise(q*32.);
    float cover=S(0.,.18,z)*(1.-S(.35,1.,z));
    float d=sat((f-deck.z+.107*cover-.19*sq(z-.42))*5.7)*cover;
    imageStore(base,id,vec4(d));
#else
    vec3 dir=sun.xzy/vec3(24,24,deck.y);
    float tau=0.,r=.017,d=texelFetch(density,id,0).r;
    for(int j=0;j<20;j++){
        vec3 q=p+dir*r;
        if(q.z>=1.)break;
        float stepSize=.028+.17*r;
        tau+=textureLod(density,q,0.).r*stepSize;
        r+=stepSize;
    }
    imageStore(lit,id,vec4(d,tau,0.,1.));
#endif
}
#else
in vec2 uv;
out vec4 frag;
#if SCENE==0
float peak(vec2 p,float x,float z,float height,float slope){
    return height-slope*length(p-vec2(x,z));
}
float stack(vec2 p,float x,float z,float width,float top){
    vec2 q=p-vec2(x,z);
    float d=width-length(q*vec2(.86,1.45));
    return min(top-.24*length(q)+.086*sin(13.*p.x),d*2.38+.021);
}
float crags(vec2 p){
    float h=0.,a=.45,g=1.;
    for(int j=0;j<10;j++){
        float f=1.-abs(2.*n(p)-1.);
        h+=a*(f-.52)*g;
        g=clamp(.53*g+f,.32,1.);
        p=turn*p*2.08+5.7;
        a*=.49;
    }
    return h;
}
float mountain(vec2 p){
    vec2 b=p+act*11.37;
    vec2 w=ns(b*.87).xy-.5+.42*(ns(b*2.).yz-.5);
    vec2 q=p+w*.44+.17*(ns(b*4.1).xy-.5);
    float x=q.x,z=q.y;
    float r=crags(b*.97+w*.44);
    float far=S(1.,8.,z);
    float m=.14+far*.89+.34*r+1.83*(fb(.73*b)-.5);
    float h;
    if(act==0){
        h=m+.55+.84*r-.81*exp(-.28*abs(x)*abs(x));
        h=max(h,peak(q,-1.46,1.57,1.03,.67)+.64*r);
        h=max(h,peak(q,2.1,2.65,1.33,.78)+r);
        h-=.62*(1.-S(0.,2.7,length(p-vec2(.22,.21))));
    }else if(act==1 || act==5){
        float d=abs(x+.33*sin(z*1.45))-(act==1?.868:1.29)-.20*sin(z*2.6);
        float bank=.225*d+.36*sq(max(0.,d))+.19*r;
        h=min(m+.21+.54*r,bank);
        h=max(h,max(z-2.35,0.)*.21-.22+.44*r);
        h=max(h,peak(q,-2.2,4.95,1.58,.88)+.94*r);
        h=max(h,peak(q,.57,5.42,act==1?2.32:1.62,1.03)+1.12*r);
        h=max(h,peak(q,2.85,4.38,1.47,.86)+r);
        h=max(h,peak(q,1.66,2.49,.5,.56)+.5*r);
        h=max(h,peak(q,-1.82,1.63,.593,.6)+.48*r);
        h=min(h,1.62+far+.92*r);
        h-=.13*(1.-S(.23,.96,abs(p.x)));
        if(act==1){
            vec2 v=p+.081*w+.021*(ns(17.*p).xy-.5);
            h=max(h,peak(v,-.82,.23,.132,.376)+.069*r);
            h=max(h,peak(v,.78,1.06,.141,.522)+.124*r);
        }
    }else if(act==2){
        float cx=-.77*sin(1.73*p.y-.42)-.088*sin(4.7*p.y+.32)+.11*w.y;
        float river=p.x-cx+.136*r;
        float d=abs(river)-(.119+.043*sin(p.y*5.9)+.057*w.x)*(1.+.52*abs(cos(1.73*p.y-.42)));
        float a=S(.054,1.08,d);
        float braid=.034-abs(river+.064*sin(p.y*3.5)+.023*w.x)*.53-.029*n(5.1*p)+.045*r;
        h=clamp(d*.295,-.043,.048)+a*(.27+.63*r+.29*w.y);
        h=max(h,braid-.046*S(.073,.47,abs(p.y-.42))-.018*S(.04,.13,abs(river)));
        h+=.0042*(n(p*76.)-.48);
        h+=max(0.,m+.34+r)*S(1.09,2.3,abs(x));
        h+=far*(.4+r)*S(.3,1.8,d);
    }else if(act==3){
        h=m+.43+.93*r;
        q.x+=.11*sin(4.*q.y)+.12*(fb(p*3.)-.5);
        h=max(h,peak(q,.225,3.33,2.61,1.04)+1.14*r);
        h=max(h,peak(q,.86,3.11,2.28,1.35)+1.02*r);
        h=max(h,peak(q,-.51,3.92,2.15,.82)+1.26*r);
        h=max(h,peak(q,1.88,3.85,2.26,.97)+1.14*r);
        h=max(h,peak(q,-2.25,2.24,1.98,.79)+r);
        h=max(h,peak(q,-.46,1.06,1.61,.95)+.79*r);
        h-=.38*(1.-S(.1,1.,length(p-vec2(-.52,.06))));
    }else{
        h=min(m-.18+.64*r,.53*(abs(x-.22*z)-2.-.28*z)+.35*r);
        q=p+.159*w+.053*(ns(9.*p).xz-.5)+.014*(ns(41.*p).xy-.5);
        float k=stack(q,-.764,1.17,.314,.416);
        k=max(k,stack(q,-1.19,1.07,.40,.26));
        k=max(k,stack(q,-.37,1.56,.128,.193));
        k=max(k,stack(q,1.48,2.52,.21,.43));
        k=max(k,stack(q,1.92,2.44,.51,.39));
        k=max(k,stack(q,-.9,3.9,.38,.28));
        h=max(h,k+.37*r+.042*(n(q*44.)-.5));
        h=max(h,peak(q,3.4,7.,.86,.61)+.84*r);
        h=max(h,peak(q,-2.7,7.3,.62,.62)+r);
    }
    return h;
}
void main(){
    vec2 p=center+(uv-.5)*area;
    float h=mountain(p),tree=0.;
    if(h>.003 && h<.95 && act!=3 && act!=4){
        float f=fb(p*4.8)+.21*(n(p*51.)-.5);
        float grow=S(.003,.018,h)*(1.-S(.49,.88,h)) * S(act==2?.43:.24,.63,f);
        for(int j=0;j<2;j++){
            vec2 q=p*95.+j*.5;
            vec4 r=rand(floor(q)+237.*j);
            float size=(.016+.02*r.x)*grow;
            float radius=length(fract(q)-.5-.53*(r.yz-.5))*.01053;
            tree=max(tree,size-4.22*radius*(.87+.29*n(520.*p)));
        }
    }
    frag=vec4(h+tree,h,0,1);
}
#elif SCENE==1
vec2 ht(vec2 p,float lod){return textureLod(land,p,lod).xy;}
void main(){
    float dx=1./textureSize(land,0).x;
    vec2 p=center+(uv-.5)*area;
    vec2 heights=ht(uv,0.);
    float h=heights.x,y=max(0.,h);
    float sh=1.,l=dx*area*1.7;
    for(int i=0;i<76;i++){
        float d=y+l*sun.y-ht(uv+l*sun.xz/area,max(0.,log2(l*.009/(area*dx)))).x;
        sh=min(sh,.54+41.*(d+.00059)/l);
        if(l>11.||sh<0.)break;
        l=l*1.11+dx*area;
    }
    sh=sat(sh);
    if(h<0.){frag=vec4(0,0,0,sh);return;}
    vec2 e=vec2(dx,0);
    vec3 N=normalize(vec3(ht(uv-e,0.).x-ht(uv+e,0.).x,2.*dx*area,ht(uv-e.yx,0.).x-ht(uv+e.yx,0.).x));
    float occ=0.;
    for(float i=2.;i<10.;i+=2.)
        occ+=max(0.,ht(uv,i).x-h)/(dx*area*exp2(i));
    float ao=exp(-1.57*occ)*(.58+.42*N.y);
    float blotch=fb(p*9.),rough=n(p*285.);
    float vein=fb((p+vec2(.35,-.21)*h+.05*ns(p*37.).xy)*34.);
    float cliff=S(.48,.93,N.y+blotch*.24-.12);
    float ice=S(snow-.38,snow+.22,h+.71*(blotch-.5)+.33*(vein-.5))*S(.34,.83,N.y+1.05*(vein-.5)+(h-snow)*.22);
    vec3 col=mix(vec3(.066,.055,.049),vec3(.355,.316,.272),.58*vein+.42*rough)*(.62+.68*blotch);
    float grass=(act==2?.87+.13*rough:1.)*cliff*(1.-S(.46,.97,h))*S(.004,.023,h);
    vec3 moss=mix(vec3(.038,.066,.027),vec3(.283,.247,.052),S(.19,.78,blotch));
    col=mix(col,moss,grass);
    if(act==4)col*=.39;
    if(h-heights.y>.0001)col=vec3(.034,.079,.036)*(.39+1.2*rough)*(.53+.74*blotch);
    col=mix(col,vec3(.77,.85,.92),ice);
    float key=max(0.,dot(N,sun))*sh;
    float shade=.57+.43*S(.26,.56,fb(.64*p-1.3));
    vec3 ambient=fill*ao*(1.-.34*ice)+vec3(.075,.052,.043)*(1.-N.y);
    frag=vec4(col*(ambient+light*key*shade),sh*shade);
}
#elif SCENE==2
uniform vec3 eye;
uniform vec4 cam;
const vec3 up=vec3(0,1,0);
float stars(vec2 p,float scale,float threshold){
    vec2 v=p*scale;
    vec4 s=rand(floor(v));
    vec2 d=fract(v)-.5-.65*(s.zw-.5);
    float k=max(scale*pix,.012);
    return S(threshold,1.,s.x)*sq(.055/k)*exp(-dot(d,d)/sq(k*1.23));
}
vec3 heaven(vec3 d){
    float h=max(0.,d.y),g=length(sun-d);
    vec2 p=d.xy/(.63+d.z);
    if(act==5){
        vec3 c=mix(sky,hz,exp(-8.1*h));
        p.x+=.00068*tm;
        vec2 b=vec2(p.x+.58*p.y-.255,p.y);
        float dust=fb(b*12.)+.37*fb(b*53.)+.23*fb(b*178.);
        float band=exp(-sq(b.x*8.7))*S(.55,1.03,dust);
        float st=stars(p,97.,.86)+stars(p,39.,.93)*.65+stars(p,219.,.72)*(.46+band);
        c+=S(.045,.32,h)*(mix(vec3(.044,.084,.162),vec3(.165,.101,.108),n(b*11.))*band+st*mix(vec3(.64,.83,1.),vec3(1.,.72,.4),n(p*80.)));
        float moon=(1.-S(.0216,.0224,g))*S(.0209,.0218,length(d-sun-vec3(.008,.005,.003)));
        return c+vec3(.65,.8,1.)*(moon*3.+.041*exp(-g*16.));
    }
    float hot=float(act==0||act==4);
    vec3 c=mix(hz,sky,1.-exp(-pow(h*(5.36+hot*.93),.84)));
    c+=light*(.022+.23*hot)*exp(-3.8*g);
    vec2 q=d.xz/(.075+h)*vec2(1.7,4.2)+.003*tm;
    float high=S(.57,.81,fb(q+2.*fb(q*.51))+.07*n(q*25.));
    c=mix(c,fill+light*.29,.39*high*S(.015,.32,h));
    return c+light*(.019/(.025+g*g)+(.33+.61*hot)*exp(-30.*g)+7.2*(1.-S(.017,.018,g)));
}
vec3 clouds(vec3 c,vec3 o,vec3 d,float farT){
    float h=deck.x,dy=abs(d.y)<.0001?.0001:d.y;
    float a=(h-o.y)/dy,b=a+deck.y/dy;
    float l=max(.0,min(a,b)),end=min(min(farT,26.),max(a,b));
    if(l>=end)return c;
    vec3 sum=vec3(0);
    float tr=1.,stepSize=min(.159,deck.y/(72.*max(.13,abs(d.y))));
    float g=length(d-sun),phase=.53+.063/(.043+g*g);
    float low=float(act==0||act==3);

    for(int i=0;i<180 && l<end;i++){
        float dl=min(stepSize,end-l);
        vec3 p=o+(l+.5*dl)*d;
        vec3 coord=vec3((p.xz+vec2(tm*.009,tm*.003))/24.+.5,(p.y-h)/deck.y);
        vec2 bar=textureLod(air,coord,0.).xy;
        if(bar.x>.006){
            float detail=textureLod(vol,p*.32,0.).r*.73+.27*textureLod(vol,p*.95,0.).r;
            float den=max(0.,bar.x-.19*detail)*(1.-S(9.,act==4?14.:23.,l));
            float extinction=1.-exp(-den*dl*(10.2+low*4.));
            float direct=exp(-5.6*bar.y);
            vec3 col=light*(phase*direct+.14*exp(-.73*bar.y))+
                fill*(.314+coord.z*.81-.31*den);
            col=mix(col,hz,.57*(1.-exp(-l*(.052+.022*low))));
            sum+=tr*extinction*col;
            tr*=1.-extinction;
            if(tr<.008)break;
        }
        l+=stepSize;
    }
    return c*tr+sum;
}
float elevation(vec2 p,float lod){
    return textureLod(land,grid(p),lod).r;
}
float trace(vec3 o,vec3 d,float maxT,float offset){
    float t=.001,prev=0.;
    for(int j=0;j<(act==4?1500:436);j++){
        vec3 p=o+t*d;
        if(t>=maxT||p.y>3.6||abs(p.x)>10.21||p.z>16.2)break;
        float footprint=(offset+t)*pix;
        float lod=max(0.,log2(footprint*505.));
        float gap=p.y-elevation(p.xz,lod);
        if(gap<=0.){
            for(int k=0;k<6;k++){
                float r=(prev+t)*.5;
                vec3 m=o+r*d;
                if(m.y>elevation(m.xz,lod))prev=r;else t=r;
            }
            return t;
        }
        prev=t;
        float stride=act==4?.089:(gap>.058?.285:.193);
        t+=max(max(.00069,footprint*.73),gap*stride);
    }
    return 60.;
}
vec3 haze(vec3 c,vec3 o,vec3 d,float t){
    float alt=o.y+.5*t*d.y;
    float g=length(d-sun);
    vec3 fogCol=mix(hz,sky,.42*S(0.,1.7,alt)) + light*.13/(.26+g*g*6.);
    float f=fog*t*exp(-.51*alt);
    float mist=0.;
    if(act!=4 && act!=5){
        for(int j=0;j<12;j++){
            vec3 p=o+d*t*((.5+j)/12.);
            float h=act==2?.18:.075;
            float k=exp(-sq((p.y-h)*6.7));
            mist+=k*S(.35,.78,fb(p.xz*1.67+.013*tm));
        }
    }
    f+=mist*(act==1?.004:.012)*t;
    if(act==5)fogCol=mix(vec3(.016,.045,.126),hz,.39);
    if(act==4)f*=.69;
    if(act==0)f*=.86;
    return mix(c,fogCol,1.-exp(-f));
}
vec3 vista(vec3 o,vec3 d,float t,float shift){
    vec3 c;
    if(t<55.){
        vec3 p=o+t*d;
        float lod=max(0.,log2((shift+t)*pix*575.));
        c=textureLod(rock,grid(p.xz),lod).rgb;
        float fine=fb(p.xz*1400.+p.y*580.);
        c*=1.+.59*(fine-.5)*(1.-S(.0,.005,(shift+t)*pix));
        c=haze(c,o,d,t);
        c=mix(c,hz,S(9.,17.,t));
    }else c=heaven(d);
    return clouds(c,o,d,t);
}
vec2 waves(vec2 p,float t){
    vec2 slope=vec2(0);
    float a=1.,f=1.,w=1.;
    for(int j=0;j<7;j++){
        vec2 q=p*vec2(.74,1.58)*f+tm*vec2(.66,.94)*w;
        vec2 s=ns(q).xy-.5;
        slope+=a*s*(1.-S(.17,.86,t*f));
        p=turn*p; f*=1.94;w*=1.34;a*=.78;
    }
    return slope;
}
vec3 water(vec3 o,vec3 d,float t){
    vec3 p=o+d*t;
    float ocean=float(act==4);
    float speed=mix(93.,26.,ocean),lod=max(0.,log2(t*pix*850.));
    float depth=max(0.,-elevation(p.xz,lod));
    vec2 slope=waves(p.xz*speed,t*pix*speed);
    float amp=act==5?.008:act==1?.018:.038+ocean*.058;
    vec3 norm=normalize(vec3(slope.x*amp,1,slope.y*amp));
    vec3 rd=reflect(d,norm);
    rd.y=max(.003,rd.y);
    rd=normalize(rd);
    p.y=.00035;
    float r=trace(p,rd,24.,t);
    vec3 refl=vista(p,rd,r,t);
    float fres=.038+.962*pow(1.-sat(dot(norm,-d)),4.4);
    float sunlit=textureLod(rock,grid(p.xz),lod+.84).a;
    float shoal=exp(-depth*65.);
    vec3 base=mix(vec3(.009,.094,.123),vec3(.064,.35,.302),shoal);
    if(act==2)base=vec3(.009,.139,.142)+vec3(.088,.138,.079)*shoal;
    if(act==4||act==5)base=vec3(.009,.043,.066);
    vec3 c=mix(base*(fill*.6+light*.45*sunlit),refl,fres);
    if(act==4){
        float breaker=fb(137.*p.xz+.67*tm);
        c+=(fill+light*.13)*.79*S(.3,.84,exp(-depth*22.)*(.14+1.19*breaker+.32*sin(depth*287.-tm*3.1)));
        c+=light*sunlit*.22*exp(-sq(length(rd-sun)*14.));
    }
    return haze(c,o,d,t);
}
void main(){
    vec2 a=(uv-.5)*vec2(1.7777778,1);
    float r=cam.z;
    a=mat2(cos(r),sin(r),-sin(r),cos(r))*a;
    vec3 front=vec3(sin(cam.x)*cos(cam.y),sin(cam.y),cos(cam.x)*cos(cam.y));
    vec3 right=normalize(cross(up,front));
    vec3 d=normalize(cam.w*front+a.x*right+a.y*cross(front,right));
    float sea=d.y<0.?-eye.y/d.y:60.;
    float t=trace(eye,d,min(26.,sea),0.);
    vec3 col;
    if(t>55.&&sea<16.){
        col=water(eye,d,sea);
        col=clouds(col,eye,d,sea);
        col=mix(col,hz,S(9.,16.,sea));
    }else col=vista(eye,d,t,0.);
    frag=vec4(col,1);
}
#else
layout(binding=7) uniform sampler2D mask;
layout(binding=8) uniform sampler2D first;
layout(binding=9) uniform sampler2D second;
uniform float title,opacity,blend;
vec3 lens(sampler2D film){
    vec3 c=textureLod(film,uv,0.).rgb;
    vec3 glow=.3*textureLod(film,uv,3.).rgb+.3*textureLod(film,uv,5.).rgb+.4*textureLod(film,uv,7.).rgb;
    return c+.13*max(glow-.31,0.);
}
void main(){
    vec3 c=lens(first);
    if(blend>0.){
        float v=S(.0,1.,sat(blend+.57*blend*(1.-blend)*(uv.y-.5)));
        vec3 x=mix(sqrt(c),sqrt(lens(second)),v); c=x*x;
    }
    vec2 p=uv-.5;
    c*=.88*(1.-.82*dot(p,p));
    c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
    c=pow(clamp(c,0.,1.),vec3(.45455));
    c=mix(c,c*vec3(.64,.58,.56),title*exp(-sq((p.y+.105)*6.)-sq(p.x*2.9)));
    c=mix(c,vec3(.99,.973,.911),title*texture(mask,vec2(uv.x,1.-uv.y)).r);
    frag=vec4(c*opacity+(rand(gl_FragCoord.xy).r-.5)*.0045,1);
}
#endif
#endif
