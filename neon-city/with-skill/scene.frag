uniform vec2 uRes;uniform float uT;uniform sampler2D uA,uB;out vec4 O;
#if SCENE==1
uniform vec3 uCam,uCar,uVr;uniform mat3 uCM,uKM;uniform float uF,uTi,uRp,uRn,uNe,uD;
uniform sampler2D uC0,uC1,uTr;uniform sampler3D uN;
const float C=80.,CB=700.,CT=950.,TAU=6.2832,RM=.1;const vec3 MOON=vec3(-.99589,.09063,0);
float PX;
float h1(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 h3(vec2 p){vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));q+=dot(q,q.yxz+33.33);return fract((q.xxy+q.yzz)*q.zyx);}
float nz(vec3 p,float l){return textureLod(uN,p,l).r;}
vec3 pal(float h){h=fract(h)*5.;return mix(mix(mix(vec3(1,.06,.5),vec3(.05,.8,1),step(1.,h)),mix(vec3(1,.45,.05),vec3(.5,.15,1),step(3.,h)),step(2.,h)),vec3(.15,1,.5),step(4.5,h));}
// box-filter coverage of a strip |d|<w seen through a footprint f
float band(float d,float w,float f){return clamp((min(d+.5*f,w)-max(d-.5*f,-w))/f,0.,1.);}
vec3 glow(vec3 d){float a=atan(d.x,d.z);
  return vec3(.01,.017,.035)+uNe*(mix(vec3(.6,.06,.45),vec3(.04,.4,.65),.5+.5*sin(a*2.+1.))+vec3(.5,.22,.03)*max(sin(a*3.+2.),0.))*(.045+.2*exp(-abs(d.y)*5.));}
float od(float y0,float y1,float t,float k,float s){float d=(y1-y0)*k,e=exp(-k*y0),f=e;if(abs(d)>1e-3)f=(e-exp(-k*y1))/d;return s*t*f;}
float fogT(vec3 ro,vec3 rd,float t){float y=ro.y+rd.y*t;return exp(-od(ro.y,y,t,1./320.,.0017)-od(ro.y,y,t,1./9.,.0016));}
float box(vec3 ro,vec3 ird,vec3 lo,vec3 hi,out vec3 n){
  vec3 a=(lo-ro)*ird,b=(hi-ro)*ird,mn=min(a,b),mx=max(a,b);
  float tn=max(max(mn.x,mn.y),mn.z),tf=min(min(mx.x,mx.y),mx.z);
  n=-sign(ird)*step(mn.yzx,mn)*step(mn.zxy,mn);
  if(tn>tf||tn<0.)tn=1e9;
  return tn;}
// blade sign k of a building: thin box sticking 4.5 m out of a facade
void sgn(vec4 R,float ha,vec2 id,float k,out vec3 lo,out vec3 hi){
  vec3 rs=h3(id*1.7+k*31.3+3.);
  float f=floor(rs.x*4.),hs=4.5*(4.+floor(rs.z*3.)),y0=min(mix(9.+40.*fract(rs.z*7.),ha*(.25+.5*fract(rs.z*13.)),k),ha-hs-2.);
  vec2 a=mix(R.xy+3.,R.zw-3.,rs.y),e=mix(R.xy-4.5,R.zw,mod(f,2.));
  if(f<2.){lo=vec3(e.x,y0,a.y-.35);hi=vec3(e.x+4.5,y0+hs,a.y+.35);}
  else{lo=vec3(a.x-.35,y0,e.y);hi=vec3(a.x+.35,y0+hs,e.y+4.5);}
  if(y0<8.){lo.y=9e4;hi.y=9e4;}}
vec3 holo(vec2 u,vec3 hk,float w,float hh){
  float gx=u.x*w/(hh*.6)+uT*(hk.y-.5),gy=(u.y-.2)/.6;
  float g=textureLod(uA,vec2((mod(floor(gx),8.)+.06+.88*fract(gx))/8.,(16.+floor(hk.y*16.)+.94-.88*gy)/32.),1.).r*step(abs(gy-.5),.5);
  return pal(hk.z*13.+.1)*(g*2.+.1+1.5*(smoothstep(.03,0.,abs(abs(u.y-.5)-.44))+smoothstep(.97,1.,abs(u.x))))*(.75+.25*sin(uT*37.+hk.y*90.))*(.8+.2*sin(u.y*hh*4.+uT*3.));}
