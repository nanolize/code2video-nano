uniform float T,A;uniform sampler2D X;out vec4 O;
#define LT (T-4.*SCENE+4.)
#define U(e,m) if(e<d){d=e;M=m;}
const float TAU=6.2832;
vec3 E,BA=vec3[](vec3(.01,.12,.2),vec3(0,.01,.07),vec3(0,.004,.008))[SCENE-1],
 BB=vec3[](vec3(.08,.5,.6),vec3(.02,.1,.4),vec3(0,.035,.05))[SCENE-1],
 SC=vec3[](vec3(.8,1,.85),vec3(.4,.8,1.8),vec3(.1,1,.8))[SCENE-1];
float M,FAR=float[](45.,20.,50.)[SCENE-1],FG=float[](.035,.16,.06)[SCENE-1],GG=float[](1.,1.,.5)[SCENE-1],SF=float[](.45,.6,.6)[SCENE-1],SY=float[](12.,10.,16.)[SCENE-1];
float h1(vec3 p){p=fract(p*.3183+.1)*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ns(vec3 x){vec3 i=floor(x),f=fract(x);f*=f*(3.-2.*f);vec2 e=vec2(0,1);
 return mix(mix(mix(h1(i),h1(i+e.yxx),f.x),mix(h1(i+e.xyx),h1(i+e.yyx),f.x),f.y),
  mix(mix(h1(i+e.xxy),h1(i+e.yxy),f.x),mix(h1(i+e.xyy),h1(i+e.yyy),f.x),f.y),f.z);}
float br(vec3 p){return sin(ns(p*2.5)*40.);}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float caus(vec2 p){mat3 m=mat3(-2,-1,2,3,-2,1,1,2,2);vec3 a=vec3(p,T*.35)*m,b=a*m*.4,c=b*m*.3;
 return pow(min(min(length(.5-fract(a)),length(.5-fract(b))),length(.5-fract(c))),7.)*25.;}
vec3 bg(vec3 r){float u=max(r.y,0.);return mix(BA,BB,.5+.5*r.y)+SC*u*u*u*(.4+caus(r.xz/max(r.y,.05)*SY*.1));}
float jel(vec3 p,float g){
#if SCENE==3
 if(p.y<3.)return 3.2-p.y;
#endif
 vec3 i=floor(p/3.),q=p-3.*i-vec3(1.5,2.1,1.5),b;
 float h=h1(i),u=sin(T*3.+h*40.),s=.7+.4*fract(h*13.),r=.5-.06*u,k=TAU/8.,a,d,e,w;
 if(h<.62)return .8;
 q-=(fract(h*vec3(9,5,57))-.5)*vec3(.8,.6,.8);q.xy*=rot(h*4.-3.2);q/=s;
 a=atan(q.z,q.x);w=q.y*5.-T*3.+h*9.;b=q;b.y*=1.2-.3*u;
 d=max(abs(length(b)-r)-.012,-q.y-.08+.03*sin(a*9.+T*2.));
 vec2 c=length(q.xz)*sin(mod(a,k)-k*.5+vec2(1.5708,0))-vec2(r*.85+sin(w)*(.03-.05*q.y),cos(w*.8)*(.03-.05*q.y));
 e=min(max(length(c)-.012,abs(q.y+.75)-.75),max(length(q.xz-.05*sin(w*.7+vec2(0,1.6)))-.07-.04*q.y,abs(q.y+.4)-.6));
 w=e<d?2.:.7+.3*sin(a*16.);d=min(d,e)*s;
 E+=g*(h<.75?vec3(.1,.8,1):h<.88?vec3(1,.15,.7):vec3(1,.65,.1))*(.75+.25*u)*(w*exp(-abs(d)*40.)+.03*exp(-abs(d)*6.)+.05*step(length(b),r)*step(-.08,q.y));
 return min(d,.8);}
float gh(vec2 x){
#if SCENE==1
 float w=min(abs(x.x+1.5*sin(x.y*.25))*.4,5.);return 2.*(floor(w)+smoothstep(.4,1.,fract(w)))+.4*ns(vec3(x*.5,1));
#else
 return 1.3*ns(vec3(x*.22,3))+.3*ns(vec3(x*.9,5));
#endif
}
vec4 cel(vec3 p,float s,float k){vec2 i=floor(p.xz/s);float h=h1(vec3(i,k));vec2 c=(i+.5+(vec2(h,fract(h*7.))-.5)*.5)*s;
 return vec4(p.x-c.x,p.y-gh(c),p.z-c.y,h);}
float map(vec3 p){
 E=vec3(0);M=0.;
#if SCENE==2
 p.y-=.2*T;return jel(p,8.);
#else
 float b=.006*br(p),d=p.y-gh(p.xz)-b,e,g;vec4 q;
#if SCENE==1
 q=cel(p,2.8,1.);e=length(q.xyz)-.35-.3*q.w-2.*b;U(e,1.)
 q=cel(p,1.7,2.);e=length(q.xyz)-.2-.2*q.w-.025*sin(q.x*24.+T*3.)*sin(q.y*24.)*sin(q.z*24.+T*2.);U(e,2.)
 E+=vec3(.8,.2,1)*.3*exp(-10.*max(e,0.));
 q=cel(p,2.3,3.);q.xz*=rot(q.w*9.);q.x+=.15*q.y*sin(T*1.5+q.w*9.);
 e=max(abs(q.z)-.015,length(q.xy-vec2(0,.6))-.5+.04*sin(atan(q.x,q.y)*14.));U(e,3.)
#else
 q=cel(p,4.6,1.);vec3 v=q.xyz-vec3(0,1.2,0);
 e=max(max(length(q.xz)-.65+.3*q.y,v.y),.3-length(v));U(e,1.)
 v.y*=v.y>0.?.25:1.;g=dot(v,v);E+=vec3(.05,.9,.7)*(.6+.4*sin(T*2.5+q.w*30.))*2.*exp(-2.5*sqrt(g));
 q=cel(p,4.,2.);g=3.+5.*q.w;q.xz+=.12*q.y*sin(T*.9+q.y*.5+q.w*9.+vec2(0,1.6));
 e=max(length(q.xz)-(.06+.09*abs(sin(q.y*3.+q.w*9.)))*(1.1-q.y/g),q.y-g);U(e,2.)
 E+=mix(vec3(.05,.9,.7),vec3(.3,1,.3),q.w)*(.5+.5*sin(q.y*1.5-T*4.+q.w*30.))*.6*exp(-20.*max(e,0.));
 e=jel(p-vec3(0,T*.6-3.3,0),.2);U(e,3.)
#endif
 return d;
#endif
}
void main(){
 vec2 F=gl_FragCoord.xy,uv=(2.*F-vec2(1280,720))/720.;
 float dn=fract(52.98*fract(dot(F,vec2(.0671,.0058)))),t=.2*dn,d,s=0.,z=LT,zm;
#if SCENE==1
 z*=2.2;vec3 ro=vec3(.3*sin(z*.3)-1.5*sin(z*.25),mix(7.5,2.2,smoothstep(-1.,4.5,LT)),z),ta=vec3(-1.5*sin(z*.25+1.25),ro.y-2.2+.6*LT,z+5.);
#elif SCENE==2
 vec3 ro=vec3(.35*sin(z*.8),.6+.25*sin(z*.6),1.4*z),ta=ro+vec3(.7*sin(z*.6+1.),.2,1);
#else
 float a=.2*z+.6,r=7.+1.6*z;vec3 ro=vec3(r*cos(a),3.+.8*z,r*sin(a)),ta=vec3(0,3.+.5*z,0);
#endif
 ro.y+=.12*sin(T*1.4);
 vec3 f=normalize(ta-ro),rx=normalize(cross(f,vec3(.08*sin(T*.9),1,0))),rd=normalize(uv.x*rx+uv.y*cross(rx,f)+1.6*f),p,G=vec3(0),c;
 for(int i=0;i<160;i++){p=ro+rd*t;d=map(p);
#if SCENE==2
  d=max(abs(d),.035);
#endif
  d*=SF;G+=GG*E*d*exp(-FG*t);if(d<.001*t||t>FAR)break;t+=d;}
 c=bg(rd);
 if(d<.001*t){
  vec3 e0=E;float m=M,gr=.5+.5*br(p);vec2 e=vec2(.003,-.003);
  vec3 n=normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)),
#if SCENE==1
  al=vec3[](mix(vec3(.85,.6,.4),.5+.5*cos(6.*ns(p*.7)+vec3(0,2,4)),.5),vec3(1,.5,.1),vec3(.6,.25,1),vec3(1,.2,.15))[int(m)],
  li=pow(.5+.5*dot(n,normalize(vec3(.3,1,.2))),2.)*(.4+1.5*caus(p.xz*.4+p.y*.1))*vec3(1.6,1.5,1.2)+(.5+.5*n.y)*vec3(.1,.3,.4);
#else
  al=vec3[](vec3(.25,.35,.4),vec3(.3),vec3(.1,.4,.3),vec3(.02))[int(m)],
  li=(.5+.5*n.y)*vec3(.03,.12,.12);
#endif
  if(m<1.5)al*=.6+.4*gr;
  c=mix(c,(al*(li+3.*e0)*clamp(map(p+n*.3)/.3,0.,1.)+e0*step(.5,m))*exp(-t*vec3(.04,.015,.01)),exp(-FG*t));
 }else t=FAR;
 zm=min(min(t,25.),rd.y>0.?(SY-ro.y)/rd.y:25.);
 for(float i=0.;i<24.;i++){z=zm*(i+dn)/24.;p=ro+rd*z;s+=smoothstep(.45,.75,ns(vec3((p.xz+(SY-p.y)*.3)*.7,T*.3)))*exp(-.15*(SY-p.y)-FG*z);}
 c+=SC*s*zm*.003+G;
 for(float i=1.;i<7.;i++){p=(ro+rd*i*1.2)*3.;p.y-=T*.15;z=h1(floor(p));
  c+=mix(SC,vec3(1),.4)*smoothstep(.07,0.,length(fract(p)-.5-(fract(z*vec3(1,7,49))-.5)*.7))*(.5+.5*sin(T*6.+z*90.))*step(i*1.2,t)*1.5/i;}
 c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 c=pow(clamp(c,0.,1.),vec3(.4545))*(1.-.18*dot(uv,uv))+(dn-.5)/255.;
 z=smoothstep(.3,.9,LT);
 vec2 x=texture(X,vec2((F.x+40.-40.*z)/1280.,(SCENE+.25-F.y/160.)/3.)).rg*z*smoothstep(3.7,3.1,LT)*step(abs(F.y-120.),80.);
 c=mix(c*(1.-.7*x.y),vec3(1),x.x);
 O=vec4(c*clamp(min(T*2.5,(11.95-T)/.55),0.,1.),A);
}
