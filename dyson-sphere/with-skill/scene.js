import * as T from 'three'
const {sin,cos,PI,sqrt,abs,floor}=Math, tau=PI*2, V=(...a)=>new T.Vector3(...a)
const X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1), polar=(a,r=1,y=0)=>V(sin(a)*r,y,cos(a)*r)
const mix=(a,b,k)=>a+(b-a)*k, sat=x=>Math.min(1,Math.max(0,x)), smooth=x=>sat(x)**2*(3-2*sat(x))
const rng=s=>()=>((s=Math.imul(s,1664525)+1013904223>>>0)/4294967296)
const attr=(g,k,a,n)=>g.setAttribute(k,new T.Float32BufferAttribute(a,n))
function maps(){
 const r=rng(81), a=new Uint8Array(256*256*2)
 for(let i=0;i<65536;i++) a[2*i]=256*r()
 for(let i=0;i<65536;i++) a[i*2+1]=a[((i+17*256+37-256*((i%256+37)>>8))&65535)*2]
 const noise=new T.DataTexture(a,256,256,T.RGFormat)
 noise.magFilter=noise.minFilter=T.LinearFilter
 const canvas=document.createElement('canvas'), c=canvas.getContext('2d')
 canvas.width=canvas.height=1024
 function rect(x,y,w,h,R,G=0,B=0){
  c.fillStyle='rgb('+[R,G,B].map(floor)+')'
  c.fillRect(x,y,w,h)
 }
 function plate(x,y,w,h){
  if(Math.max(w,h)>52+r()*180){
   const k=Math.round(mix(.25,.75,r())*(w>h?w:h)/4)*4
   if(w>h){plate(x,y,k,h);plate(x+k,y,w-k,h)}
   else {plate(x,y,w,k);plate(x,y+k,w,h-k)}
   return
  }
  const v=75+r()*110
  rect(x+1,y+1,w-1,h-1,216)
  rect(x+2,y+2,w-2,h-2,v)
  if(r()<.5)for(let j=5;j<h-6;j+=5)rect(x+5,y+j,w-10,2,v*.53)
  else {
   rect(x+4,y+4,w-8,2,58, r()>.6?230:0)
   for(let j=6;j<w-7;j+=8)rect(x+j,y+h-8,5,3,30,0,r()>.6?255:0)
   if(w>36&&h>30)rect(x+10,y+10,w/3,h/3,v*.64,74)
  }
 }
 plate(0,0,1024,1024)
 const panel=new T.CanvasTexture(canvas)
 panel.anisotropy=8
 for(const m of [panel,noise]){m.wrapS=m.wrapT=T.RepeatWrapping;m.needsUpdate=true}
 return {noise,panel}
}
const header=`
uniform float t,charge,flash;
uniform sampler2D noise,panel;
varying vec3 p;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float n(vec3 x){
 vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 vec2 ab=textureLod(noise,(i.xy+vec2(37,17)*i.z+f.xy+.5)/256.,0.).rg;
 return mix(ab.x,ab.y,f.z);
}
float fb(vec3 x){
 float a=.52,s=0.;
 for(int i=0;i<6;i++){s+=a*n(x); x=x.yzx*2.06+3.1; a*=.5;}
 return s;
}
vec3 light(float k){
 return k< -2.5?vec3(4.,.93,.087):k< -1.5?vec3(.47,3.44,6.8):vec3(1.47,.33,.035);
}`
const world=`void main(){
 p=(modelMatrix*vec4(position,1)).xyz;
 gl_Position=projectionMatrix*viewMatrix*vec4(p,1);
}`
const cosmos=`
void main(){
 vec3 d=normalize(p-cameraPosition),s=normalize(-cameraPosition);
 float r=length(cameraPosition), b=length(cross(d,s))*r*.01;
 vec3 g=vec3(d.x,d.y-.48*d.x+.11*d.z,d.z);
 float a=fb(g*4.2+9.),l=abs(g.y+.26*(a-.5));
 float v=fb(24.*g+4.*a),f=fb(g*93.+v*2.);
 float clouds=exp(-5.*l)*(.4+1.8*a)*(.24+v)*(.45+f);
 float dust=smoothstep(.28,.69,fb(g*16.+3.*v))*exp(-10.*l);
 vec3 col=vec3(.0012,.002,.006)+vec3(.004,.011,.027)*a;
 col+=mix(vec3(.018,.061,.157),vec3(.27,.157,.094),smoothstep(.35,.86,v+.18*a))*pow(clouds,2.65)*(1.-dust*.97);
 vec3 bg=col;
 if(dot(d,s)>0.){
  float h=max(0.,b-1.),u=r*.01*dot(d,s);
  float fade=smoothstep(.0,.49,dot(d,s));
  vec3 m=normalize(cameraPosition*.01+d*max(.32,u));
  float w=fb(11.*m-.06*t),q=fb(m*60.+4.*w-t*.13);
  float rays=pow(max(0.,q+.3*w),3.);
  col+=vec3(1.,.19,.027)*(.14*exp(-h*5.)+.31*exp(-h*2.35)*rays);
  col+=vec3(1.,.071,.009)*exp(-h*(16.-9.*w))*(rays+.04)*1.53;
  col+=vec3(3.4,.97,.13)*exp(-h*108.)*(.13+q)+vec3(1.4,.38,.04)*exp(-h*32.)*smoothstep(.62,.85,w*.4+q)*rays;
  float fil=fb(201.*m+q*3.+h*5.+t*.18);
  col+=vec3(2.5,.31,.018)*smoothstep(.54,.85,q*.51+fil*.66)*exp(-h*27.);
  col=mix(bg,col,fade);
 }
 gl_FragColor=vec4(col,1);
}`
const sun=`
void main(){
 vec3 d=normalize(p),v=normalize(cameraPosition-p);
 float mu=max(.0,dot(v,d)),z=.11*t;
 vec3 x=d*7.;
 float a=fb(x+vec3(z,0,-z)*.28),b=fb(x*2.4+3.5*a+z*.45);
 vec3 warp=vec3(a,b,fb(x*3.1-4.*a-z));
 vec3 h=d*71.+warp*6.4;
 float f=fb(h+z),e=fb(h*2.6+vec3(f,b,a)*3.4-z*1.28);
 float detail=fb(d*710.+vec3(f,e,b)*9.+z*3.);
 float gran=mix(n(d*3550.+z*2.+detail*5.),.5,smoothstep(.0002,.0015,length(fwidth(d))));
 float hot=.36*a+.24*b+.25*f+.23*e+.19*detail+.057*gran-.17;
 float vein=pow(sat(1.-abs(f+.28*e-.66)*6.),3.)*(.17+detail)*smoothstep(.4,.7,b);
 float plage=smoothstep(.47,.89,a*.46+b*.68);
 float bright=exp2((hot-.493)*12.6)*(1.+1.6*vein+plage*.8);
 vec3 col=vec3(1.92,.351,.039)*bright*vec3(1.,.59+.34*bright,.3+.54*bright);
 col+=vec3(1.,.43,.082)*(vein*2.+pow(plage,5.)*2.1);
 col=col*(.62+.45*sqrt(mu))+vec3(2.8,1.21,.29)*pow(1.-mu,9.);
 gl_FragColor=vec4(min(col,vec3(20)),1);
}`
const metalV=`
attribute float kind;
varying float k;
varying vec3 N;
varying vec2 st;
void main(){
 mat4 m=modelMatrix;
 #ifdef USE_INSTANCING
 m*=instanceMatrix;
 #endif
 p=(m*vec4(position,1)).xyz; N=mat3(m)*normal;
 st=uv;k=kind;gl_Position=projectionMatrix*viewMatrix*vec4(p,1);
}`
const metalF=`
varying float k;
varying vec3 N;
varying vec2 st;
void main(){
 vec3 v=normalize(cameraPosition-p),m=normalize(N),l=-normalize(p);
 vec3 R=reflect(-v,m);
 float dist=length(p-cameraPosition),dl=dot(m,l),fr=pow(1.-sat(dot(m,v)),3.);
 vec3 pat=texture(panel,st*.18).rgb;
 float cell=texture(panel,st*1.39).r;
 float grain=.31+.94*pat.x+.43*cell;
 vec3 base=vec3(.126,.16,.21);
 if(k>.5)base=vec3(.012,.019,.028);
 if(k>1.5)base=vec3(.53,.266,.079);
 if(k>2.5)base=vec3(.48,.51,.53);
 if(k>3.5){
  vec2 u=st*vec2(1.84,3.67),fw=fwidth(u);
  vec2 grid=smoothstep(vec2(0),.024+fw,abs(fract(u)-.5));
  float mask=mix(.94,grid.x*grid.y,1.-sat(fw.y));
  base=mix(vec3(.14,.112,.074),vec3(.004,.012,.028),mask);
  grain=.72+pat.x*.49;
 }
 float spec=dot(R,l),rim=sat(.16+dl);
 float extent=sqrt(max(.01,1.-10000./dot(p,p)));
 vec3 fire=vec3(1.,.334,.067),sky=vec3(.24,.55,1.);
 float refl=smoothstep(extent-.1,extent+.08,spec);
 float cool=pow(sat(dot(R,normalize(vec3(-.6,.8,.38)))),14.);
 vec3 col=base*grain*(sky*(.217+.19*m.y)+fire*3.9*rim);
 col+=grain*(.09+fr*.71)*sky*(.074+cool*2.5+.16*abs(m.x));
 col+=(k>1.5&&k<2.5?vec3(1.,.55,.14):fire)*grain*(.091+.52*fr)*refl*(.7+1.2*pow(sat(spec),12.));
 col+=pat.z*vec3(.65,1.,1.3)*(k>3.5?.02:.74)+pat.y*fire*.22;
 if(k<-.5)col=light(k)*(.85+.15*sin(p.y*1.4+p.x*.6-t*4.));
 float haze=(1.-exp(-.004*dist))*pow(sat(dot(v,normalize(cameraPosition))),5.);
 gl_FragColor=vec4(col+fire*.078*haze,1);
}`
// Local rigid parts are batched once, then instanced around each orbit.
const cube=new T.BoxGeometry(),hex=new T.CylinderGeometry(1,1,1,6)
const rot=(a=0,x=0,z=0)=>new T.Quaternion().setFromEuler(new T.Euler(x,a,z,'YXZ'))
const pose=(p,q,s=1)=>new T.Matrix4().compose(p,q,V(s,s,s))
function parts(){
 const pos=[],norm=[],uv=[],id=[],idx=[]
 function box(p,w,h,d,k=0,q=rot(),g=cube){
  let {position:P,normal:N,uv:U}=g.attributes,first=id.length
  for(let i=0;i<P.count;i++){
   let a=V().fromBufferAttribute(P,i).multiply(V(w,h,d)),m=V().fromBufferAttribute(N,i)
   if(g===hex)uv.push(a.x,a.z)
   else uv.push(U.getX(i)*(abs(m.x)>.5?d:w),U.getY(i)*(abs(m.y)>.5?d:h))
   pos.push(...a.applyQuaternion(q).add(p).toArray());norm.push(...m.applyQuaternion(q).toArray());id.push(k)
  }
  for(let i of g.index.array)idx.push(first+i)
 }
 function bar(a,b,w,k=0,h=w){
  box(a.clone().lerp(b,.5),w,h,a.distanceTo(b),k,new T.Quaternion().setFromUnitVectors(Z,b.clone().sub(a).normalize()))
 }
 function geo(){
  const g=new T.BufferGeometry()
  for(const [name,a,n] of [['position',pos,3],['normal',norm,3],['uv',uv,2],['kind',id,1]])attr(g,name,a,n)
  g.setIndex(idx);return g
 }
 return {box,bar,geo}
}
function sail(){
 const {box,bar,geo}=parts()
 for(let [w,y,h,k] of [[5.35,0,.3,1],[5.32,.14,.14,2],[5.19,.23,.12,0],[5.1,.29,.045,4],[5.12,-.18,.09,4],[1.06,.33,.18,1],[.79,.46,.16,2],[.69,.56,.12,1],[.38,.64,.08,-2]])
  box(V(0,y,0),w,h,w,k,rot(),hex)
 for(let j=0;j<6;j++){
  let a=j*tau/6,b=a+PI/6
  const B=(r,y,w,h,d,k)=>box(polar(a,r,y),w,h,d,k,rot(a))
  B(3,-.27,.18,.12,4.5,0);B(3,-.34,.042,.041,3.81,2);B(4.56,-.42,.9,.41,.59,1)
  B(3,.33,.105,.082,4.5,0);B(3,.38,.024,.024,4.2,2)
  B(5.09,.1,.45,.67,.66,0);B(5.15,.45,.26,.051,.34,2);B(5.39,.1,.18,.15,.14,-2)
  for(let [r,y,w,h,d,k] of [[4.68,0,4.9,.47,.18,0],[4.8,.08,4.7,.12,.055,-1],[4.5,.326,3.9,.026,.034,2],[4.72,.3,1.3,.21,.36,1],[4.72,.43,.87,.07,.14,-3]])
   box(polar(b,r,y),w,h,d,k,rot(b))
  for(let i=1;i<=3;i++)bar(polar(a,i*1.28,.325),polar(a+PI/3,i*1.28,.325),.028,2)
 }
 return geo()
}
function segment(r,w,d,n,style){
 const {box,bar,geo}=parts(),da=tau/n
 const P=(u,y,z)=>polar(da*u,r+z*d,y*w)
 const B=(u,y,z,a,b,c,k)=>box(P(u,y,z),a*da*(r+z*d),b*w,c*d,k,rot(da*u))
 if(style===0){
  B(0,0,0,1,.42,.45,1);B(0,0,.23,.91,.88,.11,0);B(0,0,.31,.85,.82,.05,4)
  B(0,-.49,.12,1,.07,.12,-1);B(.38,.02,.35,.043,1,.14,2)
  B(-.4,.39,.39,.078,.08,.09,-2)
 }else{
  const gate=style===2
  B(0,0,.43,.91,.92,.13,1);B(0,0,.51,.854,.85,.043,4)
  B(.47,0,0,.055,1,1,0);B(.47,0,-.52,.085,1.1,.066,2)
  B(0,0,-.41,.78,.41,.14,0);B(0,0,-.51,.68,.33,.08,1)
  B(0,0,-.56,.43,.044,.022,gate?-2:-3)
  for(let s of [-1,1]){
   for(let j of [-1,1])B(0,s*.5,j*.39,1,.084,.136,0)
   B(0,s*.56,.39,1,.04,.049,2)
   B(0,s*.557,-.39,1,.04,.051,gate?2:-1)
   B(-.32,s*.5,0,.118,.26,.94,1);B(-.32,s*.64,0,.1,.033,.63,3)
   B(-.32,s*.65,.26,.078,.04,.1,-3)
   B(.43,s*.42,.56,.043,.51,.07,2)
   for(let j=0;j<3;j++){
    let u=j/3-.5,z=j%2?.37:-.37
    bar(P(u,s*.5,z),P(u+1/3,s*.5,-z),d*.061)
   }
   if(gate){
    B(.16,.36*s,-.52,.25,.147,.25,0);B(.18,.36*s,-.655,.14,.12,.03,-1)
    B(0,s*.77,.081,1,.043,.12,2);B(0,s*.77,0,.41,.031,.028,-2)
    B(.43,s*.59,-.09,.067,.49,.83,0)
   }
  }
 }
 return geo()
}
function spire(){
 const {box,bar,geo}=parts(),r=rng(391)
 for(let s of [-1,1]){
  for(let j=0;j<12;j++){
   let a=tau*j/12,h=(j%3===0?34:22)+r()*7,rad=4+r()*1.4
   const B=(y,x,w,b,d,k)=>box(polar(a,x,s*y),w,b,d,k,rot(a))
   B(h*.5,rad,2.31,h,2.1,1);B(h*.56,rad+.7,1.8,h*.8,1.6,0)
   B(h*.56,rad+1.53,.32,h*.78,.13,2);B(h*.57,rad+1.61,.093,h*.72,.1,-1)
   B(h,rad,1.19,2.4,1.2,2);B(h+2,rad,.24,2.56,.24,-2)
   B(8,rad+2.1,2.11,6.2,2.66,1);B(8,rad+3.5,1.34,4.23,.21,3)
   for(let i=0;i<10;i++)B(h*(.05+i*.088),rad+1.53,.6+r(),r()*2,.7*r(),i%3?0:2)
   bar(polar(a,rad,s*h),V(0,s*(h+7),0),.31,0)
  }
  for(let [y,w,h,k] of [[0,9,5,0],[3,9.3,.42,-3],[4,8,.97,2],[12,8.1,.52,2],[13,7.7,1,1],[14,8,.25,-2],[21,7.2,.41,2],[19,4,38,0],[39,2.2,8,2],[44,1.17,10,0],[50,.42,8,-2]])
   box(V(0,y*s,0),w,h,w,k,rot(),hex)
 }
 return geo()
}
const tubeV=`
attribute vec3 ctl;
attribute vec3 power;
varying vec3 energy;
void main(){
 p=position;
 float a=ctl.x,b=ctl.y;
 vec3 f=normalize(p);
 float phase=ctl.z+t*.84+a*11.;
 if(b>0.){
  p+=b*sin(3.14159*a)*(vec3(sin(phase),cos(phase*1.3),sin(phase*.79))+.26*vec3(sin(phase*4.),cos(phase*4.3),sin(phase*4.7)));
  energy=power*(.49+.46*sin(phase-a*19.))*(.71+.28*cos(6.*phase));
  energy*=smoothstep(.45,5.5,length(p-cameraPosition));
 }else if(b<0.){
  float burst=exp(-sq((t-9.4-1.06*a)*8.));
  energy=power*((.17+.75*charge+flash)*(.77+.23*sin(a*59.-t*27.)+2.*pow(max(0.,cos(a*16.-t*8.)),26.))+4.*burst);
 }else{
  p+=f*.081*sin(phase*3.+4.*t);
  energy=power*(.71+.29*cos(phase*4.-t*7.));
 }
 gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1);
}`
const tubeF=`varying vec3 energy;
void main(){
 float gas=.48+n(p*2.+t*.64)*.91+n(p*7.-t)*.32;
 gl_FragColor=vec4(energy*gas,1);
}`
function fibers(){
 const xyz=[],ctl=[],pow=[],idx=[]
 function thread(path,n,width,col,amp,phase){
  let first=xyz.length/3
  for(let j=0;j<=n;j++){
   const a=j/n,d=path(a),v=path(a+.001).sub(d).normalize(),e=v.clone().cross(abs(v.y)>.94?Z:Y).normalize(),h=v.clone().cross(e)
   for(let k=0;k<4;k++){
    let u=k*PI/2,l=first+j*4+k,m=first+j*4+(k+1)%4
    xyz.push(...d.clone().addScaledVector(e,width*cos(u)).addScaledVector(h,width*sin(u)).toArray())
    ctl.push(a,amp,phase);pow.push(...col)
    if(j)idx.push(l-4,l,m,m,m-4,l-4)
   }
  }
 }
 function geo(){
  const g=new T.BufferGeometry()
  attr(g,'position',xyz,3);attr(g,'ctl',ctl,3);attr(g,'power',pow,3);g.setIndex(idx)
  return g
 }
 return {thread,geo}
}
function prominences(){
 const {thread,geo}=fibers(),r=rng(90)
 function loop(a,y,angle,size,count){
  let u=polar(a,cos(y),sin(y)),v=polar(a+PI/2).applyAxisAngle(u,angle),h=u.clone().cross(v)
  for(let j=0;j<count;j++){
   const p=r()*tau,rad=r()**1.7,tw=6+r()*6,m=.5+r()*.73
   const path=x=>{
    let w=sin(x*PI),s=x*tw+p
    return u.clone().multiplyScalar(97+size*w*(m+rad*.18*sin(s)))
     .addScaledVector(v,size*(.63*cos(PI*x)*(.74+.54*w)+rad*.18*cos(s)))
     .addScaledVector(h,size*(rad*.29*sin(s)+w*.19+.07*cos(s*1.7)))
   }
   const c=(.24+r()*.94)*(1.23-rad)
   thread(path,68,size*(.0015+r()**4*.005),[c,c*(.021+r()*.19),.012*c],size*(.018+.04*rad),p)
  }
 }
 loop(.008,.038,1.18,21,168);loop(.35,-.08,2.07,19,84)
 loop(.79,.05,1.5,29,155);loop(-.84,-.39,.87,14,70)
 for(let i=0;i<54;i++)loop(i*2.4,Math.asin(r()*2-1),tau*r(),6+16*r(),17)
 return geo()
}
const dustV=`
attribute vec4 colorSize;
varying vec3 glow;
uniform float pixels;
void main(){
 vec4 q=modelViewMatrix*vec4(position,1);
 float size=colorSize.w;
 if(size<0.){
  q.xyz+=.32*vec3(sin(t+position.y),cos(1.3*t+position.x),t);
  size=-size*67./length(q.xyz);
 }
 glow=colorSize.rgb*min(1.,size);
 gl_PointSize=clamp(size*pixels,1.,pixels*14.);
 gl_Position=projectionMatrix*q;
}`
const dustF=`
varying vec3 glow;
void main(){
 vec2 d=gl_PointCoord-.5;
 gl_FragColor=vec4(glow*exp(-dot(d,d)*16.),1);
}`
function motes(stars){
 const r=rng(stars?811:546),a=[],c=[],g=new T.BufferGeometry()
 for(let i=0;i<(stars?46500:9000);i++){
  const h=r()*2-1,l=sqrt(1-h*h),b=r()**7
  let p
  if(stars){
   p=polar(tau*r(),l,h)
   if(i>21000)p.y=p.x*.48-.11*p.z+h*.19
   p.normalize().multiplyScalar(1400)
   const k=.14+b*.97,q=r()
   c.push(k*(.52+q),k*(.77+q*.2),k*(1.4-q*.76),.86+b*1.8+r()**180*6)
  }else{
   p=V(r()*162-81,r()*62-31,100+r()*48)
   c.push(1.7+1.8*b,.42+1.1*b,.05+.36*b,-.28-b*1.31)
  }
  a.push(...p.toArray())
 }
 attr(g,'position',a,3);attr(g,'colorSize',c,4)
 return g
}
const screenV=`varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0,1);}`
const blur=`
uniform sampler2D src;
uniform vec2 stepUV;
varying vec2 u;
void main(){
 vec3 s=vec3(0);
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
 s+=texture2D(src,u+stepUV*vec2(i,j)).rgb*(i==0?.5:.25)*(j==0?.5:.25);
 gl_FragColor=vec4(s,1);
}`
const finish=`
uniform sampler2D src,b0,b1,b2,b3,b4,b5;
uniform vec2 beacon;
uniform float t,intensity;
varying vec2 u;
vec3 curve(vec3 x){
 return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);
}
void main(){
 vec2 l=u-.5;
 vec2 ch=l*.0013*dot(l,l);
 vec3 c=vec3(texture2D(src,u+ch).r,texture2D(src,u).g,texture2D(src,u-ch).b);
 vec3 b=texture2D(b0,u).rgb*.12+texture2D(b1,u).rgb*.1+texture2D(b2,u).rgb*.085+
 texture2D(b3,u).rgb*.09+texture2D(b4,u).rgb*.11+texture2D(b5,u).rgb*.16;
 vec3 streak=vec3(0.);
 for(int i=-7;i<=7;i++){
  float a=float(i);
  streak+=max(vec3(0),texture2D(b2,u+vec2(a*.009,0)).rgb-1.7)*exp(-abs(a)*.36);
 }
 c=c*.86+b*.41+streak*.019;
 vec2 z=(u-beacon)*vec2(1.778,1);
 float g=length(z);
 c+=vec3(1.,.56,.13)*intensity*(.00072/(g*g+.00027)+2.2*exp(-abs(z.y)*640.-abs(z.x)*5.));
 c*=.79*(1.-dot(l,l)*.96);
 vec3 film=curve(max(c-.0035,vec3(0.)));
 float grain=fract(52.982*fract(dot(gl_FragCoord.xy+floor(t*60.),vec2(.06711056,.00583715))))-.5;
 gl_FragColor=vec4(pow(film,vec3(.4545))+grain*.019,1);
}`
window.initFilm=async(W,H)=>{
 const renderer=new T.WebGLRenderer({antialias:false,powerPreference:'high-performance'})
 renderer.setSize(W,H)
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(60,W/H,.075,2000)
 const U=a=>Object.fromEntries(Object.entries(a).map(([k,value])=>[k,{value}]))
 const un=U({...maps(),t:0,charge:0,flash:0,pixels:H/1080})
 const shader=(v,f,options={})=>new T.ShaderMaterial({uniforms:un,vertexShader:header+v,fragmentShader:header+f,...options})
 const steel=shader(metalV,metalF),add={transparent:true,depthWrite:false,blending:T.AdditiveBlending}
 const fire=shader(tubeV,tubeF,{...add,side:T.DoubleSide,forceSinglePass:true}),points=shader(dustV,dustF,add)
 function put(parent,obj){parent.add(obj);return obj}
 const group=parent=>put(parent,new T.Group()),mesh=(p,g,m=steel)=>put(p,new T.Mesh(g,m))
 function copies(p,g,matrices){
  const obj=put(p,new T.InstancedMesh(g,steel,matrices.length))
  matrices.forEach((m,i)=>obj.setMatrixAt(i,m))
  return obj
 }
 const shell=mesh(scene,new T.SphereGeometry(1700,48,32),shader(world,cosmos,{side:T.BackSide,depthWrite:false}))
 shell.renderOrder=-5
 const stars=put(scene,new T.Points(motes(true),points))
 mesh(scene,new T.SphereGeometry(100,256,160),shader(world,sun))
 mesh(scene,prominences(),fire)
 const dust=put(scene,new T.Points(motes(false),points))
 const field=group(scene),orbit=group(scene),tunnel=group(scene),moving=[]
 const panels=sail(),mat=[],r=rng(121)
 for(let s of [-1,1])for(let j=0;j<5;j++)for(let i=-9;i<10;i++){
  const high=j>2,a=.101*(i+.48*(j%2)),y=s*((high?10+(j-3)*9:7.6+j*9.3)+r()*.83)
  const q=rot(a,PI/2+s*(high?-.91:.55+.2*cos(a*12))+(r()-.5)*.15)
  mat.push(pose(polar(a,(high?116.1:106.7)+r()*1.37,y),q,.96))
 }
 copies(field,panels,mat)
 function ring(root,r,w,d,n,style,y,speed,phase=0){
  const mats=Array.from({length:n},(_,i)=>pose(V(),rot(tau*i/n)))
  let o=copies(root,segment(r,w,d,n,style),mats)
  o.position.y=y;moving.push([o,speed,phase])
  return o
 }
 function plane(x,z,y=0){
  let a=group(orbit)
  a.rotation.set(x,y,z,'YXZ');return a
 }
 ring(orbit,148,8,3.2,162,1,0,.011)
 for(let s of [-1,1]){
  ring(orbit,154,1.2,1,209,0,s*4.6,-.024)
  for(let i=1;i<=5;i++){
   let y=s*(12*i+4),a=sqrt(131**2-y*y)
   ring(orbit,a,2.7+(i%2)*1.4,1.16,158,0,y,s*.014*(i%2?1:-1))
   ring(orbit,a+2,.51,.73,201,0,y+s*2.78,s*.031)
  }
  let p=plane(1.32,0,s*.65)
  ring(p,171,5.3,2.41,188,1,0,s*.023)
  ring(p,175,1.14,.94,256,0,s*4.8,-.033)
 }
 const outside=plane(.18,-.38)
 ring(outside,190,3.18,2.5,187,1,0,-.014)
 ring(outside,196,1.08,.99,292,0,0,.02)
 const satellites=[]
 for(let i=0;i<11;i++){
  let p=plane(.05+i*.035,.34)
  ring(p,138+i*.81,.38,.38,137,0,0,.03)
  for(let j=0;j<83;j++){
   let a=tau*j/83,b=rot(a,1.94)
   satellites.push(pose(polar(a,124+sin(i)*.97,(i-5)*8.8),b,.66))
  }
 }
 const swarm=copies(orbit,panels,satellites)
 moving.push([swarm,-.016,0])
 const tower=mesh(orbit,spire())
 tower.position.z=148
 const rays=fibers(),nodes=[]
 for(let s of [-1,1])for(let j of [-1,1])for(let i=0;i<3;i++){
  let from=polar(s*(.51+i*.248),sqrt(131**2-(28+12*i)**2),j*(28+12*i))
  nodes.push(pose(from,rot(s*(.51+i*.248),PI/2),.74))
  let to=V(s*5.8,j*4,153)
  for(const [width,power] of [[.116,[12,5.4,.55]],[.41,[.48,.109,.008]]])
   rays.thread(x=>from.clone().lerp(to,x),100,width,power,-1,0)
 }
 copies(orbit,panels,nodes)
 mesh(orbit,rays.geo(),fire)
 const ribs=parts(),electric=fibers()
 for(let i=0;i<10;i++){
  const x=[-38,-34,-23,-15,-3,1,11,22,32,40][i],g=group(tunnel)
  g.rotation.z=-PI/2;g.position.set(x,0,124)
  const spin=(i%2?-1:1)*(.16+.018*i)
  ring(g,13,i%3?1.57:2.23,i%3?1.5:2.13,i%3?40:59,2,0,spin,i*1.6)
  ring(g,14.8,.73,.72,72,0,-1.42,-spin)
  ring(g,14.8,.73,.72,72,0,1.42,-spin)
  if(i%3!==1)for(let j=0;j<5;j++){
   let a=tau*j/5+i*.9
   electric.thread(u=>V(x+.31*sin(u*28+a),11.06*sin(a+u*.9),124+11.06*cos(a+u*.9)),90,.052,[1.1,3.1,9.3],.29,a)
  }
 }
 const rail=(x,a,r)=>V(x,r*sin(a),124+r*cos(a))
 for(let j=0;j<9;j++){
  const a=tau*j/9
  for(let [rad,w,k] of [[15.8,.47,1],[15.23,.15,2],[15.12,.05,-1],[17.2,.28,0]])
   ribs.bar(rail(-41,a,rad),rail(42,a,rad),w,k)
  for(let i=-9;i<9;i++){
   let h=i%2?15.8:17.2
   if(i%3===0)ribs.bar(rail(i*4.5,a,16.1),rail((i+3)*4.5,a+tau/9,16.1),.19,0)
   if(i%4===0)ribs.box(rail(i*4.5,a,16.4),1.7,1.2,1.21,1,rot(0,-a))
   ribs.bar(rail(i*4.5,a,h),rail((i+1)*4.5,a,33-h),.15,0)
  }
 }
 mesh(tunnel,ribs.geo());mesh(tunnel,electric.geo(),fire)
 const SHOTS=[
  [0,field,u=>{
   const a=-.56+.51*u+.105*u**5,h=110+1.45*cos(6*u)+4*u**7
   const pos=polar(a,h,1.82*sin(7.9*u))
   return [pos,pos.clone().add(polar(a+PI/2+.35-.19*sin(5*u)+.15*u,.99,-.08*cos(8*u))),polar(a),.19*sin(u*8-1),68-7*u]
  }],
  [6,orbit,u=>{
   const e=smooth(u),a=-.457+1.04*u,r=137+191*(u*u*(2-u))
   return [polar(a,r,9+119*u**1.41),V(-3+3*u,4,148-112*e),Y,.16-.31*e,62-11*e]
  }],
  [12,tunnel,u=>{
   const x=-61+106*u+3*u**5,tilt=smooth((u-.67)/.33)
   return [V(x,4.7*cos(8*u),124-7.45*sin(u*7.44+.48)),V(x+24-15*tilt,2.7*sin(u*6),118-4.1*sin(6.3*u+.7)-28*tilt),Y,-.47+1.06*sin(5.5*u),75-14*u]
  }],
  [18,orbit,u=>{
   const e=1-(1-u)**2.25
   return [polar(.47-1.13*(1.33*u-.33*u*u),206+296*e,-56-103*e),V(0,0,75*(1-e)),Y,.23-.56*e,57-10*e]
  }]
 ]
 const rt=(w,h,samples=0)=>new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,depthBuffer:!!samples,samples})
 const frame=rt(W,H,4),post=new T.Scene(),cam=new T.Camera()
 const pass=(fs,uniforms)=>new T.ShaderMaterial({vertexShader:screenV,fragmentShader:fs,uniforms,depthTest:false,depthWrite:false})
 const filter=pass(blur,U({src:null,stepUV:new T.Vector2()})),quad=mesh(post,new T.PlaneGeometry(2,2),filter)
 quad.frustumCulled=false
 const glows=[],final=pass(finish,U({src:frame.texture,t:0,intensity:0,beacon:new T.Vector2()}))
 for(let j=0;j<6;j++){
  let b=rt(Math.ceil(W/2**(j+1)),Math.ceil(H/2**(j+1)))
  glows.push(b);final.uniforms['b'+j]={value:b.texture}
 }
 function draw(t){
  const [start,set,view]=SHOTS.findLast(([a])=>t>=a),u=(t-start)/6
  for(let g of [orbit,field,tunnel])g.visible=g===set
  dust.visible=set!==orbit
  const [eye,target,up,roll,fov]=view(u)
  camera.position.copy(eye);camera.up.copy(up);camera.lookAt(target);camera.rotateZ(roll)
  camera.fov=fov;camera.updateProjectionMatrix();camera.updateMatrixWorld()
  for(let g of [shell,stars])g.position.copy(eye)
  for(let [m,w,b] of moving){
   m.rotation.y=b+t*w
   if(m.parent===orbit&&m!==swarm){
    m.userData.y??=m.position.y
    const y=m.userData.y,e=smooth((t-6.32-abs(y)*.028)/2.26)
    m.position.y=y*(.55+.45*e)
   }
  }
  un.t.value=t;un.charge.value=smooth((t-7.4)/2.5)
  un.flash.value=Math.exp(-(((t-10.5)/.29)**2))
  const L=V(0,0,156).project(camera),f=final.uniforms
  f.t.value=t;f.beacon.value.set(.5+.5*L.x,.5+.5*L.y)
  f.intensity.value=set===orbit?.35+un.charge.value*.55+un.flash.value*4:0
  renderer.setRenderTarget(frame);renderer.render(scene,camera)
  let prev=frame
  quad.material=filter
  for(let b of glows){
   filter.uniforms.src.value=prev.texture;filter.uniforms.stepUV.value.set(1.21/prev.width,1.21/prev.height)
   renderer.setRenderTarget(b);renderer.render(post,cam);prev=b
  }
  quad.material=final
  renderer.setRenderTarget(null);renderer.render(post,cam)
 }
 return {gl:renderer.getContext(),draw}
}
