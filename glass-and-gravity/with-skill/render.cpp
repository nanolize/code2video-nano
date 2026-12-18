#include <cmath>
#include <cstdio>
#include <algorithm>
#include <cstdint>
#include <omp.h>
using namespace std;
using F=float;
constexpr int W=1280,H=720,FPS=24,DUR=12,SR=44100,N=round(DUR*FPS),S=round(DUR*SR);
constexpr F tau=6.2831853f;
F sq(F x){return x*x;}
F sat(F x){return min(1.f,max(x,0.f));}
F smooth(F x){return x*x*(3-2*x);}
F ease(F a,F b,F x){return smooth(sat((x-a)/(b-a)));}
F frac(F x){return x-floorf(x);}
F rep(F x){return abs(x-roundf(x));}
F rnd(unsigned a){a^=a>>16;a*=0x7feb352d;a^=a>>15;a*=0x846ca68b;return (a^(a>>16))*2.3283064e-10f;}
struct V{
 F x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 V operator*(F a)const{return {x*a,y*a,z*a};}
 F dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 F len()const{return sqrtf(dot(*this));}
 V unit()const{return *this*(1/len());}
};
constexpr V white{1,1,1},gold{1,.42,.085},ice{.095,.46,1},up{0,1,0};
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T>T mix(T a,T b,F t){return a+(b-a)*t;}
F noise(F x,F y){
 int i=floorf(x),j=floorf(y);unsigned k=i+811u*j;
 F a=smooth(x-i);return mix(mix(rnd(k),rnd(k+1),a),mix(rnd(k+811),rnd(k+812),a),smooth(y-j));
}
F fb(F x,F y){
 F s=0,a=.52;
 for(int i=0;i<6;i++,a*=.52f){
  s+=a*noise(x,y);F t=1.65*x+1.22*y;y=1.65*y-1.22*x;x=t;
 }
 return s;
}
template<int A,int B> V sample(V (&p)[B][A],F x,F y){
 int i=floorf(x),j=clamp((int)y,0,B-2),l=(i+1)&(A-1);
 F f=x-i;i&=A-1;
 return mix(mix(p[j][i],p[j][l],f),mix(p[j+1][i],p[j+1][l],f),sat(y-j));
}
V stone[512][512],spaceBG[1080][2048],cloud[1024][2048],rings[8192];
void textures(){
 #pragma omp parallel for
 for(int y=0;y<1080;y++)for(int x=0;x<2048;x++){
  F u=x/540.f,v=y/540.f;
  F d=fb(u*2,v*2),s=fb(u*5+d,v*7);
  F dust=sq(sq(d*.7f+.68f*s))*ease(.72,0,abs(v-.45f*u-.25f+.34f*s));
  V col=V{.002,.004,.014}+mix(V{.022,.096,.17},V{.17,.046,.11},ease(.29,.68,s))*dust;
  int a=x/9,b=y/9,k=a+4096*b;
  F h=rnd(k),r=sq(x%9-2-5*rnd(k+514))+sq(y%9-2-5*rnd(k+872));
  if(h>.74f)col=col+mix(V{1,.66,.38},V{.44,.73,1},rnd(k+751))*(.013f/(r+.04f)/(.003f+1-h));
  spaceBG[y][x]=col;
  if(y>=1024)continue;
  u=x/128.f;v=y/128.f;
  F dx=(u-8.65f)*.63f,dy=v-4.92f,r2=dx*dx+dy*dy;
  F ang=3.4f/(1+18*r2),sn=sinf(ang),cs=cosf(ang);
  u=8.65f+(cs*dx-sn*dy)/.63f;v=4.92f+sn*dx+cs*dy;
  F w=fb(u*2,v*5);
  v+=.18f*(w-.5f)+.055f*sinf(6*u+3*v)+.024f*fb(u*8,v*17);
  F f=.48f*noise(v*3,2)+.32f*noise(v*11,0)+.2f*noise(v*53,u*.6f);
  V c=mix(V{.11,.2,.31},V{.85,.39,.2},ease(.27,.56,f));
  c=mix(c,V{1,.83,.56},ease(.48,.71,f));
  cloud[y][x]=c*((.53f+.72f*w+.26f*noise(u*22,v*105))*(1-.48f*ease(.08,0,r2)));
  if(x<512&&y<512){
   F m=fb(x*.012f,y*.012f);
   stone[y][x]=white*(.82f+.32f*m-.24f*ease(.03,0,rep(2*m+.004f*y)));
  }
 }
 for(int i=0;i<8192;i++){
  F r=1+i/4096.f,g=noise(r*28,4),v=.6f*g+.4f*noise(r*245,5);
  F a=ease(1.21,1.55,r)*ease(2.41,2.32,r);
  if(abs(r-1.962f)<.033f||abs(r-2.23f)<.007f||abs(r-1.53f)<.012f)a*=.055f;
  rings[i]=mix(V{.54,.65,.8},V{1,.69,.41},g)*(a*(.31f+v+.24f*rnd(i))*(r<1.55f?.32f:r>1.996f?.65f:1));
 }
}
struct Camera{
 V o,d,r,u;
 void look(V p,V target,F lens,F roll=0){
  o=p;d=(target-p).unit();r=cross(up,d).unit();u=cross(d,r);
  r=r*cosf(roll)+u*sinf(roll);u=cross(d,r);d=d*lens;
 }
 V ray(F x,F y){return (d+r*x+u*y).unit();}
};
struct Gallery:Camera{
 static constexpr F R=.74;
 V ball[7],sun=V{-.58,.93,.55}.unit();
 void init(F t){
  F a=t*.25f;
  look({-2.25f+4.5f*a,2.95f-1.08f*sinf(a*2.6f),-8.25f+1.3f*sinf(3*a)},{0,1.21,0},1.025);
  for(int i=-3;i<=3;i++){
   F s=2.24f*sinf(t*3.141593f-i*.84f);
   ball[i+3]={1.58f*i,1.06f+.105f*i*i+4-sqrtf(16-s*s),.2f*i*i+s};
  }
 }
 V env(V p,V d){
  F z=((d.z>0?9:-10)-p.z)/d.z,x=((d.x>0?12:-12)-p.x)/d.x;
  F t=min(x,z),u=(x<z?p.z+t*d.z:p.x+t*d.x),y=p.y+t*d.y;
  if(y>8||y<0){
   F a=rep((p.x+d.x*(8-p.y)/d.y)*.33f);
   return a<.065f?V{4,3.8,3.25}:V{.09,.065,.048}*(.5f+a);
  }
  F a=rep(u*.25f);
  if(a<.091f||y<.2f||y>7.56f){
   F lit=frac(.25f*u)<.5f?.26f:1.55f;
   if(a<.068f)lit=.65f;
   return mix(V{.08,.095,.13},V{1,.88,.69},lit*(.36f+.64f*ease(.05,2,y)));
  }
  if(a<.102f||rep(u*.5f)<.009f||abs(y-5.9f)<.03f)return V{.14,.09,.05};
  F b=d.dot(sun),h=d.y;
  V sky=mix(V{1.92,1.94,1.98},V{.064,.27,.79},ease(-.02,.32,h));
  F az=atan2f(d.x,d.z),coast=noise(az*82,41)*.015f+noise(az*17,0)*.044f+noise(az*5,3)*.07f;
  sky=mix(mix(V{.27,.46,.7},V{.9,1.2,1.45},ease(-.18,.01,h)),sky,ease(.026,.031,h+coast));
  return sky+V{1,.74,.47}*(.027f/(1.002f-b));
 }
 V floorAt(V p,bool detail){
  F u=p.x*.5f+.5f,v=p.z*.5f+.5f;
  F a=min(rep(u),rep(v)),b=(int(floorf(u))+int(floorf(v)))&1;
  F light=1,caus=0;
  if(detail)for(int i=0;i<7;i++){
   V q=ball[i]-p;F h=q.dot(sun),r2=q.dot(q)-h*h;
   if(r2>1.65f)continue;
   F edge=.09f+h*.055f;
   light*=mix(i&1?.08f:.016f,1.f,ease(.55f-edge,.55f+edge,r2));
   if(i&1)caus+=.004f/(.0022f+sq(r2-.23f))+.006f/(.002f+r2*r2);
   else caus+=.045f*ease(.15,0,abs(r2-.69f));
  }
  F seam=ease(.001,.006,a);
  V m=stone[int(frac(u)*511)][int(frac(v)*511)];
  V base=m*(b?V{.043,.056,.079}:V{.84,.82,.77})*(.32f+.68f*seam);
  return base*(V{.063,.09,.15}+V{.94,.815,.63}*light)+V{.46,.95,1}*caus+white*(.105f*ease(.003,0,abs(a-.005f)));
 }
 V world(V p,V d){
  if(d.y<-.001f){
   V q=p-d*(p.y/d.y);
   if(abs(q.x)<12&&q.z<9&&q.z>-10)return floorAt(q,false)*.83f+env(q,{d.x,-d.y,d.z})*.17f;
  }
  return env(p,d);
 }
 V balls(V p,V d,V bg,F limit){
  int id=-1;F mu=0;
  for(int i=0;i<7;i++){
   V e=ball[i]-p;F k=e.dot(d),h=k*k-e.dot(e)+R*R;
   if(h>0&&k>0&&k-sqrtf(h)<limit){limit=k-sqrtf(h);mu=sqrtf(h)/R;id=i;}
   if(k>0)for(int j:{-1,1}){
    V l={0,5.05f+.105f*sq(i-3)-ball[i].y,.2f*sq(i-3)+.6f*j-ball[i].z};
    V n=cross(d,l);F r=n.dot(n),s=e.dot(n);
    if(s*s<r*.00032f){
     F v=cross(e,d).dot(n)/r;F t=k+v*d.dot(l);
     if(v>0&&v<1&&t<limit){
      bg=mix(bg,V{.26,.145,.05},ease(.017,.003,abs(s)/sqrtf(r)));id=-1;limit=t;
     }
    }
   }
  }
  if(id<0)return bg;
  V q=p+d*limit,n=(q-ball[id])*(1/R),r=d+n*(2*mu);
  V c=world(q,r);
  for(int j=max(0,id-2);j<=min(6,id+2);j++)if(j!=id){
   V e=ball[j]-q;F k=e.dot(r),h=k*k-e.dot(e)+R*R;
   if(k>0&&h>0){
    V a=(r*(k-sqrtf(h))-e)*(1/R);
    c=env(ball[j],r+a*(2*sqrtf(h)/R))*(j&1?V{.08,.58,.71}:V{.75,.8,.83});break;
   }
  }
  F b=max(0.f,1-r.dot(sun));
  if(id&1){
   F m=.67f,k=sqrtf(1-m*m*(1-mu*mu));
   V a=d*m+n*(m*mu-k),o=n+a*(2*k),out=a*(1/m)+o*(mu-k/m);
   V tint=id==3?V{1,.235,.021}:V{.009,.44,.67};
   V glass=world(ball[id]+o*R,out)*tint*(.26f+1.14f*mu);
   c=mix(glass,c,.09f+.91f*sq(sq(1-mu)))+tint*(.011f/(.006f+sq(mu-.37f)));
  }else c=c*V{.78,.83,.9};
  return c+V{1,.82,.59}*(.006f/(b+.00035f));
 }
 V draw(F x,F y){
  V d=ray(x,y),c;F t=-o.y/d.y;
  V q=o+d*t;
  if(t>0&&abs(q.x)<12&&q.z<9){
   V a={d.x,-d.y,d.z};
   V refl=balls({o.x,-o.y,o.z},a,env(q,a),40);
   F k=.085f+.33f*sq(1+d.y);
   c=mix(floorAt(q,true),refl,k);
  }else{t=50;c=env(o,d);}
  return balls(o,d,c,t);
 }
};
struct Vault:Camera{
 F lift,pulse;
 void init(F t){
  F z=t*5.4f;
  look({.84f*sinf(t*1.62f-1.2f),-.3f+.52f*cosf(t*1.85f),z},{-.38f*sinf(t*1.6f),.44, z+7},.78,.17f*sinf(1.92f*t-.6f));
  lift=.35f*sinf(t*3.14f);
  pulse=.76f+.24f*cosf(t*12.566f);
 }
 V draw(F x,F y){
  V d=ray(x,y),p;
  F t=.01f,a,b,r,z,m,h,g=6,l=6,base=-2.22f;
  F floorT=d.y<0?(base-o.y)/d.y:100;
  for(int i=0;i<74;i++){
   p=o+d*t;
   if(t>floorT)p.y=2*base-p.y;
   a=abs(p.x);b=max(0.f,p.y);
   r=sqrtf(a*a+b*b);
   z=5*rep(p.z*.2f);
   F u=abs(a-2.17f),v=2.5f-z;
   m=max(max(u,v),.7071f*(u+v))+.29f*abs(p.y-lift)-.47f;
   F rib=max(3.24f-r,z-.265f-.34f*max(0.f,r-3.24f));
   h=min(min(4.42f-r,rib),m);
   g=min(g,m);l=min(l,max(3.28f-r,z-.13f));
   if(h<.002f+.00048f*t||t>53)break;
   t+=h*.926f;
  }
  F k=abs(atan2f(b,a))*3.8f-min(p.y,0.f),f=rep(k*.48f),w=rep(k*2.4f);
  F shine=abs((a*abs(d.x)+b*d.y)/max(.1f,r));
  V c;
  if(m<.003f+.0005f*t){
   F u=a-2.17f,v=2.5f-z,s=abs(p.y-lift);
   F facet=abs(u)>v*2.41f?.3f:abs(u)*2.41f<v?.95f:u<0?.56f:.04f;
   F rim=ease(.042,0,abs(min(abs(u),v)-.414f*max(abs(u),v)));
   F power=rep(s*3.5f)<.036f?.06f:1;
   c=mix(V{.13,.011,.003},V{3.1,.62,.027},sq(facet))*(.29f+power)+V{1,.59,.19}*(7*rim*rim+6*ease(.08,0,abs(s-1.25f)));
  }else if(r<4.39f){
   F edge=abs(z-.256f),groove=rep((r-3.24f)*3.6f);
   F metal=.12f+.68f*sq(1-shine)+.22f*w;
   c=V{.038,.092,.24}*metal;
   if(r>3.27f)c=c*(.25f+.56f*groove)+ice*(.24f*ease(.09,0,groove));
   else c=c+ice*(.0016f/(.012f+edge));
   if(z<.044f)c=gold*(pulse*(z<.027f?5.f:1.4f));
   if(f<.017f)c=c*.24f;
   if(r>3.28f&&abs(r-3.42f)<.025f)c=V{.2,.65,1}*3.7f;
   if(r>3.29f&&r<3.36f)c=gold*(.25f+1.2f*sq(1-shine));
   if(w<.065f&&z>.14f&&z<.20f)c=ice*2;
  }else{
   F bar=abs(f-rep(p.z*.2f));
   c=V{.004,.031,.24}*(.55f+2*f+.46f*noise(k*7,p.z*3));
   if(bar<.048f||f<.026f||z>2.41f)c=V{.014,.023,.072};
   c=c+ice*(.00033f/(sq(bar)+.00024f)+.00016f/(.00038f+sq(f-.05f)));
  }
  c=c+gold*(pulse*.0026f/(.035f+sq(l)))+V{1,.205,.008}*(.008f/(.046f+sq(g)));
  F fog=expf(-.036f*t);
  c=mix(V{.012,.039,.15}+V{.35,.62,1}*sq(sq(1-fog)),c,fog);
  if(t>floorT){
   V q=o+d*floorT;
   F u=abs(q.x),s=rep(q.z*.4f),j=rep(u*.76f);
   c=c*(.21f+.23f*sq(1+d.y)+.08f*noise(12*u,86*q.z));
   if(j<.008f||s<.006f)c=c*.27f;
   c=c+ice*(.00065f/(.0004f+sq(u-1.4f)))+gold*(.00068f/(.0003f+sq(u-1.54f))+.8f*(s<.03f&&u<.14f));
  }
  return c;
 }
};
struct Orbit{
 F size,tilt,sn,cs,sx,sy,zoom,t;
 V light,moon[3];
 void init(F a){
  t=a;
  size=.292f+.332f*expf(-a*.85f);
  tilt=.19f+.108f*ease(0,4,a);
  sn=sinf(.345f-.038f*a);cs=sqrtf(1-sn*sn);
  zoom=1+.23f*size;
  sx=.314f;sy=.63f+.54f*ease(.25,3.35,a);
  light=V{sx,sy,-1.96f}.unit();
  for(int i=0;i<3;i++){
   F phase=i==0?2.42f+.32f*t:i==1?-.85f+.42f*t:-2.75f+.69f*t,r=1.88f+.28f*i;
   moon[i]={r*cosf(phase),(i==0?1.05f:i==1?-.96f:-.03f)+(.54f+.15f*i)*sinf(phase),r*sinf(phase)};
  }
 }
 V draw(F u,F v){
  V col=sample(spaceBG,1024+u*926*zoom+12*t,540-v*926*zoom);
  F x=(cs*u+sn*(v+.042f))/size,y=(cs*(v+.042f)-sn*u)/size,r=x*x+y*y;
  F dx=x-sx,dy=y-sy,s=dx*dx+dy*dy;
  F h=sqrtf(r)-1,glow=ease(.3,1.03,sy);
  V fire={1,.44,.11};
  F depth=20;
  if(r>1){
   F ray=fb(9*atan2f(dx,-dy),.43f*t+2*sqrtf(s));
   col=col+fire*((.012f+.62f*ray*ray)*glow/(.039f+3*s)+.017f/(.004f+h*h)*ease(-.4,.95,y)*glow)
    +V{1,.8,.43}*(ease(.139,.128,sqrtf(s))*12);
   col=col+ice*(.00051f/(.001f+h*h));
  }else{
   F z=sqrtf(1-r);depth=-z;
   F lat=y*sqrtf(1-tilt*tilt)+z*tilt;
   V tex=sample(cloud,956+430*atan2f(x,z)+t*68,512-lat*507);
   F l=x*light.x+y*light.y+z*light.z;
   F limb=sq(sq(1-z)),day=ease(-.12,.54,l);
   col=tex*(V{.043,.064,.108}*(.36f+.64f*(1-y))+V{2,1.08,.56}*day);
   col=col+V{.14,.39,.8}*(limb*.48f)+fire*(limb*glow*ease(-.1,.86,y)*5);
  }
  F plane=y/tilt,rho=sqrtf(x*x+plane*plane),rz=plane*sqrtf(1-tilt*tilt);
  if(rho>1.21f&&rho<2.41f&&rz<depth){
   V a=rings[int((rho-1)*4096)];
   F dot=x*light.x+y*light.y+rz*light.z;
   F shadow=dot<0?ease(.82,1.1,rho*rho-dot*dot):1;
   col=col*(1-.86f*sat(a.x))+a*(V{.076,.123,.22}+V{1.09,.92,.73}*(shadow*(.52f+.45f*glow)));
   if(a.x>.2f)depth=rz;
  }
  for(int i=0;i<3;i++){
   V p=moon[i];if(p.z>depth)continue;
   F rad=i==0?.125f:i==1?.165f:.061f;
   F a=(x-p.x)/rad,b=(y-p.y)/rad,q=a*a+b*b;
   V c=i==1?V{.45,.74,1}:V{1,.57,.26};
   if(q<1){
    F z=sqrtf(1-q);
    col=c*(.038f+(.45f+fb(a*4,b*4))*sat(-a*p.x*.45f+b*.72f-.12f*z)+1.44f*sq(1-z));
    depth=p.z;
   }else col=col+c*(.11f/q);
  }
  F flare=glow*ease(.84,1.07,sy);
  return col+fire*(flare*(.025f/(.026f+s)+.0006f/(.003f+abs(v+.042f-size*(cs*sy+sn*sx)))/(1+4*dx*dx)));
 }
};
struct Shot{const char *name;F bass;V accent;};
Shot shots[]={{"ORBITAL PENDULUM",146.832f,{1,.77,.39}},{"CRYSTALLINE LATTICE",123.471f,{.39,.81,1}},{"SOLAR ECLIPSE",73.416f,{1,.74,.39}}};
constexpr int L=DUR/3;
void audio(){
 static F track[S][2];
 auto note=[](F start,F dur,F freq,F vol,F pan,int type){
  int j=round(start*SR);
  for(int i=0;i<min(S-j,int(dur*SR));i++){
   F t=F(i)/SR,a=t*tau*freq,u=t/dur,b=sinf(a),q;
   if(type==0)q=(sinf(a+2.2f*expf(-6*t)*sinf(2.006f*a))+.24f*sinf(a*3.011f)*expf(-2*t))*ease(0,.006,t)*expf(-2.36f*t);
   else if(type==1)q=(b+.42f*sinf(2*a+.9f*b)+.21f*sinf(4*a+b))*ease(0,.018,t)*expf(-4*u);
   else{
    F v=.42f*sinf(2.3f*t+freq);
    q=(b+.6f*sinf(1.003f*a+v)+.38f*sinf(2*a+v)+.23f*sinf(3.997f*a+v))*ease(0,.29,u);
   }
   q*=vol*ease(1,type==2?.56:.84,u);
   track[i+j][0]+=q*(1-pan);track[i+j][1]+=q*pan;
  }
 };
 for(int k=0;k<3;k++){
  F f=shots[k].bass,start=k*L;
  if(!k){
   int p[]={0,7,12,16,14,7,4,12,19,16,14,7};
   for(int i=0;i<12;i++)note(.042f+i/3.f,2.3f,f*2*exp2f(p[i]/12.f),.51f,.5f+.34f*sinf(i*1.6f),0);
   note(0,4.6,f*.5f,.14,.47,2);note(.3,4.2,f*1.5f,.083,.65,2);
  }else if(k==1){
   for(int i=0;i<16;i++){
    F r=i<8?f:f*.7937f;
    if(!(i%2))note(start+i*.25f,.63,r*.5f,.57,.5,1);
    note(start+i*.25f,.44,r*(i%3==1?3:2),.164,i%2?.7:.3,1);
   }
   for(int n:{0,7,12,15,19})note(3.65,4.83,f*exp2f(n/12.f),.099,.2f+.6f*rnd(n),2);
  }else{
   for(int n:{-12,0,7,12,19,24,31}){
    note(7.54f+max(n,0)*.026f,4.45f-max(n,0)*.026f,f*exp2f(n/12.f),n<8?.225f:.135f,n<=0?.5f:rnd(n),2);
   }
   note(10,2,f*4,.32,.62,0);note(10.5,1.5,f*6,.19,.33,0);
  }
 }
 F peak=0;
 for(int i=0;i<S;i++)for(int j:{0,1}){
  F &v=track[i][j];
  for(int d:{5743,8821,13573})if(i>=d)v+=.225f*track[i-d][1-j];
  v=tanhf(1.3f*v)*ease(S-1,S-SR*.63f,i);
  if(!(abs(v)<2))abort();
  peak=max(peak,abs(v));
 }
 if(peak<.01f)abort();
 FILE *f=fopen("build/audio.wav","wb");
 uint32_t head[]={0x46464952,36+4*S,0x45564157,0x20746d66,16,131073,SR,4*SR,1048580,0x61746164,4*S};
 if(!f||fwrite(head,sizeof head,1,f)!=1)abort();
 static int16_t pcm[S][2];
 for(int i=0;i<S;i++)for(int j:{0,1})pcm[i][j]=roundf(track[i][j]*(28500/peak));
 if(fwrite(pcm,sizeof pcm,1,f)!=1||fclose(f))abort();
}
constexpr int A=W/8,B=H/8;
F aces(F x){return sqrtf(sat(x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f)));}
struct Frame{
 V img[H][W],bloom[B][A],tmp[B][A];
 unsigned char rgb[H][W][3];
 void ink(int x,int y,V color,F a){
  auto p=rgb[y][x];
  int i=0;
  for(F v:{color.x,color.y,color.z}){p[i]=mix(F(p[i]),255*v,a);i++;}
 }
 void title(int x,int y,const char *s,int scale,V col,F a){
  const char *letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123&/";
  const unsigned char glyph[][5]={
   {126,9,9,9,126},{127,73,73,73,54},{62,65,65,65,34},{127,65,65,34,28},{127,73,73,73,65},
   {127,9,9,9,1},{62,65,73,73,122},{127,8,8,8,127},{65,65,127,65,65},{32,64,65,63,1},
   {127,8,20,34,65},{127,64,64,64,64},{127,2,12,2,127},{127,4,8,16,127},{62,65,65,65,62},
   {127,9,9,9,6},{62,65,81,33,94},{127,9,25,41,70},{38,73,73,73,50},{1,1,127,1,1},
   {63,64,64,64,63},{31,32,64,32,31},{63,64,56,64,63},{99,20,8,20,99},{7,8,112,8,7},{97,81,73,69,67},
   {62,81,73,69,62},{0,66,127,64,0},{98,81,73,73,70},{34,65,73,73,54},{54,73,85,34,80},{96,16,8,4,3}};
  for(;*s;s++){
   if(*s==' '){x+=4*scale;continue;}
   int id=find(letters,letters+32,*s)-letters;
   for(int u=0;u<5*scale;u++)for(int v=0;v<7*scale;v++)
    if(glyph[id][u/scale]>>(v/scale)&1)ink(x+u,y+v,col,a);
   x+=6*scale+2;
  }
 }
 void render(int n){
  F t=F(n)/FPS;
  int k=n/(FPS*L);F a=t-L*k;
  Gallery gallery;Vault vault;Orbit orbit;
  gallery.init(t);vault.init(t-L);orbit.init(t-2*L);
  F fade=ease(DUR-1.f/FPS,DUR-.6f,t),cut=ease(.23,0,min(a,L-a));
  auto draw=[&](int i,F x,F y){
   auto ray=[&](F x,F y){return i==0?gallery.draw(x,y):i==1?vault.draw(x,y):orbit.draw(x,y);};
   if(i==1)return (ray(x-.375f/H,y-.125f/H)+ray(x+.375f/H,y+.125f/H)+ray(x+.125f/H,y-.375f/H)+ray(x-.125f/H,y+.375f/H))*.25f;
   return (ray(x-.25f/H,y+.24f/H)+ray(x+.25f/H,y-.24f/H))*.5f;
  };
  int next=a<L*.5f?k-1:k+1;
  F cross=next<0||next>2?0:cut*.5f;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   F u=(x+.5f-W*.5f)/H,v=(H*.5f-y-.5f)/H;
   V c=draw(k,u,v);
   if(cross>0)c=mix(c,draw(next,u,v),cross);
   img[y][x]=c*(1-.39f*(u*u+v*v));
  }
  if(k==1)for(int i=0;i<1300;i++){
   V p={5.6f*rnd(i)-2.8f,5*frac(rnd(i+1400)+.042f*t)-2,32*rnd(i+2800)};
   p=p-vault.o;
   F z=p.dot(vault.d)/sq(.78f);
   if(z<.65f)continue;
   F x=W*.5f+H*.78f*p.dot(vault.r)/z,y=H*(.5f-.78f*p.dot(vault.u)/z);
   F s=.22f+2.1f/z;
   V c=(i%3?gold:ice)*(ease(15,1,z)*ease(.65,1.7,z)*rnd(i+4200)*3*ease(0,.36,a)*ease(4,3.64,a));
   for(int j=max(0,int(y)-5);j<=min(H-1,int(y)+5);j++)
    for(int l=max(0,int(x)-5);l<=min(W-1,int(x)+5);l++)
     img[j][l]=img[j][l]+c*sq(sq(s)/(sq(s)+sq(l-x)+sq(j-y)));
  }
  for(int y=0;y<B;y++)for(int x=0;x<A;x++){
   V sum{};
   for(int j=0;j<8;j++)for(int i=0;i<8;i++){
    V c=img[y*8+j][x*8+i];sum=sum+c*sat((c.x+c.y+c.z-2)*.39f);
   }
   bloom[y][x]=sum*(1.f/64);
  }
  for(int dir:{0,1})for(int y=0;y<B;y++)for(int x=0;x<A;x++){
   V sum{};
   for(int i=-6;i<=6;i++)sum=sum+(dir?tmp[clamp(y+i,0,B-1)][x]:bloom[y][clamp(x+i,0,A-1)])*F(7-abs(i));
   (dir?bloom:tmp)[y][x]=sum*(1.f/49);
  }
  F alpha=fade*ease(0,.32,a)*ease(4,3.75,a);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int j=min(B-2,y/8),i=min(A-2,x/8);
   F u=sat((x-i*8)*.125f),v=sat((y-j*8)*.125f);
   V c=img[y][x]+mix(mix(bloom[j][i],bloom[j][i+1],u),mix(bloom[j+1][i],bloom[j+1][i+1],u),v)*.158f;
   F gain=fade*255*(1-.78f*ease(475,692,y)*(.52f+.48f*ease(1000,580,x)));
   F grain=rnd(x+W*y)*fade;
   auto p=rgb[y][x];p[0]=gain*aces(c.x)+grain;p[1]=gain*aces(c.y)+grain;p[2]=gain*aces(c.z)+grain;
  }
  V accent=shots[k].accent;
  char label[]="01 / GLASS & GRAVITY";label[1]+=k;
  title(61,584,label,2,accent,alpha);
  title(60,616,shots[k].name,6,white,alpha);
  for(int i=0;i<3;i++)for(int x=0;x<62;x++)for(int y=0;y<4;y++)
   ink(1016+i*71+x,654+y,x<62*(k-i+a/L)?accent:white,x<62*(k-i+a/L)?fade:.34f*fade);
 }
};
int main(){
 audio();textures();
 #pragma omp parallel num_threads(14)
 {
  Frame *frame=new Frame;
  #pragma omp for ordered schedule(dynamic,1)
  for(int n=0;n<N;n++){
   frame->render(n);
   #pragma omp ordered
   {
    if(!(n%180))fprintf(stderr,"Frame %d/%d\n",n,N);
    if(fwrite(frame->rgb,sizeof frame->rgb,1,stdout)!=1)abort();
   }
  }
  delete frame;
 }
}
