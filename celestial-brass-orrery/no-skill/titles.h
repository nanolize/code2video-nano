// Hand-cut 5 by 7 capitals, represented by one 5-bit mask per row.
const unsigned char capitals[26][7]={
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},
 {15,16,16,16,16,16,15},{30,17,17,17,17,17,30},
 {31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {15,16,16,23,17,17,15},{17,17,17,31,17,17,17},
 {14,4,4,4,4,4,14},{7,2,2,2,2,18,12},
 {17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
 {17,27,21,21,17,17,17},{17,25,25,21,19,19,17},
 {14,17,17,17,17,17,14},{30,17,17,30,16,16,16},
 {14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},
 {17,17,17,17,17,17,14},{17,17,17,17,17,10,4},
 {17,17,17,21,21,21,10},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,1,2,4,8,16,31}
};
void title(int frame){
 float time=(frame%96)/24.f;
 float alpha=sstep(.12f,.51f,time)*sstep(3.43f,2.83f,time);
 if(alpha<=0)return;
 const char* name[]={"CLOCKWORK AWAKENING","REFRACTIVE CONJUNCTION","ECLIPSE CORONA"};
 const char* num[]={"ACT I","ACT II","ACT III"};
 int width=strlen(name[act])*16;
 V gilt(249,196,111),ivory(255,242,211);
 auto ink=[&](int x,int y,V c,float f=1){
  auto p=rgb[y][x];
  p[0]=mix(float(p[0]),c.x,alpha*f);
  p[1]=mix(float(p[1]),c.y,alpha*f);
  p[2]=mix(float(p[2]),c.z,alpha*f);
 };
 for(int y=0;y<174;y++)for(int x=0;x<width+150;x++)
  ink(x,y,V(2,7,13),.71f*sstep(169,74,y)*sstep(width+150,width-24,x));
 auto text=[&](int x,int y,const char* s,int scale,int spacing,V c){
  while(*s){
   if(*s!=' ')for(int j=0;j<7*scale;j++)for(int i=0;i<5*scale;i++)
    if(capitals[*s-'A'][j/scale]&(16>>(i/scale)))ink(x+i,y+j,c);
   x+=spacing;s++;
  }
 };
 int start=55;
 text(start+24,47,num[act],1,9,gilt);
 int from=start+31+9*strlen(num[act]);
 for(int x=from;x<start+width-9;x++)ink(x,50,gilt,.7f);
 for(int i=-8;i<=8;i++)for(int j=-8;j<=8;j++)
  if((abs(i)+1)*(abs(j)+1)<=9)ink(start+6+i,50+j,gilt);
 for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)
  if(abs(i)+abs(j)<=2)ink(start+width-8+i,50+j,gilt);
 text(start,68,name[act],2,16,ivory);
}
