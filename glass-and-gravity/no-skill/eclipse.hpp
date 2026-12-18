#pragma once
#include "math.hpp"
namespace Eclipse{
Map<V> stars(2048,1024),gas(2048,1024);
Map<float> dust(4096,1);
const V copper(1,.37f,.065f),aqua(.11f,.44f,1),honey(1,.64f,.28f);

void init(){
    // Turbulent stratified atmosphere, with differential flow around oval storms.
    #pragma omp parallel for
    for(int j=0;j<1024;j++) for(int i=0;i<2048;i++){
        float x=(i-1024.f)/490.f,y=(j-512.f)/505.f;
        float u=x,v=y;
        for(int k=0;k<6;k++){
            float cx=.25f-k*.43f,cy=(k%2?-.35f:.27f)+.23f*sinf(k*33.7f);
            float a=x-cx,b=(y-cy)*2.32f;
            float angle=7.f*expf(-(a*a+b*b)*(k==1?56.f:159.f));
            if(angle>.004f){
                u+=a*(cosf(angle)-1)-b*sinf(angle);
                v+=(a*sinf(angle)+b*(cosf(angle)-1))*.431f;
            }
        }
        float wind=fbm(5*u,17*v,7);
        float cloud=fbm(21*u+wind*4,55*v+wind*5,6);
        float l=v+.034f*(wind-.5f)+.014f*(cloud-.5f);
        float swirl=fbm(u*1.8f+cloud*.34f,l*88,5);
        float stratum=.49f+.175f*sinf(l*22)+.098f*sinf(l*47+1)+.36f*(noise(l*34,2)-.5f)+.64f*(swirl-.5f);
        V pigment=mix(V(.032,.092,.166),V(.36,.54,.62),smooth(.16f,.52f,stratum));
        pigment=mix(pigment,V(.88,.53,.28),smooth(.49f,.73f,stratum));
        pigment=mix(pigment,V(1.22,.97,.69),smooth(.68f,.85f,stratum));
        gas.at(i,j)=pigment*(.33f+1.13f*cloud+.38f*(noise(l*442,u)-.5f));
        float a=(i-1024.f)/790,b=(j-512.f)/790;
        float cloud1=fbm(a*3.2f+19,b*2.8f,8);
        float r=b+.39f*a-.13f+cloud1*.48f-.23f;
        float cloud2=fbm(a*5+cloud1*4,b*6+cloud1*2,8);
        float intensity=spike(r*6.5f)*sq(sat((cloud1+cloud2-.71f)*1.58f));
        V sky=V(.0012,.0023,.007)+V(.006,.013,.033)*sq(cloud1*1.4f);
        sky+=mix(V(.015,.083,.29),V(.32,.105,.061),smooth(.25,.82,cloud2))*intensity*.78f;
        float dustLight=sq(sat((cloud2-.27f)*2));
        sky+=V(.051,.087,.157)*spike(2.9f*(b-.38f*a+.18f))*dustLight*.44f;
        stars.at(i,j)=sky;
    }
    // Star catalogue and diffraction spikes are splatted once in celestial coordinates.
    for(unsigned i=0;i<13600;i++){
        int x=16+int(2016*rand01(i*13)),y=16+int(992*rand01(i*13+1));
        float mag=rand01(i*13+2),f=.026f+.38f*fifth(mag)+3.f*fifth(fifth(mag));
        V color=mix(V(.52,.74,1),V(1,.78,.51),rand01(i*13+3))*f;
        int size=mag>.992f?12:mag>.9f?3:1;
        for(int a=-size;a<=size;a++) for(int b=-size;b<=size;b++){
            float rr=a*a+b*b;
            float s=expf(-rr/(.36f+.56f*mag))+.049f*spike(.58f*rr);
            if(size>3)s+=.16f*spike(a*.32f)*spike(b*3.f)+.16f*spike(b*.32f)*spike(a*3.f);
            stars.at(x+a,y+b)+=color*s;
        }
    }
    for(int i=0;i<4096;i++){
        float r=i/1365.f;
        float alpha=.17f+.48f*noise(56*r,12)+.32f*noise(210*r,2);
        alpha*=.93f+.16f*sinf(493*r)+.09f*sinf(846*r);
        alpha*=smooth(1.19f,1.54f,r)*smooth(2.51f,2.23f,r);
        if(r>1.87f&&r<1.94f)alpha*=.045f;
        if(r>2.18f&&r<2.207f)alpha*=.13f;
        if(r>1.49f&&r<1.507f)alpha*=.11f;
        if(r>1.62f&&r<1.87f)alpha+=.22f;
        alpha+=.64f*spike(380*(r-2.49f))+.24f*spike(245*(r-2.57f))+.38f*spike(190*(r-1.32f));
        dust.at(i,0)=sat(alpha);
    }
}
struct Moon {float x,y,size,depth;V tint;};
struct Scene{
    float time,R,ox,oy,s,c,tilt,opening,sx,sy,emerge;
    Moon moons[2];
    Scene(float t):time(t){
        float ease=1-expf(-t*.51f);
        R=350-192*ease;ox=122-90*ease;oy=-41+54*ease;
        float roll=.35f-.036f*t;
        s=sinf(roll);c=cosf(roll);tilt=.153f+.032f*t; opening=sqrtf(1-tilt*tilt);
        sx=-.665f+.041f*t;sy=.46f+.197f*t-.014f*t*t;
        emerge=smooth(.83f,1.085f,sqrtf(sx*sx+sy*sy));
        float a=.39f+.23f*t,b=3.54f+.29f*t;
        moons[0]={2.01f*cosf(a),.62f+.5f*sinf(a),.133f,-1.62f*sinf(a),V(.94,.66,.36)};
        moons[1]={2.23f*cosf(b),-.40f+.5f*sinf(b),.081f,-1.56f*sinf(b),V(.43,.77,1)};
    }
    V pixel(float X,float Y)const{
        float x=(X-ox)/R,y=(Y-oy)/R;
        float u=x*c+y*s,v=-x*s+y*c;
        float l2=x*x+y*y,limb=sqrtf(l2)-1;
        float dx=x-sx,dy=y-sy,sd=dx*dx+dy*dy;
        float z=-12;
        V col;
        float radiance=spike(sd*5.2f);
        if(l2<1){
            z=sqrtf(1-l2);
            float lon=atan2f(u,z)+.118f*time;
            float lat=v*opening+z*tilt;
            V surface=gas.get(.5f+.23926f*lon,.5f+.49316f*lat);
            float ndl=-.635f*x+.71f*y-.31f*z;
            float sunlit=smooth(-.12f,.42f,ndl);
            float earthshine=sat(.63f*x-.49f*y+.21f*z);
            float atm=fifth(1-z);
            col=surface*(V(.017,.034,.065)*(.34f+.77f*earthshine)+V(1.64,1.12,.75)*sunlit*(.32f+.86f*ndl));
            col+=aqua*(.012f+.13f*earthshine)*sq(1-z)+aqua*(.064f*atm);
            col+=honey*(.52f*atm+2.9f*sq(atm))*sat(.24f+ndl)*(.65f+2*radiance);
            col+=copper*(.045f*sunlit+.37f*atm)*radiance;
        }else{
            col=stars.get(.5f+(X+time*6.2f)/2048,.5f+(Y-time*3.5f)/1024);
            float a=atan2f(dy,dx);
            float ray=noise(56*a+time*.4f,12)+.72f*noise(a*21,14+time*.36f)+.37f*noise(a*167,2);
            ray=mix(ray,1.f,smooth(3.03f,pi,fabsf(a)));
            float corona=(.081f/(.012f+sd)+.0052f/(.0005f+sd))*(.5f+(.28f+.23f*emerge)*ray*ray);
            col+=copper*(corona*.46f+.84f*spike(limb*21)*radiance);
            col+=honey*(.014f/(.00052f+sd)+.053f*spike(limb*105)+22*sat((.0068f-sd)*600));
            col+=aqua*(.078f*spike(limb*84));
        }
        // Intersect an inclined annulus and depth-sort against the visible hemisphere.
        float rz=-v*opening/tilt;
        if(rz>z){
            float radius=sqrtf(u*u+sq(v/tilt));
            if(radius<2.62f&&radius>1.16f){
                float alpha=dust.get(radius/3,0);
                float sh=-.58f*x+.64f*y-.5f*rz;
                float visibility=sh<0?smooth(.86f,1.08f,radius*radius-sh*sh):1;
                float lit=.065f+.93f*visibility;
                V ring=mix(V(.43,.53,.72),V(1.45,.88,.45),sat(.67f-.31f*u+.16f*sinf(radius*18)));
                col=mix(col,ring*(lit*(.24f+.75f*alpha))+honey*(.34f*radiance),sat(alpha*1.12f));
            }
        }
        for(auto m:moons){
            if(m.depth<z)continue;
            float a=(x-m.x)/m.size,b=(y-m.y)/m.size,r=a*a+b*b;
            if(r<1){
                float h=sqrtf(1-r),light=sat(-a*.72f+b*.57f-.24f*h);
                float rock=fbm(a*4+time*.35f,b*4);
                col=m.tint*((.16f+1.62f*rock)*(.018f+light*1.56f)+1.34f*fifth(1-h)*(.1f+light));
                col+=aqua*(.016f*sq(1-h));
                z=m.depth;
            }else if(r<12) col+=m.tint*(.23f*spike(4*(r-1))+.027f*spike(r*.55f));
        }
        // Anamorphic glare from the uncovered fraction of the stellar disc.
        float glare=emerge*(.026f/(.017f+sd)+.93f*spike(144*dy)*spike(dx*2.3f)+
                    .083f*spike(dy*39)*spike(dx*.67f)+.27f*spike(dx*174)*spike(dy*5));
        return col+honey*glare;
    }
};
}