// translucent ad banners spanning streets at the mid-plane of each cell
void hol(vec3 ro,vec3 rd,vec2 id,float t0,float t1,inout vec3 ho){
  for(int k=0;k<2;k++){
    vec2 o=ro.xz,d=rd.xz,ii=id;if(k==1){o=o.yx;d=d.yx;ii=ii.yx;}
    float th=((ii.y+.5)*C-o.y)/d.y;
    if(th>t0&&th<t1){
      float lx=o.x+d.x*th-ii.x*C,s=step(C*.5,lx),kk=ii.x+s,y=ro.y+rd.y*th;lx-=s*C;
      float w=mix(9.6,26.,step(fract(kk*.25),.1));
      if(abs(lx)<w){
        vec3 hk=h3(vec2(kk,ii.y)+float(k)*57.+101.);float y0=20.+230.*hk.y,hh=12.+hk.z*30.;
        if(k==0&&kk==0.&&ii.y<-.5&&ii.y>-8.5&&mod(ii.y,2.)<.5){hk.x=0.;hh=30.;y0=110.-(ii.y+.5)*5.;}
        if(hk.x<.14&&y>y0&&y<y0+hh)ho+=holo(vec2(lx/w,(y-y0)/hh),hk,w,hh)*exp(-th*.0007)*smoothstep(2.,30.,th);
      }}}}
#define TRY(LO,HI,M) u=box(ro,ird,LO,HI,nn);if(u<t){t=u;n=nn;m=M;b0=LO;b1=HI;}
// 2D DDA over city cells; m: 0 miss, 1 ground, 2 building, 3/4 blade signs
float trace(vec3 ro,vec3 rd,int N,out vec3 n,out int m,out vec2 id,out vec3 b0,out vec3 b1,inout vec3 ho){
  vec3 ird=1./(rd+1e-6*step(abs(rd),vec3(1e-6))),nn,l,h;
  vec2 st=step(0.,rd.xz),td=C*abs(ird.xz);id=floor(ro.xz/C);
  vec2 tm=((id+st)*C-ro.xz)*ird.xz;
  float t0=0.,tg=1e9,u;if(rd.y<0.)tg=-ro.y*ird.y;
  m=0;n=vec3(0,1,0);b0=b1=vec3(0);
  for(int i=0;i<N;i++){
    float t1=min(tm.x,tm.y),y=ro.y+rd.y*t0,t=1e9;
    if(y>1175.&&rd.y>0.||t0>9000.)break;
    y=min(y,ro.y+rd.y*t1);
    if(ro.y>CT&&y<CB-60.)break;
    ivec2 ic=ivec2(id)&255;vec4 a=texelFetch(uC0,ic,0);
    if(y<a.x+95.){
      vec4 R=vec4(id,id+1.)*C+texelFetch(uC1,ic,0)*vec4(1,1,-1,-1);
      TRY(vec3(R.x,0,R.y),vec3(R.z,a.y,R.w),2)
      if(a.y<a.x){vec2 s=(R.zw-R.xy)*(.14+.2*a.z);TRY(vec3(R.x+s.x,a.y,R.y+s.y),vec3(R.z-s.x,a.x,R.w-s.y),2)}
      if(a.x>750.){vec2 c=(R.xy+R.zw)*.5;TRY(vec3(c.x-3.,a.x,c.y-3.),vec3(c.x+3.,a.x+90.,c.y+3.),2)}
      sgn(R,a.y,id,0.,l,h);TRY(l,h,3)
      sgn(R,a.y,id,1.,l,h);TRY(l,h,4)
    }
    hol(ro,rd,id,t0,min(min(t,tg),t1),ho);
    if(t<1e8)return t;
    if(tg<t1){m=1;return tg;}
    t0=t1;
    if(tm.x<tm.y){tm.x+=td.x;id.x+=st.x*2.-1.;}else{tm.y+=td.y;id.y+=st.y*2.-1.;}
  }
  m=0;return 1e9;}
// squared distance from the view ray to segment AB (1e9 if behind tm); s = position along AB
float seg(vec3 ro,vec3 rd,vec3 A,vec3 B,float tm,out float s){vec3 u=B-A,w=A-ro;float a=dot(u,u),b=dot(u,rd);
  s=clamp((b*dot(rd,w)-dot(u,w))/max(a-b*b,1e-4),0.,1.);vec3 q=w+u*s;float t=dot(q,rd);
  if(t<0.||t>tm)return 1e9;
  return dot(q,q)-t*t;}
