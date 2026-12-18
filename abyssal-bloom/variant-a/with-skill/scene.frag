uniform float T;
uniform sampler2D randTex,first,second,letters;
uniform float blend;
uniform int chapter;
#define sat(x) clamp(x,0.,1.)
#define S smoothstep
const float tau=6.2831853;
const vec2 asp=vec2(1.777778,1.);
float sq(float x){return x*x;}
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float hash(float x){
 vec3 v=fract(x*vec3(.1031,.1030,.0973)); v+=dot(v,v.yzx+33.33);
 return fract((v.x+v.y)*v.z);
}
float noise(vec3 p){
 vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 vec2 uv=i.xy+f.xy+vec2(37,113)*i.z+.5;
 vec2 v=textureLod(randTex,uv/512.,0.).rg;
 return mix(v.x,v.y,f.z);
}
float rock(vec3 p){
 return noise(p)+.48*noise(2.13*p)+.23*noise(4.31*p)+.11*noise(9.3*p);
}
vec3 eye;
mat3 basis;
float F=1.86;
void camera(){
 float a=T*.25,roll=.038*sin(1.32*T);
#if SCENE==1
 eye=vec3(-.42*cos(3.9*a),2.67-1.48*a+.085*sin(6.*a),-4.65+5.9*a);
 vec3 aim=vec3(.32*sin(T),eye.y-1.35+.98*a,eye.z+7.);
#elif SCENE==2
 eye=vec3(.68*sin(1.24*T-1.7),.15*sin(1.7*T),-2.9+2.81*a);
 vec3 aim=vec3(.13+.22*cos(T),.22+.64*a*a,4.3);
 roll*=1.62;
#else
 float theta=.296*a-.187;
 eye=vec3(sin(theta)*(10.+4.*a),1.94+3.03*a,6.-cos(theta)*(10.+4.*a));
 vec3 aim=vec3(0,2.13+.6*a,6.);
#endif
 vec3 z=normalize(aim-eye),x=normalize(cross(vec3(0,1,0),z));
 x=cos(roll)*x+sin(roll)*cross(z,x);
 basis=mat3(x,cross(z,x),z);
}
vec4 project(vec3 p){
 p=(p-eye)*basis;
 return vec4(F*p.xy/asp,p.z-.16,p.z);
}
#if SCENE==1
const vec3 haze=vec3(.003,.155,.217);
#elif SCENE==2
const vec3 haze=vec3(.002,.009,.072);
#else
const vec3 haze=vec3(.001,.016,.038);
#endif
vec3 fog(vec3 c,float d){
 return mix(haze,c,exp(-d*(SCENE==1?.088:.106)));
}
vec4 reef(float i,float side){
 float id=i+side*42.,h=hash(id+5.);
 float z=i*3.9+side*.83;
#if SCENE==1
 return vec4(side*(3.94+.56*sin(.64*z)+.35*h),1.18+2.64*hash(id),z,id);
#else
 return vec4(side*(5.1+.81*cos(.56*z)),1.25+5.35*hash(id),z,id);
#endif
}
vec3 root(vec4 base,float row){
 return base.xyz+vec3(-sign(base.x)*(1.83+.51*row),-base.y*(.16+.56*row),row*1.66-.89);
}
#ifdef VS
#define ID gl_InstanceID
#define V gl_VertexID
out vec3 color;
out vec2 uv;
out float alpha;
flat out float index;
#else
in vec3 color;
in vec2 uv;
in float alpha;
flat in float index;
out vec4 outC;
#endif
#if PASS==3 || PASS==4
vec3 J,tint,accent;
float radius,pulse,seed,width,height;
mat3 axis;
void jelly(float i){
 seed=i*17.13;
 float r=hash(seed+4.),h=hash(seed+8.),g=hash(seed+1.);
 float t=T+.7;
 pulse=sin(t*3.25+seed);
 width=.93-.123*pulse;
 height=.78+.131*pulse;
#if SCENE==2
 J=vec3((r-.5)*23.,(h-.5)*12.,8.+9.*g);
 radius=.36+.62*hash(seed+2.);
 if(i==21.) {J=vec3(3.1,1.87,5.5);radius=.62;}
 if(i==22.) {J=vec3(-3.88,1.64,5.1);radius=.57;}
 if(i==23.) {J=vec3(2.78,-.31,3.9);radius=.67;}
 if(i==24.) {J=vec3(-2.41,.17,3.12);radius=.725;}
 if(i==25.) {J=vec3(.49,.77,2.77);radius=1.015;}
 tint=vec3(.014,.63,1.24);accent=vec3(.54,.068,1.);
 if(mod(i,3.)==0.){tint=vec3(1.08,.034,.306);accent=vec3(.61,.085,1.);}
 if(mod(i,3.)==2.){tint=vec3(1.,.42,.027);accent=vec3(1.,.09,.042);}
#else
 J=vec3((r-.5)*15.,2.35+5.5*h,4.+10.*g);
 radius=.22+.52*hash(seed+2.);
 tint=vec3(.01,.26,.34);accent=vec3(.01,.065,.12);
#endif
 J+=vec3(.25*sin(1.23*t+seed),(.21+.12*r)*(T-2.)-.091*cos(t*3.25+seed),.18*cos(t+seed));
 vec3 y=normalize(vec3(.32*sin(t*.88+seed),1.,.23+.21*cos(t+seed)));
 vec3 x=normalize(cross(y,vec3(0,0,1)));
 axis=mat3(x,y,cross(x,y));
}
#endif
#ifdef VS
void main(){
 camera();
 float i=float(ID),v=float(V/2),k=float(V%2)*2.-1.,r=hash(i+99.),g=hash(i+4.),h=hash(i+8.);
#if PASS==2
 const int count=SCENE==1?640:26;
 float group=float(ID/count),side=mod(group,2.)*2.-1.;
 vec4 base=reef(floor(group/4.)-1.,side);
 float row=mod(floor(group/2.),2.);
 vec3 p=root(base,row);
 float b=float(ID%count),w;
#if SCENE==1
 float u=v*.1;
 vec3 col=mix(vec3(.84,.031,.084),vec3(.93,.39,.034),hash(group*3.+7.));
 if(b<364.){
  float scale=.74+.59*hash(group+5.);
  float ang=side*.66,ph=hash(group)*2.-1.;
  vec2 q=vec2(0);
  float len=.63,thick=.049,num=b;
  for(int j=0;j<6;j++){
   float f=num<1.?u:1.;
   q+=rot(ang)*vec2(0,len*f);
   if(num<1.)break;
   ang+=(mod(num-1.,3.)-1.)*.65+.31*(hash(ang+group+float(j))-.5)-.17*ang;
   num=floor((num-1.)/3.);
   len*=.729;thick*=.691;
  }
  q+=.051*sin(q.yx*12.+ph)+.025*sin(q*22.);
  q.x+=.07*q.y*sin(2.*q.y+T+group);
  q*=scale;
  p+=vec3(q.x,q.y,ph*q.x+.12*sin(q.y*5.+group));
  w=thick*(1.-.41*u);
  vec2 edge=rot(ang)*vec2(k*w,0);
  p.xy+=edge;
  color=col*(.09+.72*sat(q.y*.67)+.24*r+.21*k)+.012;
 }else{
  p+=vec3(-side*.14,.18,.29);
  float a=h*tau,l=sqrt(g);
  vec3 dir=vec3(l*cos(a),sqrt(1.-g),l*sin(a));
  p+=dir*(.265+(.27+.25*r)*u);
  p.x+=.12*u*sin(3.*u+2.*T+group+g);
  p.y+=u*.15;
  w=.011+.017*S(.72,.91,u)-.019*S(.91,1.,u);
  p+=basis[0]*k*w;
  color=mix(vec3(.21,.011,.094),vec3(.84,.059,.195),u)+mix(vec3(.71,.49,.064),vec3(.15,.86,.72),hash(group+16.))*S(.77,.93,u);
  color*=.51+.49*g;
 }
#else
 float u=v/35.,a=b*2.4,sz=(.45+g)*(.97+2.62*hash(group+1.));
 p.x+=side*.72;
 p.y=max(.02,base.y-1.91-row*1.45);
 if(p.z< -1.5)p.x+=side*.92;
 p+=vec3(cos(a),0,sin(a))*(.39+.73*u)*h;
 p.y+=u*sz;
 p.x+=u*.32*sin(5.*u+T*1.36+group)+.08*sin(10.*u+T+a);
 p.z+=u*.35*sin(6.*u+T*.91+group);
 w=(.033+r*.092)*pow(max(0.,sin(3.14*u)),.55);
 p+=vec3(cos(a+u*8.),0,sin(a+u*8.))*k*w;
 color=vec3(.012,.51+.34*r,.37+.42*g)*(.19+.38*h+.39*sin(a+u*8.))*(.5+u);
#endif
 gl_Position=project(p);
 color=fog(color,length(eye-p));
 uv=vec2(k,u);
#elif PASS==3
 jelly(floor(i/44.));
 float u=v/72.,a=mod(i,44.)*2.4+seed,ph=T*2.6+seed;
 bool frill=mod(i,44.)<7.;
 float l=frill?1.52+.82*r:1.22+2.35*g;
 float y=l*u,rad=frill?.18+.108*sin(9.*y+ph+a):(.57+.355*h)*mix(width,.68,u);
 a+=y*(frill?1.7:.31)+.18*sin(5.*y-ph);
 vec3 p=vec3(rad*cos(a),-.06-y,rad*sin(a));
 p.x+=.169*y*sin(ph*.49-y*1.7)+.079*sin(6.*y+ph+a)*u;
 p.z+=.23*sin(3.*y+ph)*u;
 float w=frill?.068+.096*sq(sin(19.*y+a+T*2.)):.005+r*.008;
 w*=1.-.74*u;
 p+=basis[0]*k*w+.035*sin(y*vec3(19,8,22)+ph+a)*(frill?1.:.2);
 gl_Position=project(J+radius*axis*p);
 uv=vec2(k,u);
 color=mix(tint,accent,.38+.37*sin(a))*(.57+.32*sin(7.*y-ph)+.35*r);
 alpha=exp(-.093*length(J-eye))*(1.-.71*u);
 index=frill?y+1.:-1.;
#elif PASS==4
 jelly(i);
 index=i;
 uv=vec2((V==1||V==4||V==2)?1.:-1.,V==0||V==1||V==3?-1.:1.)*1.48;
 gl_Position=project(J+radius*(basis*vec3(uv,0)));
#elif PASS==5
 vec3 p=vec3(26.*r-13.,14.*g-6.,21.*h-7.);
 p+=vec3(.24*sin(T+i),T*(.086+.175*r)+.062*sin(i+2.*T),.15*sin(i+T));
 gl_Position=project(p);
 float d=gl_Position.w,l=hash(i*4.47);
 gl_PointSize=clamp((4.+l*27.)/d,1.5,29.);
 alpha=(.16+1.19*pow(l,4.))*(.61+.39*sin(2.7*T+i))*S(.4,2.6,d)*(1.-S(9.,16.,d));
 color=mix(vec3(.32,.94,1.),vec3(1.,.75,.35),pow(g,6.));
#elif PASS==6
 float school=floor(i/28.),s=mod(school,2.)*2.-1.;
 vec3 p=vec3(s*(T*1.08-2.)+5.3*(r-.5),1.73+school*.76+g-.5,4.+school*2.+h*2.);
 float u=v/11.;
 vec3 q=vec3(s*(.5-u),k*(.14*sin(pow(u,.65)*4.)+.25*S(.77,1.,u)),.16*sin(14.*T+i+5.*u)*u);
 p+=q*(.19+.31*h)+vec3(0,.09*sin(i+3.*T)+.32*sin(p.x),0);
 gl_Position=project(p);
 color=fog(vec3(.002,.012,.035),length(eye-p)*.61);
#else
 uv=vec2(V==1?2.:0.,V==2?2.:0.);
 gl_Position=vec4(uv*2.-1.,0,1);
#endif
}
#else
#if PASS==1
vec2 nearer(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec2 map(vec3 p){
 float n=rock(p*1.69)-.91;
 float floorY=.16*sin(p.z*2.+p.x)+.097*n;
 vec2 res=vec2(p.y-floorY,0.);
 float side=sign(p.x);
 float i=floor((p.z-.83*side)/3.9+.5);
 vec4 base=reef(i,side);
 vec3 q=p-base.xyz;
 float d=length(q.xz);
#if SCENE==1
 float r=2.04-.33*q.y/base.y+.175*sin(q.y*8.+n*2.)+.115*cos(q.y*15.+q.z);
 float wall=max(d-r,q.y+.13*d*d);
 res=nearer(res,vec2(wall+.37*n,1.));
 for(int j=0;j<3;j++){
  vec3 a=q+vec3(side*(1.95+.2*float(j)),base.y*(.1+.336*float(j)),.52*cos(3.*float(j)+base.w));
  if(j<2){
   vec3 anchor=p-root(base,float(j));
   float dome=length((anchor+vec3(0,.21,0))*vec3(.91,1.39,.95))-.652;
   res=nearer(res,vec2(dome+.168*n,1.));
  }
  float b=length(a*vec3(1.,1.34,1.))-(.39+.31*hash(base.w+float(j)+9.));
  res=nearer(res,vec2(b+.15*n,2.+float(j)));
 }
#else
 float r=1.76-.23*q.y+.18*sin(q.y*3.+n);
 float wall=max(d-r,q.y+.69*d);
 res=nearer(res,vec2(wall+.54*n,1.));
 vec2 a=vec2(abs(p.x)-2.04,p.z);
 vec2 cell=floor(a/.68+.5);
 vec2 l=a-.68*cell;
 float id=dot(cell,vec2(21,3))+side*53.;
 l+=.085*vec2(sin(id*5.),cos(id*7.))+.053*sin(p.y*3.+id);
 float h=-.1+sq(hash(id))*(.51+1.94*sat(1.-.32*abs(cell.x)));
 float w=.069+.136*hash(cell.y*13.+cell.x);
 float rim=length(l)+.033*sin(p.y*12.+cell.y)+.046*n;
 float tube=max(abs(rim-w)-.045,abs(p.y-h*.5)-h*.5);
 res=nearer(res,vec2(tube,2.+sat((p.y-h+.23)/.23)));
#endif
 res=nearer(res,vec2(max(6.4-abs(p.x)+.81*n, p.y-4.7+2.*sin(p.z*.7)+n),1.));
 return res;
}
float caustic(vec2 x){
 vec3 q=vec3(x,T*.54);
 q.xy+=.86*vec2(noise(q),noise(q+52.));
 float a=noise(q*2.)-.5,b=noise(q*1.42+2.)-.5;
 return exp(-16.*abs(a))+.59*exp(-20.*abs(b));
}
vec3 shade(vec3 p,float mat,float d,vec3 rd){
 float e=.004+.00076*d;
 vec2 k=vec2(1,-1);
 vec3 n=normalize(k.xyy*map(p+k.xyy*e).x+k.yyx*map(p+k.yyx*e).x+k.yxy*map(p+k.yxy*e).x+k.xxx*map(p+k.xxx*e).x);
 vec3 L=normalize(vec3(.46,1.,.25));
 float ao=.38+.62*sat(map(p+n*.29).x/.28);
 float sun=sat(.09+.91*dot(n,L))*sat(.21+map(p+L*.62).x*1.4);
 float grain=rock(p*14.);
 float ca=caustic(p.xz-L.xz*p.y);
 float rim=pow(1.-sat(-dot(rd,n)),3.);
 vec3 c;
#if SCENE==1
 vec3 stone=mix(vec3(.027,.074,.145),vec3(.14,.46,.356),sat(1.4*grain-.83));
 c=mat==0.?vec3(.27,.44,.41)*(.82+.15*sin(p.x*21.+grain+sin(p.z*4.))):stone;
 if(mat>=2.){
  float a=rock(p*6.2+n*.29);
  float ridge=S(.22,.72,abs(sin(10.6*a)));
  c=mix(vec3(.88,.156,.083),vec3(.96,.61,.16),mat==2.?1.:0.);
  c*=.21+.82*ridge;
  c+=vec3(.11,.021,.006)*rim;
 }
 c*=ao*(vec3(.094,.236,.38)+(1.42+1.76*ca)*sun*vec3(.92,1.,.86))*(.42+.68*grain);
 c+=vec3(.10,.32,.33)*rim*ao*.36;
#else
 c=vec3(.021,.054,.115)*(.28+sun*(1.1+ca))*ao*grain;
 float life=pow(sat(grain-.46),7.)*(.63+.43*sin(3.*T+p.z+p.x));
 c+=vec3(.06,.55,.92)*life;
 if(mat>=2.){
  float glow=pow(mat-2.,3.)*(1.04+.66*sin(p.z*2.+T*3.+p.x));
  c+=vec3(.015,1.29,.84)*(glow*(1.+rim)*2.+.087*grain);
 }
#endif
 return fog(c,d);
}
vec3 ocean(vec3 rd,float d,vec3 base){
 vec3 L=normalize(vec3(SCENE==3?.08:.34,.52,1.));
 float sun=sat(dot(rd,L)),depth=1.-exp(-d*.084);
 float y=sat(rd.y+.49);
 float shaft=0.;
 for(int j=0;j<52;j++){
  float s=(float(j)+.5)*min(24.,d)/52.;
  vec3 p=eye+rd*s;
  vec2 x=p.xz-p.y*L.xz/L.y;
  x.x+=.24*sin(T*.67+x.y*.19);
  float n=noise(vec3(x*vec2(.59,.14),T*.23));
  float b=noise(vec3(x*vec2(2.12,.36),T*.35));
  shaft+=sq(sat((n*.67+b*.33-.38)*2.5))*(.4+1.5*exp(-s*.14));
 }
 shaft/=52.;
#if SCENE==1
 vec3 top=vec3(.065,.58,.61),ray=vec3(.32,.56,.48);
#elif SCENE==2
 vec3 top=vec3(.005,.034,.205),ray=vec3(.003,.054,.308);
#else
 vec3 top=vec3(.003,.189,.214),ray=vec3(.079,.61,.58);
#endif
 vec3 sky=mix(haze*.34,top,sq(y)*(.46+.8*pow(sun,6.)));
 float glint=pow(sun,55.);
 if(rd.y>.06){
  vec2 x=eye.xz+rd.xz*(SCENE==1?3.8:7.)/rd.y;
  float w=rock(vec3(x*vec2(1.1,1.8),T*.62));
  float spark=pow(sat(1.7*w-1.23),4.);
  sky*=1.+S(.16,.6,rd.y)*(w-1.+spark)*(SCENE==1?1.35:.54);
  sky+=ray*glint*(.58+1.9*spark);
 }
 vec3 c=d>=32.?sky:base;
 c+=depth*ray*(.13+pow(sun,7.)*3.7)*shaft;
 return c;
}
#endif
#if PASS==4
float bell(vec3 p){
 float a=atan(p.z,p.x);
 float r=width*(1.+.022*cos(12.*a)+.007*sin(36.*a));
 float edge=-.095+.061*cos(12.*a)+.021*sin(36.*a);
 return max((length(p/vec3(r,height,r))-1.)*.72,edge-p.y);
}
vec3 shell(vec3 p,vec3 d){
 float a=atan(p.z,p.x);
 float y=p.y/height;
 float edge=p.y+.095-.061*cos(12.*a)-.021*sin(36.*a);
 float fr=pow(1.-sat(abs(dot(d,normalize(p/vec3(sq(width),sq(height),sq(width)))))),2.);
 float rad=length(p.xz);
 float ribs=sq(sq(.5+.5*cos(12.*a+.44*sin(11.*y))));
 float lines=exp(-18.*abs(sin(6.*a+.29*sin(8.*y))))*S(.12,.51,rad);
 float rim=S(.79,1.,rad/width);
 float lace=rim*exp(-33.*abs(edge))*(.67+.48*cos(64.*a));
 float flecks=S(.72,.87,noise(p*44.))*(.22+ribs);
 float ring=exp(-42.*abs(y-.17-.073*cos(a*12.)));
 float face=mix(.11+.33*rim,1.,S(0.,.008,edge));
 vec3 c=tint*(face*(.035+.28*fr+.071*ribs+.75*lines+flecks*1.58)+1.36*lace);
 c+=accent*(face*(.052+.14*ribs+.22*fr+.41*ring)+lace);
 return c+vec3(.34,.52,.53)*(face*(lines+fr*.23)+lace);
}
vec4 medusa(){
 jelly(index);
 vec3 o=(eye-J)*axis/radius;
 vec3 d=normalize(basis*vec3((gl_FragCoord.xy/vec2(640,360)-1.)*asp,F))*axis;
 float t=-dot(d,o);
 vec3 q=o+t*d;
 float foggy=exp(-length(J-eye)*.083);
 float nearT=-1.3,farT=1.3;
 for(int i=0;i<36;i++){
  nearT+=bell(q+nearT*d)*.87;
  farT-=bell(q+farT*d)*.87;
  if(nearT>farT)break;
 }
 vec3 c=vec3(0);
 float opacity=0.;
 if(nearT<farT){
  float a=S(0.,.16,farT-nearT);
  vec3 front=q+d*nearT,back=q+d*farT;
  c=(shell(front,d)+.48*shell(back,d))*a;
  opacity=.42*a;
  float organ=0.;
  for(int j=0;j<28;j++){
   vec3 p=q+d*mix(nearT,farT,(float(j)+.5)/28.);
   float r=length(p.xz),y=p.y/height;
   float gut=r-.34-.11*sin(4.*atan(p.z,p.x)+3.*y)-.1*cos(7.*y);
   organ+=exp(-27.*abs(gut)-6.*abs(y-.37));
  }
  c+=accent*organ*(.54+.16*pulse);
 }
 c+=tint*.106*exp(-2.4*dot(q,q));
#if SCENE==3
 c*=.52;opacity*=2.22;
#endif
 return vec4(c*foggy*(1.+.17*pulse),opacity);
}
#endif
#if PASS==7
vec3 film(sampler2D s){
 vec3 c=textureLod(s,uv,0.).rgb;
 for(int i=2;i<=6;i++){
  vec3 b=textureLod(s,uv,float(i)).rgb;
  c+=b*(.057+.169*S(.18,1.,max(b.r,max(b.g,b.b))));
 }
 return c;
}
#endif
void main(){
#if PASS==0
 vec2 p=floor(gl_FragCoord.xy);
 outC=vec4(hash(p.x+p.y*512.),hash(dot(mod(p+vec2(37,113),512.),vec2(1,512))),0,1);
#elif PASS==1
 camera();
 vec3 rd=basis*normalize(vec3((uv*2.-1.)*asp,F));
 float d=.12;
 vec3 c=vec3(0);
#if SCENE!=2
 for(int j=0;j<154;j++){
  vec3 p=eye+rd*d;
  vec2 hit=map(p);
  if(hit.x<.0015+d*.00055){c=shade(p,hit.y,d,rd);break;}
  d+=hit.x*.52;
  if(d>32.)break;
  if(j==153)d=33.;
 }
#else
 d=33.;
#endif
 gl_FragDepth=1.-.08/(d*dot(rd,basis[2]));
 outC=vec4(ocean(rd,d,c),1.);
#elif PASS==2
 vec3 c=color*(1.-.34*abs(uv.x));
 if(SCENE==3)c+=vec3(.13,1.,.49)*(.21+.83*sq(uv.y))*exp(-10.*abs(uv.x))*(1.+.6*sin(T*3.-uv.y*9.));
 outC=vec4(c,1);
#elif PASS==3
 float v=abs(uv.x),a=(1.-S(.5,1.,v))*alpha;
 if(index>0.)a*=.13+.5*sq(v)+.21*sq(sin(v*6.+index*14.));
 outC=vec4(color*a*(SCENE==3?.31:1.48),a*(SCENE==3?1.:.14));
#elif PASS==4
 camera();
 outC=medusa();
#elif PASS==5
 float x=length(gl_PointCoord-.5);
 outC=vec4(color*alpha*(exp(-36.*x*x)+.16*(1.-S(.32,.5,x))),0);
#elif PASS==6
 outC=vec4(color,1.);
#elif PASS==7
 vec3 c=film(first);
 if(blend>0.)c=mix(c,film(second),blend);
 c*=1.07-.46*dot(uv-.5,uv-.5);
 c=pow(sat(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14)),vec3(.455));
 float t=T-float(chapter)*4.;
 float fade=S(0.,.51,t)*(1.-S(3.18,3.83,t));
 vec2 p=gl_FragCoord.xy*vec2(1,-1)+vec2(-72,720-554);
 c*=1.-.82*fade*exp(-sq((p.x-140.)/433.)-sq((p.y-69.)/112.));
 if(p.x>=0.&&p.x<640.&&p.y>=0.&&p.y<112.){
  float m=texture(letters,(p+vec2(0,112*chapter))/vec2(640,336)).r;
  c=mix(c,p.y<38.?vec3(.49,1.,.927):vec3(1.,.985,.937),m*fade);
 }
 c+=(hash(dot(gl_FragCoord.xy,vec2(1,1280)))-.5)/160.;
 outC=vec4(c*(1.-S(11.4,11.9583,T)),1);
#endif
}
#endif
