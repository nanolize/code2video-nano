#pragma once
#include "math.hpp"

namespace Hud {
// Seven rows per glyph, most-significant bit at the left.
constexpr uint8_t alphabet[][7]={
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{15,16,16,16,16,16,15},
 {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {15,16,16,23,17,17,15},{17,17,17,31,17,17,17},{31,4,4,4,4,4,31},
 {7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
 {17,27,21,21,17,17,17},{17,25,25,21,19,19,17},{14,17,17,17,17,17,14},
 {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
 {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{30,1,1,14,16,16,31},{30,1,1,14,1,1,30},
 {12,18,20,8,21,18,13},{1,1,2,4,8,16,16}
};
constexpr V white(255,251,239),gold(255,203,124);
void rect(int x,int y,int w,int h,V color,float alpha){
    for(int j=y;j<y+h;j++)for(int i=x;i<x+w;i++){
        auto p=rgb[j][i];
        p[0]=mix(float(p[0]),color.x,alpha)+.5f;
        p[1]=mix(float(p[1]),color.y,alpha)+.5f;
        p[2]=mix(float(p[2]),color.z,alpha)+.5f;
    }
}
void text(int x,int y,const char* s,int size,int tracking,V ink,float alpha){
    for(;*s;s++){
        if(*s==' '){x+=size*3+tracking;continue;}
        int idx=*s=='&'?30:*s=='/'?31:*s>='A'?*s-'A':26+*s-'0';
        for(int j=0;j<7;j++)for(int i=0;i<5;i++)
            if(alphabet[idx][j]&(16>>i))rect(x+size*i,y+size*j,size,size,ink,alpha);
        x+=size*5+tracking;
    }
}
void title(int frame){
    int k=frame/96,t=frame%96;
    const char *names[]={"ORBITAL PENDULUM","CRYSTALLINE LATTICE","SOLAR ECLIPSE"};
    float opacity=smooth(0,9,t)*smooth(95,86,t);
    if(k==0)opacity=smooth(95,86,t);
    if(k==2)opacity=smooth(0,9,t)*smooth(84,67,t);
    if(opacity<=0)return;
    int y=642+int(6*(1-opacity));
    // A little three-phase emblem accompanies the tracked series name.
    for(int j=-8;j<=8;j++)for(int i=-8;i<=8;i++){
        float r=sqrtf(float(i*i+j*j));
        if((r<8.6f&&r>6.5f)||r<2.4f)rect(64+i,y-21+j,1,1,gold,opacity);
    }
    rect(79,y-22,30,2,gold,opacity);
    text(121,y-27,"GLASS & GRAVITY",2,4,V(0),opacity*.74f);
    text(60,y+2,names[k],4,7,V(0),opacity*.66f);
    text(120,y-28,"GLASS & GRAVITY",2,4,gold,opacity);
    text(58,y,names[k],4,7,white,opacity);
    char number[]="01 / 03";number[1]+=k;
    text(1141,639,number,2,3,V(0),opacity*.74f);
    text(1140,638,number,2,3,white,opacity*.96f);
    for(int i=0;i<3;i++){
        int x=1052+59*i;
        rect(x,665,52,2,white,.39f*opacity);
        int w=i<k?52:i==k?int(t*52/95.f):0;
        if(w)rect(x,665,w,2,gold,opacity);
        if(i==k)rect(x+w-1,662,3,8,gold,opacity);
    }
}
}