vec3 globe(vec3 ro,vec3 rd,vec3 c,float tm,float sd){
  const float r=30.;vec3 oc=ro-c,col=vec3(0),nr=normalize(vec3(.35,1,.2));float b=dot(oc,rd),h=b*b-dot(oc,oc)+r*r,cs=cos(uT*.3),sn=sin(uT*.3);
  if(h>0.){h=sqrt(h);
    for(float s=-1.;s<2.;s+=2.){float t=-b+s*h;if(t>0.&&t<tm){
      vec3 p=(oc+rd*t)/r,q=vec3(p.x*cs-p.z*sn,p.y,p.x*sn+p.z*cs);
      vec2 g=abs(fract(vec2(atan(q.x,q.z),asin(clamp(q.y,-1.,1.)))*24./TAU)-.5);
      col+=(smoothstep(.1,.04,min(g.x,g.y))+.5*smoothstep(.5,.56,nz(q*.4+sd,0.))+.9*pow(1.-abs(dot(p,rd)),3.))*(.7-.3*s);
    }}}
  float t=dot(c-ro,nr)/dot(rd,nr);
  if(t>0.&&t<tm){vec3 p=ro+rd*t-c;col+=smoothstep(.2,.15,abs(length(p)/r-1.55))*(.35+.65*step(.5,fract(atan(p.x,p.z)*16./TAU-uT*.2)));}
  float s,dd=seg(ro,rd,vec3(c.x,0,c.z),c,tm,s);col+=.3*s/(1.+dd/(2.+s*s*300.));
  return pal(sd)*col*1.5*exp(-length(oc)*.0006);}
vec3 trail(vec3 ro,vec3 rd,float tm){
  vec3 a=texelFetch(uTr,ivec2(0),0).xyz,z=texelFetch(uTr,ivec2(15,0),0).xyz,c=(a+z)*.5-ro,o=uKM[0]*1.13;
  float rr=length(a-z)*.5+4.,b=dot(c,rd),g=0.,e=0.,x;
  if(dot(c,c)-b*b>rr*rr||b<-rr)return vec3(0);
  for(int i=1;i<16;i++){vec3 q=texelFetch(uTr,ivec2(i,0),0).xyz;
    for(float s=-1.;s<2.;s+=2.){float d=seg(ro,rd,a+o*s,q+o*s,tm,x),f=pow(1.-(float(i-1)+x)/15.,1.5);g=max(g,f/(1.+d/.012));e=max(e,f/(1.+d/.5));}
    a=q;}
  return vec3(.2,.75,1)*(g*4.+e*.1);}
// headlight cones scattering in the rain haze
vec3 head(vec3 ro,vec3 rd,float tm,float dth){
  vec3 c=uCar+uKM[2]*24.-ro;float b=dot(c,rd),h=b*b-dot(c,c)+625.,g=0.;if(h<0.)return vec3(0);
  h=sqrt(h);float t0=max(b-h,0.),t1=min(b+h,tm);
  for(int i=0;i<10;i++){vec3 q=(ro+rd*mix(t0,t1,(float(i)+dth)/10.)-uCar)*uKM;q.z-=2.3;
    if(q.z>0.){float r=length(vec2(abs(q.x)-.6,q.y))/(.2+q.z*.2);g+=exp(-r*r)/(1.+q.z*q.z*.012);}}
  return vec3(.75,.88,1)*g*max(t1-t0,0.)*.003*(.2+.8*uRn);}
// air traffic: light dots streaming along the street lines on three altitude planes
vec3 traf(vec3 ro,vec3 rd,float tm){
  vec3 c=vec3(0);
  for(int i=0;i<3;i++){
    float t=(90.+165.*float(i)-ro.y)/rd.y;
    if(t>0.&&t<tm&&t<6000.){
      vec2 p=ro.xz+rd.xz*t;float r=1.+t*PX/abs(rd.y);
      for(int k=0;k<2;k++){
        vec2 q=p;if(k==1)q=q.yx;
        float ln=floor(q.x/C+.5),hl=h1(vec2(ln,float(i*2+k)+.5)),dir=sign(hl-.5),s=q.y/50.-dir*uT*(.5+hl)+hl*31.,si=floor(s);
        vec2 dd=vec2(q.x-ln*C-dir*3.,(s-si-.5)*50.);
        c+=step(.4,hl)*step(.35,h1(vec2(si,ln+float(i)*17.)))*mix(vec3(1,.25,.1),vec3(.7,.85,1),step(.5,h1(vec2(si*3.1,ln))))*exp(-dot(dd,dd)/(r*r))/(r*r)*exp(-t*.0007);
      }}}
  return c*6.;}
float sdCar(vec3 q){
  q.x=abs(q.x);float z=q.z/2.4;
  vec3 d=abs(q)-vec3(1.05-.32*smoothstep(-.1,1.,z)-.12*smoothstep(-.4,-1.,z),.3-.13*smoothstep(.1,1.,z),2.4)+.2;
  float body=length(max(d,0.))+min(max(d.x,max(d.y,d.z)),0.)-.2,cab=(length((q-vec3(0,.27,-.3))/vec3(.66,.45,1.3))-1.)*.45;
  float h=clamp(.5+.5*(cab-body)/.22,0.,1.),s=mix(cab,body,h)-.22*h*(1.-h);
  vec3 f=abs(q-vec3(.92,.52,-2.05))-vec3(.025,.26,.32);
  return min(min(s,length(q-vec3(1.13,-.02,clamp(q.z,-2.25,-.75)))-.3),max(f.x,max(f.y,f.z)));}
