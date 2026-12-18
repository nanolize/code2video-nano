import * as T from 'three'
window.initFilm=async (W,H)=>{
const {sin,cos,PI,pow,sqrt,abs,min,max,floor,exp,atan2,hypot}=Math,tau=2*PI,V=(...p)=>new T.Vector3(...p)
const renderer=new T.WebGLRenderer({powerPreference:'high-performance'}), scene=new T.Scene(),cam=new T.PerspectiveCamera(55,W/H,.35,2400)
renderer.setSize(W,H)
const random=s=>()=>((s=Math.imul(s,1664525)+1013904223>>>0)/4294967296)
let rand=random(131)
const r=(a=0,b=1)=>a+(b-a)*rand(), sign=[-1,1],each=(n,f)=>Array.from({length:n},(_,i)=>f(i)),loop=(n,f)=>{for(let i=0;i<n;i++)f(i)}
const U={},u=(name,value)=>U[name]={value},mat=(vertexShader,fragmentShader,opt)=>new T.ShaderMaterial({uniforms:U,vertexShader,fragmentShader,...opt})
u('time',0);u('storm',1);u('aspect',W/H);u('px',new T.Vector2(1/W,1/H));u('speed',V())
const tex=(name,t,mips=true)=>{
 t.wrapS=t.wrapT=t.wrapR=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=mips?T.LinearMipmapLinearFilter:T.LinearFilter
 t.generateMipmaps=mips;t.needsUpdate=true;u(name,t)
}
let raw=new Uint8Array(64**3*4)
loop(raw.length,i=>raw[i]=r(0,256))
tex('cloud',new T.Data3DTexture(raw,64,64,64))
const L=1024,K=10,veins=new Uint8Array(L*L*4),sites=each(K*K,()=>[r(),r(),r()])
loop(L*L,i=>{
 let x=i%L*K/L,y=floor(i/L)*K/L,a=8,b=8,c
 for(let j=floor(y)-1;j<=floor(y)+1;j++)for(let k=floor(x)-1;k<=floor(x)+1;k++){
  let [dx,dy,s]=sites[(j+K)%K*K+(k+K)%K],d=(x-k-dx)**2+(y-j-dy)**2
  if(d<a){b=a;a=d;c=s}else if(d<b)b=d
 }
 veins.set([min(255,(sqrt(b)-sqrt(a))*600),255*c,255*r(),255*sqrt(a)],i*4)
})
tex('vein',new T.DataTexture(veins,L,L))
const common=`
uniform float time,storm,aspect;
uniform vec2 px;
uniform highp sampler3D cloud;
uniform sampler2D vein;
vec3 N(vec3 p){return texture(cloud,p/64.).xyz-.5;}
float n(vec3 p){return N(p).r;}
float fb(vec3 p){return n(p)+.52*n(p*2.16)+.26*n(p*4.7)+.14*n(p*10.3);}
float sat(float x){return clamp(x,0.,1.);}
float h(vec2 p){vec3 v=fract(p.xyx*vec3(.1031,.103,.0973));v+=dot(v,v.yzx+33.33);return fract((v.x+v.y)*v.z);}
vec3 mist(vec3 ray){return mix(vec3(.21,.386,.72),vec3(.95,.74,1.26),smoothstep(-.06,.3,ray.y-.12*ray.x));}
`
const light=V(-.82,.68,.26).normalize()
u('sun',light)
const surface=mat(`
attribute float kind;
attribute vec4 shard;
varying vec3 pos,nor,orig;
varying float id;
uniform float time;
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
void main(){
 id=kind;nor=normal;orig=pos=position;
 if(shard.w>0.){
  float k=shard.w,f=smoothstep(11.95+2.25*k,19.+3.*k,time),a=f*(k*3.-1.5);
  vec3 p=pos-shard.xyz;
  p.xz*=rot(a);p.yz*=rot(a*1.6);nor.xz*=rot(a);nor.yz*=rot(a*1.6);
  vec3 v=normalize(shard.xyz-vec3(0,112,0));
  pos=shard.xyz+p+f*(v*vec3(17,7,13)+vec3(4.*sin(32.*k),7.+k*21.+1.8*sin(time*1.7+k*5.),2.));
 }
 gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
}`,common+`
uniform vec3 sun;
uniform sampler2D shadow;
uniform mat4 lightVP;
varying vec3 pos,nor,orig;
varying float id;
float shade(vec3 p){
 vec3 q=(lightVP*vec4(p,1.)).xyz*.5+.5;
 if(max(abs(q.x-.5),abs(q.y-.5))>.497)return 1.;
 float s=0.;
 for(int i=0;i<9;i++){
  float a=float(i)*2.4;
  s+=step(q.z-.00024,texture(shadow,q.xy+vec2(cos(a),sin(a))*sqrt(float(i))*.00024).x);
 }
 return s/9.;
}
vec3 cracks(vec3 p,vec3 w){
 return texture(vein,p.yz).rgb*w.x+texture(vein,p.xz).rgb*w.y+texture(vein,p.xy).rgb*w.z;
}
void main(){
 vec3 eye=cameraPosition-pos;float d=length(eye);eye/=d;
 vec3 g=normalize(nor);if(dot(g,eye)<0.)g=-g;
 vec3 p=orig;
 int k=int(id+.5);
 float iris=smoothstep(8.45,9.38,time),core=smoothstep(9.97,10.98,time),pulse=1.+.055*sin(5.*time);
 vec3 cyan=vec3(.113,1.74,4.18),emit=vec3(0.);
 if(k>=9){
  float on=k==9?.012+.62*smoothstep(2.35,4.6,time+.065*(p.y-39.)):k==10?iris*3.6:k==11?core*(.51+4.8*pow(max(0.,g.z),14.)):k==12?.055+.44*iris:.48*core;
  emit=cyan*pulse*on*(1.+.28*n(p*1.6));
 }
 vec3 m=N(p*.21),fine=N(p*2.4),grain=N(p*12.);
 float a=fb(p*.19),b=fb(p*1.65),v=a+.53*b+.16*grain.x;
 float rock=float(k==4),metal=float(k==1||k==2||k==3),ice=float(k==6||k==7||k==8);
 vec3 base=vec3(.181,.226,.26);
 if(k==1)base=mix(vec3(.323,.134,.047),vec3(.06,.156,.16),smoothstep(.13,.46,v));
 if(k==2)base=vec3(.593,.28,.082);
 if(k==3||k>=9)base=vec3(.041,.055,.071);
 if(k==4)base=vec3(.064,.097,.15);
 if(k==5)base=vec3(.58,.75,.9);
 if(ice>0.)base=k==6?vec3(.012,.087,.2):vec3(.041,.21,.385);
 float face=1.-smoothstep(12.,18.,abs(p.x));
 float shell=0.;
 if(k<=3){
  float mask=face*smoothstep(95.,103.,p.y)*(1.-smoothstep(124.,131.,p.y));
  shell=smoothstep(.07,.34,a+.28*b+.32*(1.-face)+.15*sin(p.y*.43)-.18*mask);
  shell*=smoothstep(50.,65.,p.y)*.94;
  base=mix(base,vec3(.08,.265,.4),shell*.77);
 }
 vec3 nn=normalize(g+(m*.14+fine*(.21+rock*.37)+grain*.25)*(1.-.46*metal));
 float sc=g.y+.51*a+.33*b+.12*grain.y;
 float patina=abs(fract(1.14+v*.95+.15*sin(p.y))-.5);
 base*=1.-metal*(.4*smoothstep(.43,.48,patina)+.43*smoothstep(.13,.51,b));
 if(k==4)sc+=.19-.23*n(p*.056);
 float snow=k>=9?0.:smoothstep(.51,.69,sc+.19*rock+.25*float(k==5)-.18*metal-.085*ice);
 if(k==4)snow=mix(snow,smoothstep(.39,.65,sc),.6);
 float frost=max(ice,shell),line=0.,cell=.5;
 if(frost>.015){
  vec3 w=pow(abs(g),vec3(5));w/=dot(w,vec3(1.));
  vec3 q=p+.49*N(p*.49)+.148*fine+.046*grain;
  vec3 e=cracks(q*.016,w),f=cracks(q*.053+1.21,w);
  line=(1.-smoothstep(.025,.21,e.x))*(.69+.6*f.y)+.36*(1.-smoothstep(.014,.165,f.x));
  cell=e.y;
  float burn=smoothstep(11.98,12.32,time-length((p-vec3(-5.,115.,14.))*vec3(.074,.092,.068))+.24*v);
  burn*=smoothstep(91.,105.,p.y)*(1.-smoothstep(19.,33.,abs(p.x)))*(1.-.58*smoothstep(15.,19.,time));
  emit+=cyan*line*burn*(.7+.65*cell)*frost;
  base+=vec3(.21,.46,.62)*frost*(line*.67+.17*(cell-.45)+.26*max(0.,b));
  nn=normalize(nn+.18*frost*vec3(cell-.5,e.z-.5,f.y-.5));
 }
 base*=max(.25,1.+.61*a+.36*b+.17*grain.x);
 base=mix(base,vec3(.85,.93,.99)*(1.+.24*v),snow);
 if(p.y>94.&&p.y<135.&&p.z>8.&&abs(p.x)<17.&&k<9){
  vec2 q=vec2(abs(p.x),p.y)-vec2(5.,115.);
  float rad=length(q),t0=time-12.08-.123*rad-.19*sign(p.x);
  float drift=.37*n(p*1.54)+.085*n(p*5.8)+.64*n(p*.37);
  float path=abs(sin(3.5*atan(q.y,q.x)+.31*sign(p.x)+.26*rad))*rad*.285;
  float crack=abs(path+drift);
  float spark=(smoothstep(-.05,.12,t0)-smoothstep(1.,4.2,t0))*smoothstep(.7,2.5,rad);
  emit+=cyan*spark*(1.54*exp(-crack*15.)+.15*exp(-crack*2.))*(1.+b*.56);
 }
 float sh=shade(pos+g*.126),nl=sat(dot(nn,sun)),up=sat(.5+.5*nn.y),edge=pow(1.-sat(dot(nn,eye)),3.);
 vec3 ref=reflect(-eye,nn);
 float spec=pow(sat(dot(ref,sun)),mix(29.,85.,metal));
 float strip=smoothstep(.04,.55,ref.y)*(.23+.77*smoothstep(.45,.98,abs(ref.x)));
 vec3 env=mix(vec3(.018,.041,.092),vec3(.325,.53,.9),up*up);
 vec3 col=base*(env+vec3(1.93,1.52,1.29)*sh*nl);
 col+=sh*spec*vec3(1.2,1.38,1.56)*(.24+metal+frost);
 col+=strip*(metal*base*vec3(1.25,1.,.96)+vec3(.24,.46,.61)*frost)*(1.-snow);
 col+=vec3(.29,.57,.9)*edge*(.13+up*.39+frost*.48)*(1.-snow*.58);
 col+=vec3(.045,.37,.78)*frost*(.076+cell*.17+line*.21)*(.6+.4*nl);
 vec3 l=vec3(0,73,25)-pos;
 float blue=core*exp(-.102*length(l))*(.32+sat(dot(nn,normalize(l))))*2.;
 blue+=iris*exp(-.54*length(vec3(abs(pos.x)-5.,pos.y-115.,pos.z-15.)))*1.22;
 float shock=exp(-pow(abs((time-10.41)*31.-length(l)),2.)*.024)*smoothstep(10.35,10.8,time);
 col+=vec3(.006,.46,1.26)*(blue+shock*.58*shell)+emit;
 col*=mix(vec3(1.),vec3(.33,.56,.82),1.-smoothstep(.9,3.9,time));
 float depth=max(0.,d-47.),low=exp(-max(pos.y,0.)*.024);
 float far=smoothstep(140.,400.,length(pos.xz));
 col*=mix(1.,.64+.29*smoothstep(0.,20.,pos.y),ice);
 float fog=1.-exp(-depth*(.00032+.00133*low+.00064*storm+.0026*far)-.054*low);
 col=mix(col,mist(-eye)*(.61+.32*far+.19*a),fog);
 gl_FragColor=vec4(col,1.);
}`,{side:T.DoubleSide})
let P=[],A=[],M=[],S=[],tr=new T.Matrix4(),move=[0,0,0,0]
function flush(){
 let geo=new T.BufferGeometry()
 for(let [key,arr,c] of [['position',P,3],['normal',A,3],['kind',M,1],['shard',S,4]])geo.setAttribute(key,new T.Float32BufferAttribute(arr,c))
 scene.add(new T.Mesh(geo,surface));P=[];A=[];M=[];S=[]
}
function local([x,y,z],[a=0,b=0,c=0],fn,s=1){
 let save=tr
 tr=tr.clone().multiply(new T.Matrix4().makeRotationFromEuler(new T.Euler(a,b,c,'YXZ')).setPosition(x,y,z).scale(V(s,1,1)))
 fn();tr=save
}
const pt=([x,y,z])=>V(x,y,z).applyMatrix4(tr),normal=(a,b,c)=>V().subVectors(b,a).cross(V().subVectors(c,a)).normalize()
function tri(k,a,b,c){
 let n=normal(a,b,c)
 for(let v of [a,b,c]){P.push(v.x,v.y,v.z);A.push(n.x,n.y,n.z);M.push(k);S.push(...move)}
}
function link(k,a,b){
 loop(a.length,i=>{let j=(i+1)%a.length;tri(k,a[i],a[j],b[j]);tri(k,a[i],b[j],b[i])})
}
function close(k,row,c){row.forEach((p,i)=>tri(k,p,row[(i+1)%row.length],c))}
function skin(k,rows,cap=true){
 rows.forEach((row,i)=>{if(i)link(Array.isArray(k)?k[i-1]:k,rows[i-1],row)})
 if(cap)for(let a of [rows[0],rows.at(-1)])close(Array.isArray(k)?k.at(-1):k,a,a.reduce((v,b)=>v.add(b),V()).divideScalar(a.length))
}
function plate(k,path,z,t=.6,b=.1,edge=k){
 let a=path.map(([x,y,d=0])=>pt([x,y,z+d])),c=a.reduce((p,q)=>p.add(q),V()).divideScalar(a.length)
 let shift=h=>V(0,0,h).applyMatrix4(tr).sub(pt([0,0,0]))
 let top=a.map(p=>p.clone().lerp(c,b).add(shift(.24*t)))
 link(3,a.map(p=>p.clone().add(shift(-t))),a);link(edge,a,top);close(k,top,c.add(shift(.42*t)))
}
function loft(k,rows,n=16,shape=1,tilt=0){
 const f=x=>Math.sign(x)*pow(abs(x),shape)
 skin(k,rows.map(([y,w,d,z=0,x=0,l=0])=>each(n,i=>{
  let a=(i+tilt)*tau/n;return pt([x+w*f(sin(a)),y+l*abs(sin(a)),z+d*f(cos(a))])
 })))
}
function rod(k,a,b,r1,r2=r1,n=8){
 let x=pt(a),y=pt(b),v=y.clone().sub(x).normalize(),j=v.clone().cross(abs(v.y)>.9?V(1,0,0):V(0,1,0)).normalize(),h=v.clone().cross(j)
 skin(k,[[x,r1],[y,r2]].map(([c,r])=>each(n,i=>c.clone().addScaledVector(j,r*sin(i*tau/n)).addScaledVector(h,r*cos(i*tau/n)))))
}
function line(k,path,w){for(let i=1;i<path.length;i++)rod(k,path[i-1],path[i],w,w,5)}
function ring(k,x,y,z,r,w,d,n=40){
 let row=(a,b)=>each(n,i=>pt([x+a*sin(i*tau/n),y+a*cos(i*tau/n),z+b]))
 skin(k,[row(r-w*.5,-d),row(r+w*.5,-d),row(r+w*.5,0),row(r+w*.32,.33*d),row(r-w*.32,.33*d),row(r-w*.5,0),row(r-w*.5,-d)],false)
}
const mirror=fn=>sign.forEach(s=>local([0,0,0],[],()=>fn(s),s))
function seal(x,y,z,r,glow,n){
 rod(3,[x,y,z-2],[x,y,z],r,r,32)
 for(let [k,a,b,h] of [[1,1,.12,.4],[2,.91,.031,.48],[glow,.845,.043,.2],[1,.69,.18,.41],[2,.59,.038,.48],[glow,.54,.035,.18]])ring(k,x,y,z+r*.08*h,r*a,r*b,r*.12)
 loop(n,i=>local([x,y,z],[0,0,i*tau/n],()=>{
  let t=i%4===0
  plate(i%2?2:1,[[-.04*r,.61*r],[.04*r,.61*r],[.045*r,r*(t?1.04:.78)],[0,r*(t?1.13:.82)],[-.045*r,r*(t?1.04:.78)]],r*.09,r*.062,.2)
  if(t)rod(glow,[0,.7*r,.09*r],[0,.93*r,.12*r],.013*r)
 }))
}
function shards(x,y,z,w,h,d,k=7,lean=0){
 let n=5+floor(r(0,3)),f=r(-.3,.3)
 let path=each(n,i=>[sin(tau*i/n)*w*r(.78,1.16),cos(tau*i/n)*d*r(.8,1.2),r(.57,.94)])
 skin(k,[[0,.64],[.27,1],[.88,.85],[1,.2]].map(([s,b])=>path.map(([u,v,j])=>pt([x+u*b+s*lean,y+h*s*(s==.88?j:1)+.16*b*v,z+v*b+f*s*w]))))
}
function icicles(x,y,z,w,h,n=22){
 loop(n,()=>{let a=x+r(-w,w),b=z+r(-.45,.45),l=r(.12,1)**2*h+.25
 rod(7,[a,y+r(-.52,.56),b],[a+.09*l,y-l,b+.02*l],.08+.06*l,.015,5)})
}
rand=random(664)
loft(3,[[3,35,15],[48,31,17],[76,43,19],[86,41,16],[94,22,14],[106,14,12]],32)
for(let i=0;i<5;i++)loft(i%2?1:3,[[87+2*i,18-i,16-i*.6],[89+2*i,17-i,16-i*.6]],28)
mirror(()=>{
 for(let i=0;i<6;i++){
  let y=74-i*6
  plate(1,[[0,y,2],[29,y+9,-7],[33,y+5,-9],[22,y-2,-3],[6,y-7,1],[0,y-5,2]],18-i*.41,2,.12,2)
 }
 plate(1,[[0,83,4],[14,94,-2],[40,87,-9],[34,72,-7],[12,65,2],[0,69,4]],17,5,.095,2)
 for(let j=0;j<3;j++)line(j==1?13:2,[[8,80+j,22],[22,85+j*1.4,18],[31,84+j*1.5,14]],.28)
 for(let i=0;i<5;i++){
  let a=14+3*i
  plate(1,[[a,87,-3],[a+3,87,-4],[a+6,100+i*1.4,-8],[a+3,98+i,-7]],11-i*2,3,.12,2)
 }
 local([43,78,-1],[.04,.22,-.27],()=>{
  loft(3,[[-38,13,13],[-15,14,15],[0,17,17],[10,11,11]],16)
  for(let i=0;i<4;i++){
   let h=10-i*5.4,w=15+i*1.53
   loft([1,2,3,1],[[h-5,w+.6,w+.6],[h-4,w+1,w+1],[h-3,w+.8,w+.8],[h,w,w],[h+4,w-3,w-3]],24,1,.5)
   loop(10,j=>local([0,h,0],[0,(j-4.5)*tau/24],()=>{
    plate(1,[[-1.9,1.7],[1.9,1.7],[2.3,-2.8],[0,-4.8],[-2.3,-2.8]],w+.45,.72,.14,2)
    rod(i==1?13:2,[0,-.8,w+.5],[0,-.8,w+1.1],.51,.45)
   }))
  }
  loft(1,[[9,16,16],[14,14,14],[18,9,9],[20,4,4]],24)
  loop(40,()=>{let a=r(-1.45,1.45),b=r(8,16)
   shards(b*sin(a),10,b*cos(a),r(.6,2.5),r(5,13),2,7,2.5*sin(a))})
  icicles(0,-8,21,8,10,60)
 })
 rod(1,[43,68,0],[46,17,12],14,11,16)
})
seal(0,73,23,11.6,13,36)
for(let i=0;i<4;i++)ring(i%2?2:13,0,73,24+i*.38,5.05-i*.55,.32,.65)
loop(24,i=>local([0,73,0],[0,0,i*PI/12],()=>{
 plate(3,[[0,2.5],[.23,3.92],[0,5.6],[-.32,4.2]],25.3,.58,.22,2)
}))
rod(13,[0,73,23],[0,73,24.6],3,2.98,24)
local([0,73,24.5],[PI/2],()=>loft(11,[[0,2.68,2.68],[1.2,2.42,2.42],[2.26,1.38,1.38],[2.75,.24,.24]],16))
icicles(0,63,24,5,5)
flush()
rand=random(455)
local([-43,40,57],[-.23,.36,.21],()=>{
 rod(1,[0,-10,-1],[-3,-28,-12],11,12,16)
 rod(3,[-3,-28,-12],[0,-24,-46],13,12,16)
 for(let i=0;i<3;i++)loft(i==2?2:1,[[-19+i*3,13,12,-6+i*1.4],[-17+i*3,14,12,-5+i*1.4]],16)
 loft(1,[[-14,9,6],[-8,12,6],[5,14,5.5],[12,13,4.6],[16,10,4]],16,.65)
 for(let i=0;i<4;i++){
  let x=i*6.45-9.8,y=[11,14,14,12][i]
  local([x,y,0],[.035,0,(1.6-i)*.108],()=>{
   let z=0,h=0
   loop(3,j=>{
    let l=([8,10,10.8,9][i]-j*1.55),b=3.02-j*.28
    local([0,h,z],[.08+j*j*.19],()=>{
     loft([3,2,1,1,2,3],[[0,b,b],[.8,b+.15,b+.28],[1.32,b+.23,b+.37],[2,b,b],[l-.98,b-.1,b-.1],[l-.54,b,b],[l+.1,b*.78,b*.78]],10,.8)
     plate(1,[[-1.64,1.7],[1.64,1.7],[1.87,l-.6],[0,l+.25],[-1.87,l-.6]],b,.56,.17,2)
     line(9,[[-.9,l*.68,b+.24],[0,l*.45,b+.29],[.94,l*.65,b+.24]],.108)
     for(let s of sign)rod(2,[s*b,l*.82,0],[s*(b+.21),l*.82,0],.9,.77)
     if(j==2)shards(0,l-.4,0,b*.74,2,b*.92,7,.34)
    })
    z+=l*sin(.08+j*j*.19);h+=l*cos(.08+j*j*.19)
   })
  })
 }
 rod(1,[9,-4,1],[19,5,4],5.4,4.3)
 rod(2,[17,3,3],[20,6,5],4.79,4.3)
 rod(1,[19,5,4],[23,14,10],4.2,3.3)
 rod(1,[23,14,10],[22,19,14],3.5,2.72)
 for(let s of sign)plate(1,[[s*6,-7],[s*12,-5],[s*14,12],[s*6,14],[s*4,7]],5.28,2,.12,2)
 seal(0,.5,6.28,9.35,9,24)
 for(let s of sign){
  line(9,[[0,5,6.68],[s*3.1,.55,6.74],[0,-4.1,6.68],[0,4.94,6.7]],.29)
  line(9,[[s*3.1,3.62,6.7],[0,.5,6.7],[s*3.1,-2.85,6.7]],.16)
 }
 loop(57,()=>{let x=r(-12,12);shards(x,r(-14,-10),r(4,9),r(.38,1.7),r(2,7),1,7,x*.13)})
 icicles(-9,10,6,3,5)
})
flush()
rand=random(203)
// The mask is built in relief on a stepped skull.
loft(0,[[96,5.4,6,4],[99,9.8,10,2],[106,12.3,11],[114,13.8,11.7],[124,14,12.4],[131,10,9],[134,4,4]],24,.74)
mirror(()=>{
 plate(3,[[.5,118,1],[10,120,-1],[11,113,-2],[5,112],[1,113]],12.15,2)
 plate(10,[[1.66,115.38,.2],[5,115.79,.2],[9.1,116.53,-.8],[7.3,115.12,-.25],[4.15,114.72,.25]],12.85,.46)
 plate(0,[[.42,115.57,1.45],[1.3,121,.1],[11.8,123,-4],[11,117,-2],[6,116.56,.52]],13.82,2.6,.19)
 plate(1,[[.32,118,1.3],[1.5,121,.8],[12.8,124,-4],[12,121,-2.9]],14,1,.15,2)
 plate(0,[[1.55,115,.82],[4.4,113.84,.64],[8,114.22,.25],[11.6,117,-2],[11,110,-1.7],[5.2,106.4],[2.5,109,1]],12.5,2.8,.17)
 plate(2,[[3,113.33,1],[8.3,113.98],[11.7,116,-1.85],[9,112.83],[5,112.4,.66]],13.43,.46)
 plate(0,[[4,108,1],[10,111,-.42],[9.3,103,-1],[5.55,98,-.7],[4.75,104,.1]],12,2,.15)
 plate(1,[[6.2,105],[8.4,111],[13,115,-4],[12,103,-4],[8,98,-1.25],[3,96,.3]],12.3,1.3,.13,2)
 for(let j=0;j<3;j++)line(j==1?12:2,[[8.1+j,104,13.44-j*.65],[9.2+j,109,13.54-j*.66],[12+j,112,10-j]],.14)
 plate(0,[[0,110,2],[2,110,1],[5.46,105,-.22],[4.76,104.21],[0,105,1.33]],13,1.25)
 plate(3,[[0,105.35,1],[5.25,104.88],[5.38,104.07],[0,104.42,1]],13.67,.56)
 plate(0,[[0,104.47,1.25],[5,103.94],[4,102],[0,101.82,1]],13.47,1)
 plate(0,[[0,102,1],[4,102.8],[6.45,98,-.4],[4,95.5],[0,95,.65]],13,2.5)
 plate(1,[[0,101,.5],[4.2,100,.3],[7.34,102,-1],[5.46,94.2],[0,91.5]],14,1.5,.23,2)
 for(let i=0;i<4;i++){
  let x=1.42*i
  plate(1,[[x,99],[x+1.2,99.2],[x+1.4,93+i*.5],[x+.45,90.5+i*.7]],15.23-.1*i,.6,.19,2)
 }
 icicles(5,97,14,2,6)
 local([14.3,114,1],[0,1.22,.06],()=>{
  seal(0,0,1,7.85,12,24)
  ring(2,0,0,2,3.33,.69,1)
  rod(1,[0,0,1],[0,0,3],2.87,2.4)
  icicles(0,-6,3,4,10)
 })
 for(let i=0;i<6;i++){
  let x=12+i*.95,z=8-i*2.8
  plate(1,[[x,121,-1],[x+3.6,124,-1],[x+6,94-i],[x+2,86-i,3],[x-1,101,2]],z,3,.12,2)
  for(let j=0;j<7;j++)rod(j%3==0?2:3,[x+1+j*.31,110-j*2,z+1],[x+1.25+j*.31,108.4-j*2,z+1.2],1.48,1.53)
 }
})
loft(0,[[107.35,1.62,1.57,14],[108.6,3.36,2.96,14.5],[110.2,2.36,2.64,14.68],[116.5,1.24,1.73,14.2],[119,1.6,.94,13.6]],8,.77)
for(let i=0;i<4;i++)loft(i==1?2:1,[[120+i*2,15.9,14,0,0,3],[121.89+i*2,16,14.4,0,0,3]],28,1,.5)
for(let i=-7;i<=7;i++)local([0,122,0],[0,i*.36],()=>{
 let h=i==0?23:11+3*cos(i*2)+abs(i)*1.4
 plate(1,[[-2.96,4],[0,-1],[2.96,4],[2.24,h*.73,-1],[0,h,-2],[-2.24,h*.73,-1]],14.4,3,.135,2)
 plate(3,[[-1.64,5],[0,2.7],[1.64,5],[0,h-2,-2]],15.48,1,.15,2)
 line(12,[[0,5,15.91],[0,h*.64,15.82]],.18)
})
plate(2,[[0,115.7],[-3.1,123],[0,131],[3.1,123]],16.1,1.56,.24,1)
plate(12,[[0,119.1],[-1.33,123],[0,127.4],[1.33,123]],17,.98)
mirror(()=>{
 for(let j=0;j<3;j++){
  let x=13+3*j,y=120-j*4
  plate(1,[[x-3,y-8],[x+4,y],[x+11,y+25-j*2,-6],[x+3,y+17,-3],[x-1,y+5]],3-j*4,4,.17,2)
  line(2,[[x,y-1,4-j*4],[x+8,y+19,-1-j*4]],.43)
 }
 for(let j=0;j<58;j++){
  let x=r(9.4,17.5),y=r(98,128),z=12-max(0,x-10)*.74
  shards(x,y,z,r(.32,1.87),r(1,8),r(.52,1.81),7,1)
 }
 icicles(11,110,12,2.3,8)
})
flush()
rand=random(3141)
loop(520,i=>{
 let a=r(0,tau),w=i<76?r(.54,2.05):r(.08,.62),b=r(13,18.8)
 let x=sin(a)*b,y=r(97,136),z=cos(a)*b
 if(z>0&&abs(x)<10&&y<128){x+=x<0?-11:11;z-=1.75}
 move=[x,y,z,r(.005,1)]
 local([x,y,z],[r(-.6,.6),r(),r(-1,1)],()=>shards(0,-w,0,w,r(1,3.52)*w,w*r(.4,.95),8,.5*w))
})
move=[0,0,0,0];flush()
const floats=scene.children.at(-1);floats.visible=false
rand=random(1312)
const hash=(i,j)=>{let k=Math.imul(i,99991)^Math.imul(j,12347);k=Math.imul(k^(k>>>16),0x45d9f3b);return ((k^k>>>16)>>>0)/4294967296}
const mix=(a,b,k)=>a+(b-a)*k,smooth=x=>x*x*(3-2*x)
function noise(x,y){
 let i=floor(x),j=floor(y),a=smooth(x-i),b=smooth(y-j)
 return mix(mix(hash(i,j),hash(i+1,j),a),mix(hash(i,j+1),hash(i+1,j+1),a),b)
}
function grid(n,k,fn,m=n){
 let row=each(n+1,i=>fn(i/n,0))
 loop(m,j=>{let next=each(n+1,i=>fn(i/n,(j+1)/m))
  loop(n,i=>{let a=row[i],b=row[i+1],c=next[i],d=next[i+1]
   tri(k,a,b,c);tri(k,c,b,d)})
  row=next
 })
}
function peak(x,z,h,w,n){
 let p=r(0,900),q=r(.3,.85)
 grid(n,4,(i,j)=>{
  let a=i*2-1,b=j*2-1,f=hypot(a,b)
  let u=a+.22*(noise(a*4+p,b*4)-.5),v=b+.22*(noise(a*3,b*4+p)-.5),y=0
  for(let k=2;k<110;k*=2.14)y+=(.51-abs(noise(p+u*k,v*k)-.5)*1.84)/k
  let ridge=.08*cos(atan2(b,a)*9+f*4)*min(1,4*f)
  return V(x+w*a,(1-f*1.22+ridge+y*.84)*h-18,z+w*q*b)
 })
 flush()
}
loop(13,i=>peak(-940+151*i,r(-650,-404),r(198,346)*(.51+.58*smooth(abs(i-6)/7)),r(240,480),70))
for(let s of sign){
 loop(9,i=>peak(s*r(310,461),-393+i*99,r(144,327),r(165,264),76))
 loop(7,i=>peak(s*r(178,256),-189+i*78,r(90,163),r(101,172),92))
}
grid(200,5,(i,j)=>{
 let x=i*510-255,z=600*j-130
 return V(x,8+noise(x*.022,z*.029)*6+noise(x*.052,z*.06)*2+.6*noise(x*.34,z*.42)+abs(x)*.087-23*exp(-((x+39-3*sin(z*.1))**2)/260)-9*exp(-(x*x)/1320),z)
},260)
flush()
rand=random(78)
function drift(x,z,w,d,h){
 let p=r(0,120)
 grid(64,5,(i,j)=>{
  let a=2*i-1,b=2*j-1,u=p+i*5,v=j*5
  let q=noise(u,v)*.23+noise(u*3,v*3)*.073+noise(u*8,v*8)*.034
  let X=x+w*a,Z=z+d*b
  let cut=smooth(min(1,max(0,(Z-68)/12)))*smooth(min(1,max(0,(22-abs(X-channel(Z)))/13)))
  return V(X,mix(5+h*(.88-a*a-b*b+q),-9,cut),Z)
 })
 flush()
}
function glacier(x,y,z,w,h,d,lean,k=6){
 shards(x,y,z,w,h,d,k,lean)
 loop(9,()=>{
  let dx=r(-1,1),b=r(.065,.29)
  shards(x+dx*w,y,z+r(.37,1)*d,w*b,h*r(.52,1.027),d*b,rand()>.45?7:k,lean+dx*.14*w)
 })
}
for(let s of sign){
 loop(24,()=>{
  let x=r(53,90)
  glacier(s*x,-1,r(-40,-16),r(5,20),r(51,106),r(8,21),s*r(-22,27))
 })
 loop(23,()=>{
  let x=r(31,72)
  glacier(s*x,0,r(2,22),r(3,12),r(32,61),r(3,13),s*r(-8,18))
 })
 loop(19,()=>{
  let x=r(3,39)
  glacier(s*x,1,r(18,30),r(2,8),min(56,r(18,35)+x*.52),r(2,6),s*r(-6,9))
 })
 for(let i=0;i<24;i++){
  let a=i*tau/24
  shards(s*(21+6*sin(a)),41,15+6*cos(a),r(.48,2.3),r(18,38),1.87,7,s*r(-4,12))
 }
 flush()
}
loop(38,()=>glacier(r(-61,-28),1,r(51,68),r(2,6),r(12,26),r(1,6),r(-5,6)))
flush()
const channel=z=>-39+3*sin(z*.1)
for(let s of sign){
 grid(116,6,(i,j)=>{
  let z=72+i*99,y=-14+34*j+3*noise(27*i,9*j)
  return V(channel(z)+s*(6.4+2.8*noise(7*j,22*i)+1.5*j),min(y,4+smooth(max(0,min(1,(z-79)/30)))*(13+6*noise(17*i,2))),z)
 },11)
 loop(102,i=>{
  let z=r(80,165),x=channel(z)+s*r(8.8,14),y=r(14,26)
  if(z<106)y*=.21+.79*max(0,(z-81)/25)
  shards(x,-4,z,r(1.4,4),y+5,r(2,6),rand()>.66?7:6,r(-2.3,3)*s)
  if(i%4==1)icicles(x-s*3,y*.61,z,1,7,10)
 })
 loop(86,i=>{
  let z=r(79,166)
  shards(channel(z)+s*r(3.5,8),-5,z,r(.34,2),r(2,9),2,7,1.1*s)
 })
 flush()
}
for(let s of sign)for(let i=0;i<5;i++){
 let z=66+i*70,x=s*(109+i*11)
 peak(x,z,[78,97,78,65,61][i],r(63,95),75)
 loop(8,()=>glacier(x+r(-30,30),0,z+r(-42,42),r(6,19),r(19,54),r(7,13),s*r(-13,18)))
 flush()
}
for(let s of sign){
 drift(66*s,28,42,43,31)
 drift(81*s,80,43,58,38)
 drift(95*s,138,57,61,25)
 drift(91*s,208,73,85,43)
 drift(108*s,280,94,97,48)
}
drift(1,36,37,18,17)
drift(-44,61,24,15,17)
const rt=(w,h,opts)=>new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,...opts})
const sm=4096,smap=new T.WebGLRenderTarget(sm,sm,{depthTexture:new T.DepthTexture(sm,sm)}),lamp=new T.OrthographicCamera(-126,126,126,-126,92,382),at=V(-7,71,31)
lamp.position.copy(at).addScaledVector(light,220);lamp.lookAt(at);lamp.updateMatrixWorld()
scene.overrideMaterial=new T.MeshDepthMaterial({side:T.DoubleSide})
renderer.setRenderTarget(smap);renderer.render(scene,lamp);scene.overrideMaterial=null;floats.visible=true
u('shadow',smap.depthTexture);u('lightVP',new T.Matrix4().multiplyMatrices(lamp.projectionMatrix,lamp.matrixWorldInverse))
const sky=new T.Mesh(new T.SphereGeometry(1580,40,24),mat(`
varying vec3 ray;
void main(){ray=position-cameraPosition;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,common+`
varying vec3 ray;
void main(){
 vec3 v=normalize(ray);
 float t=max(.0,v.y);
 vec3 sky=mix(vec3(.86,.94,1.4),vec3(.34,.225,.69),smoothstep(.03,.33,t));
 sky=mix(sky,vec3(.018,.046,.17),smoothstep(.19,.64,t));
 vec3 q=vec3(v.x,v.y*.4,v.z)/(.08+t);
 float f=fb(q*2.6+vec3(time*.014,0,0));
 sky+=vec3(.24,.25,.46)*f;
 float glow=exp(-length((v-vec3(-.39,.17,-.888))*vec3(2.,4.,2.)));
 sky+=vec3(1.68,.85,.54)*glow;
 float band=v.y-.39+.08*sin(6.*v.x)+.1*n(vec3(v.x*6.,0.,time*.04));
 sky+=vec3(.12,.57,.56)*exp(-abs(band)*9.)*(.47+.31*n(vec3(v.x*122.,t*6.,1.)));
 vec2 p=v.xy*484.;
 sky+=step(.995,h(floor(p)))*smoothstep(.3,.6,t)*exp(-17.*dot(fract(p)-.5,fract(p)-.5))*2.;
 gl_FragColor=vec4(sky,1.);
}`,{side:T.BackSide,depthWrite:false}))
scene.add(sky)
rand=random(901)
const flakes=new T.InstancedBufferGeometry(),count=38400
flakes.setAttribute('position',new T.Float32BufferAttribute([-1,-1,0,1,-1,0,-1,1,0,1,1,0],3));flakes.setIndex([0,1,2,2,1,3])
flakes.setAttribute('init',new T.InstancedBufferAttribute(Float32Array.from(each(4*count,()=>rand())),4))
let snow=new T.Mesh(flakes,mat(`
attribute vec4 init;
uniform vec3 speed;
uniform float storm,time;
varying vec2 coord;
varying float alpha;
void main(){
 float f=init.w,t=time*(.7+f*.54),k=6.28*f;
 vec3 vel=vec3(22.,-5.,3.)*(.7+f*.54);
 vec3 a=init.xyz*88.+vel*time+vec3(1.4*cos(t+k),1.4*sin(t*1.6+k),.7*cos(t*2.));
 vec3 p=mod(a-cameraPosition+44.,88.)-44.;
 vec3 b=mat3(viewMatrix)*p;
 vec3 wind=mat3(viewMatrix)*(vel-speed);
 vec2 axis=normalize(wind.xy),c=position.xy;
 float w=(.025+.083*pow(f,4.))*(1.+.78*storm);
 coord=c;
 b.xy+=vec2(axis.y,-axis.x)*w*c.x+axis*c.y*(w+length(wind.xy)*.0067);
 alpha=(.44+.52*f)*smoothstep(.88,3.6,-b.z)*(1.-smoothstep(32.,44.,length(p)))*(.072+.94*storm);
 gl_Position=projectionMatrix*vec4(b,1.);
}`,`varying vec2 coord;varying float alpha;
void main(){gl_FragColor=vec4(1.05,1.39,1.68,alpha*(1.-smoothstep(.0,1.,dot(coord,coord))));}`,{depthWrite:false,transparent:true}))
snow.frustumCulled=false;scene.add(snow)
const frame=rt(W,H,{samples:4,depthTexture:new T.DepthTexture(W,H)}),post=new T.Scene(),flat=new T.OrthographicCamera(-1,1,1,-1,0,1)
const pass=(fs)=>mat('varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}',common+'varying vec2 st;\n'+fs,{depthTest:false,depthWrite:false})
u('src',frame.texture);u('depthTex',frame.depthTexture);u('basis',cam.matrixWorld);u('zoom',1)
const blur=[2,4,8,16,32].map((k,i)=>{let t=rt(floor(W/k),floor(H/k),{depthBuffer:false});u('m'+i,t.texture);return t})
u('inputTex',null)
const down=pass(`
uniform sampler2D inputTex;
void main(){
 vec2 d=.74/vec2(textureSize(inputTex,0));
 gl_FragColor=.25*(texture(inputTex,st+d)+texture(inputTex,st-d)+texture(inputTex,st+vec2(-d.x,d.y))+texture(inputTex,st+vec2(d.x,-d.y)));
}`)
const finish=pass(`
uniform sampler2D src,depthTex,m0,m1,m2,m3,m4;
uniform mat4 basis;
uniform float zoom;
float depth(vec2 q){return 840./(2400.-texture(depthTex,q).x*2399.65);}
vec3 view(vec2 q){return vec3((q-.5)*vec2(aspect,1.)*zoom,-1.)*depth(q);}
vec3 halo(sampler2D t){
 vec2 d=.72/vec2(textureSize(t,0));
 vec3 s=.25*(texture(t,st+d).rgb+texture(t,st-d).rgb+texture(t,st+vec2(d.x,-d.y)).rgb+texture(t,st+vec2(-d.x,d.y)).rgb);
 return max(vec3(0),s-.54);
}
void main(){
 vec3 v=view(st),ray=mat3(basis)*normalize(v);
 vec3 norm=normalize(cross(dFdx(v),dFdy(v)));
 float d=length(v),g=h(gl_FragCoord.xy+floor(time*60.)),ao=0.;
 vec3 col=texture(src,st).rgb;
 if(d<710.){
  for(int i=0;i<14;i++){
   float r=(float(i)+g)*.07,a=float(i)*2.4+g*6.;
   vec3 dif=view(st+vec2(cos(a),sin(a))*px*(2.+r*r*min(52.,5100./d)))-v;
   float len=length(dif);
   ao+=max(0.,dot(norm,dif)/max(len,.001)-.105)/(1.+len*len*.081);
  }
  col*=1.-min(ao*.093,.56);
 }
 float fog=0.;
 for(int i=0;i<5;i++){
  float z=(float(i)+.8)*14.;
  vec3 p=basis[3].xyz+ray*z;
  vec3 b=(p-vec3(time*9.,0.,time*2.))*vec3(.056,.176,.04);
  float f=.42+n(b)+.41*n(b*2.35)+.18*n(b*5.4);
  fog+=smoothstep(z*.5,z*1.35,d)*f*f*(.004+.091*storm*storm);
 }
 col=mix(col,vec3(.32,.55,1.),min(.58,fog));
 col+=.09*halo(m0)+.13*halo(m1)+.18*halo(m2)+.28*halo(m3)+.47*halo(m4);
 for(int i=-6;i<=6;i++){
  vec3 streak=texture(m1,st+vec2((float(i)+g-.5)*.012,0.)).rgb;
  col+=vec3(.49,.66,1.)*max(streak-1.26,vec3(0.))*.017*(1.-abs(float(i))*.13);
 }
 float vig=dot(st-.5,st-.5);
 col*=1.02-.99*vig;
 col=max(vec3(.0),col-.014);
 col=(col*(2.15*col+.11))/(col*(2.13*col+.81)+.175);
 col=pow(col,vec3(.5,.491,.477));
 gl_FragColor=vec4(col+(g-.5)*.019,1.);
}`)
const quad=new T.Mesh(new T.PlaneGeometry(2,2),down);quad.frustumCulled=false;post.add(quad)
const SHOTS=[
 [0,6,[
 [-37,7.6,149, -39,3,123,68, -.073,1],
 [-38.8,8.3,127, -42,8,108,67,.045,1],
 [-42,16.5,108, -43,30,68,64,.077,.73],
 [-35,34,96, -43,46,57,61,.015,.44],
 [-19,52,84, -44,64,44,57,-.064,.58]]],
 [6,12,[
 [29,17,68, 25,43,21,65,.093,1],
 [24,34,65, 14,58,16,64,.044,.94],
 [15,57,71, 4,80,12,65,-.041,.65],
 [4,79,84, 0,95,10,58,-.052,.31],
 [-6,94,91, 0,99,8,55,-.028,.26]]],
 [12,18,[
 [1.04,51,106,115,49,-.062,.27],
 [.61,49,111,116,47,-.043,.21],
 [.094,47,117,116,46,.007,.18],
 [-.425,49,124,117,46,.051,.2],
 [-.92,56,131,117,48,.058,.22]]],
 [18,24,[
 [-64,111,119, 0,97,3,56,-.043,.19],
 [-57,97,177, 0,86,2,51,-.026,.142],
 [-29,82,254, 0,81,0,44,.004,.11],
 [14,69,319, 0,79,0,38,.01,.086],
 [52,64,358, 0,79,0,35,0,.074]]]
]
function lens(t){
 let [a,b,keys]=SHOTS.find(([a,b])=>t>=a&&t<b)
 let f=(t-a)/(b-a)*(keys.length-1),j=floor(f),s=f-j
 let k=keys[j].map((v,i)=>{
  let w=keys[j+1][i],p=(w-(keys[j-1]?.[i]??(2*v-w)))/2,q=((keys[j+2]?.[i]??(2*w-v))-v)/2
  return mix(v,w,smooth(s))+s*(1-s)*(p*(1-s)-q*s)
 })
 if(a==12){let [ang,r,y,h,...rest]=k;return [r*sin(ang),y,5+r*cos(ang),0,h,5,...rest]}
 return k
}
return {gl:renderer.getContext(),draw(t){
 let [x,y,z,a,b,c,f,roll,wind]=lens(t)
 cam.position.set(x,y,z);cam.lookAt(a,b,c);cam.rotateZ(roll);cam.fov=f;cam.updateProjectionMatrix()
 U.time.value=t;U.storm.value=wind;U.zoom.value=2*Math.tan(f*PI/360)
 let dt=t%6<.02?.01:-.01
 U.speed.value.fromArray(lens(t+dt)).sub(cam.position).divideScalar(dt)
 renderer.setRenderTarget(frame);renderer.render(scene,cam)
 quad.material=down
 for(let [i,o] of blur.entries()){
  U.inputTex.value=(i?blur[i-1]:frame).texture
  renderer.setRenderTarget(o);renderer.render(post,flat)
 }
 quad.material=finish
 renderer.setRenderTarget(null);renderer.render(post,flat)
}}
}
