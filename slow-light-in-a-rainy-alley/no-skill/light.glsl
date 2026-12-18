precision highp sampler2DArray;
uniform sampler2DArray tiles;
uniform samplerCube shadow0,shadow1,shadow2;
uniform sampler2D reflection,moonZ;
uniform mat4 moonVP;
uniform float t;
uniform int pass;
uniform vec3 src[3];
uniform vec2 power[3],screen;
varying vec3 P,N;
varying vec4 K;
const vec3 gold=vec3(1.,.396,.113),copper=vec3(1.,.59,.218),rose=vec3(1.,.074,.043);
const vec3 moon=vec3(-.115,.52,-.846);
float sat(float v){return clamp(v,0.,1.);}
vec4 field(vec2 v){return texture(tiles,vec3(v,12.));}
float sq(float a){return a*a;}
float vis(samplerCube map,vec3 v,float d){
 float e=.023+.0036*d;
 vec3 a=vec3(.72,-.43,.66)*e;
 vec2 z=vec2(texture(map,v+a).x,texture(map,v-a).x);
 return dot(smoothstep(vec2(d-2.*e),vec2(d-.47*e),z*64.),vec2(.5));
}
float gate(float d,int i){
 vec2 phases=5.*(t-power[i])-d;
 return smoothstep(0.,.055,phases.x)-smoothstep(0.,.055,phases.y);
}
float highlight(vec3 n, vec3 l, vec3 v,float rough){
 float q=max(0.,1.-dot(n,normalize(l+v)));
 return 1./sq(1.+q/(.0015+.042*rough*rough));
}
vec3 direct(int i,samplerCube map,vec3 po,vec3 n,vec3 v,vec3 albedo,float d,float rough,float shine,vec3 flux){
 vec3 l=src[i]-po;float a=length(l),path=a+d;
 vec2 f=5.*(t-power[i])-path;
 if(f.x<=0.||f.y>.06)return vec3(0.);
 float light=gate(path,i);
 vec3 L=l/max(a,.0001);
 float nl=dot(L,n),occ=vis(map,-l,a);
 float luminous=highlight(n,L,v,rough)*shine*(.36+.64*sat(nl));
 float front=exp(-abs(f.x-.048)*13.)*6.88;
 vec3 rgb=albedo*(max(nl,0.)+.094)+luminous;
 float rolloff=1.-.72*exp(-a*.49)+2.6*smoothstep(9.,29.,a);
 rgb*=rolloff;
 return flux*(rgb+front*(albedo+.34)*(.58+smoothstep(.2,6.,a))*vec3(1.,1.68,2.7))*occ*light/(a*a+4.7);
}
// Intersection of a camera ray with the prolate spheroid, in metres.
// r + |eye + r*dir - source| = s, so r = (s² - D²) / 2(s - dir.focus).
vec3 air(int i,samplerCube map,vec3 dir,float stop,vec3 tint){
 vec3 delta=src[i]-cameraPosition;
 float D=length(delta),l=dot(dir,delta);
 vec2 s=(t-power[i])*5.;
 if(s.x<D||s.y>stop+length(stop*dir-delta)+.3)return vec3(0.);
 float r=(s.x*s.x-D*D)/max(.0001,2.*(s.x-l));
 float b=s.y<D?0.:(s.y*s.y-D*D)/max(.0001,2.*(s.y-l));
 float end=min(r,stop),extent=max(0.,end-b);
 float side=s.y>D?b:r;
 vec3 shell=side*dir-delta;
 float ds=length(shell);
 vec3 p=shell+src[i];
 float radiance=0.;
 if(side<=stop&&ds<43.){
 vec4 cloud=field(p.xz*.116+p.y*vec2(.087,.069)-t*.018);
 float m=cloud.r*cloud.g*1.77;
 float tracing=exp(-abs(stop-side-.138)*2.7);
 float haze=.027+m*m*.42+.54*exp(-abs(p.y-.53)*1.4);
 float incidence=1.+dot(dir,shell)/max(ds,.01);
 float density=1./(.361+incidence);
 float o=smoothstep(ds-.12,ds,64.*texture(map,shell).r);
 radiance=o*haze*density*(s.y>D?.46:1.)*smoothstep(0.,.13,side)*smoothstep(0.,.099,stop-side)*(3.15+tracing*39.)/(18.+ds*ds*.24);
 }
 float q=max(0.,D*D-l*l);
 float nearRay=clamp(l,b,max(b,end));
 vec3 a=dir*nearRay-delta;
 float glow=min(1.,extent/(1.+sqrt(q)))*1.29/(2.4+dot(a,a)*1.65);
 glow*=.381;
 if(extent>0.&&l>0.){
 float halo=exp(-sqrt(q)*2.5)*min(1.,extent)*smoothstep(-.2,.12,end-l+.16);
 glow+=halo*1.45;
 }
 // A lower layer of fog lies across the lane. Integrate the lit
 // chord only, clipped by both the arrival and extinction surfaces.
 if(extent>.01&&stop>6.&&pass!=2){
 float x=.5*(b+end);
 vec3 hit=dir*x-delta;
 float height=abs(cameraPosition.y+dir.y*x-.54);
 float shadow=smoothstep(length(hit)-.11,length(hit),texture(map,hit).r*64.);
 float fog=.58;
 float depth=1.-exp(-extent*.103);
 glow+=depth*shadow*(.065+.26*fog*fog)*exp(-height*.799)*smoothstep(6.,10.,stop);
 }
 return tint*(radiance+glow*.56);
}
vec3 sky(vec3 dir){
 float h=sat(dir.y+.06);
 vec2 uv=dir.xz/(.26+abs(dir.y));
 vec4 noise=field(uv*.213+vec2(.0012*t,0));
 vec3 col=mix(vec3(.138,.28,.449),vec3(.009,.026,.084),smoothstep(.0,.712,h));
 col*=.72+noise.x*.41+noise.y*.146;
 float r=length(dir-moon);
 col+=vec3(.47,.72,1.)*(.009/(.013+r*r)+2.13*(1.-smoothstep(.037,.038,r)));
 col+=vec3(.75,.87,.99)*smoothstep(.94,1.,noise.a)*h*.8;
 return col;
}
void main(){


 vec3 view=cameraPosition-P;
 float d=length(view);
 vec3 v=view/d;
 int k=int(K.a+.5);
 vec3 col=vec3(0.);
 if(k==20){col=sky(-v);d=80.;}
 else{
 vec3 n=normalize(N);if(dot(n,v)<0.)n=-n;
 vec3 norm=n;
 vec3 alb=K.rgb;
 float shine=.065,rough=.7;
 vec2 mirrorUV=gl_FragCoord.xy/screen;
 mirrorUV.x=1.-mirrorUV.x;
 vec3 a=abs(n);
 vec3 tangent=a.x>a.z?vec3(0,0,1):vec3(1,0,0);
 vec3 bitangent=vec3(0.,1.,0.);
 if(a.y>.72){tangent=vec3(1,0,0);bitangent=vec3(0,0,1);}
 vec2 uv=vec2(dot(P,tangent),dot(P,bitangent));
 float pool=0.;vec2 delta=vec2(0.);
 if(k<=5){
 float scale=k==0?4.44:k==1?2.98:k==2?4.73:k==3?1.05:2.24;
 vec4 base=texture(tiles,vec3(uv/scale,float(k*2)));
 vec4 bump=texture(tiles,vec3(uv/scale,float(k*2+1)));
 vec4 wear=field(uv*.132);
 rough=base.a;
 alb*=base.rgb*1.52*(.76+.43*wear.r);
 if(k==1||k==2)alb*=.56+.44*smoothstep(.16,2.44,P.y+wear.g);
 delta=bump.xy*2.-1.;
 if(k==0){
 float wet=field(P.xz*vec2(.176,.236)+.21).r;
 pool=smoothstep(.514,.589,.35*wear.r+.69*wet+.123*(.59-bump.a));
 pool=max(pool,1.-smoothstep(.45,1.21,length(P.xz-vec2(.06,4.012))));
 shine=.64;rough=.283+.21*base.a;
 delta*=.72-.707*pool;
 alb*=.82-.47*pool;
 }else{
 shine=k==4?.195:.053;
 delta*=k==1?.74:.61;
 }
 n=normalize(n+tangent*delta.x+bitangent*delta.y);
 }else if(k==6){shine=.34;rough=.34;}
 else if(k==13||k==7||k==15){shine=1.31;rough=.13;}
 if(k==19){alb=vec3(.59);shine=.28;}
 vec3 key=(moonVP*vec4(P,1.)).xyz*.5+.5;
 float shade=smoothstep(key.z-.003,key.z-.0007,texture(moonZ,key.xy).r);
 float up=sat(n.y*.67+.48);
 float openness=.53+.47*smoothstep(.04,2.,P.y);
 vec3 env=vec3(.072,.137,.248)*(.43+up*.8)*openness+vec3(.023,.031,.052);
 float rim=pow(1.-sat(dot(n,v)),4.);
 col=alb*(env+vec3(.311,.544,.941)*shade*(sat(dot(n,moon))+.06));
 col+=vec3(.31,.575,.94)*shine*(highlight(n,moon,v,rough)*shade*2.36+rim*.195*up);
 if(k==7||k==13||k==15){
 vec3 ref=reflect(-v,n);
 if(k==13)col+=vec3(.38,.45,.52)*pow(sat(abs(ref.x)),23.)*smoothstep(-.4,.56,ref.y+.28);
 col+=sky(ref)*(.076+.49*rim)*(.31+smoothstep(.06,.51,ref.y));
 }
 if(k==8)col=K.rgb*1.39;
 if(k==14)col=K.rgb*1.87;
 if(k==10||k==11||k==12){
 int id=k-10;float path=length(src[id]-cameraPosition);
 vec3 rgb=id==0?vec3(1.,.705,.422):id==1?vec3(1.,.646,.29):K.rgb*vec3(1.,.41,.42);
 col=col*.34+rgb*(id==2?6.9:17.)*gate(path,id);
 }else if(k==9&&pass==0){
 col=texture(reflection,mirrorUV).rgb*vec3(.83,.77,.675);
 }else{
 col+=direct(0,shadow0,P,n,v,alb,d,rough,shine,gold*91.);
 col+=direct(1,shadow1,P,n,v,alb,d,rough,shine,copper*39.);
 col+=direct(2,shadow2,P,n,v,alb,d,rough,shine,rose*31.);
 }
 #ifdef ROAD
 vec2 bend=(delta*.029+vec2(0.,.004)*(field(P.xz*.33).b-.5))*(1.-.9*pool);
 vec2 tc=clamp(mirrorUV+bend,vec2(.002),vec2(.998));
 vec3 bounce=texture(reflection,tc).rgb;
 bounce=mix(bounce,.5*(texture(reflection,tc+vec2(.001,.007)).rgb+texture(reflection,tc-vec2(.001,.007)).rgb),.5*(1.-pool));
 float F=pow(1.-sat(v.y),3.);
 float wetness=mix(.089+.27*F,.419+.52*F,pool);
 col=mix(col,bounce,wetness);
 #endif
 // silver aerial perspective and low pearlescent banks in the alley
 float fog=1.-exp(-d*.019);
 float vapor=field(P.xz*.035+P.y*.016+vec2(.019,-.008)*t).x;
 float layer=exp(-abs(P.y-.26)*.81)*sq(vapor)*1.39;
 col=mix(col,vec3(.045,.108,.205)*(.65+.57*vapor),sat(fog*(.76+layer)));
 }
 if(d>3.&&k!=20){
 float mist=field(P.xz*vec2(.045,.075)+vec2(.031*t,-.002*t)+.51).g;
 col+=vec3(.042,.09,.136)*smoothstep(2.,15.,d)*exp(-1.44*abs(P.y-.484))*pow(mist,3.)*1.74;
 }
 col+=air(0,shadow0,-v,d,gold*1.13);
 col+=air(1,shadow1,-v,d,copper*.83);
 col+=air(2,shadow2,-v,d,rose*.66);
 gl_FragColor=vec4(col,1.);
}