float carT(vec3 ro,vec3 rd){
  vec3 o=(ro-uCar)*uKM,d=rd*uKM;float b=dot(o,d),h=b*b-dot(o,o)+10.;if(h<0.)return 1e9;
  h=sqrt(h);float t=max(-b-h,0.);
  for(int i=0;i<56;i++){float s=sdCar(o+d*t);if(s<.002*(1.+t*.05))return t;t+=s*.85;if(t>-b+h)break;}
  return 1e9;}
vec3 env(vec3 r){float a=atan(r.x,r.z);
  return glow(r)*3.+uNe*pal(floor(a*1.6+uD*.02)*.37)*pow(.5+.5*sin(a*9.+uD*.2),8.)*exp(-abs(r.y)*2.5)*2.
    +(1.-uNe)*vec3(.6,.75,1)*(pow(max(dot(r,MOON),0.),40.)*6.+.05+.1*max(r.y,0.));}
vec3 carC(vec3 p,vec3 rd){
  vec3 q=(p-uCar)*uKM;vec2 e=vec2(.004,0);
  vec3 n=uKM*normalize(vec3(sdCar(q+e.xyy)-sdCar(q-e.xyy),sdCar(q+e.yxy)-sdCar(q-e.yxy),sdCar(q+e.yyx)-sdCar(q-e.yyx)));
  float ax=abs(q.x),gl=smoothstep(.34,.38,q.y)*step(abs(q.z+.3),1.25);
  vec3 c=mix(vec3(.05,.055,.07),vec3(.01),gl)*glow(n)*6.+env(reflect(rd,n))*mix(.22,.6,gl)*(.3+.7*pow(1.-max(dot(n,-rd),0.),5.)+.4*gl);
  c+=vec3(1,.05,.1)*9.*step(q.z,-2.3)*step(abs(q.y-.08),.07)*step(ax,.85);
  c+=vec3(.5,.9,1)*16.*step(q.z,-2.38)*step(length(vec2(ax-1.13,q.y+.02)),.2);
  c+=vec3(1,.95,.85)*12.*step(2.3,q.z)*step(abs(ax-.55),.22)*step(abs(q.y-.02),.05);
  c+=vec3(1,.1,.6)*3.*step(abs(q.y-.13),.022)*step(.75,ax)*step(abs(q.z),1.9);
  c+=vec3(.2,.8,1)*5.*step(q.y,-.2)*smoothstep(.06,0.,abs(length(vec2(ax-.55,abs(q.z)-1.3))-.28));
  return c;}
vec3 gnd(vec3 p,vec3 rd,float t,out vec3 gn,out float fr){
  vec2 id=floor(p.xz/C),l=p.xz-id*C;ivec2 ic=ivec2(id)&255;vec4 mg=texelFetch(uC1,ic,0);
  vec2 dq=max(mg.xy-l,l-C+mg.zw),dl=min(l,C-l),bl=step(fract((id+step(C*.5,l))*.25),vec2(.1));
  float db=max(dq.x,dq.y),f=t*PX/max(-rd.y,.03),sx=step(dl.x,dl.y),lat=mix(dl.y,dl.x,sx),al=mix(p.x,p.z,sx),lg=log2(f*128.);
  float n1=nz(vec3(p.xz/23.,.1),lg-4.5),n2=nz(vec3(p.xz/5.,.6),lg-2.3),side=step(db,3.),pud=smoothstep(.54,.68,n1*.75+n2*.25)*(1.-side);
  float alb=mix(.05,.1,side)*(.5+n2)*(.6+.8*nz(vec3(p.xz*1.7,.45),lg+.8))+.25*mix(bl.y,bl.x,sx)*(band(lat-8.7,.1,f)+band(lat-17.4,.1,f))*step(.5,fract(al/12.));
  vec3 dc=p-uCar,lc=dc*uKM;lc.z-=2.3;float hr=length(vec2(abs(lc.x)-.6,lc.y))/(.3+max(lc.z,0.)*.25);
  vec3 li=glow(vec3(0,1,0))*2.+pal(texelFetch(uC0,ic,0).w*5.3)*.5*exp(-max(db,0.)/7.)+vec3(.2,.8,1)*14./(dot(dc,dc)+3.)+vec3(.9,.95,1)*5.*exp(-hr*hr)*step(0.,lc.z)/(1.+lc.z*lc.z*.003);
  vec3 c=alb*li+vec3(.1,.8,1)*band(lat,.12,f)*band((fract(al/6.)-.5)*6.,.5,f)*(1.+3.*pow(.5+.5*sin(al*.12-uT*5.),4.));
  vec2 pn=(vec2(nz(vec3(p.xz*.9,.3),lg-.15),nz(vec3(p.xz*.9+.37,.3),lg-.15))-.5)*mix(.12,.008,pud)+(vec2(nz(vec3(p.xz*.13,.8),lg-3.),nz(vec3(p.xz*.13+.41,.8),lg-3.))-.5)*.03;
  vec2 rc=floor(p.xz/1.3),rq=p.xz/1.3-rc-.5;vec3 rr=h3(rc);rq-=(rr.xy-.5)*.5;float rp=fract(uT*1.4+rr.z*9.),rl=length(rq);
  pn+=rq/max(rl,.01)*sin((rl-rp*.45)*60.)*smoothstep(.07,0.,abs(rl-rp*.45))*(1.-rp)*.12*pud/(1.+f*f*200.);
  gn=normalize(vec3(pn.x,1,pn.y));
  fr=(.03+.97*pow(1.-max(dot(gn,-rd),0.),5.))*mix(.4,1.,pud)*(1.-.5*side);
  return c;}
