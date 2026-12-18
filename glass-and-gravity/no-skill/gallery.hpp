#pragma once
#include "math.hpp"

namespace Gallery {
Map<float> stone(1024,1024);
Map<V> landscape(8192,512);
void init(){
    #pragma omp parallel for
    for(int j=0;j<1024;j++) for(int i=0;i<1024;i++){
        float u=i/1024.f,v=j/1024.f;
        float m=fbm(5*u,6*v,8),n=fbm(u*8+m*2,v*12+m*3,7);
        float a=fabsf(n-.51f);
        stone.at(i,j)=.85f+.27f*(m-.5f)+.15f*(n-.5f)-.19f*spike(a*150)-.11f*spike(a*34);
    }
    #pragma omp parallel for
    for(int i=0;i<8192;i++){
        float x=i/8192.f;
        float peaks[5];
        for(int k=0;k<5;k++) peaks[k]=(.48f*fbm(x*27,3.57f*k+1,9)-.195f)-k*.040f;
        for(int j=0;j<512;j++){
            float h=j/1024.f-.25f;
            V col=mix(V(1.95,1.48,.94),V(.23,.67,1.22),smooth(.0,.22,h));
            for(int k=0;k<5;k++) if(h<peaks[k]+.003f){
                V ridge=mix(V(1.28,1.07,.83),V(.028,.11,.21),.32f+k*.17f-1.05f*(peaks[k]-h));
                col=mix(col,ridge,smooth(-.002f,.002f,peaks[k]-h));
            }
            landscape.at(i,j)=col;
        }
    }
}
const V sun=unit({.65f,.81f,1});
const V gold(1,.54,.16),day(1,.78,.53);
inline V sky(V d){
    V c;
    if(d.y<.24f) c=landscape.get(.5f+.23f*d.x+.14f*d.z,.5f+max(-.48f,2*d.y));
    else c=mix(V(.53,1,1.5),V(.09,.32,.66),smooth(.24f,.9f,d.y));
    float s=max(0.f,1-dot(sun,d));
    return c+day*(.028f/(.012f+s)+42*sat(1-s*1800));
}
// Intersect the enclosing arcade. Each bay contains a recessed bronze frame.
inline V hall(V o,V d){
    float tx=((d.x>0?12:-12)-o.x)/d.x,tz=((d.z>0?9:-12)-o.z)/d.z;
    float t=min(tx,tz);
    V p=o+d*t;
    float u=(tx<tz?p.z:p.x),y=p.y;
    float a=fabsf(frac((u+.4f)/3.8f)-.5f)*3.8f;
    float arch=y-4.8f;
    float f=arch>0?sqrtf(a*a+arch*arch):a;
    if(y>8){
        float s=fabsf(frac((o.x+d.x*(8-o.y)/d.y)*.088f+.66f)-.5f);
        return mix(V(.009,.016,.027)+V(.11,.18,.24)*sq(1-d.y),V(3.5,4,4.5),smooth(.24f,.218f,s)*smooth(.093f,.11f,s))+gold*(.46f*spike((s-.28f)*108));
    }
    if(y<.29f) return (y>.23f||y<.045f)?gold*.58f:V(.046,.056,.064);
    if(f>1.56f){
        float b=f-1.56f;
        if(b<.045f||fabsf(b-.125f)<.016f) return gold*(.25f+1.8f*sat(.9f-a*.22f));
        float l=(u+.4f)-3.8f*floorf((u+.4f)/3.8f);
        float lit=l<1.9f?1.07f:.055f;
        float flute=frac(l*14);
        if(b>.155f)lit*=.47f+.51f*flute;
        return mix(V(.024,.043,.062),V(1.24,.95,.67),lit)*(.76f+.24f*sat((y-.48f)*3));
    }
    if(f>1.5f||y<.36f||fabsf(y-1.2f)<.02f||a<.018f)
        return V(.08,.066,.052)+gold*(.4f*sat((a-1.512f)*90));
    return sky(d)*(.4f+.6f*sat(d.z*2));
}
constexpr int count=9;
struct Orb {V c,axis,tint;float radius;bool glass;};
struct Scene {
    Camera cam;
    Orb balls[count];
    Scene(float t):cam({-1.35f+.56f*t,2.88f-.18f*t,-7.75f+.29f*t},{.03f,1.48f,.16f},905){
        for(int i=0;i<count;i++){
            float k=i-4.f;
            float a=.61f*sinf(2.65f*t-.71f*k+.43f);
            V axis=V(.34f*sinf(a),cosf(a),-.9404f*sinf(a));
            V center=V(k*1.51f,5.24f+.047f*k*k,k*.49f)-axis*4.16f;
            balls[i]={center,axis,i%4==0?V(.012,.53,.63):V(.96,.255,.022),.669f,i%2==0};
        }
    }
    int nearest(V o,V d,int omit,float& hit)const{
        int id=-1;
        for(int i=0;i<count;i++)if(i!=omit){
            float t=sphere(balls[i].c-o,d,balls[i].radius);
            if(t>.001f && t<hit)hit=t,id=i;
        }
        return id;
    }
    V floorColor(V p,V d,bool secondary)const{
        float u=p.x*.637f+.14f,v=p.z*.637f+.61f;
        float x=frac(u),y=frac(v);
        bool dark=(int(floorf(u))^int(floorf(v)))&1;
        float m=stone.get(x*.43f+.22f*frac(u*.25f),y*.49f+.27f*frac(v*.25f));
        V tile=dark?V(.028,.044,.061)*(1.8f-m*1.3f):V(.89,.87,.81)*m;
        float edge=min(min(x,1-x),min(y,1-y));
        float seam=sat((edge-.0015f)*350);
        float ao=1,shadow=1;
        V caustic=0;
        float win=fabsf(frac((p.x+(.65f*(9-p.z))+.4f)/3.8f)-.5f);
        float sunlit=smooth(.425f,.37f,win);
        for(const auto& b:balls){
            V q=b.c-p;
            float h=dot(q,sun);
            float r2=dot(q,q);
            ao*=1-.43f*sat(1.32f/(.36f+r2));
            if(h>0){
                float a=r2-h*h;
                float sh=smooth(.27f-.053f*h,.56f+.073f*h,a);
                shadow*=sh;
                if(b.glass&&a<1.15f){
                    float ring=sqrtf(max(a,0.f))-.38f;
                    caustic+=b.tint*(.23f*spike(16*a)+1.65f*spike(22*ring)+2.8f*spike(8*a));
                }
            }
        }
        V col=tile*(V(.102,.147,.219)*ao+day*(1.12f*sunlit*shadow))+caustic*(.4f+tile.x)*sunlit;
        col=mix(V(.046,.04,.034),col,seam);
        if(!secondary){
            V r={d.x,-d.y,d.z};
            float t=1000;int id=nearest(p,r,-1,t);
            V reflection=id>=0?shade(p+r*t,r,id,true):hall(p,r);
            float fresnel=.028f+(dark?.105f:.021f)+.32f*fifth(1+d.y);
            col=mix(col,reflection,fresnel*(.52f+.48f*seam));
        }
        return col+V(.11,.16,.23)*smooth(5.f,16.f,p.z);
    }
    V env(V p,V r,int id,bool simple)const{
        float t=r.y<-.00001f?-p.y/r.y:1e4f;
        if(!simple){
            int other=nearest(p,r,id,t);
            if(other>=0)return shade(p+r*t,r,other,true);
        }
        if(t<40&&fabsf(p.x+t*r.x)<12&&fabsf(p.z+t*r.z)<9)
            return floorColor(p+r*t,r,true);
        return hall(p,r);
    }
    V shade(V p,V d,int id,bool simple)const{
        const Orb &b=balls[id];
        V n=(p-b.c)/b.radius,r=reflect(d,n);
        float mu=sat(-dot(n,d));
        float f=fifth(1-mu);
        V reflected=env(p+n*.0003f,r,id,simple);
        float spec=max(0.f,1-dot(r,sun));
        V glitter=day*(32*spike(spec*3400)+.005f/(.001f+spec));
        if(!b.glass) return reflected*V(.69,.78,.91)+glitter+V(.012,.02,.029);
        // Snell at the entry and exit points of the solid sphere.
        constexpr float eta=1.f/1.49f;
        float cosT=sqrtf(1-eta*eta*(1-mu*mu));
        V inside=d*eta+n*(eta*mu-cosT);
        V exitN=n+inside*(2*cosT);
        V through=d+ (n+exitN)*(mu-cosT/eta);
        V transmitted=env(b.c+exitN*b.radius,through,id,true);
        float band=spike((mu-.39f)*19);
        V dye=mix(b.tint,b.tint*b.tint,.68f*cosT);
        V body=transmitted*dye*.93f+b.tint*(.027f+.36f*band+1.94f*spike((dot(n,sun)+.87f)*17));
        return mix(body,reflected,.065f+.86f*f)+glitter+V(.13,.19,.2)*band;
    }
    V pixel(float x,float y)const{
        V d=cam.ray(x,y),o=cam.eye;
        float hit=d.y<0?-o.y/d.y:1e5f;
        int id=nearest(o,d,-1,hit);
        // Fine suspension wires, with turned brass ferrules at both ends.
        for(auto& b:balls){
            V a=b.axis,q=b.c-o;
            float ad=dot(d,a),along=(ad*dot(d,q)-dot(q,a))/(1-ad*ad);
            if(along<.642f||along>4.2f)continue;
            V rel=q+a*along;
            float t=dot(rel,d);
            if(t>=hit)continue;
            V sep=rel-d*t;
            float width=along<.692f?.098f:along<.726f?.072f:along<.795f?.037f:.009f;
            if(dot(sep,sep)<width*width){
                float s=dot(sep,cam.right)/width;
                return gold*(.095f+2.1f*spike(5*(s-.41f))+.64f*spike(9*(s+.85f)));
            }
        }
        if(id>=0)return shade(o+d*hit,d,id,false);
        V p=o+d*hit;
        if(hit<100&&fabsf(p.x)<12&&p.z<9)return floorColor(p,d,false);
        return hall(o,d);
    }
};
}
