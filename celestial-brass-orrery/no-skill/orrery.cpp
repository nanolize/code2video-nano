// Celestial Brass Orrery
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <vector>
#include <omp.h>
#include "music.h"
using namespace std;
constexpr int W=1280,H=720;
constexpr float pi=3.141592654f, tau=2*pi;
inline float sq(float x){return x*x;}
inline float sat(float x){return max(0.f,min(x,1.f));}
inline float smooth(float x){x=sat(x);return x*x*(3-2*x);}
inline float sstep(float a,float b,float v){return smooth((v-a)/(b-a));}
inline float fract(float x){return x-floorf(x);}
inline float fifth(float x){return x*x*x*x*x;}
inline float bell(float x){x*=x;return 1.f/(1+x*(1+.45f*x));}
inline float line(float x,float w,float aa){return sat(.5f+(w-fabsf(x))/aa);}
inline float rep(float x){return fract(x+.5f)-.5f;}
inline uint32_t hash32(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;return x^(x>>16);}
inline float rand01(int n){return (hash32(n)>>8)*(1.f/16777216);}
struct V{
 float x,y,z;
 V()=default;
 constexpr V(float a,float b,float c):x(a),y(b),z(c){}
 explicit constexpr V(float f):x(f),y(f),z(f){}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator-()const{return {-x,-y,-z};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 V operator*(float b)const{return {x*b,y*b,z*b};}
 V operator/(float b)const{return *this*(1.f/b);}
 void operator+=(V b){*this=*this+b;}
};
inline V operator*(float b,V a){return a*b;}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float len2(V a){return dot(a,a);}
inline float len(V a){return sqrtf(len2(a));}
inline V unit(V a){return a*(1.f/len(a));}
inline V reflect(V d,V n){return d-2*dot(d,n)*n;}
template<typename T> inline T mix(T a,T b,float t){return a+(b-a)*t;}
constexpr V Y(0,1,0),Sun(0,2.44f,0),gold(1,.56f,.21f),hot(1,.44f,.113f),ice(.28f,.64f,1);
constexpr float SR=.95f;
V polar(float a){return {sinf(a),0,cosf(a)};}
inline float angle(float y,float x){
 float a=fabsf(x),b=fabsf(y),u=min(a,b)/(max(a,b)+1e-18f),s=u*u;
 float v=u*(.999866f+s*(-.3302995f+s*(.180141f+s*(-.085133f+s*.0208351f))));
 if(b>a)v=pi*.5f-v;
 if(x<0)v=pi-v;
 return y<0?-v:v;
}
template<typename T,int L,int K=L>struct Texture{
 static constexpr int w=1<<L,h=1<<K;
 T data[w*h];
 T& at(int x,int y){return data[(x&(w-1))+((y&(h-1))<<L)];}
 T sample(float x,float y){
  float u=floorf(x),v=floorf(y);int a=int(u),b=int(v);
  return mix(mix(at(a,b),at(a+1,b),x-u),mix(at(a,b+1),at(a+1,b+1),x-u),y-v);
 }
};
Texture<float,9> grain,cloud;
Texture<V,12,11> sky;
inline float noise(float x,float y){return cloud.sample(x,y);}
void textures(){
 for(int i=0;i<512*512;i++)grain.data[i]=rand01(i);
 #pragma omp parallel for
 for(int j=0;j<512;j++)for(int i=0;i<512;i++){
  float f=0,amp=.39f;
  for(int k=64;k;k/=2){
   int x=i/k,y=j/k,m=512/k-1;
   float a=smooth((i%k)/float(k)),b=smooth((j%k)/float(k));
   f+=amp*mix(mix(grain.at(x,y),grain.at((x+1)&m,y),a),mix(grain.at(x,(y+1)&m),grain.at((x+1)&m,(y+1)&m),a),b);amp*=.645f;
  }
  cloud.at(i,j)=f;
 }
 #pragma omp parallel for
 for(int j=0;j<2048;j++){
  for(int i=0;i<4096;i++){
   float a=i*(tau/4096),v=j-1024.f;
   float u=i*.25f,w=j*.25f;
   float n=noise(u,w),b=noise(u+n*80,w+n*64);
   float lane=bell((v-90-145*sinf(3*a)+230*(b-.5f))/116.f);
   V c=V(.002f,.005f,.013f)+V(.015f,.052f,.082f)*(.13f+2*bell((v-35)/305)*n*n)
       +V(.028f,.082f,.121f)*(lane*sq(max(0.f,3*b-.82f))*(.36f+n));
   sky.at(i,j)=c*.47f;
  }
 }
 for(int i=0;i<34500;i++){
  int x=rand01(4*i)*4096,y=rand01(4*i+1)*2048;
  float h=rand01(4*i+2),r=.29f+.6f*h*h*h*h;
  V c=mix(V(.45f,.74f,1),V(1,.75f,.45f),rand01(4*i+3))*(.08f+2.8f*fifth(h)*h*h*h);
  int l=h>.974f?9:2;
  for(int b=-l;b<=l;b++)for(int a=-l;a<=l;a++){
   float d=(a*a+b*b)/(r*r);
   sky.at(x+a,y+b)+=c*(1/(1+d*(1+d))+(l>2?.044f*sat(1-d*.012f)/(1+.12f*d)+.086f*(!a||!b)*sat(1-d*.012f)/(1+.28f*d):0));
  }
 }
}
enum Type{DISC,BOX,BALL};
enum Mat{BRASS,DARK,GILT,ENAMEL,TRACK,COPPER,DIAL,SOLAR,AQUA,ONYX,PEARL,RUBY,OPAL};
struct Object{
 Type type;
 Mat mat;
 V p,n,u,v;
 float r,h,in,bevel,rot;
 int left,right,top,bottom;
};
vector<Object> objects;
V eye,fw,rt,up,ray0,dx,dy;
float focal,T,phase,eclipse,ssx,ssy,rsun;
int act;
struct Planet{V p;float r;Mat mat;};
Planet planets[5];
V satNormal,hoopNormal[2];
void add(Type ty,Mat mat,V p,V n,V u,float r,float h,float in,float bevel,float rot=0){
 V v=cross(n,u);
 Object o={ty,mat,p,n,u,v,r,h,in,bevel,rot,0,0,0,0};
 V pc=p-eye;
 // Project a tight conservative box, including objects crossing the near plane.
 float x0=W,x1=0,y0=H,y1=0;
 float b=ty==BOX?in:r;
 for(int i=0;i<8;i++){
  V q=pc+n*((i&1)?h:-h)+u*((i&2)?r:-r)+v*((i&4)?b:-b);
  float f=focal/max(.04f,dot(q,fw));
  float x=W*.5f+dot(rt,q)*f,y=H*.5f-dot(up,q)*f;
  x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y);
 }
 o.left=max(0,int(x0)-1);o.right=min(W,int(x1)+2);o.top=max(0,int(y0)-1);o.bottom=min(H,int(y1)+2);
 if(o.left<o.right&&o.top<o.bottom)objects.push_back(o);
}
void ring(V p,float r,float ri,float h,Mat m=BRASS,float b=.012f,V n=Y,float a=0){
 V u=unit(cross(n,V(.001f,.01f,1)));
 add(DISC,m,p,n,u,r,h,ri,min({b,h,(r-ri)*.45f}),a);
}
void box(V p,V u,float r,float w,float h,Mat m=BRASS,float b=.012f){
 add(BOX,m,p,Y,u,r,h,w,b);
}
void ball(V p,float r,Mat m){add(BALL,m,p,Y,V(1,0,0),r,r,0,0);}
void gear(V p,float r,float in,float h,int teeth,float a,Mat m=BRASS){
 ring(p,r,in,h,m,.012f);
 for(int j=0;j<teeth;j++){
  V d=polar(j*tau/teeth+a);
  float w=pi*r/teeth;
  box(p+d*(r+.39f*w),d,.68f*w,w*.52f,h*.91f,m,.009f);
 }
 ring(p+Y*h,r*.97f,r*.92f,.009f,GILT,.005f);
 ring(p+Y*h,in+.034f,in,.012f,GILT);
}
void scene(int f,float shutter=0){
 T=(f+shutter)/24.f;act=f/96;phase=(f%96+shutter)/95.f;
 float t=phase,az,d,y,target,fov;
 float outer=1.91f+.067f*T;
 eclipse=0;
 if(!act){
  az=-.46f+.93f*t;d=13.65f-1.45f*t;y=5.95f-1.55f*t;target=1.41f+.18f*t;fov=34;
 }else if(act==1){
  float approach=smooth((t-.47f)/.61f);
  az=-1.025f+1.91f*t;d=6.88f-1.65f*t-2.25f*approach;y=3.95f-2.76f*t-.31f*approach;target=1.55f+.84f*t-.40f*approach;fov=47+5*t+14*approach;
 }else{
  float k=sstep(0,.74f,t);
  az=outer-.51f*sq(max(0.f,1-t/.735f));d=11.95f-1.75f*t;y=3.23f-.79f*k;target=2.08f+.36f*k;fov=29-5*t;
  eclipse=sstep(.29f,.73f,t);
 }
 eye=d*polar(az)+y*Y;fw=unit(Y*target-eye);rt=unit(cross(fw,Y));up=cross(rt,fw);
 focal=H*.5f/tanf(fov*pi/360);dx=rt/focal;dy=-up/focal;
 ray0=fw-dx*(W*.5f-.5f)-dy*(H*.5f-.5f);
 float sf=focal/dot(Sun-eye,fw);ssx=W*.5f+sf*dot(Sun-eye,rt);ssy=H*.5f-sf*dot(Sun-eye,up);rsun=SR*sf;
 objects.clear();
 planets[0]={3.45f*polar(-1.25f+.184f*T)+1.98f*Y,.655f,AQUA};
 planets[1]={4.6f*polar(outer)+2.44f*Y,.558f,ONYX};
 planets[2]={4.46f*polar(-1.89f+.223f*T-.176f*max(0.f,T-4.f))+2.71f*Y,.50f,PEARL};
 planets[3]={2.36f*polar(.22f+.365f*T)+1.48f*Y,.324f,RUBY};
 planets[4]={3.01f*polar(3.35f-.275f*T)+1.21f*Y,.215f,OPAL};
 satNormal=unit(Y+polar(outer+1.31f)*.39f-polar(outer)*(.55f-.33f*sstep(2,8,T)));
 ball(Sun,SR,SOLAR);
 for(auto q:planets)ball(q.p,q.r,q.mat);
 // Turned central arbor and stacked, independently driven trains.
 ring(Y*.085f,1.54f,0,.085f,DARK,.055f);
 ring(Y*.16f,1.51f,0,.035f,GILT);
 ring(Y*.216f,1.39f,0,.04f,BRASS);
 gear(Y*.295f,1.29f,.73f,.066f,76,T*.14f);
 ring(Y*.374f,1.14f,0,.026f,ENAMEL);
 for(int i=0;i<5;i++){
  float l=.444f+.118f*i;
  float r=1.08f-.132f*i;
  ring(Y*l,r,0,.055f,i%2?COPPER:BRASS,.021f);
  ring(Y*l,r+.008f,r-.04f,.017f,DARK);
  ring(Y*(l+.04f),r+.01f,r-.03f,.009f,GILT);
 }
 gear(Y*.993f,.61f,.32f,.053f,40,-T*.34f);
 ring(Y*1.105f,.36f,0,.10f,BRASS,.06f);
 ring(Y*1.22f,.27f,0,.11f,DARK);
 ring(Y*1.32f,.4f,0,.045f,GILT);
 ring(Y*1.41f,.46f,0,.055f,BRASS);
 ring(Y*1.47f,.52f,0,.027f,GILT);
 // Graduated orbital rails. Each has a dark chased channel and two bright lips.
 for(int j=0;j<5;j++){
  int ix[]={1,2,0,4,3};int i=ix[j]; auto q=planets[i];
  V n=unit(V(q.p.x,0,q.p.z)),v=cross(Y,n);
  float r=dot(n,q.p),l=.444f+.118f*j;
  float rail=r+(j==1?-.15f:0);
  float a=angle(n.x,n.z);
  if(j!=1){
   ring(Y*(l-.093f),rail+.094f,rail-.094f,.041f,TRACK,.014f,Y,a);
   ring(Y*(l-.09f),rail+.099f,rail+.081f,.047f,GILT,.008f);
  }
  // Paired struts with a recessed core, and short counterweight.
  box(Y*l+n*(r*.5f-.27f),n,r*.5f+.4f,.102f,.044f,DARK);
  for(float k:{-1.f,1.f})box(Y*l+n*(r*.5f-.27f)+v*(k*.095f),n,r*.5f+.43f,.034f,.058f,BRASS);
  box(Y*(l+.046f)+n*(r*.5f),n,r*.49f,.022f,.01f,GILT,.005f);
  V foot=n*r+Y*l;
  float stop=q.p.y-q.r;
  ring(foot,.188f,0,.089f,BRASS,.026f);
  ring(foot+.09f*Y,.144f,0,.029f,DARK);
  ring(foot+.129f*Y,.127f,0,.022f,GILT);
  ring(n*r+Y*((l+stop)*.5f),.048f,0,(stop-l)*.5f+.035f,BRASS);
  for(float h:{l+.2f,stop-.09f})ring(n*r+h*Y,.077f,0,.025f,GILT);
  ring(n*r+Y*stop,.126f,0,.045f,BRASS);
  for(int k=0;k<3;k++)ball(foot-n*(.32f+.28f*k)+Y*.062f,.038f,GILT);
 }
 for(int j=0;j<6;j++){
  V p=polar(tau*j/6+.27f)*1.915f+Y*.285f;
  gear(p,.542f,.375f,.049f,32,-T*.14f*76/32+.04f,COPPER);
  for(int i=0;i<3;i++)box(p,polar(pi*i/3-T*.14f*76/32),.41f,.036f,.031f);
  ring(p,.156f,0,.075f,BRASS);ring(p+.078f*Y,.082f,0,.026f,GILT);
  ring(p-.113f*Y,.114f,0,.127f,DARK);
 }
 // Gimbals turned about the vertical spindle.
 for(int j=0;j<2;j++){
  V n=unit(polar(j?-.76f-.227f*T:.49f+.19f*T)+Y*(j?-.46f:.2f));
  hoopNormal[j]=n;
  float r=1.38f+j*.31f;
  ring(Sun,r,r-.087f,.039f,TRACK,.013f,n,T*.53f);
  ring(Sun,r+.011f,r-.009f,.051f,GILT,.009f,n);
  V u=unit(cross(n,Y)),v=cross(n,u);
  for(int i=0;i<8;i++){
   float a=i*pi/4+T*.21f;
   ball(Sun+(u*cosf(a)+v*sinf(a))*(r-.035f),i%2?.045f:.065f,GILT);
  }
 }
 // Raised bezel and chapter ring.
 ring(Y*(-.16f),6.38f,0,.16f,DIAL,.04f);
 ring(Y*(-.28f),6.46f,6.18f,.069f,BRASS,.042f);
 ring(Y*.032f,6.39f,6.11f,.062f,TRACK,.026f);
 ring(Y*.072f,6.42f,6.367f,.065f,GILT,.025f);
 ring(Y*.049f,6.11f,6.064f,.052f,BRASS);
 for(int i=0;i<32;i++){
  V p=polar(i*tau/32)*6.24f;
  ball(p+.089f*Y,.045f,GILT);
 }
}
struct Hit{float t;int id,side;};
void traceRow(int y,V first,Hit* hits){
 for(int x=0;x<W;x++)hits[x]={1.e5f,-1,0};
 for(int id=0;id<int(objects.size());id++){
  const Object& o=objects[id];if(y<o.top||y>=o.bottom)continue;
  V q=eye-o.p;float rr=o.r*o.r;
  int x0=o.left,x1=o.right;
  if(o.type==BALL){
   float c=len2(q)-rr;
   for(int x=x0;x<x1;x++){
    V d=first+dx*x;
    float b=dot(q,d),a=len2(d),h=b*b-a*c;
    if(h>0){float t=(-b-sqrtf(h))/a;if(t>.025f&&t<hits[x].t)hits[x]={t,id,0};}
   }
   continue;
  }
  float an=dot(o.n,q),dn=dot(o.n,first),dnx=dot(o.n,dx);
  if(o.type==BOX){
   float h0=(-o.h-an)/dn,h1=(o.h-an)/dn;
   if(h0>h1)swap(h0,h1);
   if(h1<0)continue;
   float a=dot(q,o.u),b=dot(q,o.v);
   for(int x=x0;x<x1;x++){
    V d=first+dx*x;
    float iu=1.f/dot(o.u,d),iv=1.f/dot(o.v,d);
    float t0=-a*iu,t1=-b*iv,wu=o.r*fabsf(iu),wv=o.in*fabsf(iv);
    float h=max(h0,max(t0-wu,t1-wv));
    if(h>.025f&&h<hits[x].t&&h<=min(h1,min(t0+wu,t1+wv)))hits[x]={h,id,0};
   }
   continue;
  }
  // A finite annular solid has two plane faces and two cylindrical walls.
  V qp=q-an*o.n;
  float c=len2(qp),ri=o.in*o.in;
  float face=an>0?o.h:-o.h;
  for(int x=x0;x<x1;x++){
   float nd=dn+dnx*x;
   float t=(face-an)/nd;
   if(t>=hits[x].t)continue;
   if(t<0&&fabsf(an)>o.h)continue;
   V d=first+dx*x;
   float b=dot(d,qp),a=len2(d)-nd*nd;
   float r2=(a*t+2*b)*t+c;
   if(t>.025f&&r2<=rr&&r2>=ri){hits[x]={t,id,face>0?1:-1};continue;}
   bool inside=r2<ri;
   float disc=b*b-a*(c-(inside?ri:rr));
   if(disc<=0)continue;
   float tw=(-b+(inside?1.f:-1.f)*sqrtf(disc))/a;
   if(tw>.025f&&tw<hits[x].t&&fabsf(an+nd*tw)<o.h)hits[x]={tw,id,inside?-2:2};
  }
 }
}
V background(V d){
 return sky.sample(angle(d.x,d.z)*(4096/tau),1024+651.9f*d.y*(1+.21f*d.y*d.y));
}
inline V env(V r){
 // Reflected strip lights and the cool vault above the table.
 float a=r.x*.62f+r.z*.785f,b=r.z*.62f-r.x*.785f;
 float dark=sstep(-.18f,.45f,r.y);
 V c=mix(V(.047f,.03f,.021f),V(.20f,.27f,.34f),dark);
 float key=bell((a+.32f)*5)*sstep(-.2f,.6f,r.y+.54f*b);
 float strip=bell((a+.32f)*24)*sat(2*r.y+b);
 float fill=bell((b-.12f)*11)*sstep(.0f,.65f,-a+.5f*r.y);
 float rim=bell((r.y+.045f)*25);
 return c*(.32f+dark*.5f)+V(1,.83f,.56f)*(key*2.2f+strip*6+rim*.53f)
       +V(.55f,.8f,1)*(3.7f*fill+1.5f*bell((r.y-.77f)*15));
}
inline float glint(V r,V l,float w){
 float x=(1.f-dot(r,l))*w;
 return 1.f/(1+x+x*x);
}
V solar(V n){
 float u=angle(n.x,n.z)*81.4873f+T*4,v=n.y*198.f;
 float a=noise(u,v),b=noise(u*3+a*65,v*2+a*58+T*5),g=grain.sample(u*7,v*6);
 float h=sat(1.45f*b+.84f*a+.29f*g-.66f);
 return mix(V(3.8f,.44f,.012f),V(10,5.f,.88f),h*h)*(1+eclipse);
}
float dialMarks(float r,float a,float aa){
 float f=0;
 for(float d:{1.62f,2.16f,2.76f,3.23f,3.83f,4.19f,4.99f,5.16f,5.82f,5.91f,6.03f}){
  float x=fabsf(r-d);
  f+=line(x,.009f,aa)+line(x-.038f,.003f,aa)*.55f;
 }
 if(r>5.15f){
  float d=fabsf(rep(a*12)),x=d*2.88f;
  f+=line(rep(a*360)*.099f,.009f,aa)*sstep(5.67f,5.7f,r)*sstep(5.82f,5.795f,r);
  f+=line(rep(a*60)*.576f,.015f,aa)*sstep(5.51f,5.53f,r)*sstep(5.81f,5.79f,r);
  float y=r-5.49f;
  f+=line(fabsf(y)+x*2-.256f,.014f,aa)+line(x,.015f,aa)*line(y,.216f,aa);
  f+=line(y,.076f,aa)*line(x,.032f,aa);
  f+=line(y+.126f,.009f,aa)*line(x-.66f,.49f,aa);
  f+=line(sqrtf(sq(x-.75f)+sq(y))-.062f,.011f,aa);
 }else{
  float k=r<3.23f?2.77f:(r<4.19f?3.83f:4.99f);
  f+=line(rep(a*144)*r*(tau/144),.009f,aa)*line(r-k+.071f,.052f,aa);
  f+=line(rep(a*24)*r*(tau/24),.01f,aa)*line(r-k+.14f,.125f,aa);
  float u=rep(a*12)*r*(tau/12);
  f+=line(u,.006f,aa)*.66f+line(fabsf(u)-.034f,.004f,aa)*.43f;
  float x=fabsf(u),v=r-3.52f;
  f+=line(fabsf(v)+x*.62f-.19f,.009f,aa);
  f+=line(sqrtf(x*x+v*v)-.087f,.008f,aa);
 }
 return min(1.f,f);
}
V metal(V p,V n,V d,Mat m,float ao=1){
 V r=reflect(d,n),s=Sun-p;
 float dis=len2(s);s=s/sqrtf(dis);
 float nd=sat(-dot(n,d)),nl=sat(dot(n,s));
 V tint=m==DARK?V(.19f,.114f,.077f):m==COPPER?V(.86f,.33f,.13f):m==GILT?V(1,.72f,.33f):V(.85f,.479f,.164f);
 if(m==ENAMEL)tint=V(.032f,.085f,.115f);
 float fres=fifth(1-nd);
 V refl=env(r);
 float spec=glint(r,s,dis*2.8f);
 V c=(refl*.56f+hot*(spec*9.f+nl*(1.92f/(.8f+dis)))+V(.046f,.052f,.06f)*(.5f+.5f*n.y));
 return ao*(c*mix(tint,V(1,.9f,.73f),fres*.64f)+tint*(.023f+.064f*nl));
}
V table(V p,V d,float t,bool secondary=false){
 float r=len(p),a=angle(p.x,p.z)/tau;
 float aa=min(.046f,1.2f*t/focal+.0012f);
 float base=noise(p.x*64,p.z*64);
 float grit=grain.sample(155*p.x,155*p.z);
 float f=dialMarks(r,a,aa);
 float shadow=1,ao=sstep(1.34f,1.9f,r)*.85f+.15f;
 V caustic(0),refl(0);
 V rd={d.x,-d.y,d.z};
 V l=Sun-p; float dl=len(l);l=l/dl;
 float smear=.66f+.5f*base+.14f*grit;
 if(!secondary){
  for(auto b:planets){
   V q=b.p-p;
   float h=dot(rd,q),rad=b.r*b.r;
   float df=len2(q)-h*h;
   if(h>0)refl+= (b.mat==AQUA?V(.04f,.37f,.58f):V(.27f,.137f,.065f))*sstep(rad*1.85f,.4f*rad,df);
   // Project the drive bars and the turned pillars towards the point source.
   float x=p.x*b.p.z-p.z*b.p.x;
   float rad2=b.p.x*b.p.x+b.p.z*b.p.z;
   float z=p.x*b.p.x+p.z*b.p.z;
   if(z>0){
    float perp=x*x/rad2;
    float sw=sstep(1.65f*rad2,1.1f*rad2,z)*sstep(.064f,.002f,perp);
    float sp=sstep(.12f,.001f,perp)*sstep(.94f*rad2,1.08f*rad2,z);
    shadow*=1-.64f*max(sw,sp);
   }
   float u=sq(q.x)+sq(q.z);ao*=.36f+.64f*sat(5*u);
   if(u<3){
    float phi=angle(q.x,q.z);
    float streak=grain.sample(phi*(24/pi),T*.35f);
    float w=sqrtf(u)/b.r+.068f*sinf(3*phi+T*1.43f)+.04f*sinf(6*phi-T*1.64f);
    float ca=bell((w-.83f+.14f*base)*11)+.77f*bell((w-.69f+.08f*grit)*19)+.55f*bell(w);
    caustic+=(b.mat==AQUA?V(.024f,.56f,1):b.mat==RUBY?V(1,.077f,.018f):V(1,.43f,.095f)*.36f)*(ca*ca*(.36f+1.25f*streak));
   }
  }
  for(float rr:{2.36f,3.01f,3.45f,4.6f})shadow*=1-.51f*bell((r-rr)*7);
 }
 float shine=glint(rd,l,13.f+base*6);
 V slate=V(.015f,.043f,.06f)*(.45f+base+.5f*grit);
 V c=slate+hot*((shine*1.05f+.036f)*smear*shadow)+refl*.44f+V(.051f,.119f,.173f)*fifth(1+d.y)*smear;
 V etch=gold*(.22f+.29f*smear+shine*1.7f)*(.4f+.6f*shadow);
 return (mix(c,etch,f)+caustic)*ao;
}
// Secondary rays use the central planes of the narrow graduated rails.
V throughMachine(V start,V out){
 V toSun=Sun-start;float t=dot(toSun,out);
 float nearT=1e4f;
 V result(0);
 float miss=len2(toSun)-t*t;
 if(t>0&&miss<SR*SR){
  nearT=t-sqrtf(SR*SR-miss);
  result=solar((out*nearT-toSun)/SR);
 }
 for(int j=0;j<2;j++){
  V n=hoopNormal[j];
  float t=dot(toSun,n)/dot(out,n);
  if(t<0||t>nearT)continue;
  V q=t*out-toSun;
  float u=len(q)-(1.337f+.31f*j);
  if(fabsf(u)<.051f){
   nearT=t;
   result=gold*(.18f+2.1f*bell((fabsf(u)-.04f)*120));
  }
 }
 if(out.y<-.01f){
  for(int j=0;j<4;j++){
   const float radius[]={4.6f,3.45f,3.01f,2.36f};
   float u=(.351f+.118f*(j+(j>0))-start.y)/out.y;
   if(u<=0||u>=nearT)continue;
   V q=start+out*u;
   float x=sqrtf(q.x*q.x+q.z*q.z)-radius[j];
   if(fabsf(x)<.1f){
    nearT=u;
    result=gold*(.15f+1.27f*bell((fabsf(x)-.085f)*43));
   }
  }
  float u=-start.y/out.y;
  V pt=start+out*u;
  if(u<nearT&&len2(pt)<40)return table(pt,out,u,true);
 }
 if(nearT<1e4f)return result;
 return background(out)*1.72f+env(out)*.105f;
}
// Snell refraction through both interfaces of a solid sphere.
V glassRay(V p,V n,V d,float rad,float eta){
 float c=-dot(d,n);
 V tr=d*eta+n*(eta*c-sqrtf(1-eta*eta*(1-c*c)));
 float dist=-2*dot(n,tr);
 V ne=n+tr*dist;
 V out=tr/eta+ne*(c-.5f*dist/eta);
 V start=p+tr*(rad*dist);
 return throughMachine(start,out);
}
V planetShade(const Object& o,V p,V n,V d){
 if(o.mat==SOLAR)return solar(n)*(.65f+.35f*sat(-dot(n,d)*1.6f));
 V s=unit(Sun-p),r=reflect(d,n);
 float c=sat(-dot(n,d)),f=fifth(1-c),l=dot(n,s);
 float u=angle(n.x,n.z)*81.487f+T*6,v=(n.y+.26f*n.x)*184;
 float b=noise(u,v),h=noise(u*3+b*39,v*3+b*44);
 float spec=glint(r,s,58);
 V light=env(r),col;
 if(o.mat==AQUA||o.mat==OPAL){
  V tint=o.mat==AQUA?V(.09f,.62f,.91f):V(.92f,.48f,.19f);
  V through=glassRay(p,n,d,o.r,.72f);
  through.x=glassRay(p,n,d,o.r,.724f).x;
  through.z=glassRay(p,n,d,o.r,.713f).z;
  float k=bell((c-.39f)*24),w=bell((c-.69f)*18);
  col=through*mix(V(1),tint,.73f)*(.76f-.56f*f);
  col+=tint*(.021f+.24f*sq(1-c)+.44f*powf(sat(-l),4.f)+.42f*k+.15f*w);
  col+=light*(.066f+.54f*f)+V(1,.59f,.24f)*(spec*7+glint(r,s,13)*.62f);
  col+=throughMachine(p,r)*(.039f+.39f*f);
  col+=V(.36f,.87f,1)*(.12f*bell((c-.24f)*56)+.42f*bell((c-.56f)*43))*sat(-l+.4f);
  col+=V(1,.135f,.052f)*(bell((c-.32f)*46)*.5f)+V(.15f,.52f,1)*bell((c-.27f)*40)*.8f;
  return col;
 }
 if(o.mat==ONYX){
  float band=noise(u*.38f,(n.y+.34f*n.x)*505+b*24);
  col=mix(V(.007f,.013f,.023f),V(.092f,.15f,.193f),band*band)*(.27f+1.4f*sat(l)+.43f*h);
  col=col*(1-.91f*eclipse)+light*(.024f+.08f*f)*(1-.95f*eclipse);
  col+=hot*((.23f+eclipse*2)*f+2.5f*spec+sat(l)*.19f);
  return col;
 }
 if(o.mat==RUBY){
  col=mix(V(.125f,.014f,.008f),V(.97f,.19f,.041f),sat(.25f+2*(h-.42f)+b*.4f));
 }else{
  float j=noise(u*.21f,v*1.36f+16*b+8*h);
  float band=.5f+.5f*sinf(v*.35f+b*7+h*3);
  col=mix(V(.115f,.048f,.021f),V(.99f,.76f,.47f),sat(j*1.3f+band*.41f-.17f));
 }
 return col*(V(.185f,.254f,.33f)*(.9f+n.y*.48f)+V(1,.66f,.31f)*sat(l)*1.9f)+light*(.027f+.16f*f)+hot*(3.6f*spec+f*.42f);
}
V solid(const Object& o,V p,V d,float t,int side){
 V a=p-o.p;
 if(o.type==BALL)return planetShade(o,p,unit(a),d);
 if(o.mat==DIAL&&side==1)return table(p,d,t);
 float y=dot(a,o.n),x=dot(a,o.u),z=dot(a,o.v);
 float b=o.bevel;
 if(o.type==BOX){
  V n=o.n*copysignf(max(0.f,b-o.h+fabsf(y)),y)
      +o.u*copysignf(max(0.f,b-o.r+fabsf(x)),x)
      +o.v*copysignf(max(0.f,b-o.in+fabsf(z)),z);
  return metal(p,unit(n),d,o.mat);
 }
 V axis=a-o.n*y;
 float r=len(axis);
 float ny=copysignf(max(0.f,b-o.h+fabsf(y)),y);
 float nr=max(0.f,b-o.r+r)-(o.in>0?max(0.f,b-r+o.in):0);
 V n=unit(o.n*ny+axis*(nr/max(1.e-6f,r)));
 Mat m=o.mat;
 float ao=1;
 if(m==TRACK){
  float a=(angle(x,z)-o.rot)/tau;
  float u=(r-o.in)/(o.r-o.in);
  float pitch=(o.r>3?240.f:120.f);
  float aa=min(.42f,t*pitch/(focal*tau*o.r));
  if(abs(side)==1&&u>.15f&&u<.85f){
   m=ENAMEL;
   float f=max(line(rep(a*pitch),.085f,aa)*sstep(.37f,.47f,u),line(rep(a*(pitch/5)),.043f,aa*.2f));
   return mix(metal(p,n,d,m),metal(p,n,d,GILT),f);
  }else if(abs(side)==2){
   float v=y/o.h;
   ao=1-.65f*line(v,.24f,.24f);
  }
 }else if(m==DIAL)m=DARK;
 return metal(p,n,d,m,ao);
}
// Thin, partially transmitting particulate ring, depth tested against the planet.
V saturn(V c,V d,float depth){
 V rel=planets[1].p-eye;
 float den=dot(satNormal,d),t=dot(satNormal,rel)/den;
 if(t<=0||t>=depth)return c;
 V a=t*d-rel;
 float r2=len2(a);
 if(r2>.716f*.716f&&r2<1.335f*1.335f){
  float r=sqrtf(r2),u=(r-.716f)/.619f;
  float stripe=grain.sample(u*63,7);
  float b=grain.sample(u*20,3);
  float alpha=(.31f+.64f*stripe)*(.7f+.3f*b);
  alpha*=1-.97f*line(u-.63f,.038f,.012f);
  alpha*=1-.81f*line(u-.861f,.013f,.01f);
  alpha*=sstep(.0f,.15f,u)*sstep(1,.98f,u);
  V l=unit(Sun-planets[1].p);
  float shadow=dot(a,l)<0?sstep(.24f,.39f,r2-sq(dot(a,l))):1;
  V dust=mix(V(.34f,.17f,.089f),V(1,.75f,.44f),b)*((.22f+.19f*eclipse+1.6f*shadow)*(.28f+stripe));
  dust+=V(1,.74f,.33f)*(line(u-.57f,.009f,.012f)+line(u-.955f,.006f,.01f)+line(u-.168f,.008f,.01f))*1.7f;
  return mix(c,dust,alpha);
 }
 return c;
}
V hdr[H][W];
unsigned char rgb[H][W][3];
float rays[2048];
void sampleRow(int y,float sx,float sy,float weight){
 Hit hits[W];
 V first=ray0+dy*(y+sy)+dx*sx;
 traceRow(y,first,hits);
 for(int x=0;x<W;x++){
  V d=first+dx*x;
  Hit h=hits[x];
  V p=eye+d*h.t;float dist=len(d);
  d=d/dist;
  V col=h.id<0?background(d):solid(objects[h.id],p,d,h.t,h.side);
  col=saturn(col,d,h.t*dist);
  float ux=(x+.5f+sx-ssx)/rsun,uy=(y+.5f+sy-ssy)/rsun;
  float r2=ux*ux+uy*uy;
  if(r2<36){
   float r=sqrtf(r2);
   float k=max(0.f,r-.985f),e=.20f+1.65f*eclipse;
   // Integrate a (1 + radius^2)^(-3/2) scattering density along the
   // camera ray, truncating its column at the nearest opaque surface.
   V delta=Sun-eye;
   float axis=dot(d,delta),falloff=1.4f+len2(delta)-axis*axis;
   float z=h.t*dist-axis;
   float lens=.064f*(z/sqrtf(falloff+z*z)+axis/sqrtf(falloff+axis*axis))/falloff;
   float a=(angle(uy,ux)/tau+.5f)*2048.f;
   int i=int(a);float q=mix(rays[i&2047],rays[(i+1)&2047],a-i);
   float radial=1.f/(1+k*(5+12*k));
   float halo=(radial*(.54f+eclipse*2.5f)+bell(k*16)*(.65f+3*eclipse));
   float occ=h.id<0||objects[h.id].mat==SOLAR?1.f:sstep(len(eye-Sun)-1.24f,len(eye-Sun)+1.4f,h.t)*.57f;
   float arc=(halo+q*q*e/(1+k*(1.4f+3*k)))*occ;
   col+=V(1,.375f,.078f)*(lens*(1-.9f*eclipse)+arc)*sstep(6.f,4.4f,r);
   col+=V(1,.55f,.14f)*(.014f+eclipse*.14f)*bell(uy*96)/(1+.27f*r2);
  }
  hdr[y][x]+=col*weight;
 }
}
constexpr int BW=W/4,BH=H/4;
V lo[BH][BW],tmp[BH][BW],bloom[BH][BW];
void blur(int radius){
 #pragma omp parallel for
 for(int y=0;y<BH;y++){
  V s(0);
  for(int i=-radius;i<=radius;i++)s+=lo[y][max(0,i)];
  for(int x=0;x<BW;x++){
   tmp[y][x]=s*(1.f/(2*radius+1));
   s+=lo[y][min(BW-1,x+radius+1)]-lo[y][max(0,x-radius)];
  }
 }
 #pragma omp parallel for
 for(int x=0;x<BW;x++){
  V s(0);
  for(int i=-radius;i<=radius;i++)s+=tmp[max(0,i)][x];
  for(int y=0;y<BH;y++){
   lo[y][x]=s*(1.f/(2*radius+1));
   s+=tmp[min(BH-1,y+radius+1)][x]-tmp[max(0,y-radius)][x];
  }
 }
}
float lut[16384];
void post(){
 #pragma omp parallel for
 for(int y=0;y<BH;y++)for(int x=0;x<BW;x++){
  V s(0);
  for(int j=0;j<4;j++)for(int i=0;i<4;i++)s+=hdr[4*y+j][4*x+i];
  lo[y][x]=s*(1.f/16*sat((s.x+s.y+s.z)/40-.28f));
 }
 blur(2);blur(2);
 #pragma omp parallel for
 for(int y=0;y<BH;y++)for(int x=0;x<BW;x++)bloom[y][x]=lo[y][x]*.078f;
 blur(8);blur(10);
 float fade=sstep(0,.32f,T)*sstep(287.f/24,11.4f,T);
 #pragma omp parallel for
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  float v=sq((x-640)*.0012f)+sq((y-360)*.00155f);
  float gain=(1-.60f*v)*.72f;
  float u=max(0.f,.25f*x-.375f),v0=max(0.f,.25f*y-.375f);
  int i=int(u),j=int(v0),ii=min(i+1,BW-1),jj=min(j+1,BH-1);
  auto glow=[&](int a,int b){return bloom[b][a]+lo[b][a]*(.092f-.054f*eclipse);};
  V fog=mix(mix(glow(i,j),glow(ii,j),u-i),mix(glow(i,jj),glow(ii,jj),u-i),v0-j);
  V c=(hdr[y][x]+fog)*gain;
  float n=rand01(y*W+x)-.5f;
  auto tone=[&](float a){
   return (unsigned char)(min(255.f,max(0.f,lut[clamp(int(a*4096),0,16383)]+n))*fade+.5f);
  };
  rgb[y][x][0]=tone(c.x);rgb[y][x][1]=tone(c.y);rgb[y][x][2]=tone(c.z);
 }
}
#include "titles.h"
int main(int argc,char**argv){
 if(argc>1&&!strcmp(argv[1],"--score")){
  if(argc!=3)return 2;
  score(argv[2]);return 0;
 }
 double start=omp_get_wtime();
 textures();
 for(int i=0;i<16384;i++){
  float x=i/4096.f;
  lut[i]=255*powf(sat(x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f)),1/2.2f);
 }
 for(int f=0;f<(argc>1?argc-1:288);f++){
  int frame=argc>1?atoi(argv[f+1]):f;
  if(frame<0||frame>=288)return 2;
  T=frame/24.f;
  for(int i=0;i<2048;i++){
   float a=i+T*8;
   rays[i]=grain.sample(a*.5f,T*.38f)*.28f+grain.sample(a*.125f,T*.27f)*.37f+grain.sample(a*.03125f,T*.26f)*.51f;
  }
  // Rotated subpixel patterns, with a short shutter for the fast dolly shot.
  int count=frame/96==1?6:4;
  const float sx[]={-.375f,.125f,.375f,-.125f,.28f,-.28f};
  const float sy[]={.125f,.375f,-.125f,-.375f,.26f,-.26f};
  for(int i=0;i<count;i++){
   if(!i||count==6)scene(frame,count==6?(i-2.5f)*.046f:0);
   #pragma omp parallel for schedule(dynamic,5)
   for(int y=0;y<H;y++){
    if(!i)fill(hdr[y],hdr[y]+W,V(0));
    sampleRow(y,sx[i],sy[i],1.f/count);
   }
  }
  T=frame/24.f;
  post();title(frame);
  if(fwrite(rgb,1,sizeof(rgb),stdout)!=sizeof(rgb))return 1;
  if(f%48==47||argc>1)fprintf(stderr,"frame %d  %.3f s\n",frame,omp_get_wtime()-start);
 }
}