vec3 surf(vec3 p,vec3 n,vec3 rd,float t,int m,vec2 id,vec3 b0,vec3 b1){
  vec4 a=texelFetch(uC0,ivec2(id)&255,0);vec3 r=h3(id+.5),nc=pal(a.w*5.3);
  float an=max(abs(dot(n,rd)),.02),f=t*PX,ax=step(.5,abs(n.x));
  vec3 base=vec3(.012,.014,.02)+glow(reflect(rd,n))*(.04+.96*pow(1.-an,5.))*.6;
  float u=mix(p.x,p.z,ax),ul=mix(b0.x,b0.z,ax),uh=mix(b1.x,b1.z,ax),L=uh-ul,v=p.y;
  float fu=f*(1.+abs(mix(rd.x,rd.z,ax))/an),fv=f*(1.+abs(rd.y)/an),ut=mix(u-ul,uh-u,step(.5,n.z-n.x)),ff=max(fu,fv);
  if(m>2){
    vec3 rs=h3(id*1.7+float(m-3)*31.3+3.),sc=pal(rs.y*7.+rs.x);
    if(L<1.||n.y!=0.)return sc*2.5;
    float vv=(b1.y-v)/4.5,ci=floor(vv);
    float g=textureLod(uA,vec2((ci+.06+.88*ut/4.5)/8.,(16.+floor(rs.y*16.)+.06+.88*(vv-ci))/32.),clamp(log2(ff*14.),0.,5.)).r;
    return base+sc*(.05+g*5.+3.*band(min(min(ut,4.5-ut),min(v-b0.y,b1.y-v))-.2,.12,ff))*(1.-.8*step(.93,rs.z)*step(.6,h1(vec2(floor(uT*14.),rs.x*99.))));
  }
  if(n.y>.5){
    float fp=f/an;vec2 q=min(p.xz-b0.xz,b1.xz-p.xz);
    return base+.015*step(.7,h1(floor(p.xz/5.)+id))+nc*2.5*step(.35,a.w)*band(min(q.x,q.y)-.5,.3,fp)
      +vec3(1,.5,.1)*2.*step(.75,a.z)*step(20.,min(b1.x-b0.x,b1.z-b0.z))*band(length(p.xz-(b0.xz+b1.xz)*.5)-6.,.35,fp)
      +vec3(1,.04,.04)*10.*step(max(q.x,q.y),1.6)*step(300.,b1.y)*step(.5,fract(uT*.6+a.z*7.));
  }
  if(L<7.)return base+nc*.06+vec3(1,.04,.04)*12.*step(b1.y-10.,v)*step(.4,fract(uT*.5+a.z*7.));
  float sty=floor(r.x*4.),s1=step(1.,sty),s2=step(2.,sty),s3=step(3.,sty);
  float ww=mix(mix(2.6,3.4,s1),mix(9.,1.7,s3),s2),fh=mix(3.6,7.2,s3);
  vec2 fl=mix(mix(vec2(.62,.5),vec2(.72,.62),s1),mix(vec2(.97,.45),vec2(.5,.9),s3),s2);
  ww=L/max(1.,floor(L/ww+.5));
  vec2 g=vec2((u-ul)/ww,v/fh),wi=floor(g),wf=g-wi-.5;
  float hw=h1(wi+id*7.3+ax*3.1+n.x+n.z*2.),hf=h1(vec2(wi.y,id.x*3.1+id.y*1.7)),lf=(.1+.5*r.y)*(.3+1.4*hf);
  float lit=mix(mix(step(hw,lf)*(.3+.7*fract(hw*57.)),lf*.65,smoothstep(.35,1.1,fu/ww)),(.1+.5*r.y)*.65,smoothstep(.35,1.1,fv/fh));
  if(a.x>750.)lit=mix(lit,1.,.6*step(a.x-30.,v));
  float dv=mix(.5+.7*h1(floor(vec2(u-ul,v)/vec2(1.2,1.7))+id*3.3+ax),.85,smoothstep(.3,.9,ff));
  base+=vec3(.014,.016,.024)*(band((abs(wf.y)-.5)*fh,.25,fv)+band((abs(wf.x)-.5)*ww,.12,fu));
  vec3 c=base+nc*.03*exp(-v/40.)+dv*mix(mix(vec3(1,.62,.3),vec3(.5,.76,1),step(.5,r.z)),nc,.4*step(.7,fract(hw*13.)))*lit*1.7*(.6+.8*smoothstep(-.5,.5,wf.y/fl.y))*band(wf.x*ww,.5*ww*fl.x,fu)*band(wf.y*fh,.5*fh*fl.y,fv);
  // billboard: lettering (vd=0) or LED video wall (vd=1)
  vec3 rf=h3(id*2.3+n.xz*5.+b0.y*.01+9.);
  float vd=step(.6,rf.z),pw=min(L*.8,mix(40.,24.,vd)),ph=pw*mix(.16,.62,vd);
  vec2 s=vec2((ut-(L-pw)*.5)/pw,(v-mix(b0.y+14.,b1.y-ph-5.,rf.y))/ph);
  if(rf.x<.45&&b1.y-b0.y>ph+30.&&abs(s.x-.5)<.5&&abs(s.y-.5)<.5){
    vec3 pc=pal(rf.y*9.+.2);float pt;
    if(vd<.5)pt=.05+5.*textureLod(uA,vec2(.02+.96*s.x,(floor(rf.z/.6*16.)+.95-.9*s.y)/32.),clamp(log2(ff/pw*512.),0.,6.)).r;
    else{
      vec2 q=(floor(s*vec2(64,40))+.5)/40.;float k=floor(rf.y*3.);
      if(k<1.)pt=.5+.5*sin(length(q-vec2(.8,.5))*28.-uT*4.);
      else if(k<2.)pt=step(q.y,.5+.4*sin(floor(q.x*10.)*1.7+uT*2.5));
      else pt=textureLod(uA,vec2((floor(rf.x*17.)+.06+.88*(q.x-.3))/8.,(16.+floor(rf.y*48.)-32.+.94-.88*q.y)/32.),0.).r*step(abs(q.x-.8),.5)*(.6+.4*sin(uT*3.));
      pc=mix(pc,pal(rf.y*9.+.6),q.y);pt*=2.2;
    }
    c=base+pc*(pt+2.*band(min(min(s.x,1.-s.x)*pw,min(s.y,1.-s.y)*ph)-.2,.12,ff));
  }
  // street level: lit shop windows with a lettered fascia above
  if(b0.y<1.&&v<7.5){
    float sg=floor(ut/10.),su=ut/10.-sg,tv=(v-5.)/1.4;vec3 hs=h3(vec2(sg,id.x*5.+id.y*3.+n.x*2.+n.z));
    c=base+step(.2,hs.x)*(mix(vec3(1,.8,.5),pal(hs.y*5.),.5)*band(v-2.4,1.9,fv)*band((su-.5)*10.,4.5,fu)*(.5+.9*v/4.3)*dv*(1.-.7*band(fract(ut/2.5)*2.5-1.25,.07,fu))
      +pal(hs.z*7.+.3)*4.5*textureLod(uA,vec2(su,(floor(hs.z*16.)+.95-.9*tv)/32.),clamp(log2(ff*51.2),0.,6.)).r*step(abs(tv-.5),.5));
  }
  c+=nc*3.5*step(.5,a.w)*band(min(u-ul,uh-u)-.3,.25,fu)+nc*3.*step(.45,a.z)*band(b1.y-v-.5,.35,fv);
  if(a.x>750.)c+=nc*3.*band(mod(v,90.)-45.,.7,fv);
  return c;}
