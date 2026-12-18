#pragma once
#include "math.hpp"

namespace Vault {
const V ice(.012f,.32f,1.78f),fire(1.65f,.46f,.038f),midnight(.002f,.006f,.028f);
constexpr float bay=5.6f;
inline float fold(float z){return z-bay*floorf(z/bay+.5f);}
inline float bevel(float x,float y,float b){return max(max(x,y),.707107f*(x+y+b));}
struct Field {
    float x,y,z,arch,frame,crystal,back,cy,dx,dz,rail;
    Field(V p,const float* drift){
        x=fabsf(p.x);y=fabsf(p.y);z=fold(p.z);
        float h=max(0.f,y-2.34f);
        arch=sqrtf(sq(x+2.25f)+h*h)-5.88f;
        frame=bevel(fabsf(arch)-.53f,fabsf(z)-.43f,.132f);
        // A second lattice, offset by a half bay, is visible through the vault.
        back=bevel(fabsf(arch-2.28f)-.75f,2.8f-fabsf(z)-.56f,.23f);
        rail=max(fabsf(arch-1.42f)-.13f,fabsf(y-2.43f)-.13f);
        float index=floorf(p.z/bay);
        float k=p.z-bay*(index+.5f);
        cy=y-2.11f-drift[int(index)&7];
        dx=x-2.7f; dz=k;
        float section=max(max(fabsf(dx),fabsf(dz)),.707107f*(fabsf(dx)+fabsf(dz)));
        crystal=max(section-.35f,(section+.56f*fabsf(cy)-.87f)*.8725f);
    }
    float distance()const{return min(min(frame,back),min(crystal,rail));}
};
struct Scene{
    float time,drift[8];
    Camera cam;
    explicit Scene(float t):time(t),
        cam({.86f*sinf(1.44f*t-.9f),2.25f+.42f*cosf(t*1.78f),t*6.4f-2.1f},
            {-.6f*sinf(t*1.3f),3.05f+.51f*sinf(t*1.76f),t*6.4f+6.9f},
            690,.108f*sinf(t*1.65f-.74f)){
        for(int i=0;i<8;i++)drift[i]=.37f*sinf(t*2.6f-i*pi*.5f);
    }
    V surface(const Field &m,V p,V d)const{
        float z=fabsf(m.z),a=m.arch;
        float dist=m.distance();

        float twinkle=.74f+.26f*cosf((p.z-time*9)*1.12f);
        if(m.crystal==dist){
            float x=fabsf(m.dx),b=fabsf(m.dz),e=max(x,b);
            float facet=.707107f*(x+b);
            float bevel=fabsf(facet-e);
            float v=fabsf(m.cy);
            float side=e>facet?(x>b?.21f:.48f):(m.dx*m.dz>0?.76f:.08f);
            if(m.cy>.927f)side+=.43f;
            if(m.cy<-.927f)side*=.22f;
            float rim=spike(bevel*173);
            float cap=spike((v-.927f)*95);
            float bands=spike((v-.78f)*181)+spike((v-.72f)*181);
            float core=spike(28*min(x,b));
            return fire*(.006f+side*side*side*1.25f+4.6f*rim+cap*3+bands+core*(.1f+twinkle)+.06f*spike(5*m.cy))
                  +V(1,.76f,.26f)*sq(sat((v-1.06f)*2.4f))*4+ice*(.003f+.035f*side);
        }
        if(dist==m.rail)return fire*(.005f+3*spike((m.y-2.43f)*110));
        bool outer=dist==m.back;
        float u=outer?(a-2.28f)/.75f:a/.53f;
        float v=outer?(2.8f-z)/.56f:z/.43f;
        float au=fabsf(u);
        float border=min(fabsf(au-.78f),fabsf(v-.72f));
        float cuts=frac((m.y+.36f*m.x)*1.48f);
        float joint=smooth(0,.022f,min(cuts,1-cuts));
        float light=sq(sat(.87f-.54f*u))*(.66f+.34f*cosf(2.6f*m.y));
        float h=max(m.y-2.34f,0.f);
        float nd=fabsf((m.x+2.25f)*copysignf(1.f,p.x)*d.x+h*d.y)/(a+5.88f);
        float fres=fifth(1-sat(nd));
        bool side=v<.704f;
        V base=midnight+ice*(.002f+.019f*light);
        if(side){
            base=ice*(.008f+.28f*fres+.22f*sq(v)) + fire*(.052f*light+.08f*spike(2*(m.y-2.2f)));
            if(v<.065f)base=fire*(outer?.95f:3.8f);
            else if(fabsf(v-.39f)<.04f)base=ice*2;
        }else if(au>.739f){
            base=ice*(.017f+.51f*(1-nd))+fire*(.05f+.26f*sq(v));
        }else{
            base+=ice*(.043f*spike(5*(u+.65f))+.008f*joint);
            if(u<-.485f)base=ice*(.35f+2.3f*twinkle);
            if(fabsf(u+.32f)<.034f||fabsf(u-.65f)<.052f)base=fire*2.7f;
            if(fabsf(u)<.22f)base=midnight+ice*(.002f+.015f*joint);
            if(fabsf(u)<.12f&&cuts<.074f)base=fire*1.9f;
        }
        base+=ice*(.16f*spike(19*(u+.52f))+ .24f*spike(43*border));
        base+=fire*(.26f*spike((u+.31f)*23));
        return base*(.48f+.52f*joint)*(outer?.58f:1.f);
    }
    V pixel(float x,float y)const{
        V d=cam.ray(x,y),o=cam.eye;
        float floorT=d.y<-.0001f?-o.y/d.y:1e4f;
        float t=.01f,glow=0,amber=0;
        V col=0;bool hit=false;
        for(int k=0;k<76&&t<55;k++){
            V p=o+d*t;
            Field m(p,drift);
            float step=m.distance();
            if(step<.0012f+t*.00042f){
                col=surface(m,p,d);
                hit=true;
                break;
            }
            float w=min(.42f,step)/(.92f+.052f*t);
            glow+=w*spike(m.frame*5.f);
            amber+=w*spike(m.crystal*4.f);
            t+=step;
        }
        float horizon=spike(80*(sq(d.x)+sq(d.y-.016f)));
        float transmission=expf(-.033f*t);
        V fog=V(.004,.023,.084)+ice*(.31f*horizon)+fire*(2.65f*horizon*horizon*horizon);
        if(!hit){
            float stripe=fabsf(frac(atan2f(d.x,d.z)*43.f)-.5f);
            col=midnight+ice*(.014f+.16f*sq(d.y)+.45f*spike(44*stripe));
        }
        col=mix(fog,col,transmission)+ice*(.024f*glow)+fire*(.038f*amber);
        if(t>floorT){
            V p=o+d*floorT;
            float u=fabsf(p.x),z=fabsf(fold(p.z));
            float fres=.23f+.55f*fifth(1+d.y);
            float grout=min(fabsf(frac(p.z/1.4f+.5f)-.5f),fabsf(frac(u*.78f+.5f)-.5f));
            V mat=midnight+ice*(.035f+.19f*spike(3.5f*z)*spike(2*(u-2.87f)));
            mat+=fire*(.28f*spike((u-2.65f)*4)*spike((z-2.8f)*1.5f));
            mat+=fire*(1.8f*spike((u-2.17f)*96)+.52f*spike((u-2.07f)*120));
            mat+=ice*(1.2f*spike((u-2.94f)*33)+.11f*spike(z*28));
            mat+=fire*(.23f*spike((z-.21f)*100)*sat((u-1.98f)*26));
            col=mix(col,col*fres+mat*expf(-.042f*floorT),smooth(30,9,floorT));
            col*=.71f+.29f*smooth(0,.009f,grout);
        }
        return col;
    }
};
}
