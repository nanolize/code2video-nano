// CPU optical finish. The WebGL alpha channel identifies the reflected pass.
// All sampling, including rain and grain, is keyed to the film frame.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <vector>
using namespace std;
constexpr int W=1280,H=720;
struct Pixel {uint8_t r,g,b,a;};
struct RGB {
 float r,g,b;
 RGB operator+(RGB v)const{return {r+v.r,g+v.g,b+v.b};}
 RGB operator-(RGB v)const{return {r-v.r,g-v.g,b-v.b};}
 RGB operator*(float s)const{return {r*s,g*s,b*s};}
 RGB operator*(RGB v)const{return {r*v.r,g*v.g,b*v.b};}
};
inline RGB color(Pixel c){return {float(c.r),float(c.g),float(c.b)};}
template<class V>inline V mix(V a,V b,float t){return a+(b-a)*t;}
inline float sat(float v){return clamp(v,0.f,1.f);}
inline float ease(float t){t=sat(t);return t*t*(3-2*t);}
inline unsigned hash32(unsigned x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
float random1(unsigned k){return (hash32(k)>>8)*(1.f/16777216);}
Pixel pixels[H][W],title[140][W];
uint8_t out[H][W][3];
RGB raw[H][W];
float tex[512][512],clouds[512][2048];
inline float noise(float x,float y){
 int ix=floorf(x),iy=floorf(y);float a=x-ix,b=y-iy;
 const float *r=tex[iy&511],*s=tex[(iy+1)&511];
 return mix(mix(r[ix&511],r[(ix+1)&511],a),mix(s[ix&511],s[(ix+1)&511],a),b);
}
void init(){
 for(int j=0;j<512;j++)for(int i=0;i<512;i++)tex[j][i]=random1(i+j*512)-.5f;
 for(int j=0;j<512;j++)for(int i=0;i<2048;i++){
  float u=i*.006f,v=j*.017f;
  float c=0,a=1;
  u+=noise(u,v)*.63f;v+=noise(u,v)*.42f;
  for(int k=0;k<7;k++){
   c+=noise(u,v)*a;a*=.625f;
   float s=u*1.77f-v,t=u+v*1.77f;u=s;v=t;
  }
  clouds[j][i]=c;
 }
}
struct Blur{
 int w,h;
 vector<RGB> p,q;
 Blur(int w,int h):w(w),h(h),p(w*h),q(w*h){}
 void down(const RGB*src){
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
   const RGB *a=src+4*y*w+x*2;
   p[y*w+x]=(a[0]+a[1]+a[w*2]+a[w*2+1])*.25f;
  }
 }
 void blur(int r){
  const float n=1.f/(r*2+1);
  for(int y=0;y<h;y++){
   RGB *a=p.data()+w*y;RGB acc=a[0]*float(r+1);
   for(int i=1;i<=r;i++)acc=acc+a[i];
   for(int x=0;x<w;x++){
    q[y*w+x]=acc*n;
    acc=acc+a[min(w-1,x+r+1)]-a[max(0,x-r)];
   }
  }
  for(int x=0;x<w;x++){
   RGB *a=q.data()+x;RGB acc=*a*float(r+1);
   for(int i=1;i<=r;i++)acc=acc+a[i*w];
   for(int y=0;y<h;y++){
    p[y*w+x]=acc*n;
    acc=acc+a[min(h-1,y+r+1)*w]-a[max(0,y-r)*w];
   }
  }
 }
 void add(const Blur& low,float strength){
  for(int y=0;y<h;y++){
   const auto *a=&low.p[min(low.h-1,y/2)*low.w], *b=&low.p[clamp((y+(y%2?1:-1))/2,0,low.h-1)*low.w];
   for(int x=0;x<w;x++){
    int j=x/2,k=clamp((x+(x%2?1:-1))/2,0,low.w-1);
    p[y*w+x]=p[y*w+x]+((a[j]*3.f+b[j])*3.f+a[k]*3.f+b[k])*(strength/16);
   }
  }
 }
};
Blur b1(640,360),b2(320,180),b3(160,90),b4(80,45),b5(40,22);
void bloom(){
 for(int y=0;y<H;y+=2)for(int x=0;x<W;x+=2){
  RGB acc{};
  for(int j=0;j<2;j++)for(int i=0;i<2;i++){
   const RGB v=raw[y+j][x+i];float peak=max(v.r,max(v.g,v.b));
   const float v1=sat((peak-77)*.012f);
   acc=acc+v*RGB{v.r,v.g,v.b}*(v1*.00117f);
  }
  b1.p[y/2*640+x/2]=acc;
 }
 b1.blur(1);b2.down(b1.p.data());b2.blur(1);b3.down(b2.p.data());b3.blur(1);b4.down(b3.p.data());b4.blur(1);b5.down(b4.p.data());b5.blur(1);b5.blur(1);
 b4.add(b5,1.4f);b3.add(b4,1.14f);b2.add(b3,1.08f);b1.add(b2,1.02f);
}
inline RGB sky(int x,int y,float elev,float yaw,float t){
 float h=fabsf(elev);
 const float c=clouds[clamp(int(434-h*541),0,511)][(int(x*.69f+790+yaw*538+t*3.8f))&2047];
 float f=1/(1+h*6.f);f*=f;
 float glow=sat(1.f-fabsf(x-865+yaw*191)*.0018f);
 RGB haze=mix(RGB{41,72,119},RGB{75,47,103},glow);
 RGB v=mix(RGB{3,7,23},haze,f)+RGB{13,17,26}*(c*(.55f+1.3f*f));
 return v;
}
inline RGB sample(int x,int y,RGB back){
 Pixel p=pixels[H-1-clamp(y,0,H-1)][clamp(x,0,W-1)];
 if(p.a>171||p.a==0)return back;
 return color(p);
}
void rain(int frame,int act){
 int count=act==0?2100:act==1?1300:580;
 for(int i=0;i<count;i++){
  int id=i*17;float d=random1(id+33),x=random1(id)*1512,y=random1(id+2)*910;
  float len=5+28*d*d,speed=11+43*d*d;
  float dx=act==1?(.0016f*(x-760)-.18f):-.285f;
  x=fmodf(x+frame*dx*speed+18000,1512)-115;
  y=fmodf(y+frame*speed,910)-92;
  RGB col=RGB{79,137,190}*((.065f+.19f*d*d)*(act==2?.54f:1.f));
  for(int k=0;k<len;k++){
   float xx=x+dx*k;int u=int(xx),v=int(y)+k;
   if(unsigned(u)>=W-1||unsigned(v)>=H)continue;
   RGB c=col*(1-k/len);raw[v][u]=raw[v][u]+c*(1-(xx-u));raw[v][u+1]=raw[v][u+1]+c*(xx-u);
  }
 }
}
inline uint8_t tone(float x){
 x=max(0.f,x);
 float over=max(0.f,x-186);return uint8_t(min(255.f,x-over+over/(1+over*.01449f)));
}
void render(float *cam){
 int frame=cam[0],act=cam[7];float t=frame/24.f,F=cam[1],pitch=cam[2],yaw=cam[3];
 float horizon=360+F*tanf(pitch);
 bool road=act==1;
 for(int y=0;y<H;y++){
  const float el=(horizon-y)/F,depth=sat(-el*2.6f),move=t*(road?8.1f:1.15f);
  for(int x=0;x<W;x++){
   Pixel p=pixels[H-1-y][x];RGB c=color(p);
   if(p.a==0&&el>=(act==2?-.106f:0.f))c=sky(x,y,el,yaw,t);
   else if(p.a<=171&&el<0){
    float u=x*(road?.072f:.046f),v=(y-horizon)*.44f;
    float a=noise(u*.3f+move,v*.6f+t*2.7f),b=noise(u*1.91f-t*2,v*1.9f+move),e=noise(u*.84f+move,v*.89f-move);
    float m=a+.57f*b+.82f*e;
    float dy=road?m*(4+depth*13):m*(18+depth*78);
    float dx=road?e*2.6f:(b+e)*(2.8f+depth*12);
    RGB bg=road?RGB{16,24,42}:RGB{28,52,86}*(1-depth*.7f);
    int sy=max(int(horizon+1),int(y+dy)),sx=x+int(dx);
    RGB refl=sample(sx,sy,bg)*.53f+sample(sx+1,sy+2,bg)*.27f+sample(sx-1,sy-2,bg)*.20f;
    float fac=road?.39f+.13f*e:.79f-.32f*depth+m*.17f;
    if(!road){
     const float l=max(0.f,max(refl.b,max(refl.g,refl.r))-58.f);
     fac+=sat(l/90.f)*.77f;
    }
    c=refl*fac+RGB{2,6,13}+RGB{7,14,22}*(m*m+.33f*depth);
    if(road)c=c+RGB{10,13,19}*(.48f+b);
    if(act==2&&el>-.18f)c=mix(sky(x,y,el,yaw,t),c,ease((-el-.106f)/.074f));
   }else if(!p.a)c=sky(x,y,el,yaw,t);
   raw[y][x]=c;
  }
 }
 // The broad, vertically scattered component of the reflected neon.
 if(!road){
  RGB shaft[W]{};
  for(int y=0;y<H;y++){
   for(int x=0;x<W;x++){
    Pixel p=pixels[H-1-y][x];
    RGB c=raw[y][x];
    float strength=sat((max(c.r,max(c.g,c.b))-105)*.011f);
    shaft[x]=shaft[x]*.996f+c*(strength*.023f);
   }
   if(y<horizon)continue;
   for(int x=0;x<W;x++){
    if(pixels[H-1-y][x].a>171)continue;
    float ripple=noise(x*.03f+t,y*.63f+t*3.f)+noise(x*.155f-t,y*.79f-t)*.5f;
    int xx=clamp(x+int(27*ripple),9,W-10);
    RGB shine=(shaft[xx]+shaft[xx-8]+shaft[xx+8])*(.3333f*(.12f+1.35f*ripple*ripple));
    raw[y][x]=raw[y][x]+shine;
   }
  }
 }
 // Expanding ellipses at the impact points of the nearest rain.
 if(act==0)for(int i=0;i<480;i++){
   int birth=(frame+int(random1(i+723)*17)),id=i+birth/17*510;
   float age=(birth%17)/17.f;
   int cx=random1(id*3)*W,cy=H-1-random1(id*3+1)*190;
   float radius=2+age*(7+random1(id*3+2)*24);
   for(int j=0;j<60;j++){
    int x=cx+int(radius*cosf(j*.10472f)),y=cy+int(radius*.159f*sinf(j*.10472f));
    if(unsigned(x)>=W||unsigned(y)>=H||y<horizon||pixels[H-1-y][x].a>171)continue;
    raw[y][x]=raw[y][x]+RGB{6,14,22}*((1-age)*ease(age*5)*(.5f+.5f*sinf(j*1.37f)));
   }
 }
 bloom();rain(frame,act);
 float fade=1-ease((frame-272.6f)/14.4f),type=ease((frame-3)/12.f)*(1-ease((frame-65)/18.f));
 for(int y=0;y<H;y++){
  float vy=(y-360)*.00277778f;
  const auto *a=&b1.p[y/2*640],*b=&b1.p[clamp((y+(y%2?1:-1))/2,0,359)*640];
  for(int x=0;x<W;x++){
   int j=x/2,k=clamp((x+(x%2?1:-1))/2,0,639);
   RGB glow=((a[j]*3.f+b[j])*3.f+a[k]*3.f+b[k])*(1.f/16);
   float vx=(x-640)*.0015625f;
   float vign=1.08f-.145f*(vx*vx+vy*vy);
   RGB col=raw[y][x]+glow*RGB{.99f,.80f,1.06f}*(road?.56f:.95f);
   float grain=(random1((frame*H+y)*W+x)-.5f)*4.4f;
   col=col*vign+RGB{grain,grain,grain};
   if(type>0&&y>405&&x<855){
    col=col*(1-.68f*type*ease((y-405)/180.f)*ease((855-x)/315.f));
    if(y>=515&&y<655){
     Pixel px=title[y-515][x];col=mix(col,color(px),type*px.a/255.f);
    }
   }
   out[y][x][0]=tone(col.r)*fade;out[y][x][1]=tone(col.g)*fade;out[y][x][2]=tone(col.b)*fade;
  }
 }
}
int main(){
 init();
 if(fread(title,1,sizeof title,stdin)!=sizeof title)return 1;
 float cam[8];
 while(fread(cam,1,32,stdin)==32){
  if(fread(pixels,1,sizeof pixels,stdin)!=sizeof pixels)return 2;
  render(cam);
  if(fwrite(out,1,sizeof out,stdout)!=sizeof out)return 3;
 }
}
