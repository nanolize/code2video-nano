// Tonal finish for RGB frames from the Three.js renderer. Alpha marks the
// virtual hall below the mirror plane. Units in the geometry pass are metres.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace std;
constexpr int W=1280,H=720,N=W*H, B=W/4,D=H/4;
struct RGB {
 float r,g,b;
 RGB operator+(RGB o)const{return {r+o.r,g+o.g,b+o.b};}
 RGB operator-(RGB o)const{return {r-o.r,g-o.g,b-o.b};}
 RGB operator*(float f)const{return {r*f,g*f,b*f};}
 RGB operator*(RGB o)const{return {r*o.r,g*o.g,b*o.b};}
};
struct Pixel {uint8_t r,g,b,a;};
RGB color(Pixel a){return {(float)a.r,(float)a.g,(float)a.b};}
float sat(float a){return max(0.f,min(1.f,a));}
float sq(float a){return a*a;}
float curve(float a){a=sat(a);return a*a*(3-2*a);}
float rand2d(int x,int y){
 unsigned s=(unsigned)x*0x941fea47u+(unsigned)y*0x9134bcb7u;
 s^=s>>15;s*=0x2c1b3c6d;s^=s>>12;
 return float(s>>8)*(1.f/16777216.f)-.5f;
}
float noise(float x,float y){
 int a=floorf(x),b=floorf(y);x-=a;y-=b;
 return ((1-x)*rand2d(a,b)+x*rand2d(a+1,b))*(1-y)+((1-x)*rand2d(a,b+1)+x*rand2d(a+1,b+1))*y;
}
float repeat(float x,float period){return x-period*floorf(x/period+.5f);}
RGB mix(RGB a,RGB b,float k){return a+(b-a)*k;}
RGB source[N],image[N],glow[B*D],small[B*D],work[B*D];
float mirror[N],vignette[N],titleMatte[N];
Pixel title[N];unsigned char output[3*N];
void blur(RGB *in,RGB *out,int radius){
 for(int axis=0;axis<2;axis++){
  int length=axis?D:B, count=axis?B:D, jump=axis?B:1;
  RGB *p=axis?work:in,*q=axis?out:work;
  for(int j=0;j<count;j++){
   int i=axis?j:j*B;
   RGB val=p[i]*float(radius+1);
   for(int k=1;k<=radius;k++)val=val+p[i+k*jump];
   for(int k=0;k<length;k++){
    q[i+k*jump]=val*(1.f/(2*radius+1));
    val=val+p[i+min(k+radius+1,length-1)*jump]-p[i+max(k-radius,0)*jump];
   }
  }
 }
}
RGB sample(RGB *arr,int width,int height,float x,float y){
 x=min(max(x,0.f),width-1.001f);y=min(max(y,0.f),height-1.001f);
 int a=int(x),b=int(y);auto p=arr+b*width+a;
 return mix(mix(p[0],p[1],x-a),mix(p[width],p[width+1],x-a),y-b);
}
void resizeFrame(Pixel* raw,int w,int h){
 for(int y=0;y<H;y++){
  float v=(H-y-.5f)*h/H-.5f;int b=v;v-=b;if(w==1920)v=(y%2==0?2.f:1.f)/3.f;
  auto row=raw+w*b;
  for(int x=0;x<W;x++){
   float u=(x+.5f)*w/W-.5f;int l=u;u-=l;if(w==1920)u=(x%2==0?1.f:2.f)/3.f;
   auto p=row+l;int i=x+y*W;
   if(w==W){source[i]=color(p[0]);mirror[i]=1-p[0].a/255.f;continue;}
   source[i]=mix(mix(color(p[0]),color(p[1]),u),mix(color(p[w]),color(p[w+1]),u),v);
   mirror[i]=1-((p[0].a*(1-u)+p[1].a*u)*(1-v)+(p[w].a*(1-u)+p[w+1].a*u)*v)/255.f;
  }
 }
}
void floorPass(float *m){
 float fy=m[3],focal=m[1],last=curve((m[0]-192)/64);
 for(int y=0;y<H;y++){
  float dy=(359.5f-y)/focal,vy=m[12]+m[9]*dy;
  float t=-fy/min(-.001f,vy),pix=t/focal;
  for(int x=0;x<W;x++){
   int i=y*W+x;
   RGB col=source[i];
   if(mirror[i]>.001f && vy<0){
    float dx=(x-639.5f)/focal;
    float X=m[2]+t*(m[11]+m[5]*dx+m[8]*dy),Z=m[4]+t*(m[13]+m[7]*dx+m[10]*dy);
    float ax=fabsf(X);
    float grain=noise(6*X,9*Z)+.6f*noise(X*39,Z*44)+.52f*rand2d(x,y);
    float tone=noise(X*1.8f,Z*3)+grain*.46f;
    float r=1.13f+.8f*sat(1+vy*3);
    RGB refl=sample(source,W,H,x+grain*.64f,y+grain*r)*.57f;
    refl=refl+(source[min(N-1,i+W)]+source[max(0,i-W)])*.12f+(source[min(N-1,i+3*W)]+source[max(0,i-3*W)])*.095f;
    float grazing=sat(1+vy*2.3f);
    float k=.438f+.212f*grazing+.039f*tone;
    float ao=1-sat(.8f*(ax-12.f))*.31f;
    float sw=0,cw=0;
    for(int j=0;j<8;j++){
     float *l=m+14+j*4;
     float d=(sq(X-l[0])*.54f+sq(Z-l[1]))/(l[2]*l[2]);
     float w=sq(sat(1-d*.80f))*l[3];
     if(j%2)cw+=w;else sw+=w;
    }
    float copper=0;
    float footprint=pix*(1+.38f/max(.035f,-vy));
    float grid=min(fabsf(repeat(X,3.5f)),fabsf(repeat(Z,3.5f)));
    float seam=sat(1.f-grid/(.012f+.42f*footprint))*min(1.f,.066f/footprint);
    float rr=sqrtf(X*X+Z*Z);
    float dist=min(fabsf(rr-10.7f),fabsf(rr-10.92f));
    float lines=min(fabsf(ax-10.65f),fabsf(ax-10.89f));
    copper=max(sat(.5f+(.025f-dist)/footprint)*min(1.f,.12f/footprint),sat(.5f+(.015f-lines)/pix)*curve((Z-1)/2));
    float light=1+grain*.21f+tone*.17f;
    RGB floor=refl*(k*ao)*RGB{.88f,.945f,1}+RGB{4,7,10}*(1+tone*.4f);
    floor=floor+(RGB{166,130,76}*sw+RGB{95,128,158}*cw)*(light*(1+.29f*last));
    floor=floor*(1-.57f*seam)+RGB{59,46,24}*(copper*light);
    col=mix(col,floor,mirror[i]);
   }
   image[i]=col;
   float bright=max(col.r,max(col.g,col.b));
   int j=y/4*B+x/4;
   glow[j]=glow[j]+col*(sat((bright-112)*.0085f)/16.f);
  }
 }
}
uint8_t encode(float c){return (uint8_t)min(255.f,max(0.f,c+.5f));}
void finish(int f){
 blur(glow,small,1);blur(small,small,1);
 blur(glow,glow,6);blur(glow,glow,6);blur(glow,glow,5);
 float on=curve((f+1)/13.f)*curve((87-f)/18.f),fade=curve((287-f)/14.f);
 float bloom=.326f+.16f*curve((f-192)/70.f);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int i=y*W+x;
  RGB col=image[i],g1=sample(small,B,D,x*.25f-.375f,y*.25f-.375f),g2=sample(glow,B,D,x*.25f-.375f,y*.25f-.375f);
  col=(col-RGB{11,10,9})*RGB{1.093f,1.076f,1.054f};
  col=col+g1*.155f+g2*RGB{1,.87f,.687f}*bloom;
  col=col*vignette[i];
  // Soft shoulder on luminous highlights.
  auto film=[](float x){
   float a=max(0.f,x-204.f);
   return x-a+54*a/(54+a);
  };
  col={film(col.r),film(col.g),film(col.b)};
  if(on>0 && y>405){
   col=col*(1-on*titleMatte[i]);
   if(title[i].a)col=mix(col,color(title[i]),on*title[i].a/255.f);
  }
  float grain=rand2d(x+f*133,y+f*387)*3.7f;
  col=(col+RGB{grain,grain,grain})*fade;
  output[3*i]=encode(col.r);output[3*i+1]=encode(col.g);output[3*i+2]=encode(col.b);
 }
 fill(glow,glow+B*D,RGB{});
}
int main(int argc,char**argv){
 int w=atoi(argv[2]),h=atoi(argv[3]);bool still=atoi(argv[4]);string root=argv[1];
 vector<Pixel> data(w*h);
 FILE* text=fopen((root+"/type.rgba").c_str(),"rb");
 if(!text||fread(title,sizeof(title),1,text)!=1)return 2;fclose(text);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  float k=sq((x-640)/750.f)+sq((y-345)/490.f);
  vignette[y*W+x]=1.028f-.219f*k-.117f*sq(k);
  titleMatte[y*W+x]=.794f*curve((y-427)/158.f)*curve((940-x)/354.f);
 }
 float a[64];
 while(fread(a,256,1,stdin)&&fread(data.data(),data.size()*4,1,stdin)){
  int f=a[0];resizeFrame(data.data(),w,h);floorPass(a);finish(f);
  string path=still?"out/"+to_string(f)+".ppm":root+"/"+to_string(f)+".rgb";
  FILE* file=fopen(path.c_str(),"wb");
  if(still)fprintf(file,"P6\n1280 720\n255\n");
  fwrite(output,sizeof(output),1,file);fclose(file);
  printf("%d\n",f);fflush(stdout);
 }
}