float cd(vec3 p,float l){
  return clamp((CB+(CT-CB)*(.25+.6*nz(vec3(p.xz/1900.,.37),l))+(nz(p/300.,l+2.)-.5)*110.+(nz(p/85.,l+3.8)-.5)*34.-p.y)/30.,0.,1.)*clamp((p.y-CB-30.*nz(vec3(p.xz/400.,.8),l))/50.,0.,1.);}
// cloud deck: T = transmittance over the whole ray, Tk = up to distance dk
void cloud(vec3 ro,vec3 rd,float tm,float dk,float dth,inout float T,inout float Tk,inout vec3 cc){
  float ta=(CB-ro.y)/rd.y,tb=(CT-ro.y)/rd.y;
  if(ta>tb){float s=ta;ta=tb;tb=s;}
  ta=max(ta,0.);tb=min(tb,min(tm,2.5e4));
  if(ta>=tb||ta>mix(8e3,3e4,step(CB,ro.y)))return;
  vec3 pe=ro+rd*ta,cg=mix(vec3(.9,.1,.55),vec3(.08,.5,.9),nz(vec3(pe.xz/2900.,.2),0.))*(.15+nz(vec3(pe.xz/1100.,.7),0.))*.7;
  float t=ta+dth*max(6.,ta*.008);
  for(int i=0;i<96;i++){
    float ds=max(6.,t*.008),l=max(log2(t*PX*.067),0.);vec3 p=ro+rd*t;float d=cd(p,l);
    if(t<dk)Tk=T;
    if(d>.01){
      float h=(p.y-CB)/(CT-CB),a=1.-exp(-d*ds*.035),mo=max(dot(rd,MOON),0.);vec3 ml=normalize(MOON+vec3(0,.1,0));
      vec3 L=vec3(.5,.62,.95)*.5*exp(-cd(p+ml*45.,l)*2.5-cd(p+ml*170.,l)*2.)*(.6+1.2*pow(mo,6.))+vec3(.012,.02,.042)*(.4+h)+cg*exp(-(p.y-CB)/70.);
      cc+=T*a*mix(L,vec3(.028,.042,.08)+vec3(.09,.12,.19)*pow(mo,4.),1.-exp(-t/14000.));T*=1.-a;
      if(T<.02){T=0.;break;}
    }
    t+=ds;if(t>tb)break;
  }
  if(t<=dk)Tk=T;
  float f=fogT(ro,rd,ta);cc*=f;T=1.-f*(1.-T);}
