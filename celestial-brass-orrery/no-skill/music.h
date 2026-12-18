// A small stereo modal synthesizer. Score times are in film seconds.
namespace sound {
constexpr int rate=44100, count=rate*12;
constexpr double turn=6.283185307179586;
float left[count],right[count];
uint32_t seed=870756;
double hiss(){
 seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;
 return double(seed)/2147483648.-1;
}
void place(int i,double s,double pan){
 left[i]+=s*sqrt(.5-.5*pan);
 right[i]+=s*sqrt(.5+.5*pan);
}
void tone(double at,double hz,double gain,double pan,double attack,double decay,
          double duration,double vibrato=0,double sweep=0){
 double phase=0,k=turn/rate;
 int end=std::min(count,int((at+duration)*rate)),start=int(at*rate);
 double e=1,w=exp(-1/(rate*decay));
 for(int i=start;i<end;i++){
  double t=(i-start)/double(rate);
  double rise=std::min(1.,t/attack),tail=std::min(1.,(end-i)/(rate*.13));
  double env=rise*(2-rise)*e*tail;
  phase+=k*(hz+sweep*exp(-42*t)+vibrato*sin(turn*4.39*t));
  place(i,sin(phase)*env*gain,pan);
  e*=w;
 }
}
void chime(double at,double hz,double gain,double pan,bool glass=false){
 double ratios[]={1,2.003,2.991,4.022,5.414,6.84,8.24};
 double vol[]={1,.36,.23,.13,.097,.07,.034};
 for(int j=0;j<7;j++){
  double freq=hz*ratios[j];
  if(glass)freq=hz*((j+1)+.0007*j*j);
  if(freq>13700)break;
  double level=vol[j]*gain;
  double d=(glass?1.34:1.69)/(1+.48*j);
  tone(at,freq,level,pan,glass?.046:.005,d,d*4.1,glass?.0011*freq:0,freq*.001);
  if(j<3)tone(at+.004,freq*1.0027,level*.38,-pan*.81,glass?.084:.019,d*.92,d*4,.12);
 }
 if(!glass)tone(at,hz*.499,.33*gain,-pan*.5,.012,1.6,5.3);
}
void tick(double at,double pan,int beat,double amp){
 double hz=(beat%2?3380:2430),old=0;
 for(int j=0;j<2380;j++){
  int i=int(at*rate)+j;
  double t=j/double(rate),noise=hiss(),click=(noise-old);
  old=noise;
  double s=(click*.43+sin(turn*t*hz)*.81+sin(turn*t*hz*1.79)*.44)*exp(-500*t)
             +.44*sin(turn*t*hz*.385)*exp(-175*t);
  if(j>530)s+=.32*(click+sin(turn*hz*.8*t))*exp(-520*(t-.012));
  place(i,amp*s,pan);
 }
}
void pad(double at,double base,double gain,double life){
 for(int j=0;j<5;j++){
  double f=base*(j+1),v=gain/(1+j*j*.86);
  tone(at,f,v,-.46,.88,8,life,.064);
  tone(at+.03,f*1.003,v*.91,.5,1.13,7,life,.091);
 }
}
void reverb(){
 // Four mutually coupled delays, damped at each reflection.
 constexpr int lens[]={1559,1867,2137,2521};
 float mem[4][2521]={},lp[4]={};
 for(int i=0;i<count;i++){
  float mean=0;
  for(int k=0;k<4;k++){
   lp[k]+=.64f*(mem[k][i%lens[k]]-lp[k]);mean+=.5f*lp[k];
  }
  for(int k=0;k<4;k++)mem[k][i%lens[k]]=.87f*(mean-lp[k])+.38f*(k&1?left[i]:right[i])*(k==2?-1:1);
  left[i]+=.35f*(lp[0]+lp[2]+lp[3]);right[i]+=.35f*(lp[1]-lp[2]+lp[3]);
 }
}
}
void score(const char* path){
 using namespace sound;
 for(int i=0;i<32;i++)tick(.045+.25*i,i%2?.46:-.43,i,(i%2?.105:.165)*(i<16?1.:.55*(32-i)/16.));
 pad(0,73.416,.056,4.9);pad(.2,110,.028,7.9);
 chime(.14,293.665,.172,-.3);
 chime(1.05,440,.121,.32);chime(1.8,659.255,.079,-.54);
 chime(2.54,369.994,.125,.16);chime(3.31,554.365,.087,-.24);
 pad(3.73,61.735,.054,4.51);
 constexpr double notes[]={493.883,739.989,880,1108.73,1479.98,987.767,739.989,659.255,587.33,880,1108.73,1318.51,987.767};
 for(int j=0;j<13;j++){
  double a=4.01+.294*j;
  chime(a,notes[j],.088/(1+.1*(j%5)),.62*sin(.87*j-1.2),true);
 }
 pad(7.52,49,.087,3.09);pad(7.68,73.416,.068,4.28);
 pad(8.26,110,.048,3.69);
 chime(8.02,146.832,.141,-.11);
 // Air and bow noise swell into the instant of totality.
 double low=0,high=0;
 for(int i=0;i<count;i++){
  double t=i/double(rate);
  high+=.27*(hiss()-high);low+=.04*(high-low);
  double a=exp(-pow((t-10.18)/.78,2));
  place(i,.047*(high-low)*a,.51*sin(t*3));
 }
 tone(8.21,220,.07,.18,2.08,7,2.47,.29);
 tone(8.5,329.627,.054,-.32,1.83,7,2.31,.31);
 pad(10.05,73.416,.09,2.0);
 chime(10.17,293.665,.176,-.36);
 chime(10.22,440,.137,.3);chime(10.29,587.33,.10,-.19);
 chime(10.36,739.989,.084,.45);chime(10.43,1108.73,.056,-.58,true);
 reverb();
 double peak=0;
 for(int i=0;i<count;i++)peak=std::max(peak,double(std::max(fabsf(left[i]),fabsf(right[i]))));
 FILE* out=fopen(path,"wb");if(!out){perror(path);exit(1);}
 auto bytes=[&](uint32_t x,int n=4){while(n--){fputc(x&255,out);x>>=8;}};
 fwrite("RIFF",1,4,out);bytes(36+4*count);fwrite("WAVEfmt ",1,8,out);
 bytes(16);bytes(1,2);bytes(2,2);bytes(rate);bytes(4*rate);bytes(4,2);bytes(16,2);
 fwrite("data",1,4,out);bytes(count*4);
 for(int i=0;i<count;i++){
  double f=std::min({1.,i/(.054*rate),(count-i)/(.69*rate)});
  double scale=28600./peak*f*f*(3-2*f);
  bytes(int(lround(left[i]*scale)),2);bytes(int(lround(right[i]*scale)),2);
 }
 if(fclose(out))exit(1);
}
