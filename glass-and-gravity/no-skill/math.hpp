#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <array>
#include <cstdlib>
#include <omp.h>

constexpr int W=1280,H=720,FPS=24;
constexpr float pi=3.141592654f;
using std::min;
using std::max;
inline float sat(float a){return min(1.f,max(0.f,a));}
inline float frac(float a){return a-floorf(a);}
inline float sq(float x){return x*x;}
inline float fifth(float x){return sq(sq(x))*x;}
inline float smooth(float a,float b,float x){x=sat((x-a)/(b-a));return x*x*(3-2*x);}
struct V {
    float x,y,z;
    constexpr V(float a=0):x(a),y(a),z(a){}
    constexpr V(float a,float b,float c):x(a),y(b),z(c){}
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator-() const {return {-x,-y,-z};}
    V operator*(float b) const {return {x*b,y*b,z*b};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    V operator/(float b) const {return *this*(1.f/b);}
    V& operator+=(V b){return *this=*this+b;}
    V& operator*=(float b){return *this=*this*b;}
};
inline V operator*(float a,V b){return b*a;}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V unit(V a){return a*(1.f/sqrtf(dot(a,a)));}
inline V reflect(V a,V n){return a-n*(2*dot(n,a));}
template<class T> inline T mix(T a,T b,float t){return a+(b-a)*t;}
inline uint32_t hash32(uint32_t n){
    n^=n>>16;n*=0x7feb352du;n^=n>>15;n*=0x846ca68bu;return n^(n>>16);
}
inline float rand01(uint32_t s){return (hash32(s)>>8)*(1.f/16777216);}
inline float noise(float x,float y){
    float ix=floorf(x),iy=floorf(y);
    uint32_t p=uint32_t(int(ix))+uint32_t(int(iy))*131071u;
    x-=ix;y-=iy;x*=x*(3-2*x);y*=y*(3-2*y);
    return mix(mix(rand01(p),rand01(p+1),x),mix(rand01(p+131071),rand01(p+131072),x),y);
}
inline float fbm(float x,float y,int n=6){
    float a=.5f,s=0;
    for(int i=0;i<n;++i){
        s+=a*noise(x,y);
        float u=x*1.66f-y*1.21f;
        y=x*1.21f+y*1.66f;x=u;a*=.51f;
    }
    return s;
}
template<class T> struct Map {
    int w,h;
    std::vector<T> data;
    Map(int w,int h):w(w),h(h),data(w*h){}
    T& at(int x,int y){return data[y*w+x];}
    T get(float u,float v)const{
        u*=w; v*=h;
        int i=int(floorf(u)),j=int(floorf(v));u-=i;v-=j;
        int x=i&(w-1),y=j&(h-1),x1=(i+1)&(w-1),y1=(j+1)&(h-1);
        return mix(mix(data[y*w+x],data[y*w+x1],u),mix(data[y1*w+x],data[y1*w+x1],u),v);
    }
};
struct Camera{
    V eye,front,right,up;
    Camera(V e,V target,float focal,float roll=0):eye(e){
        V f=unit(target-e),r=unit(cross({0,1,0},f)),u=cross(f,r);
        front=f*focal;right=r*cosf(roll)+u*sinf(roll);up=cross(f,right);
    }
    V ray(float x,float y) const{return unit(front+right*x+up*y);}
};
inline float sphere(V offset,V d,float r){
    float b=dot(d,offset),q=b*b-dot(offset,offset)+r*r;
    return q>0 ? b-sqrtf(q) : -1;
}
inline float spike(float x){return 1.f/(1.f+x*x);}