vec3 sky(vec3 d){
  vec3 c=mix(vec3(.025,.045,.1),vec3(.002,.004,.012),smoothstep(-.1,.5,d.y))+vec3(.05,.07,.12)*exp(-abs(d.y)*8.)*(.4+.6*max(dot(d,MOON),0.));
  vec3 si=floor(d*70.),s=si+.2+.6*h3(si.xy+si.z*37.7),mu=normalize(cross(MOON,vec3(0,1,0)));
  c+=smoothstep(.1,.03,length(s-d*dot(s,d)))*pow(h1(si.xz+si.y*11.3),24.)*9.;
  vec2 q=vec2(dot(d,mu),dot(d,cross(mu,MOON)))/RM;float r=length(q);
  if(dot(d,MOON)>0.){
    vec3 n=vec3(q,sqrt(max(1.-r*r,0.)));
    c=mix(c,mix(vec3(1,.97,.9),vec3(.5,.52,.58),smoothstep(.42,.6,nz(n*.33+.1,0.)))*(.75+.5*nz(n*1.7+.4,0.))*1.5*smoothstep(-.1,.3,dot(n,normalize(vec3(.5,.35,.75))))*pow(n.z,.35),smoothstep(1.,.985,r));
    r=max(r-1.,0.)*RM;c+=vec3(.3,.42,.7)*(.5*exp(-r*30.)+.08*exp(-r*5.));
  }
  return c;}
// streaks on cylinders around the axis of the drops' velocity relative to the camera
float rain(vec3 rd,float tm){
  float v=length(uVr),acc=0.,L=.55+v*.012,sp=4.+L*2.;vec3 ax=uVr/v,e1=normalize(cross(ax,vec3(.31,.2,.93)));
  float ca=dot(rd,ax),sa=sqrt(max(1.-ca*ca,1e-5)),ph=atan(dot(rd,e1),dot(rd,cross(ax,e1)))/TAU+.5;
  for(int i=0;i<6;i++){
    float r=1.1*pow(2.,float(i)),n=floor(TAU*r*2.2),cp=ph*n,ci=floor(cp);
    float s=(ca/sa*r-uRp)/sp+h1(vec2(ci,float(i)))*57.,si=floor(s),hh=h1(vec2(ci+si*7.1,float(i)*3.3+si));
    acc+=band(cp-ci-.5-(hh-.5)*.7,.0033,PX/sa*n/TAU)*smoothstep(0.,.1,s-si)*smoothstep(L/sp,L/sp*.6,s-si)*step(hh,.6)*step(r/sa,tm)*smoothstep(.5,.15,r*PX/(sa*sa)/sp);
  }
  return acc*(1.2+2./(1.+v*.05));}
