export const common=`
uniform float tm;
uniform sampler2D fields,shade;
uniform mat4 shadowMatrix;
uniform vec3 sun;
uniform vec2 dims;
float sat(float v){return clamp(v,0.,1.);}
float hash(vec2 x){
 vec3 a=fract(vec3(x.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);
}
float cloud(vec2 p){return textureLod(fields,p,0.).g;}
float shadowAt(vec3 pos){
 vec3 p=(shadowMatrix*vec4(pos,1.)).xyz*.5+.5;
 if(any(greaterThan(abs(p-.5),vec3(.499))))return 1.;
 float falloff=1.-smoothstep(.4,.498,max(abs(p.x-.5),abs(p.y-.5)));
 return mix(1.,smoothstep(-.00046,.00018,textureLod(shade,p.xy,0.).r-p.z),falloff);
}
float pulse(){return smoothstep(9.06,10.25,tm)*(1.+.48*exp(-pow(abs(tm-10.3)*3.,2.))+.075*sin(tm*4.8));}
float awaken(){return smoothstep(8.22,8.92,tm)*(1.+1.6*exp(-pow(abs(tm-8.97)*5.,2.)));}
vec3 blue=vec3(.085,.71,1.54);
vec3 horizon(vec3 ray){
 return mix(vec3(.23,.41,.67),vec3(.73,.54,.84),smoothstep(.0,.6,ray.y))* (.78+.52*max(0.,-ray.x));
}
`
export const solidVert=`
attribute vec3 info;
varying vec3 vP,vN,vInfo,vRock;
uniform float tm;
#ifdef DEBRIS
attribute vec3 origin,flight;
#endif
void main(){
 vec3 p=position;
 vRock=p;
 vec3 n=normal;
 #ifdef DEBRIS
 float t=max(0.,tm-flight.x);
 float k=1.-exp(-t*.71);
 p-=origin;
 vec3 ax=normalize(vec3(sin(origin.y),cos(origin.x),flight.z-.5));
 float a=(flight.y-.51)*3.55*t;
 p=p*cos(a)+cross(ax,p)*sin(a)+ax*dot(ax,p)*(1.-cos(a));
 n=n*cos(a)+cross(ax,n)*sin(a)+ax*dot(ax,n)*(1.-cos(a));
 #ifndef SHELL
 p*=smoothstep(0.,.58,t);
 #endif
 p+=origin+vec3(sign(origin.x)*(.5+flight.y)*12.*k+3.*sin(.84*t+origin.x)*k, (.21+flight.z)*t*1.53+sin(t*.94+origin.x)*k*2.+k*2., k*(flight.z*9.+.4)+t*.39);
 #endif
 vInfo=info;
 vP=(modelMatrix*vec4(p,1.)).xyz;vN=mat3(modelMatrix)*n;
 gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);
}
`
export const solidFrag=common+`
varying vec3 vP,vN,vInfo,vRock;
vec4 tri(vec3 p,vec3 w){
 return texture2D(fields,p.xy)*w.z+texture2D(fields,p.zy)*w.x+texture2D(fields,p.xz)*w.y;
}
vec3 reflSky(vec3 r,float rough){
 vec3 col=mix(vec3(.085,.18,.32),vec3(.27,.46,.77),smoothstep(-.15,.66,r.y));
 col+=vec3(.54,.52,.67)*exp(-abs(r.y-.22)*mix(13.,4.,rough));
 col+=vec3(1.,.85,.64)*pow(max(dot(r,sun),0.),mix(70.,5.,rough))*3.;
 col+=vec3(.5,.73,1.)*pow(max(dot(r,normalize(vec3(.82,.46,-.24))),0.),mix(70.,5.,rough))*2.8;
 return col;
}
void main(){
 vec3 P=vP,V=normalize(cameraPosition-P),N=normalize(vN);
 if(dot(N,V)<0.)N=-N;
 vec3 baseN=N;
 vec3 W=N*N;W*=W;W/=max(.0001,W.x+W.y+W.z);
 int m=int(floor(vInfo.x+.51));
 vec3 rp=vRock;
 #ifdef HILLS
 rp*=.45;
 #endif
 vec4 tex=tri(rp*.051,W),fine=tri(rp*.267+vec3(.21,.1,.11),W),macro=tri(rp*.013+vec3(.4,.55,.3),W);
 float grain=tex.r*.48+fine.r*.31+macro.r*.21;
 float breakup=macro.g*.53+tex.g*.33+grain*.14;
 float fissure=tex.b+.58*fine.b;
 float pat=smoothstep(.51,.72,tex.g*.47+macro.a*.22+fine.g*.15+grain*.16);
 float snow=smoothstep(.39,.56,N.y+(breakup-.5)*1.34+(grain-.5)*1.19+(.5-macro.a)*.24);
 vec3 offset=vec3(.00164,0.,0.);
 vec3 slope=vec3(tri(rp*.051+offset.xyz,W).r,tri(rp*.051+offset.yxz,W).r,tri(rp*.051+offset.yzx,W).r)-tex.rrr;
 slope=4.4*(slope-dot(N,slope)*N);
 slope+=.43*(vec3(tex.r,macro.r,fine.r)-.5);
 vec3 base=vec3(.193,.202,.22);
 float metal=.21,rough=.46,bump=.13;
 float alpha=1.;
 if(m==1||m==2){
   base=m==1?vec3(.44,.205,.078):vec3(.87,.53,.19);
   base=mix(base,vec3(.06,.205,.218),pat*.82);
   metal=.89-.41*pat;rough=.27+.28*pat;bump=.113;
 }else if(m==3){base=vec3(.039,.056,.071);metal=.56;rough=.38;}
 else if(m==11){base=vec3(.22,.29,.37);metal=.77;rough=.28;bump=.12;}
 else if(m==4){
    base=mix(vec3(.009,.082,.196),vec3(.095,.438,.63),smoothstep(.23,.75,breakup));
    base+=vec3(.21,.46,.6)*pow(tex.a,2.)*.48;
    rough=.18;metal=.34;bump=.135;
    snow=smoothstep(.33,.64,N.y+(grain-.5)*1.35+(.5-macro.g)*1.3);
 }else if(m==5||m==6){
    base=vec3(.064,.105,.15)*mix(.45,1.2,macro.a);
    metal=.09;rough=.57;bump=.38;
    snow=smoothstep(.24,.46,baseN.y+(grain-.5)*1.29+(.5-macro.g)*1.27+.43*(tex.a-.5)+(m==5?.36:0.));
 }
 if(m>=7&&m<=10){base=vec3(.013,.056,.098);metal=.42;rough=.14;snow*=.1;bump=.049;}
 if(m!=4&&m!=5&&m!=6&&P.y>69.&&abs(P.x)<10.)snow*=smoothstep(87.,94.,P.y);
 base*=vInfo.y*clamp(.88+1.39*(grain-.5)+.82*(breakup-.5)+.36*(tex.a-.5)-.85*fissure,.16,1.78);
 base=mix(base,vec3(.63,.83,1.02)*(.6+.51*grain),snow);
 metal*=1.-snow;rough=mix(rough,.65,snow);rough+=.22*(tex.r-.5);
 bump=mix(bump,.17,snow);
 N=normalize(N-bump*clamp(slope,vec3(-3.),vec3(3.)));
 float facing=sat(dot(V,N));
 float fr=pow(1.-facing,3.9);
 vec3 refl=reflect(-V,N);
 float diff=dot(N,sun);
 float vis=0.;
 vec3 test=P+baseN*.09+sun*.055;
 vis=(shadowAt(test+vec3(.037,0,0))+shadowAt(test+vec3(-.037,0,0))+shadowAt(test+vec3(0,0,.044))+shadowAt(test+vec3(0,0,-.044)))*.25;
 vec3 key=vec3(1.71,1.43,1.26)*vis;
 vec3 rim=normalize(vec3(.64,.46,-.68));
 vec3 rimLight=vec3(.29,.57,.97);
 vec3 ambient=mix(vec3(.045,.074,.122),vec3(.24,.35,.6),.5+.5*N.y);
 float occl=mix(.43,.94,vis);
 vec3 indirect=ambient*occl;
 vec3 light=indirect+key*max(0.,diff)+rimLight*max(0.,dot(N,rim));
 vec3 F=mix(vec3(.047),base,metal);
 vec3 spec=reflSky(refl,rough)*mix(F,vec3(.78),fr)*(.99-rough*.71)*occl;
 float glint=pow(max(0.,dot(refl,sun)),exp2(9.6-6.5*rough))*(1.06-rough)*9.;
 spec+=glint*key*(F+.095);
 spec+=pow(sat(dot(refl,rim)),53.)*rimLight*(F+.16)*2.4;
 vec3 col=base*light*(1.-.57*metal)+spec;
 if(m==4){
   float vein=sat(fissure*1.7);
   col+=vec3(.004,.05,.13)*(.48+tex.a)*(.37+max(0.,-diff)*.52);
   col+=vec3(.27,.7,1.)*(.54*vein+.42*fr)*(1.-snow);
   col+=vec3(.012,.109,.21)*exp(-abs(P.y+4.)*.17);
   #ifdef SHELL
   float crack=smoothstep(11.94,13.6,tm-.047*length(P-vec3(1.,85.,15.)));
   col+=blue*crack*(.022+pow(vein,2.)*.93);
   alpha=sat(.125+snow*.21+vein*.37+.27*fr+.13*(tex.a-.5));
   #endif
 }
 float power=pulse(),eyes=awaken();
 float d=length(P-vec3(0.,50.,22.));
 vec3 aux=vec3(.011,.33,.93)*power*15./(7.+.68*d*d);
 float ocular=length(vec3(abs(vRock.x)-3.7,vRock.y-4.93,vRock.z-11.75));
 aux+=vec3(.0,.46,1.)*eyes*2.02/(.9+ocular*ocular);
 col+=aux*(.56+base*.74+fr);
 if(m==7)col+=eyes*vec3(.86,4.42,7.31)*(.31+.83*exp(-abs(vRock.y-5.05)*1.4));
 if(m==8){
   float k=length((P-vec3(0,50,0)).xy);
   float v=cloud(P.xy*.16+tm*.096+tex.r*.023);
   float g=sin(6.*k+.82*tm+v*11.);
   float twist=atan(P.y-50.,P.x)-tm*1.3+k*.77;
   float arm=pow(abs(sin(twist*2.+v*7.)),5.);
   float swirl=pow(.5+.5*sin(7.*k+twist*4.+v*9.-tm),4.);
   col+=power*vec3(.035,.5,1.64)*(.24+v*.33+arm*1.2+swirl*1.68+7.5*exp(-k*k*.34)+exp(-abs(k-5.6)*4.));
   col+=vec3(1.)*power*pow(sat(1.-k*.23),2.)*4.6;
 }
 if(m==9)col+=blue*(P.y<26.?.65+.39*sin(tm*2.8+1.):P.y>68.?eyes*1.95:power*1.29);
 if(m==10){float on=smoothstep(vInfo.z,vInfo.z+.076,tm);alpha=on;col=blue*(.13+8.*exp(-abs(tm-vInfo.z)*1.76));}
 gl_FragColor=vec4(col,alpha);
}
`
export const screen=`
varying vec2 vUv;
void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}
`
export const sky=common+`
varying vec2 vUv;
uniform mat3 cam;
uniform float tanF;
vec3 rayat(vec2 uv){return normalize(cam*vec3((uv*2.-1.)*vec2(1.77777778,1.)*tanF,-1.));}
float stars(vec2 p){
 vec2 g=floor(p);float b=hash(g);return smoothstep(.945,1.,b)*exp(-240.*dot(fract(p)-.5,fract(p)-.5))*(.3+1.3*hash(g+47.));
}
void main(){
 vec3 rd=rayat(vUv);
 float alt=max(rd.y,0.);
 vec3 c=mix(vec3(.57,.51,.86),vec3(.12,.096,.31),smoothstep(-.074,.33,rd.y));
 c=mix(c,vec3(.021,.045,.163),smoothstep(.2,.72,rd.y));
 vec2 uv=vec2(atan(rd.x,-rd.z),asin(rd.y));
 vec2 p=rd.xz/(alt+.089);
 float stratus=cloud(p*.05+vec2(tm*.0011,.5))*.52+cloud(p*.11-tm*.0014)*.27+cloud(p*.33)*.21;
 c=mix(c,c*.54+vec3(.025,.024,.069),smoothstep(.44,.77,stratus));
 c+=vec3(.32,.26,.39)*(.35+stratus)*pow(sat(dot(rd,normalize(vec3(-.54,.13,-.81)))),13.);
 c+=(stars(uv*278.)+stars(uv*102.))*smoothstep(.1,.39,alt);
 float band=.31+.091*sin(uv.x*4.+tm*.14)+.06*sin(uv.x*10.)+.17*(cloud(uv*.49+tm*.0031)-.5);
 float dis=uv.y-band;
 float curtain=texture2D(fields,vec2(uv.y*.033,uv.x*.24+uv.y*.044+tm*.002)).a;
 c+=mix(vec3(.064,.58,.49),vec3(.32,.11,.42),smoothstep(.004,.19,dis))*(.17+curtain)*smoothstep(-.068,.022,dis)*exp(-max(0.,dis)*12.)*.67;
 vec3 moon=normalize(vec3(-.399,.269,-1.));
 float ang=length(rd-moon);
 c+=vec3(.88,.85,1.)*(.25*exp(-ang*13.)+.92*(1.-smoothstep(.047,.048,ang))*(.33+.75*cloud(uv*5.1)));
 c=mix(c,horizon(rd),1.-smoothstep(-.05,.155,rd.y));
 gl_FragColor=vec4(c,1.);
}
`
const post=common+`
uniform sampler2D depthMap,src;
uniform mat3 cam;
uniform float tanF;
uniform vec3 eye;
varying vec2 vUv;
vec3 rayat(vec2 uv){return cam*vec3((uv*2.-1.)*vec2(1.77777778,1.)*tanF,-1.);}
float depth(vec2 uv){return .32/(1.-texture2D(depthMap,uv).r*(1.-.32/1300.));}
`
export const mist=post+`
void main(){
 vec3 ray=rayat(vUv);
 float L=min(251.,depth(vUv)*length(ray));vec3 rd=normalize(ray);
 float bliz=1.-smoothstep(3.,8.,tm);
 float jitter=hash(gl_FragCoord.xy);
 float trans=1.;vec3 sum=vec3(0.);
 vec3 tint=horizon(rd);
 for(int i=0;i<22;i++){
   float s=(float(i)+jitter)/22.;
   float z=L*s*s,dist=L*max(.003,s)*.09091;
   vec3 p=eye+rd*z;
   vec2 a=vec2(.006*p.x-.041*tm+.004*p.z,.024*p.y+.007*p.z-.006*tm);
   float vap=cloud(a)*.72+cloud(a*2.74+vec2(0.,tm*.011))*.28;
   float den=(.00215+.021*bliz+.023*exp(-pow(abs(tm-6.95)*1.76,2.)))*smoothstep(.32,.83,vap)*(1.-.78*smoothstep(23.,91.,p.y));
   den+=.011*exp(-abs(p.y-7.)*.088)*(.23+.77*bliz);
   den+=.044*exp(-abs(p.y-10.)*.083)*smoothstep(.4,.79,vap)*smoothstep(103.,178.,eye.z);
   den+=.039*exp(-abs(p.y+6.)*.13)*(1.-smoothstep(.2,2.9,tm));
   float vol=1.-exp(-dist*den);
   float shadow=shadowAt(p);
   vec3 col=mix(vec3(.068,.127,.235),vec3(.317,.458,.61),shadow);
   col+=.74*blue*pulse()*exp(-length(p-vec3(0.,50.,23.))*.084);
   col=mix(col,vec3(.013,.079,.16),1.-smoothstep(-11.,2.,p.y));
   sum+=vol*trans*col;
   trans*=1.-vol;
 }
 gl_FragColor=vec4(sum,trans);
}
`
export const atmos=post+`
uniform sampler2D fog;
vec3 pos(vec2 at){return rayat(at)*depth(at);}
void main(){
 vec2 uv=vUv;
 vec3 rgb=texture2D(src,uv).rgb;
 float z=depth(uv);
 vec3 pv=rayat(uv)*z;
 float L=length(pv);
 vec3 ray=normalize(pv);
 if(z<900.){
  vec3 n=normalize(cross(dFdx(pv),dFdy(pv)));
  float occlusion=0.;
  float rot=hash(gl_FragCoord.xy)*6.283;
  vec2 u=vec2(cos(rot),sin(rot));
  for(int i=0;i<12;i++){
   u=mat2(-.737,-.676,.676,-.737)*u;
   float q=(float(i)+.8)/12.;
   vec2 d=vec2(.5625,1.)*u*(.0019+.051*q*q)*min(1.,130./z);
   vec3 v=pos(uv+d)-pv;float l=length(v);
   occlusion+=max(0.,dot(n,v)/max(l,.001)-.075)*max(0.,1.-l/min(10.,z*.135));
  }
  rgb*=max(.21,1.-occlusion*.173);
  rgb=mix(vec3(.0021,.016,.047),rgb,smoothstep(-17.,-4.,eye.y+pv.y));
  float density=mix(.0021,.00147,smoothstep(43.,110.,eye.y+pv.y*.5));
  vec3 haze=mix(vec3(.07,.155,.29),vec3(.3,.267,.525),smoothstep(93.,334.,L));
  float farLayer=smoothstep(100.,220.,L)*(1.-smoothstep(3.,10.,tm))+smoothstep(96.+max(0.,eye.z-52.),250.+max(0.,eye.z-52.),L);
  rgb=mix(rgb,haze,1.-exp(-L*density-.83*farLayer));
 }
 vec4 veil=texture2D(fog,uv);
 rgb=rgb*veil.w+veil.rgb;
 gl_FragColor=vec4(rgb,1.);
}
`
export const snowVert=`
attribute vec4 flake;
uniform float tm,tanF;
uniform mat4 last;
varying vec3 look;
varying float Z;
void main(){
 float a=flake.w;
 vec3 seed=flake.xyz;
 float l=mix(41.,142.,step(.54,a)),w=tm*1.83+seed.z*18.;
 vec3 speed=vec3(8.+7.*seed.y,-3.1-2.7*seed.x,1.5);
 vec3 movement=speed*tm+vec3(2.*sin(w*.57),2.*sin(w*.92+seed.x*10.),1.4*cos(w*.56));
 vec3 diff=mod(seed*l+movement-cameraPosition+.5*l,l)-.5*l;
 vec3 p=diff+cameraPosition;
 vec4 c=projectionMatrix*viewMatrix*vec4(p,1.);
 vec4 prev=last*vec4(p-speed/60.,1.);
 vec2 travel=clamp((c.xy/max(.1,c.w)-prev.xy/max(.1,prev.w))*vec2(960.,540.)*.49,vec2(-42.),vec2(42.));
 float motion=length(travel);
 vec2 dir=motion>.01?normalize(travel):vec2(1.,0.);
 float size=clamp((.008+pow(seed.z,4.)*.05)*540./tanF/max(.12,c.w),.78,21.);
 float blur=max(0.,10.-c.w)*.72;
 float width=size+blur,len=width+motion*.61;
 c.xy+=(dir*position.x*len+vec2(-dir.y,dir.x)*position.y*width)*vec2(1./960.,1./540.)*c.w;
 gl_Position=c;Z=c.w;
 float f=1.-smoothstep(.37*l,.5*l,length(diff));
 look=vec3(position.xy,f*size/width*sqrt(size/len)*smoothstep(.25,2.8,c.w)*(.37+seed.y*.59));
}
`
export const snowFrag=common+`
uniform sampler2D depthMap;
varying vec3 look;varying float Z;
void main(){
 float z=.32/(1.-texture2D(depthMap,gl_FragCoord.xy/dims).r*(1.-.32/1300.));
 float x=smoothstep(0.,.9,z-Z)*look.z*(1.-smoothstep(.26,1.,length(look.xy)));
 gl_FragColor=vec4(vec3(.69,.88,1.2),x*(.74+.26*(1.-smoothstep(3.,9.,tm))));
}
`
export const blur=`
varying vec2 vUv;
uniform sampler2D src;
uniform vec2 axis;
uniform float high;
void main(){
 vec3 sum=vec3(0.);
 for(int i=-4;i<=4;i++){
   float f=float(i);
   vec3 c=texture2D(src,vUv+axis*f).rgb;
   if(high>.5)c=max(vec3(0.),c-.78);
   sum+=c*exp(-f*f*.124)/4.923;
 }
 gl_FragColor=vec4(sum,1.);
}
`
export const film=common+`
varying vec2 vUv;
uniform sampler2D src,b1,b2,b3,b4,line;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){
 vec2 uv=vec2(vUv.x,1.-vUv.y);
 vec2 p=uv-.5,q=p*dot(p,p)*.0023;
 vec3 color=vec3(texture2D(src,uv+q).r,texture2D(src,uv).g,texture2D(src,uv-q).b);
 vec3 bloom=texture2D(b1,uv).rgb*.23+texture2D(b2,uv).rgb*.26+texture2D(b3,uv).rgb*.33+texture2D(b4,uv).rgb*.41;
 color+=bloom*.81+texture2D(line,uv).rgb*vec3(.11,.23,.29);
 color*=1.04-.84*dot(p,p);
 color=pow(aces(color*vec3(.95,.96,1.015)*.61),vec3(.46));
 color=clamp(1.115*color-.057,0.,1.);
 color+=.014*(hash(gl_FragCoord.xy+fract(tm*13.17)*427.)-.5);
 gl_FragColor=vec4(color,1.);
}
`

export const lens=post+`
uniform mat4 last;
uniform float focus;
void main(){
 vec2 uv=vUv;float z=depth(uv);
 vec3 P=eye+rayat(uv)*z;
 vec4 past=last*vec4(P,1.);
 vec2 velocity=clamp((past.xy/max(.32,past.w)*.5+.5-uv)*dims*.33,vec2(-14.),vec2(14.));
 float r=clamp(abs(1.-focus/z)*min(5.2,131./focus),.48,8.3);
 vec3 sum=texture2D(src,uv).rgb;
 float weight=1.;
 vec2 disk=vec2(.77,.64);
 for(int i=0;i<16;i++){
  disk=mat2(-.737,-.676,.676,-.737)*disk;
  float f=(float(i)+.5)/16.;
  vec2 tap=uv+(disk*(r*sqrt(f))+velocity*(f-.5))/dims;
  float z1=depth(tap);
  float k=.06+.94*smoothstep(.78,1.,z1/z);
  sum+=texture2D(src,tap).rgb*k;
  weight+=k;
 }
 gl_FragColor=vec4(sum/weight,1.);
}
`
