#include "gallery.hpp"
#include "vault.hpp"
#include "eclipse.hpp"
#include "score.hpp"
#include <chrono>
using Clock=std::chrono::steady_clock;
auto begin=Clock::now();
double elapsed(){return std::chrono::duration<double>(Clock::now()-begin).count();}
unsigned char rgb[H][W][3];
#include "hud.hpp"

V hdr[H][W];
constexpr int BW=W/4,BH=H/4;
V shine[BH][BW],scratch[BH][BW],glow[BH][BW];
void bloom(){
    #pragma omp parallel for
    for(int y=0;y<BH;y++)for(int x=0;x<BW;x++){
        V acc=0;
        for(int j=0;j<4;j++)for(int i=0;i<4;i++){
            V c=hdr[4*y+j][4*x+i];
            float b=max(c.x,max(c.y,c.z));
            acc+=c*(sat((b-.57f)*1.6f)*min(1.f,4.f/(b+.0001f)));
        }
        shine[y][x]=acc/16;
    }
    // Separable box cascade. Retain the narrow lobe around emissive edges.
    for(int r:{2,3,8,12}){
        #pragma omp parallel for
        for(int y=0;y<BH;y++){
            V sum=shine[y][0]*r;
            for(int i=0;i<=r;i++)sum+=shine[y][i];
            for(int x=0;x<BW;x++){
                scratch[y][x]=sum/(2*r+1);
                sum+=shine[y][min(BW-1,x+r+1)]-shine[y][max(0,x-r)];
            }
        }
        #pragma omp parallel for
        for(int x=0;x<BW;x++){
            V sum=scratch[0][x]*r;
            for(int i=0;i<=r;i++)sum+=scratch[i][x];
            for(int y=0;y<BH;y++){
                V c=shine[y][x]=sum/(2*r+1);
                if(r==3)glow[y][x]=c*.43f;
                if(r==12)glow[y][x]+=c*.57f;
                sum+=scratch[min(BH-1,y+r+1)][x]-scratch[max(0,y-r)][x];
            }
        }
    }
}
inline unsigned char display(float x,float g,float fade){
    x=max(0.f,x);
    float aces=x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f);
    return (unsigned char)min(255.f,max(0.f,(255*sqrtf(min(1.f,aces))+g)*fade));
}
template<class S> void render(const S &s,float blend=1){
    #pragma omp parallel for schedule(dynamic,4)
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){
        float x=i+.5f-W/2,y=H/2-j-.5f;
        V c=(s.pixel(x-.32f,y-.14f)+s.pixel(x+.32f,y+.14f)+
             s.pixel(x+.14f,y-.32f)+s.pixel(x-.14f,y+.32f))*.25f;
        hdr[j][i]=blend==1?c:mix(hdr[j][i],c,blend);
    }
}
// Project a sparse cloud of drifting motes in the open central aisle.
// Keeping their positions in world coordinates preserves fly-by parallax.
void motes(const Camera& cam,float t,float weight){
    V axis=unit(cam.front);
    for(unsigned i=0;i<2100;i++){
        V p={4.2f*(rand01(i*7)-.5f)+.09f*sinf(t*1.46f+i),
             .42f+4.78f*rand01(i*7+1)+.12f*t,42.f*rand01(i*7+2)-4};
        V delta=p-cam.eye;
        float z=dot(delta,axis);
        if(z<.92f||z>12)continue;
        float x=W*.5f+690*dot(delta,cam.right)/z;
        float y=H*.5f-690*dot(delta,cam.up)/z;
        if(x<-10||y<-10||x>W+10||y>H+10)continue;
        float r=.52f+2.7f/sq(z);
        float alpha=smooth(.92f,2.45f,z)*smooth(12,5,z)*weight;
        float phase=.57f+.36f*sinf(t*3+i*73.4f);
        V light=mix(V(.16,.63,1.3),V(1.4,.7,.17),rand01(i*7+3))*phase*alpha;
        int radius=int(4*r+1);
        for(int j=max(0,int(y)-radius);j<=min(H-1,int(y)+radius);j++)
        for(int k=max(0,int(x)-radius);k<=min(W-1,int(x)+radius);k++){
            float d=(sq(k+.5f-x)+sq(j+.5f-y))/sq(r);
            hdr[j][k]+=light*(spike(d)+.062f*spike(d*.21f));
        }
    }
}
void frame(int f){
    float t=f/24.f;
    float b=smooth(91,100,f),c=smooth(187,196,f);
    if(b<1)render(Gallery::Scene(t));
    if(b>0&&c<1){
        Vault::Scene vault(t-4);
        render(vault,b);
        motes(vault.cam,t-4,b);
    }
    if(c>0)render(Eclipse::Scene(t-8),c);
    bloom();
    float fade=smooth(287,273.6f,f);
    float intensity=mix(.105f,.42f,b)-.31f*c;
    #pragma omp parallel for
    for(int j=0;j<H;j++){
        float v=max(0.f,(j-1.5f)*.25f);int y=int(v),yn=min(y+1,BH-1);v-=y;
        float shade=smooth(497,739,j);
        for(int i=0;i<W;i++){
            float u=max(0.f,(i-1.5f)*.25f);int x=int(u),xn=min(x+1,BW-1);u-=x;
            V soft=mix(mix(glow[y][x],glow[y][xn],u),mix(glow[yn][x],glow[yn][xn],u),v);
            V color=hdr[j][i]+soft*intensity;
            float vignette=.89f-.27f*(sq((i-640)/670.f)+sq((j-360)/449.f));
            color*=vignette;
            float grain=2.05f*(rand01(j*W+i+f*W*H)-.5f);
            float exposure=fade*(1-(.77f-.34f*b-.27f*c)*shade);
            auto p=rgb[j][i];
            p[0]=display(color.x,grain,exposure);
            p[1]=display(color.y,grain,exposure);
            p[2]=display(color.z,grain,exposure);
        }
    }
    Hud::title(f);
    if(fwrite(rgb,1,sizeof(rgb),stdout)!=sizeof(rgb)){perror("RGB stream");exit(1);}
}
int main(int argc,char**argv){
    if(argc==3&&!strcmp(argv[1],"--score")){Score::write(argv[2]);return 0;}
    Gallery::init();Eclipse::init();
    if(argc==2){frame(atoi(argv[1]));return 0;}
    fprintf(stderr,"Rendering with %d OpenMP workers\n",omp_get_max_threads());
    for(int i=0;i<288;i++){
        frame(i);
        if(i%96==95)fprintf(stderr,"%d / 288 frames   %.2f s\n",i+1,elapsed());
    }
}