void main(){
  vec2 uv=(gl_FragCoord.xy*2.-uRes)/uRes.y;PX=3.2*uF/uRes.y;
  vec3 ro=uCam,rd=normalize(uCM*vec3(uv*uF,1)),rd0=rd,col=vec3(0),w=vec3(1),vc=vec3(0),vk=vec3(0),cc=vec3(0),n,b0,b1,gn;vec2 id;int m,N=140;
  float tp=0.,fr=0.,Tc=1.,Tk=1.,dth=h1(gl_FragCoord.xy+fract(uT)*91.);
  for(int k=0;k<2;k++){
    vec3 ho=vec3(0),c=vec3(0);
    float t=trace(ro,rd,N,n,m,id,b0,b1,ho),tc=carT(ro,rd);
    if(tc<t){t=tc;m=5;}
    vec3 p=ro+rd*t;
    if(m==5)c=carC(p,rd);else if(m==1)c=gnd(p,rd,t,gn,fr);else if(m>1)c=surf(p,n,rd,t,m,id,b0,b1);
    else{t=2e4;if(k==0)c=sky(rd)*(1.-uNe);}
    float T=fogT(ro,rd,t);vec3 g=trail(ro,rd,t)+head(ro,rd,t,dth);
    c=c*T+glow(rd)*(1.-T);
    if(k==0){tp=t;col=c;vc=ho;vk=g;}else col+=w*(c+ho+g);
    if(m!=1)break;
    w=vec3(fr*T);ro=p+vec3(0,.03,0);rd=reflect(rd,gn);rd.y=abs(rd.y);N=48;
  }
  vc+=traf(uCam,rd0,tp)+globe(uCam,rd0,vec3(0,190,0),tp,.25)+globe(uCam,rd0,vec3(0,150,640),tp,.05)+globe(uCam,rd0,vec3(0,250,-960),tp,.65);
  for(int i=0;i<6;i++){float fi=float(i),s;vec2 ci=vec2(mod(fi*13.,9.)-4.,fi*4.-10.);
    vec3 o=vec3(ci.x*C+40.,texelFetch(uC0,ivec2(ci)&255,0).x,ci.y*C+40.),d=normalize(vec3(sin(uT*.35+fi*2.1)*.55,1,cos(uT*.27+fi*1.3)*.55));
    float dd=seg(uCam,rd0,o,o+d*max(CB+60.-o.y,0.)/d.y,tp,s);
    vc+=vec3(.5,.75,1)*.5/(1.+dd/(9.+s*s*400.))*(1.-.6*s);}
  cloud(uCam,rd0,tp,length(uCar-uCam),dth,Tc,Tk,cc);
  col=col*Tc+cc+vc*mix(1.,Tc,step(CB,uCam.y))+vk*Tk;
  col+=rain(rd0,tp)*uRn*(glow(rd0)*2.5+col*.35+.012);
  vec2 q=gl_FragCoord.xy/uRes;q.y=1.-q.y;
  col*=1.-.85*uTi*step(30.,uT)*smoothstep(.45,.2,1.-q.y);
  col+=uTi*(texture(uB,q).r*vec3(.75,.95,1)*1.7+texture(uB,q+vec2(.0015,0)).r*vec3(.9,.05,.5)*.8+texture(uB,q-vec2(.0015,0)).r*vec3(0,.5,.9)*.8);
  if(any(isnan(col))||any(isinf(col)))col=vec3(0);
  O=vec4(clamp(col,0.,60.),1);}
#elif SCENE==2
uniform float uK,uM;
void main(){vec2 uv=gl_FragCoord.xy/uRes,d=uK/vec2(textureSize(uA,0));
  O=(texture(uA,uv+d)+texture(uA,uv-d)+texture(uA,uv+d*vec2(1,-1))+texture(uA,uv+d*vec2(-1,1)))*.25+texture(uB,uv)*uM;}
#else
uniform float uK;
void main(){vec2 uv=gl_FragCoord.xy/uRes,d=uv-.5;
  vec3 c=vec3(texture(uA,uv-d*.002).r,texture(uA,uv).g,texture(uA,uv+d*.002).b)+texture(uB,uv).rgb*.04;
  c*=.9*uK*(1.-.9*dot(d,d));
  c=pow(clamp(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0.,1.),vec3(.45));
  O=vec4(mix(c,c*c*(3.-2.*c),.3)+(fract(sin(dot(gl_FragCoord.xy+uT*37.,vec2(12.9898,78.233)))*43758.5453)-.5)/128.,1);}
#endif
