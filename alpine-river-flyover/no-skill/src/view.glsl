uniform sampler2D canopy,needles;
uniform vec3 eye,forward,right;
uniform float weight,focal,clock,phase;
uniform vec2 res,offset;
uniform int quality;
out vec4 color;
float pixel, jitter;
vec3 light,horizon,upper,ambient,haze,glare;
float mist,cloudBase;
bool night;
void weather(){
    night=scene==5;
    if(scene==0){
        light=vec3(3.56,1.45,.61);
        horizon=vec3(1.52,.534,.188);upper=vec3(.031,.108,.219);
        ambient=vec3(.26,.32,.48);haze=vec3(.193,.232,.36);glare=vec3(1.54,.6,.152);
        mist=.000123;cloudBase=2150.;
    }else if(scene<=2){
        light=vec3(2.22,1.97,1.57);
        horizon=vec3(.646,.826,.96);upper=vec3(.021,.153,.313);
        ambient=vec3(.27,.405,.55);haze=vec3(.277,.489,.649);glare=vec3(.85,.74,.58);
        mist=.000109;cloudBase=2360.;
    }else if(scene==3){
        light=vec3(3.06,1.53,.69);
        horizon=vec3(.801,.75,.733);upper=vec3(.021,.133,.301);
        ambient=vec3(.226,.328,.491);haze=vec3(.393,.516,.679);glare=vec3(1.2,.82,.53);
        mist=.000241;cloudBase=3450.;
    }else if(scene==4){
        light=vec3(3.91,1.21,.28);
        horizon=vec3(1.68,.35,.068);upper=vec3(.036,.057,.179);
        ambient=vec3(.174,.169,.294);haze=vec3(.391,.144,.206);glare=vec3(1.89,.55,.107);
        mist=.000164;cloudBase=2210.;
    }else{
        light=vec3(.146,.234,.342);
        horizon=vec3(.077,.121,.187);upper=vec3(.003,.009,.044);
        ambient=vec3(.052,.081,.134);haze=vec3(.049,.118,.14);glare=vec3(.029,.067,.098);
        mist=.000129;cloudBase=2700.;
    }
}
float top(vec2 p){
    float h=textureLod(surface,uv(p),0.).r;
    return scene==1?mix(h,stone(p),detail(p)):h;
}
// A texel bounds the entire segment when its midpoint and length fit that level.
float trace(vec3 ro,vec3 rd,float limit){
    float t=.15;
    int level=7;
    int launch=0;
    for(int i=0;i<1130;i++){
        float dt=grid*exp2(float(level));
        float end=min(t+dt,limit);
        vec3 p=ro+rd*(.5*(t+end));
        if(p.y>2830. && rd.y>0.)break;
        float mx=textureLod(bounds,uv(p.xz),float(level)).r;
        if(p.y-.5*abs(rd.y)*(end-t)>mx) {
            t=end;
            if(++launch>=2){level=min(10,level+1);launch=0;}
        }else if(level>0){
            level--;launch=0;
        }else{
            for(int j=0;j<2;j++){
                float b=j==0?.5*(end+t):end;
                vec3 q=ro+rd*b;
                if(q.y<=top(q.xz)){
                    float a=t;
                    for(int k=0;k<7;k++){
                        float m=.5*(a+b);
                        vec3 mp=ro+rd*m;
                        if(mp.y<top(mp.xz)) b=m; else a=m;
                    }
                    return .5*(a+b);
                }
                t=b;
            }
            level=1;
        }
        if(t>=limit)break;
    }
    return FAR;
}
float cloudShadow(vec3 p){
    vec2 q=p.xz+sun.xz*(cloudBase-p.y)/max(.2,sun.y);
    float f=fbm(q/2040.-.007*clock);
    return mix(1.,scene==2?.30:.59,ss(.01,.39,f));
}
vec3 groundLight(vec3 p,vec3 rd,float t){
    float footprint=t*pixel;
    float lev=max(.0,log2(footprint/grid));
    vec3 mat=vec3(0.,textureLod(canopy,uv(p.xz),lev).xy);
    vec2 sh=textureLod(lightmap,uv(p.xz),max(0.,lev-1.)).xy;
    float s=grid*exp2(lev);
    vec2 a=vec2(.59*s,0.);
    vec3 nor=normalize(vec3(textureLod(surface,uv(p.xz-a),lev).r-textureLod(surface,uv(p.xz+a),lev).r,2.*a.x,
                  textureLod(surface,uv(p.xz-a.yx),lev).r-textureLod(surface,uv(p.xz+a.yx),lev).r));
    if(scene==1){
        float f=detail(p.xz);
        vec3 grassN=normalize(vec3(stone(p.xz-a)-stone(p.xz+a),2.*a.x,stone(p.xz-a.yx)-stone(p.xz+a.yx)));
        nor=normalize(mix(nor,grassN,f));
        sh*=1.-f*mat.y*.49;
        mat.y*=1.-f;
    }
    vec2 q=p.xz+vec2(.41,-.57)*p.y;
    float band=ns(vec2(p.y*.112+q.x*.037+fbm(p.xz/22.),q.y*.051));
    float stain=fbm(q/40.);
    float grit=n3(p*.42)*2.-1.;
    vec3 bump=vec3(grit,band,2.*n3(p*.35+71.)-1.);
    bump+=.47*vec3(ns(q/.68),ns(q/.52),ns(q/.81))*(1.-ss(.2,1.2,footprint));
    float vine=ss(.16,.76,nor.y+.21*stain)*(1.-ss(440.,920.,p.y+stain*367.));
    float line=scene==3?1240.:scene==5?451.:scene==4?806.:scene==1?993.:834.;
    float slush=sat((p.y-line+fbm(q/154.)*323.+102.*stain)/584.+.49);
    float snow=ss(.674,.91,slush*.56+nor.y*.56+dot(bump,vec3(.085))-.084*nor.z)*ss(.02,.25,slush);
    vec3 rock=mix(vec3(.056,.061,.068),vec3(.223,.199,.172),sat(.41+.42*stain+.09*band+.09*grit));
    vec3 grass=mix(vec3(.042,.069,.046),vec3(.183,.155,.06),ss(-.36,.43,fbm(p.xz/253.)+stain*.3));
    vec3 base=mix(rock,grass,vine*.88);
    base*=mix(.48,1.,ss(0.,4.,p.y));
    base=mix(base,vec3(.81,.909,1.)*(.96+stain*.087),snow);
    base=mix(base,vec3(.041,.066,.039)*(.22+mat.z*1.36),mat.y);
    nor=normalize(nor+(bump*.29)*(1.-.76*snow));
    float sunlit=sh.r*cloudShadow(p);
    float diffuse=max(0.,dot(nor,sun));
    float rim=pow(sat(1.+dot(rd,nor)),3.)*mat.y;
    vec3 sky=ambient*(.29+.71*nor.y)*sh.g*sh.g;
    vec3 bounce=light*.021*(1.-nor.y*.56)*sh.g;
    return base*(sky+bounce+light*sunlit*(diffuse+.15*rim))+
           light*sunlit*.039*pow(sat(dot(normalize(sun-rd),nor)),19.);
}
// Emission integrated through folded sheets in the high atmosphere.
vec3 aurora(vec3 rd){
    vec3 sum=vec3(0.);
    if(rd.y<.01)return sum;
    int count=quality>0?68:34;
    for(int i=0;i<count;i++){
        float z=(float(i)+jitter)/float(count);
        float h=.89+z*.98;
        vec2 p=h*rd.xz/max(.025,rd.y)+vec2(0.,clock*.034);
        vec2 q=p*.55;
        q+=.46*warp(.88*p+vec2(clock*.033,0));
        float line=sin(q.y*3.2+q.x*1.68+1.4*sin(q.x*2.35+clock*.27)+.43*ns(p+clock*.032)+.071*ns(p*4.6));
        float glow=exp2(-abs(line)*13.)+.13*exp2(-abs(line)*3.);
        float ray=.21+.79*noise(p*vec2(29.,8.)+.13*clock);
        vec3 tint=mix(vec3(.032,.867,.477),vec3(.32,.089,.7),ss(.08,.52,z));
        sum+=tint*glow*ray*ss(.0,.104,z)*exp2(-z*5.4);
    }
    return sum*(14./float(count))*ss(.06,.33,rd.y);
}
vec3 stars(vec3 rd){
    vec2 p=rd.xy/(rd.z+.44);
    vec3 col=vec3(0.);
    for(int i=0;i<3;i++){
        float freq=65.*exp2(float(i));
        vec2 q=p*freq;
        vec3 h=hash(floor(q));
        vec2 dif=fract(q)-(.2+.6*h.xy);
        float rad=max(.00045,pixel*.87)*freq;
        float l=exp(-dot(dif,dif)/(rad*rad));
        col+=mix(vec3(.58,.78,1.),vec3(1.,.85,.71),h.x)*l*pow(h.z,44.)*(.91/exp2(float(i)));
    }
    return col*ss(.017,.31,rd.y);
}
float cumulus(vec3 p,float detail){
    float h=(p.y-cloudBase)/1200.;
    if(h<0.||h>1.)return 0.;
    vec3 q=(p-vec3(13.,0.,-4.)*clock)*vec3(.000672,.00126,.000672)+37.41;
    q+=.352*vec3(n3(q*1.81),n3(q*1.7-14.),n3(q*2.+18.));
    float n=.4*n3(q)+.264*n3(q*2.15+5.12)+.157*n3(q*4.5)+.118*n3(q*9.3)+.061*n3(q*18.9);
    if(detail>.5)n+=.061*(n3(q*33.1)+.66*n3(q*62.1)-.83);
    float threshold=(scene==3?.608:scene==1?.567:.577)+.177*sq((h-.41)*2.3)+.09*(1.-ss(.0,.16,h));
    return max(0.,(n-threshold)*5.6)*ss(.0,.067,h);
}
vec3 skyColor(vec3 ro,vec3 rd,float sunspot){
    float cs=sat(dot(sun,rd)),ds=length(rd-sun);
    float y=max(0.,rd.y);
    vec3 sky=mix(horizon,upper,1.-exp(-y*(night?6.4:7.63)));
    if(night){
        return sky+aurora(rd)+stars(rd);
    }
    vec3 glow=glare*(.17*pow(cs,6.)+.24*pow(cs,36.)+.009/(.002+sq(ds)));
    sky+=glow;
    vec2 wind=rd.xz/max(.019,y)+ro.xz*.000115;
    float cir=fbm(wind*vec2(1.1,3.6)+1.18*fbm(wind*2.7)+clock*.013);
    sky+=ss(-.03,.53,cir)*ss(0.,.21,y)*(.07*horizon+.061*light);
    float sr=scene==4?.013:.009;
    sky+=sunspot*light*(46.*(1.-ss(sr-.001,sr+.001,ds))+.15*exp(-ds*42.));
    float nearT=(cloudBase-ro.y)/max(.001,y);
    if(nearT>34000.)return sky;
    float farT=min(37000.,(cloudBase+1200.-ro.y)/max(.001,y));
    int steps=quality==0?24:quality==1?42:62;
    float stepL=(farT-nearT)/float(steps);
    float T=1.;vec3 L=vec3(0.);
    for(int i=0;i<steps;i++){
        vec3 p=ro+rd*(nearT+stepL*(float(i)+jitter));
        float d=cumulus(p,1.);
        if(d>.0001){
            float tau=0.;
            for(int j=0;j<5;j++){
                float dt=35.*exp2(float(j));
                tau+=cumulus(p+sun*dt,.0)*dt;
            }
            float sunTr=exp(-tau*.014);
            float h=sat((p.y-cloudBase)/1200.);
            vec3 lit=ambient*(.73+.96*h)+light*(.11+.57*sunTr)*(.68+1.55*pow(cs,8.))*(1.-.52*exp(-d*6.));
            lit+=glow*(.17+.66*sunTr);
            float w=1.-exp(-stepL*.009*d);
            L+=w*T*lit;T*=1.-w;
            if(T<.009)break;
        }
    }
    return mix(sky,L+T*sky,exp(-nearT*.000042)*(1.-ss(14000.,33000.,nearT)));
}
// Fractal extinction for low advection fog. The layer can have gaps and an uneven ceiling.
float inversion(vec3 p,float a,float thickness){
    vec3 q=(p-vec3(9.,0.,3.)*clock)*vec3(.00158,.00324,.00158)+14.32;
    float lower=n3(q*.61);
    float ht=(p.y-a)/thickness+.94*(lower-.5);
    float f=.36*lower+.29*n3(q*1.56)+.16*n3(q*3.12)+.10*n3(q*6.44)+.061*n3(q*13.5)+.029*n3(q*29.);
    float l=scene==0?.54:scene==1?.61:scene==2?.57:scene==3?.439:scene==4?.53:.572;
    return sat((f-l-.114*ht*ht)*7.);
}
vec3 aerial(vec3 c,vec3 ro,vec3 rd,float dst){
    float d=min(dst,FAR);
    float cs=sat(dot(rd,sun));
    float a=scene==3?1080.:scene==4?227.:scene==2?563.:scene==1?217.:scene==5?93.:136.;
    float thickness=scene==3?420.:scene==4?135.:scene==2?172.:82.;
    float intensity=scene==3?.007:scene==4?.0026:scene==2?.0029:scene==0?.0016:.0017;
    vec3 beam=glare*(.058*pow(cs,3.)+.19*pow(cs,14.)+.83*pow(cs,96.));
    vec3 fog=haze*.74+beam;
    vec2 hit=(a+vec2(-1.95,1.95)*thickness-ro.y)/(abs(rd.y)<1.e-6?1.e-6:rd.y);
    float startT=clamp(min(hit.x,hit.y),0.,d);
    float stopT=clamp(max(hit.x,hit.y),0.,d);
    float beta=mist*exp(-max(0.,ro.y+rd.y*d*.5)*.00042);
    float T=exp(-startT*beta);
    vec3 L=(1.-T)*fog;
    if(stopT>startT){
        int count=quality==0?19:quality==1?33:56;
        float stepL=(stopT-startT)/float(count);
        for(int i=0;i<count;i++){
            float dist=startT+(float(i)+jitter)*stepL;
            vec3 p=ro+rd*dist;
            float dens=inversion(p,a,thickness);
            float cloud=intensity*dens;
            float w=1.-exp(-stepL*(beta+cloud));
            vec3 scatter=fog;
            if(dens>.0001){
                float li=textureLod(lightmap,uv(p.xz),0.).x;
                float vol=mix(li,1.,ss(0.,1120.,p.y));
                float shadow=0.;
                for(int j=0;j<4;j++){
                    float s=thickness*.127*exp2(float(j));
                    shadow+=inversion(p+sun*s,a,thickness)*s;
                }
                vol*=exp(-shadow*intensity*1.65);
                float ht=(p.y-a)/thickness;
                vec3 cloudy=ambient*(.49+.27*sat(.49+.46*ht))+
                    light*(.037+.435*vol)*(.8+.63*pow(cs,6.))+beam*(.22+.61*vol);
                scatter=mix(fog,cloudy,cloud/(cloud+beta));
            }
            L+=T*w*scatter;T*=1.-w;
            if(T<.008)break;
        }
    }
    return mix(fog,c,exp(-(d-stopT)*beta))*T+L;
}
vec3 scenery(vec3 ro,vec3 rd,float d,float initial,float disk){
    if(d<FAR){
        vec3 p=ro+rd*d;
        vec3 c=groundLight(p,rd,d+initial);
        c=aerial(c,ro,rd,d);
        return mix(c,haze*.74+glare*.58*pow(sat(dot(rd,sun)),37.),ss(12700.,FAR,d));
    }
    vec3 c=skyColor(ro,rd,disk);
    return aerial(c,ro,rd,min(6570.,230./max(rd.y,.01)));
}
vec2 wave(vec2 q,float t){
    vec2 n=vec2(0.);
    vec2 dir=vec2(.46,.89);
    float freq=.176;
    for(int i=0;i<8;i++){
        vec2 p=q*freq+dir*clock*sqrt(freq)*1.1;
        p.y*=1.99;
        vec2 f=fract(p);vec2 id=floor(p);
        float a=rn(id),b=rn(id+vec2(1,0)),c=rn(id+vec2(0,1)),d=rn(id+1.);
        vec2 u=f*f*(3.-2.*f);
        vec2 slope=(vec2(b-a,c-a)+(a-b-c+d)*u.yx)*6.*f*(1.-f);
        n+=slope*(1.-ss(.42,1.50,t*pixel*freq*2.6))*(1.-float(i)*.088);
        freq*=1.97;dir=rot(dir);q=rot(q);n=rot(n);
    }
    return n;
}
vec3 water(vec3 ro,vec3 rd,float dist){
    vec3 p=ro+dist*rd;
    float elev=top(p.xz);
    float speed=noise(p.xz/121.);
    vec2 w=wave(p.xz,dist);
    float amp=scene==0?.004:scene==5?.0032:.009;
    vec3 N=normalize(vec3(w.x*amp,1.,w.y*amp*(1.+speed)));
    vec3 V=reflect(rd,N);V.y=max(.003,V.y);V=normalize(V);
    vec3 ref=scenery(p,V,trace(p,V,FAR),dist,0.);
    float fres=.029+.927*pow(1.-sat(dot(-rd,N)),4.66);
    vec2 sh=textureLod(lightmap,uv(p.xz),max(.0,log2(dist*pixel/grid))).xy;
    float direct=sh.x*cloudShadow(p);
    float caustic=ss(-33.,0.,elev);
    vec3 deep=mix(vec3(.009,.074,.112),vec3(.019,.307,.277),caustic);
    vec3 color=deep*(ambient*.88+light*direct*sun.y*.53);
    float gloss=scene==0?.013:.032;
    float spec=exp(-dot(V-sun,V-sun)/sq(gloss))*(scene==0?5.7:scene==4?5.1:1.5);
    color=mix(color,ref,fres)+spec*direct*light*(.088+.912*fres);
    return aerial(color,ro,rd,dist);
}
void main(){
    weather();
    vec2 fc=gl_FragCoord.xy+offset;
    vec2 st=(2.*fc-res)/res.x;
    pixel=2./(res.x*focal);
    vec3 rd=normalize(forward*focal+right*st.x-cross(forward,right)*st.y);
    jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+offset.x);
    float limit=rd.y<-.00001?min(FAR,-eye.y/rd.y):FAR;
    float d=trace(eye,rd,limit);
    vec3 col;
    if(d>=FAR && limit<FAR)col=water(eye,rd,limit);
    else col=scenery(eye,rd,d,0.,1.);
    if(scene==1){
        vec4 needlesHere=texelFetch(needles,ivec2(gl_FragCoord.xy),0);
        if(needlesHere.w>0. && needlesHere.w<min(limit,d)){
            vec3 p=eye+rd*needlesHere.w;
            vec3 fir=mix(vec3(.036,.053,.031),vec3(.087,.114,.054),ss(-.42,.45,fbm(p.xz/79.)));
            vec3 foliage=fir*needlesHere.x*(ambient*.74+light*(.041+needlesHere.y*1.09*cloudShadow(p)));
            col=mix(col,aerial(foliage,eye,rd,needlesHere.w),needlesHere.z);
        }
    }
    color=weight*vec4(max(col,vec3(0.)),1.);
}
