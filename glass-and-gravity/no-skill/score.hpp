#pragma once
#include "math.hpp"
#include <cstring>
namespace Score {
constexpr int rate=44100,N=12*rate;
constexpr double tau=6.283185307179586;
struct Stereo {float l,r;};
Stereo dry[N]{},wet[N]{};
inline double pitch(int note){return 440*exp2((note-69)/12.);}
inline void pan(int i,double v,double p){
    dry[i].l+=v*sqrt(.5-.5*p);
    dry[i].r+=v*sqrt(.5+.5*p);
}
// The inharmonic sidebands decay before the pitched body of each strike.
void chime(double start,int note,double level,double balance){
    double w=tau*pitch(note);
    int first=int(start*rate);
    for(int i=first;i<min(first+3*rate,N);i++){
        double t=(i-first)/double(rate);
        double ph=w*t;
        double e=(1-exp(-570*t))*exp(-2.25*t);
        double fm=1.73*exp(-9*t)*sin(2.707*ph);
        double sound=sin(ph+fm)+.28*sin(ph*2.004+fm*.65)+.135*exp(-3*t)*sin(ph*4.016);
        pan(i,level*sound*e,balance);
    }
}
void pad(double start,double end,int note,double level,double attack,double release,double brightness){
    double w=tau*pitch(note);
    for(int i=int(start*rate);i<min(N,int(end*rate));i++){
        double t=i/double(rate)-start,dur=end-start;
        double env=smooth(0,attack,t)*smooth(0,release,dur-t);
        double ph=w*t+.031*sin(3.1*t+note);
        double drift=.31*sin(1.7*t+.2*note);
        for(int k=-1;k<=1;k+=2){
            double a=ph*(1+.0017*k)+drift*k+.63*k;
            double tone=sin(a)+.47*sin(2*a+.24)+.19*sin(3*a)+brightness*(.19*sin(4*a)+.12*sin(6*a)+.061*sin(8*a));
            pan(i,level*env*tone*(.51+.085*sin(2.6*t+k)),k*.76);
        }
    }
}
void pulse(double start,int note,double level,int n){
    double w=tau*pitch(note);
    for(int i=int(start*rate);i<min(N,int((start+.76)*rate));i++){
        double t=i/double(rate)-start;
        double env=smooth(0,.009,t)*exp(-6.2*t);
        double a=w*t+.73*exp(-15*t)*sin(w*2*t);
        double v=sin(a)+.35*sin(2*a)+.24*sin(3*a)+.12*sin(4*a)+.074*sin(5*a);
        pan(i,level*v*env,.42*sin(2.5*n));
        if(n%2==0)pan(i,.185*sin(tau*(49*t+2.7*(1-exp(-38*t))))*exp(-10*t)*smooth(0,.003,t),0);
    }
}
void compose(){
    const int motif[]={74,81,86,78,76,81,73,78,71,78,83,86,81,78,76,73};
    for(int k=0;k<16;k++){
        double volume=k%4==0?.176:k%2==0?.118:.074;
        chime(.033+.25*k,motif[k],volume,.61*sin(k*2.3-.7));
    }
    for(int n:{38,50,57,64})pad(0,4.67,n,.055,.52,1.32,.19);
    const int bass[]={35,42,35,47,35,42,50,47,31,38,43,50,33,40,45,52};
    for(int k=0;k<16;k++)pulse(4+.25*k,bass[k],k%2?.118:.223,k);
    for(int k=0;k<3;k++){
        const int chord[3][4]={{35,54,57,62},{31,50,54,59},{33,52,57,62}};
        double start=k==0?3.61:4.83+k;
        double end=k==0?6.29:6.32+k;
        for(int n:chord[k])pad(start,end,n,.070,.37,.43,.89);
    }
    for(int k=0;k<32;k++){
        int pattern[]={71,74,78,81,83,78,74,69};
        pulse(4+.125*k,pattern[k%8]-(k>23?2:0),.028+.016*(k%4==0),k+1);
    }
    for(int n:{38,45,50,57,62,69,74})pad(7.62,12,n,n<51?.097:.071,.92,1.19,.95);
    pad(8.03,10.77,76,.062,1.33,.86,.41);
    pad(9.54,11.88,78,.039,.85,1.15,.38);
    chime(8.02,74,.098,-.44);
    chime(9.01,81,.073,.46);
    chime(10.02,86,.072,-.22);
    // Airy crescendos into the cuts. One-pole filters shape the noise spectrum.
    float low=0,band=0;
    for(int i=0;i<N;i++){
        float t=i/float(rate);
        low+=.125f*(2*rand01(i+481)-1-low);
        band+=.018f*(low-band);
        float swell=spike((t-4)*5)+spike((t-8)*4)+.38f*spike((t-10.1f)*3);
        pan(i,(low-band)*.068*swell,sinf(t*2.6f)*.62f);
    }
    // A stereo eighth-note echo feeds four mutually coupled delay lines.
    int lag[]={1789,2137,2521,2939};
    float buffer[4][3000]={},filter[4]={};
    for(int i=0;i<N;i++){
        Stereo e=i>=16537?dry[i-16537]:Stereo{};
        Stereo d={dry[i].l+.22f*e.r,dry[i].r+.22f*e.l};
        float sum=0;
        for(int k=0;k<4;k++){
            filter[k]+=.38f*(buffer[k][i%lag[k]]-filter[k]);
            sum+=filter[k];
        }
        for(int k=0;k<4;k++)
            buffer[k][i%lag[k]]=(k%2?d.l:d.r)+.79f*(sum*.5f-filter[k]);
        wet[i]={d.l+.135f*(filter[0]+filter[2]),d.r+.135f*(filter[1]+filter[3])};
    }
}
void write(const char* name){
    compose();
    FILE* f=fopen(name,"wb");
    if(!f){perror(name);exit(1);}
    auto word=[&](unsigned x){fputc(x&255,f);fputc((x>>8)&255,f);};
    auto dword=[&](unsigned x){word(x);word(x>>16);};
    fwrite("RIFF",1,4,f);dword(36+N*4);fwrite("WAVEfmt ",1,8,f);dword(16);
    word(1);word(2);dword(rate);dword(rate*4);word(4);word(16);fwrite("data",1,4,f);dword(N*4);
    for(int i=0;i<N;i++){
        double env=smooth(0,.012f,i/float(rate))*smooth(0,.66f,(N-1-i)/float(rate));
        for(float a:{wet[i].l,wet[i].r})word(int(lrint(30100*env*tanh(1.95*a))));
    }
    if(fclose(f)!=0){perror(name);exit(1);}
}
}
