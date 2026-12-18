#include <cstdio>
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
#include <cassert>
using namespace std;
constexpr int W=1280,H=720,FPS=24,DUR=12,SR=44100,F=DUR*FPS,S=DUR*SR;
constexpr float pi=M_PI,tau=2*pi;
struct V{
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float k)const{return {x*k,y*k,z*k};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
};
constexpr V Y{0,1,0},sun{0,1.92,0},gold{1,.57,.21},hot{1,.38,.065},ice{.34,.76,1};
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float len(V a){return sqrtf(dot(a,a));}
V unit(V v){return v*(1/len(v));}
V dir(float a){return {sinf(a),0,cosf(a)};}
float sat(float a){return clamp(a,0.f,1.f);}
float sq(float x){return x*x;}
float smooth(float a){a=sat(a);return a*a*(3-2*a);}
template<class T>T mix(T a,T b,float k){return a+(b-a)*k;}
float fract(float a){return a-floorf(a);}
float wave(float a){return fabsf(fract(a+.5)-.5);}
float bell(float a){a=1/(1+a*a);return a*a;}
float angle(float x,float z){
 float a=fabsf(x),b=fabsf(z),v=min(a,b)/(max(a,b)+1e-12f),s=v*v;
 v*=.999866f+s*(-.3302995f+s*(.180141f+s*(-.085133f+s*.0208351f)));
 if(a>b)v=pi*.5f-v;
 return copysignf(z<0?pi-v:v,x);
}
float rnd(unsigned i){
 i^=i>>16;i*=0x7feb352d;i^=i>>15;i*=0x846ca68b;i^=i>>16;
 return i*2.3283064e-10f;
}
float noise[512*512];
V sky[1024][4096];
float tex(float x,float y){
 int i=floorf(x),j=floorf(y);
 auto at=[](int i,int j){return (j&511)*512+(i&511);};
 float u=x-i,v=y-j;
 return mix(mix(noise[at(i,j)],noise[at(i+1,j)],u),mix(noise[at(i,j+1)],noise[at(i+1,j+1)],u),v);
}
void maps(){
 for(int j=0;j<512;j++)for(int i=0;i<512;i++){
  float a=0;
  for(int k=2;k<=512;k*=2){
   float x=i*k/512.f,y=j*k/512.f;
   auto n=[&](int u,int v){return rnd(((int(x)+u)%k+((int(y)+v)%k)*512)^k*17051)-.5f;};
   float u=smooth(fract(x)),v=smooth(fract(y));
   a+=mix(mix(n(0,0),n(1,0),u),mix(n(0,1),n(1,1),u),v)*powf(2.f/k,.53f);
  }
  noise[j*512+i]=a;
 }
 #pragma omp parallel for
 for(int y=0;y<1024;y++)for(int x=0;x<4096;x++){
  float f=tex(x*.5,y*.5),g=tex(x*1.5+56*f,y*1.6),d=bell((y-460+195*sinf(x*tau/2048)+130*g)/205);
  sky[y][x]=V{.0018,.004,.012}+V{.014,.055,.092}*(sq(.67f+g+.6f*f)*(.13f+d))+V{.014,.011,.024}*sq(.6f+f);
 }
 for(int i=0;i<11500;i++){
  int x=4096*rnd(3*i+1),y=1024*rnd(3*i+2);
  float q=rnd(3*i),b=.1f+4*sq(sq(q*q)),w=.48f+.69f*sq(q*q);
  V c=mix(ice,gold,rnd(i+3)*.92f)*b;
  for(int j=-9;j<=9;j++)if(y+j>=0&&y+j<1024)for(int k=-9;k<=9;k++){
   V &v=sky[y+j][(x+k)&4095];
   float r=sqrtf(j*j+k*k);
   v=v+c*(bell(r/w)+.024f*bell(r/(3*w)));
  }
 }
}
V stars(V d){
 float x=angle(d.x,d.z)*(4096/tau)+4096,y=clamp(512-850*d.y,0.f,1022.f);
 int i=int(x)&4095,j=(i+1)&4095,k=y;
 return mix(mix(sky[k][i],sky[k][j],fract(x)),mix(sky[k+1][i],sky[k+1][j],fract(x)),fract(y));
}
struct Shot{const char* name;float distance,end,height,rise,focal,zoom;int notes[8];};
Shot shots[]={
 {"CLOCKWORK AWAKENING",14.7,12.9,4.3,5.45,1170,1080,{50,57,62,69,66,57,64,69}},
 {"REFRACTIVE CONJUNCTION",6.95,5.14,3.35,1.68,900,790,{74,81,88,85,78,90,81,76}},
 {"ECLIPSE CORONA",15.6,14.25,3.3,2.47,2670,3680,{38,45,50,57,62,66,69,76}}
};
enum {Sun,Glass,Stone,Dark,Metal,Base,Track,Wheel,Hoop,Rings};
struct Obj{V p,n;float r,h,in;int mat;float a;V color;};
vector<Obj> scene;
V eye,front,rightV,up;
float foc,t,u,eclipse;
int act;
void disk(V p,float r,float h,float hole=0,int m=Metal,float a=0,V n=Y){
 scene.push_back({p,n,r,h,hole,m,a,gold});
}
void rod(V a,V b,float r){
 disk((a+b)*.5,r,len(b-a)*.5,0,Metal,0,unit(b-a));
}
void gear(V p,float r,int count,float a){
 disk(p,r,.062,r*.26,Wheel,a);
 for(int j=0;j<count;j++)disk(p+dir(a+j*tau/count)*r,r*2/count,.056);
 disk(p+Y*.047,r*.48,.044);
}
void frame(int f){
 t=f/float(FPS);act=f/96;u=(f%96)/95.f;
 auto s=shots[act];
 float outer=-1.85f-.23f*t,glass=2.49f-.415f*t,k=smooth((u-.02f)/.71f);
 float a=act==0?-.73f+1.26f*u:act==1?glass+.54f-.96f*u:outer+.22f*sq(1-min(u*1.48f,1.f))+.019f*(.66f-u);
 float l=act==2?k:u;
 eye=dir(a)*mix(s.distance,s.end,u)+Y*mix(s.height,s.rise,l);
 front=unit(Y*(act==0?1.08f:act==1?1.38f+.43f*u:1.77f)-eye);
 rightV=unit(cross(front,Y));up=cross(rightV,front);foc=mix(s.focal,s.zoom,u);
 eclipse=act==2?smooth((u-.16f)*2):0;
 scene.clear();
 scene.push_back({sun,Y,.88,0,0,Sun});
 auto planet=[&](float d,float a,float y,float r,int m,V c){scene.push_back({dir(a)*d+Y*y,dir(a),r,0,d,m,a,c});};
 planet(1.57,-2.24f-.86f*t,1.46,.24,Stone,{.73,.102,.036});
 planet(2.39,1.26f-.63f*t,2.32,.365,Glass,{.6,.88,1});
 planet(3.36,glass,1.89,.582,Glass,{.085,.72,.83});
 planet(4.52,-.135f-.31f*t,2.02,.63,Stone,{.95,.48,.2});
 planet(5.62,outer,2.14,.528,Dark,{.051,.11,.165});
 for(int i=3;i<=5;i++){
  auto o=scene[i];
  disk(o.p,o.r*(i==3?1.55:1.93),0,o.r*1.23,Rings,i,unit(Y+dir(o.a+(i==5?1.26f:2.5f))*(i==5?.32f:.43f)));
 }
 disk({},6.65,.055,0,Base);
 disk(Y*-.128,6.71,.124);
 disk(Y*-.285,6.61,.05);
 disk(Y*.067,6.63,.046,6.47,Track);
 for(int i=1;i<=5;i++){
  auto o=scene[i];V d=dir(o.a);
  float h=.81f-.116f*i;
  V p=d*o.in+Y*h;
  disk(Y*(h-.096),o.in+.059,.037,o.in-.059,Track,o.a);
  rod(Y*h,p,.064);
  rod(Y*h-d*.63,Y*h-d*.97,.12);
  rod(p,o.p,.036);
  disk(p,.147,.102);
  disk(p+Y*.125,.095,.032);
  disk(o.p-Y*o.r,.28*o.r,.044);
  disk(o.p-Y*(o.r+.07),.16*o.r,.033);
  disk(Y*h,.49f-.041f*i,.035);
 }
 disk(Y*.55,.219,.55);
 for(int j=0;j<3;j++)gear(Y*(.2+.32*j),.94-.18*j,36-6*j,t*(j==1?-.42:.32));
 for(int j=0;j<4;j++)gear(dir(j*pi/2)*1.376f+Y*.20,.37,14,-t*.82f+.11);
 for(int j=0;j<2;j++){
  float a=.32*t+j*1.46;
  V n=unit(Y+dir(a)*((j?1.85f:3.9f)*(1-eclipse*.94f)));
  disk(sun,1.2+j*.16,.024,1.154+j*.17,Hoop,a,n);
 }
}
struct Hit{float z=100;int id=-1;V n{};};
struct Row{
 Hit h[W],ring[W];
 V b;float offset;
 void cast(int id){
  auto &o=scene[id];
  V v=eye-o.p,n=o.n;
  float r=o.r,l=o.h,r2=r*r,in=o.in*o.in,B=dot(b,b),X=-dot(v,rightV),Z=-dot(v,b);
  float nv=dot(v,n),nb=dot(b,n),nx=dot(rightV,n);
  float bound=r2+l*l,C=dot(v,v)-bound;
  int x0=0,x1=W;
  if(o.mat>=Metal&&n.y==1){
   if(fabsf(nv*B+Z*nb)>(r*fabsf(nb)+l)*sqrtf(B))return;
  }
  float q=X*X+Z*Z/B-C;
  if(q<=0)return;
  float m=C-X*X;
  if(m>0&&Z>0){
   float w=sqrtf(B*C*q),k=foc/m;
   x0=max(0,int(639+k*(X*Z-w)));x1=min(W,int(642+k*(X*Z+w)));
  }
  float A=dot(v,b),c=dot(v,v)-nv*nv;
  int sign=nv>0?1:-1;
  for(int x=x0;x<x1;x++){
   float s=(x+offset-640)/foc,d=A-X*s,e=B+s*s;
   Hit &p=h[x];
   if(o.mat<Metal){
    float g=d*d-C*e;
    if(g>0){
     float z=(-d-sqrtf(g))/e;
     if(z>0&&z<p.z)p={z,id};
    }
    continue;
   }
   float dn=nb+s*nx,z=(sign*l-nv)/dn;
   if(z>0&&z<p.z&&fabsf(nv)>=l){
    float rr=c+z*(2*(d-nv*dn)+z*(e-dn*dn));
    if(rr<r2&&rr>=in){
     if(o.mat!=Rings)p={z,id,n*sign};
     else if(z<ring[x].z)ring[x]={z,id,n*sign};
     continue;
    }
   }
   if(o.mat==Rings)continue;
   float a=e-dn*dn,f=d-nv*dn,g=f*f-a*(c-r2);
   if(g<=0)continue;
   z=(-f-sqrtf(g))/a;
   float y=nv+z*dn;
   if(z>0&&z<p.z&&fabsf(y)<l)p={z,id,(v+(b+rightV*s)*z-n*y)*(1/r)};
   else if(in>0&&(g=f*f-a*(c-in))>0){
    z=(-f+sqrtf(g))/a;y=nv+z*dn;
    if(z>0&&z<p.z&&fabsf(y)<l)p={z,id,(n*y-v-(b+rightV*s)*z)*(1/o.in)};
   }
  }
 }
};
V env(V r){
 float a=r.y+.19f*r.x,b=r.z+.33f*r.y;
 float f=bell((a-.38f)*12)+.52f*bell((a+.055f)*36)+.17f*bell((a-.62f)*32);
 return ice*(.022f+f*(.3f+2*sq(b))+5*bell((b-.32f)*21)*smooth(4*a))+
 gold*(.012f+bell((a+.42f)*10)*.62f+bell((b+.6f)*25)*smooth(6*a)*4);
}
V marble(V n,V c,float a,bool dark){
 float y=n.y+.17f*n.x;
 float x=angle(n.x,n.z)*81.49f+64*(a+t*.45f);
 float h=tex(x,y*240),v=y*610+54*h+12*tex(x*5,y*480);
 float f=tex(x*3,v*3)+tex(x,v*13)*.48f;
 return c*(.78f+f*.67f)+V{1,.8,.59}*(sq(.43f+tex(x,v))*(dark?.042f:.77f));
}
V fire(V n){
 float x=81.49f*angle(n.x,n.z)+19*t,y=206*n.y+3*t;
 float f=tex(x*2+tex(x,y)*70,y*3)+tex(x*8,y*10)*.6;
 return V{5.8,1.12,.042}+V{4,2.3,.48}*(.91f+f);
}
V through(V p,V d){
 V l=sun-p;
 float b=dot(d,l),r=dot(l,l)-b*b;
 if(b>0&&r<.7744f)return V{9,5,1.7};
 V c=env(d)*.16f;
 for(int i=1;i<=5;i++){
  auto &o=scene[i];V v=o.p-p;
  float k=dot(v,d),q=dot(v,v)-k*k;
  if(k>0&&q<o.r*o.r)return o.color*(1.3f-q/(o.r*o.r));
 }
 if(d.y<-.01f){
  V v=p-d*(p.y/d.y);
  float a=len(v);
  if(a<6.65f){
   float w=wave(a-.57f);
   c=gold*(.025f+.6f*bell(w*21)+.55f*bell(w*65-6)+.23f*bell(wave(a*9)*18));
   c=c*(.88f+2*bell(wave(angle(v.x,v.z)*15.28f)*7));
  }
 }else c=c+stars(d);
 return c+hot*(2*bell(max(0.f,r-.77f)*2)*sat(b));
}
V shade(V p,V d,V n,const Obj&o){
 V v=p-o.p;
 if(o.mat<Metal)n=v*(1/o.r);
 if(o.mat==Sun)return fire(n);
 V a=p-sun;
 float dist=len(a),ao=1;
 V light=a*(-1/dist),glow=hot*(3.2f/(.6f+dist*dist));
 float radius=0,mark=0;
 if(o.mat>=Metal){
  float y=dot(v,o.n);
  radius=sqrtf(max(0.f,dot(v,v)-y*y));
  if(radius>.001f){
   V side=(v-o.n*y)*(1/radius);
   float edge=o.r-radius,dy=o.h-fabsf(y),w=min(o.h*.42f,.015f);
   if(o.in&&radius-o.in<edge){edge=radius-o.in;side=side*-1;}
   if(edge<w&&dy<w)n=unit(side*max(.001f,w-edge)+o.n*copysignf(max(.001f,w-dy),y));
   float az=angle(v.x,v.z)/tau;
   if(o.mat==Track||o.mat==Hoop){
    float k=o.mat==Hoop?angle(dot(v,dir(o.a+pi/2)),y)/tau:az-o.a/tau;
    float m=wave(k*(o.mat==Hoop?96:48*roundf(o.r)));
    mark=(m<.102f&&dy<.008f&&edge<.032f)||fabsf(edge-.021f)<.003f?.78f:0;
   }
   if(o.mat==Wheel)mark=wave(az*12-o.a*12/tau)<.21f&&radius>o.r*.55f&&radius<o.r*.79f?.95f:0;
  }
 }
 float nv=sat(-dot(n,d)),fres=sq(sq(1-nv))*(1-nv);
 V r=d+n*(2*nv);
 float spec=sat(dot(r,light)),diff=sat(dot(n,light));
 V shine=env(r)+hot*((2+9*diff)*bell((1-spec)*dist*dist*2.25f));
 if(o.mat<Metal){
  float g=(1-spec)*dist*dist;
  shine=ice*(.31f*bell((r.y-.36f)*6)+10*bell(25*(1-dot(r,V{-.54,.751,.38}))))+
   V{1,.81,.51}*(21*bell(g*1.84f)+3*bell(g*.57f));
  if(r.y<-.05f){
   float k=len(p-r*(p.y/r.y));
   if(k<6.66f)shine=shine+gold*(.17f+1.7f*bell(wave(k-.57f)*13));
  }
 }
 if(o.mat==Glass){
  float ct=sqrtf(1-.465f*(1-nv*nv));
  V ray=d*.682f+n*(nv*.682f-ct),exit=p+ray*(2*ct*o.r),nn=(exit-o.p)*(1/o.r);
  V tr=through(exit,ray*1.466f+nn*(nv-1.466f*ct));
  float j=dot(n,light);
  V rim=mix(V{1,.08,.01},V{.053,.58,1},sat(nv*12-2));
  rim=rim+V{.17,.94,.12}*bell(28*(nv-.206f));
  float f=bell((nv-.22f)*13)*(.31f+sq(j)*2);
  tr=tr+ice*(.34f*bell((nv-.39f)*10));
  return (tr*o.color+o.color*(.038f+.14f*diff))*(1-fres)+shine*(.105f+.895f*fres)+
   rim*f+o.color*(.91f*bell((j+.89f)*14));
 }
 if(o.mat<Metal){
  bool dark=o.mat==Dark;
  V color=marble(n,o.color,o.a,dark);
  float sh=1;
  if(o.in>3){
   V normal=scene[dark?8:7].n;
   float k=-dot(normal,v)/(dot(normal,light)+.0001f);
   float w=len(v+light*k)/o.r;
   if(k>0)sh=1-.59f*sat((w-1.23f)*9)*sat((1.93f-w)*9);
  }
  return (color*(V{.27,.36,.49}*(.62f+.52f*n.y)+glow*(diff*3*sh))+shine*(.06f+.51f*fres)+ice*sq(fres)*.58f)*(dark?1-eclipse*.99f:1);
 }
 if(o.mat==Base&&n.y>.9f){
  float az=angle(p.x,p.z)/tau;
  float f=tex(p.x*204,p.z*204),w=wave(radius-.57f),k=wave(az*12),h=radius-6;
  float g=min(fabsf(w-.122f),fabsf(w-.177f));
  float tick=wave(az*240),major=wave(az*48),m=k*.6f;
  float line=min(g,min(fabsf(h-.12f),fabsf(h-.41f)));
  float ink=sat(1.4f-80*line);
  if(h>.12f&&h<.41f)ink=max(ink,sat(1.4f-10*tick)*sat((h-.245f+1.24f*max(0.f,.16f-major))*20));
  if(radius<6){
   if(w<.12f||w>.43f)ink=max(ink,sat(1.45f-12*major));
   float q=fabsf(m-.085f*(1-fabsf(radius-3.5f)*.46f));
   if(radius>1.4f)ink=max(ink,.88f*sat(1.3f-100*q));
  }
  V caustic{};
  for(int i=1;i<=5;i++){
   auto &b=scene[i];V e=b.n;
   float x=p.x*e.z-p.z*e.x,y=dot(p,e)-b.in;
   float R=sqrtf(x*x+y*y);
   ao*=1-.85f*bell(6*R);
   ao*=1-.7f*sat(1.6f-fabsf(x)*7)*sat((y+b.in)*8)*sat(-y*8);
   ao*=1-.56f*sat(1.7f-fabsf(x)/(b.r+.16f))*sat(y+1);
   if(b.mat==Glass&&R<2.1f){
    float L=sqrtf(x*x+sq((y-.23f)*.69f))/b.r;
    caustic=caustic+b.color*(.46f*bell(L)+1.8f*bell((L-.82f-.18f*f)*13)*sat(.68f+x));
   }
   V rel=b.p-p;float proj=dot(rel,r);
   if(proj>0){
    float q=(dot(rel,rel)-proj*proj)/sq(b.r+.19f);
    caustic=caustic+b.color*(.37f*bell(q));
   }
  }
  ao*=(.27f+.73f*sat((w-.045f)*11))*(.3f+.7f*smooth((radius-.94f)*3));
  float orbit=clamp(roundf(radius-.57f),1.f,5.f)+.57f;
  float gap=radius*(1-(.712f-.116f*(orbit-.57f))/1.92f)-orbit;
  ao*=1-.55f*bell(gap*11);
  return (mix(V{.017,.04,.059},gold,ink*.82f)*(V{.22,.32,.47}+glow*2)+
   shine*(.055f+.3f*fres+.25f*ink))*(ao*(.86f+f*.43f))+caustic;
 }
 if(o.mat==Metal&&o.h>.13f&&o.n.y>.99f&&o.r<.05f)
  mark=.56f*sat((.17f-wave(v.y*9))*15);
 float scratch=tex(radius*900,dot(p,V{31,12,41}));
 V c=mix(gold,V{.65,.31,.102},sat(.48f+scratch*.59f));
 return (c*(shine*(.76f+fres*.4f)+glow*(diff*.84f)+V{.077,.106,.14}*(.72f+.4f*n.y))+
  ice*(.055f*fres))*(1-mark);
}
V hdr[H][W],blur[H/8][W/8],tmp[H/8][W/8];
unsigned char rgb[H][W][3],buf[H][W][3];
void trace(int y,float delta){
 Row row;row.offset=.5f+delta;
 row.b=front+up*((359.5f-y+delta)/foc);
 for(int i=0;i<int(scene.size());i++)row.cast(i);
 V l=sun-eye;
 for(int x=0;x<W;x++){
  V ray=row.b+rightV*((x-639.5f+delta)/foc);
  float scale=len(ray);
  V d=ray*(1/scale);
  auto h=row.h[x],r=row.ring[x];
  V c=h.id<0?stars(d):shade(eye+ray*h.z,d,h.n,scene[h.id]);
  if(act==2&&h.id>0&&h.id!=5)c=c*(1-.76f*eclipse);
  if(r.z<h.z){
   auto &o=scene[r.id];
   V v=eye+ray*r.z-o.p;
   float a=(len(v)-o.in)/(o.r-o.in),g=dot(v,d);
   float q=tex(a*357,14),m=tex(1201*a,42),w=tex(a*46,29);
   float alpha=sat(.56f+.24f*q+.26f*m+.55f*w)*sat((fabsf(a-.68f)-.022f)*340)*sat((fabsf(a-.84f)-.007f)*300);
   V tint=o.a==3?ice:gold;
   c=mix(c,tint*(.4f+.7f*sq(w+.53f)+.36f*q+.25f*m+eclipse*bell(g)*2),alpha);
  }
  float b=dot(l,d),q=h.z*scale-b;
  V off=d*b-l;
  float impact=len(off),w=impact-.88f;
  float glow=.27f*bell(impact*.52f)*sat(q+1.33f);
  if(w<2.6f){
   float phi=angle(dot(off,up),dot(off,rightV))*81.49f;
   float f=tex(phi*3,t*22+26*w),g=tex(phi*16,7*t+13*w);
   float rays=sq(.81f+.87f*f+.6f*g);
   float k=max(0.f,w);
   float fog=bell(k*3.1f)*(.6f+.7f*rays)+bell(k*1.06f)*.38f*rays;
   glow+=(.27f+.91f*eclipse)*fog*sat(q+1.06f);
   if(act==2)glow+=eclipse*(.05f*fog+.39f*bell((impact-.86f)*23)*rays)*sat((impact-.59f)*4);
   glow+=sat(q+1.1f)*bell(k*19)*(.94f+.64f*rays);
  }
  V col=c+hot*glow;
  hdr[y][x]=delta<0?col:(col+hdr[y][x])*.5f;
 }
}
float aces(float x){
 x=max(0.f,x);
 return sqrtf(sat(x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f)));
}
void develop(){
 #pragma omp parallel
 {
 #pragma omp for schedule(dynamic,2)
 for(int y=0;y<H;y++){trace(y,-.25f);trace(y,.25f);}
 #pragma omp for
 for(int y=0;y<H/8;y++)for(int x=0;x<W/8;x++){
  V c{};
  for(int i=0;i<8;i++)for(int j=0;j<8;j++)c=c+hdr[8*y+i][8*x+j];
  blur[y][x]=c*(1.f/64);
 }
 for(int p=0;p<2;p++){
  #pragma omp for
  for(int y=0;y<H/8;y++)for(int x=0;x<W/8;x++){
   V c{};
   for(int j=-8;j<=8;j++)c=c+(p?tmp[clamp(y+j,0,H/8-1)][x]:blur[y][clamp(x+j,0,W/8-1)])*bell(j*.33f);
   (p?blur:tmp)[y][x]=c*.216f;
  }
 }
 #pragma omp for
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  float a=clamp(x*.125f-.45f,0.f,158.99f),b=clamp(y*.125f-.45f,0.f,88.99f);
  int i=a,j=b;
  V c=mix(mix(blur[j][i],blur[j][i+1],a-i),mix(blur[j+1][i],blur[j+1][i+1],a-i),b-j);
  float shade=1-.72f*smooth((y-517)/84.f)*(1-smooth((x-(act==2?567:795))/216.f));
  float v=sq((x-640)*.0012f)+sq((y-355)*.0021f);
  V col=(hdr[y][x]+c*.095f)*((.92f-.45f*v)*(1-.8f*smooth((y-526)/184.f)*(1-smooth((x-750)/440.f))));
  float grain=2.1f*rnd(x+W*y)-1.05f;
  int k=0;
  for(float q:{col.x,col.y,col.z})buf[y][x][k++]=clamp(255*shade*aces(q)+grain,0.f,255.f);
 }
 #pragma omp for
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  auto p=reinterpret_cast<unsigned char*>(&buf)+3*(W*y+x);
  int i=x>0&&x<W-1?3:0,j=y>0&&y<H-1?3*W:0;
  int m=abs(p[i+1]-p[1])+abs(p[1-i]-p[1]),n=abs(p[j+1]-p[1])+abs(p[1-j]-p[1]);
  for(int k=0;k<3;k++,p++)rgb[y][x][k]=(m+n>58?(10*(*p)+p[i]+p[-i]+p[j]+p[-j]+7)/14:*p);
 }
 }
}
const char *font[]={
 "EHHVHHH","UHHUHHU","FHHGGHF","UHHHHHU","VGGUGGV","VGGUGGG","FHGNHHF","HHHVHHH","E44444E","72222IC","HIKOKIH","GGGGGGV","HRLLHHH","HPLJHHH","EHHHHHE","UHHUGGG","EHHHLID","UHHUKIH","FGGE11U","V444444","HHHHHHE","HHHHHA4","HHHLLLA","HHA4AHH","HHA4444","V1248GV"
};
void hud(){
 float alpha=smooth(10*u)*smooth((1-u)*10);
 auto pixel=[&](int x,int y,V c,float f=1){
  int k=0;
  for(float q:{c.x,c.y,c.z}){
   auto &p=rgb[y][x][k++];p=mix(float(p),q,alpha*f);
  }
 };
 V ink{255,245,211},brass{246,183,92};
 auto title=[&](int x,int y,const char *s,int w,int h,int pitch,V c){
  for(;*s;s++,x+=pitch)if(*s!=' ')for(int i=0;i<7*h;i++){
   char v=font[*s-'A'][i/h];
   int bits=v>='A'?v-'A'+10:v-'0';
   for(int j=0;j<5*w;j++)if(bits&(16>>(j/w)))pixel(x+j,y+i,c);
  }
 };
 title(154,596,"CELESTIAL BRASS ORRERY",2,2,16,brass);
 title(154,628,shots[act].name,4,6,28,ink);
 for(int x=513;x<760;x++)pixel(x,603,brass,sat((760-x)*.006f));
 for(int j=-51;j<=51;j++)for(int i=-51;i<=51;i++){
  float r=sqrtf(i*i+j*j),a=angle(i,-j)/tau+.5f;
  float line=max(1.3f-fabsf(r-39),.84f-fabsf(r-34));
  if(r>42&&r<47&&wave(40*a)<.088f)line=.86f;
  if(fabsf(r-46)<2&&a<u)line=1;
  if(line>0)pixel(87+i,634+j,brass,sat(line));
 }
 for(int i=-act;i<=act;i+=2)for(int j=-16;j<=16;j++){
  int w=abs(j)>=14?5:1;
  for(int k=-w;k<=w;k++)pixel(87+i*7+k,634+j,ink);
 }
 float fade=smooth((F-1-t*FPS)/(.6f*FPS-1));
 if(fade<1)for(auto &row:rgb)for(auto &p:row)for(auto &c:p)c*=fade;
}
float audio[S][2];
void music(){
 auto put=[](int i,float s,float pan){
  if(unsigned(i)<S){
   audio[i][0]+=s*(1-pan);audio[i][1]+=s*(1+pan);
  }
 };
 auto tone=[&](int start,int midi,float gain,float pan,float attack,float decay,float ratio,float vib){
  float hz=440*exp2f((midi-69)/12.f)*ratio;
  double phase=rnd(midi*83+start)*tau;
  float amp=gain,fall=expf(-1/(decay*SR));
  for(int j=0;j<min(S-start,int(8*decay*SR));j++){
   float t=j/float(SR);
   phase+=(tau*hz/SR)*(1+vib*sinf(29*t+pan*4));
   put(start+j,sin(phase)*amp*smooth(t/attack),pan);
   amp*=fall;
  }
 };
 for(int i=0;i<32;i++){
  int start=SR*(.055f+i*.25f);
  float p=i%2?.42f:-.42f,f=i%2?2413:1740;
  for(int j=0;j<SR/14;j++){
   float t=j/float(SR),n=rnd(i*6781+j)-.5f;
   float v=(n*1.4f+sinf(tau*f*t)+.52f*sinf(tau*f*1.76f*t))*expf(-360*t)+.34f*sinf(tau*722*t)*expf(-115*t);
   float a=(i%2?.05f:.085f)*(i>=16?.52f:1);
   put(start+j,v*a,p);put(start+j+591,-v*a*.4f,p*.6f);
  }
 }
 for(int a=0;a<3;a++)for(int j=0;j<8;j++){
  int note=shots[a].notes[j],start=SR*(4*a+(a==2?(j<2?j*.25f:2.42f+.028f*j):.054f+j*.5f));
  float p=.58f*sinf(2+j*4);
  if(a==2&&j<2){
   for(float q:{.997f,1.003f,1.5f,2.f,3.f})tone(start,note,.082f/q,(q-1)*.34f+(q<1?-.37f:.28f),2.4,9,q,.001);
  }else if(a==1){
   for(float q:{1.f,1.004f,2.001f,3.01f,4.006f})tone(start,note,.060f/q,q==1?p:-p,.235f,1.05f,q,.0023f);
  }else{
   for(float q:{1.f,2.003f,2.708f,4.083f,5.43f})tone(start,note,(a?.076f:.14f)/sq(q),p,.006f*q,1.38f/sqrtf(q),q,.0006f);
   tone(start,note,.047,-p,.022,1.8,1.003,0);
  }
 }
 float peak=0;
 for(int i=0;i<S;i++)for(int j=0;j<2;j++){
  float &x=audio[i][j];
  for(int d:{2681,4567,7883,12253})if(i>=d)x+=.195f*audio[i-d][1-j];
  x*=smooth((S-1-i)/(.69f*SR));
  peak=max(peak,fabsf(x));
 }
 assert(peak>.001f);
 static int16_t pcm[S][2];
 for(int i=0;i<S;i++)for(int j=0;j<2;j++){
  float v=audio[i][j]*(28600/peak);
  uint32_t bits;__builtin_memcpy(&bits,&v,4);assert((bits&0x7fffffff)<0x7f800000&&abs(v)<=28601);pcm[i][j]=lrintf(v);
 }
 FILE *w=fopen("audio.wav","wb");assert(w);
 uint32_t head[]={0x46464952,36+S*4,0x45564157,0x20746d66,16,131073,SR,SR*4,1048580,0x61746164,S*4};
 if(fwrite(head,1,44,w)!=44||fwrite(pcm,1,sizeof pcm,w)!=sizeof pcm||fclose(w))abort();
}
int main(){
 music();
 maps();
 for(int f=0;f<F;f++){
  frame(f);develop();hud();
  if(f%180==0)fprintf(stderr,"Frame %d/%d\n",f,F);
  if(fwrite(rgb,1,sizeof rgb,stdout)!=sizeof rgb)return 1;
 }
}
