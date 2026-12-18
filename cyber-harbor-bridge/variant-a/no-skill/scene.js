import * as T from '/three.module.js';
const W=1280,H=720,pi=Math.PI,tau=pi*2,{sin,cos,sqrt,abs,pow}=Math;
let seed=2127;
function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
const mix=(a,b,k)=>a+(b-a)*k, sat=v=>Math.max(0,Math.min(1,v)),smooth=x=>sat(x)**2*(3-2*sat(x));
const scale=(c,n)=>c.map(v=>v*n), blend=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t));
const ice=[95,244,255],blue=[22,127,255],pink=[255,26,121],hot=[255,103,173],white=[214,248,255],gold=[255,157,75],red=[255,44,37];
const steel=[29,51,78],dark=[8,14,30],gun=[18,30,49];
const renderer=new T.WebGLRenderer({antialias:true,alpha:true,premultipliedAlpha:false,preserveDrawingBuffer:false});
renderer.setSize(W,H); renderer.setClearColor(0,0);renderer.autoClear=false;
const gl=renderer.getContext(),cam=new T.PerspectiveCamera(45,W/H,.35,2600),scene=new T.Scene();
const clock={value:0},mirror={value:0},level={value:0};
const atlas=new Uint8Array(512*512*4);
for(let y=0;y<512;y+=4)for(let x=0;x<512;x+=4){
 let k=rand()<.53?.02:rand()**2*.93+.07;
 if((x%52<8)||(y%80===0))k*=.18;
 const c=scale(rand()<.18?[255,186,117]:rand()<.5?[127,206,255]:[195,217,255],k);
 for(let j=0;j<2;j++)for(let i=0;i<3;i++)atlas.set([...c,255],((y+j)*512+x+i)*4);
}
const windows=new T.DataTexture(atlas,512,512);
windows.wrapS=windows.wrapT=T.RepeatWrapping;windows.magFilter=T.LinearFilter;windows.minFilter=T.LinearMipMapLinearFilter;windows.generateMipmaps=true;windows.needsUpdate=true;
const uniforms={clock,mirror,level,windows:{value:windows}};
const material=new T.ShaderMaterial({uniforms,side:T.DoubleSide,vertexShader:`
 attribute vec3 tint;
 attribute vec3 style;
 attribute vec3 edge;
 attribute vec2 travel;
 uniform float clock,mirror,level;
 varying vec3 rgb;
 varying vec3 uvw;
 void main(){
   vec3 p=position;
   if(travel.y!=0.)p.x+=mod(travel.x+343.+clock*travel.y,686.)-343.-travel.x;
   vec3 c=tint;
   if(style.z==-2.0){
     float wave=cos(p.y*.11-clock*6.283185-p.x*.013);
     c*=.69+.49*pow(.5+.5*wave,3.);
   }
   if(style.z==-3.0) c*=.5+.5*pow(.5+.5*sin(clock*6.283+p.x*.12),5.);
   if(mirror>0.)p.y=2.*level-p.y;
   vec4 v=modelViewMatrix*vec4(p,1.);
   if(style.z==-1.){
     vec3 dir=mat3(viewMatrix)*edge;
     vec2 slope=dir.xy*(-v.z)+v.xy*dir.z;
     vec2 n=normalize(vec2(-slope.y,slope.x)+.000001);
     float radius=abs(style.x);
     float pix=max(.0001,-v.z/(360.*projectionMatrix[1][1]));
     v.xy+=n*sign(style.x)*max(radius,pix*.54);
     c*=clamp(radius/(pix*.54),.42,1.);
   }
   float dist=length(v.xyz);
   float haze=1.-exp(-max(0.,dist-65.)*.00148);
   vec3 fog=mix(vec3(37,69,114),vec3(45,37,84),smoothstep(0.,175.,position.y));
   rgb=mix(c,fog,haze*vec3(.87,.91,.94));
   uvw=vec3(style.xy,max(0.,style.z)*(1.-haze*.83));
   gl_Position=projectionMatrix*v;
 }`,fragmentShader:`
 varying vec3 rgb;
 varying vec3 uvw;
 uniform sampler2D windows;
 uniform float mirror;
 void main(){
  vec3 c=rgb/255.;
  if(uvw.z>0.)c+=texture2D(windows,uvw.xy).rgb*uvw.z;
  gl_FragColor=vec4(c,1.-mirror*.74);
 }`});
material.defaultAttributeValues.travel=[0,0];
class Batch{
 constructor(){this.p=[];this.c=[];this.st=[];this.e=[];this.i=[];this.travel=[]}
 quad(a,b,c,d,col,fx=0,uv=null){
  let j=this.p.length/3;this.p.push(...a,...b,...c,...d);this.i.push(j,j+1,j+2,j,j+2,j+3);
  for(let k=0;k<4;k++){
   this.c.push(...(Array.isArray(col[0])?col[k]:col));this.st.push(uv?uv[k][0]:0,uv?uv[k][1]:0,fx);this.e.push(0,0,0)
  }
 }
 line(a,b,r,col,end=col){
  const j=this.p.length/3;this.i.push(j,j+1,j+2,j,j+2,j+3);
  this.p.push(...a,...a,...b,...b);this.c.push(...col,...col,...end,...end);
  this.st.push(-r,0,-1,r,0,-1,r,0,-1,-r,0,-1);
  for(let k=0;k<4;k++)this.e.push(b[0]-a[0],b[1]-a[1],b[2]-a[2]);
 }
 box(x,y,z,w,h,d,c,fx=0){
   const l=x-w/2,r=x+w/2,b=y-h/2,t=y+h/2,n=z-d/2,f=z+d/2;
   this.quad([l,b,n],[r,b,n],[r,t,n],[l,t,n],c,fx);
   this.quad([l,b,f],[r,b,f],[r,t,f],[l,t,f],c,fx);
   const side=scale(c,.67);
   for(const a of [l,r])this.quad([a,b,n],[a,b,f],[a,t,f],[a,t,n],side,fx);
   this.quad([l,t,n],[r,t,n],[r,t,f],[l,t,f],scale(c,1.18),fx);
   this.quad([l,b,n],[r,b,n],[r,b,f],[l,b,f],scale(c,.4),fx)
 }
 mesh(){
  const g=new T.BufferGeometry();
  for(const [key,arr] of [['position',this.p],['tint',this.c],['style',this.st],['edge',this.e]])g.setAttribute(key,new T.Float32BufferAttribute(arr,3));
  if(this.travel.length)g.setAttribute('travel',new T.Float32BufferAttribute(this.travel,2));
  g.setIndex(this.i);const m=new T.Mesh(g,material);m.frustumCulled=false;scene.add(m);return m
 }
}
const base=new Batch(),arch=new Batch(),city=new Batch(),deck=new Batch();
const line=(...args)=>arch.line(...args),box=(...args)=>arch.box(...args);
function tower(x,z,w,h,d,kind){
 if(z< -288 && abs(x)<200) h*=.74;
 const tint=[5+rand()*11,10+rand()*13,24+rand()*19],lit=rand()*.74+.54;
 const accent=[blue,ice,pink,gold,white][Math.floor(rand()*5)];
 let y=0;
 const floors=kind===1?3:1;
 for(let i=0;i<floors;i++){
   const a=x-w/2,b=x+w/2,e=z-d/2,f=z+d/2,t=floors===1?h:i===0?h*.73:i===1?h*.91:h;
   for(const [u,v,s,r] of [[a,e,b,e],[b,e,b,f],[b,f,a,f],[a,f,a,e]]){
    const o=rand(),q=rand(),m=o+(abs(u-s)+abs(v-r))/280,n=q+(t-y)/345;
    city.quad([u,y,v],[s,y,r],[s,t,r],[u,t,v],scale(tint,u===s?.65:1),lit*(u===s?.72:1),[[o,q],[m,q],[m,n],[o,n]]);
    if(kind===2||kind===3)city.line([u,t+.1,v],[s,t+.1,r],.42,accent);
    if(kind===3||kind===4)city.line([u,y,v],[u,t,v],.29,scale(accent,.86));
   }
   city.quad([a,t,e],[b,t,e],[b,t,f],[a,t,f],scale(tint,1.25));y=t;d*=.72;w*=.74;
 }
 if(h>65){
  const p=h+5+rand()*15;
  city.line([x,h,z],[x,p,z],.55,steel);city.line([x,p,z],[x,p+1.7,z],.75,red);
  if(kind===1)city.box(x,h+2,z,w*.56,4,d*.56,accent);
 }
}
for(let l=0;l<3;l++){
 for(let i=-940;i<930;){
   const w=12+rand()*28,h=13+rand()**2*(78+38*l);
   tower(i,-305-l*101-rand()*45,w,h,17+rand()*24,Math.floor(rand()*9));i+=w+rand()*10;
 }
 for(const s of [-1,1])for(let i=-320;i<410;){
   const w=14+rand()*27;
   if(abs(i)>34)tower(s*(383+l*107+rand()*45),i,w,16+rand()**2*(70+35*l),w,Math.floor(rand()*9));i+=w+rand()*7;
 }
}
for(let i=0;i<440;i++){
 const x=rand()*1400-700,z=-293+rand()*6;
 city.box(x,2,z,2+rand()*6,3+rand()*9,8,gun);
 city.line([x,4,z+4],[x+1+rand()*5,4,z+4],.46,rand()<.5?gold:ice);
}
city.mesh();
for(let x=-345;x<345;x+=30){
 base.box(x,21.8,0,30,3.9,28,gun);base.box(x,19.9,0,30,.58,27,steel);
 for(const s of [-1,1]){
   base.box(x,22.7,s*14.09,30,1.4,.25,[15,30,51]);
   base.box(x,23.65,s*14.23,30,.24,.38,s===1?ice:pink);
   base.box(x,20.3,s*14.06,30,.14,.14,blue);
   for(let j=-15;j<15;j+=5){
    base.line([x+j,20.4,s*14.16],[x+j+2.5,22.96,s*14.16],.19,steel);
    base.line([x+j+2.5,22.96,s*14.16],[x+j+5,20.4,s*14.16],.19,steel);
    base.box(x+j,21.28,s*14.3,.35,.31,.22,gold);
   }
 }
}
for(let x=-340;x<=340;x+=68)if(abs(x)>165){
 base.box(x,9.7,0,6,19.4,23,gun);base.box(x,2,0,11,4,30,steel);
 base.box(x,17,0,10,3,27,steel);
 base.box(x,4,0,11.1,.35,30.1,blue);
}
function pylon(X){
 base.box(X,2.4,0,21,4.8,48,gun);base.box(X,4.95,0,19,.46,46,ice);
 base.box(X,5.85,0,17,1.5,44,steel);
 base.box(X,17.75,0,10,4,37,steel);
 for(let s of [-1,1]){
  const col=s===1?ice:hot,trim=s===1?blue:pink;
  const zs=y=>s*(y<24?16.6:(16.6-(y-24)*.104));
  const xs=y=>5.4-.022*y;
  const ws=y=>3.48-y*.012;
  function ring(y,off=0){
   const w=ws(y)+off,b=xs(y)+off,z=zs(y),k=.86;
   return [[-b+k,-w],[b-k,-w],[b,-w+k],[b,w-k],[b-k,w],[-b+k,w],[-b,w-k],[-b,-w+k]].map(([u,v])=>[X+u,y,z+v]);
  }
  const colors=[[22,53,78],[42,89,116],[15,27,50],[37,70,115],[21,47,72],[52,102,131],[14,29,53],[34,74,103]];
  function segment(y,t,off,alpha){
   const a=ring(y,off),b=ring(t,off);
   const batch=y<24?base:arch;
   for(let j=0;j<8;j++){const k=(j+1)%8;batch.quad(a[j],a[k],b[k],b[j],scale(colors[j],alpha))}
  }
  for(const [y,t] of [[6,24],[24,101],[101,106]]){
   segment(y,t,0,y===101?.6:1);
   const batch=y<24?base:arch;
   for(const f of [-1,1]){
    const v=(h,n)=>[X+f*(xs(h)-n),h,zs(h)+s*(ws(h)+.08)];
    batch.line(v(y,1.14),v(t,1.14),.53,scale(trim,.57));
    batch.line(v(y,1.14).map((n,i)=>i===2?n+.06*s:n),v(t,1.14).map((n,i)=>i===2?n+.06*s:n),.24,col);
    const a=(h,k)=>[X+f*(xs(h)+.09),h,zs(h)+k*s];
    batch.line(a(y,0),a(t,0),1.17,scale(trim,.36));
    for(const q of [-1,1])batch.line(a(y,q*1.27),a(t,q*1.27),.19,q===1?ice:pink);
   }
  }
  for(let h=28;h<=102;h+=6){
   segment(h,h+.42,.15,.45);
   const a=ring(h+.46,.17),b=ring(h+.76,.17);
   for(let i=0;i<8;i++)arch.quad(a[i],a[(i+1)%8],b[(i+1)%8],b[i],h%12===4?col:scale(trim,.72),-2);
  }
  for(let j=0;j<8;j++){
   let y=30+j*9.35;
   const detail=h=>[X,h,zs(h)+s*(ws(h)+.13)];
   line(detail(y),detail(y+7.55),.21,s>0?hot:ice);
   line(detail(y+7.77),detail(y+8.3),.28,white);
  }
  box(X,106,zs(106),6.1,.74,4.4,col,-2);
  line([X,106,zs(106)],[X,110,zs(106)],.14,steel);
  box(X,110,zs(106),.75,.85,.78,red,-3);
 }
 box(X,90,0,5.8,4,17,gun);
 for(const f of [-1,1]){
   for(const s of [-1,1]){
    const xp=X+f*3.09;
    arch.quad([xp,89,0],[xp,94,0],[xp,87,10*s],[xp,78,10*s],steel);
    line([xp+f*.1,89,0],[xp+f*.1,80,9*s],.24,ice);
    line([xp+f*.1,93,0],[xp+f*.1,86,10*s],.15,hot);
    line([xp+f*.2,96,0],[xp+f*.2,92,4*s],.35,white);
    line([xp+f*.2,92,4*s],[xp+f*.2,88,0],.35,ice);
   }
 }
}
for(const x of [-116,116])pylon(x);
for(const s of [1,-1]){
 const cable=(x,y)=>[x,y,s*(14-(y-24)*.07)];
 const height=x=>abs(x)<=116?40+60*(x/116)**2:25+75*((254-abs(x))/138)**2;
 for(let x=-254;x<254;x+=2){
   const y=height(x),a=cable(x,y),b=cable(x+2,height(x+2));
   line(a,b,.57,[32,64,105]);line([a[0],y+.46,a[2]],[b[0],b[1]+.46,b[2]],.14,s>0?ice:hot);
   if(x%4===0)line([x,y+.74,a[2]],[x+.48,y+.74,a[2]],.245,white);
   if(x%8===0)line(a,[x,24,s*13.8],.105,s>0?[68,154,192]:[147,65,128]);
 }
 for(const X of [-116,116])for(const f of [-1,1])for(let j=0;j<11;j++){
  const y=65+j*3.12,xx=X+f*(18+j*7.28);
  const a=[X+f*2.6,y,s*(16.6-(y-24)*.104+1)],b=[xx,24.55,s*13.25];
  line(a,b,.135,s>0?[87,183,223]:[205,90,166]);
  line(b,blend(b,a,.052),.21,s>0?ice:hot);
  box(xx,24.9,s*13.25,.8,1.6,.8,steel);
 }
}
const baseMesh=base.mesh();arch.mesh();
for(let x=-345;x<345;x+=30){
 for(const s of [-1,0,1]){
  const z=s*12.35;
  deck.box(x,24.49,z,30,.98,.65,gun);
  deck.box(x,24.98,z,30,.09,.68,s>0?pink:ice);
  deck.box(x,24.25,z,30,.12,.7,s>0?blue:pink);
  if(s){
   deck.line([x-15,25.57,z],[x+15,25.57,z],.083,steel);
   for(let j=-15;j<15;j+=3)deck.line([x+j,25,z],[x+j,25.6,z],.047,steel);
   const a=[x,24.88,z],b=[x,31.18,z-s*.53],c=[x,32.65,z-s*3.18];
   deck.line(a,b,.14,steel);deck.line(b,c,.145,steel);
   deck.line([x,32.23,z-s*2.48],c,.23,white);
   deck.line([x,31.14,z-s*.65],[x,32.23,z-s*2.48],.085,s===1?hot:ice);
  }
  for(let j=-15;j<15;j+=5)deck.box(x+j,24.77,z,.84,.18,.73,s===0?gold:white);
 }
}
deck.mesh();
const paint=new Batch();
for(let x=-350;x<350;x+=10)for(const s of [-1,1])for(const z of [.88,4.31,8,11.76]){
 const dash=z>.9&&z<11;
 paint.quad([x,24,s*z],[x+(dash?4:10),24,s*z],[x+(dash?4:10),24,s*(z+.14)],[x,24,s*(z+.14)],z<1?gold:[138,175,198]);
}
const lanes=paint.mesh();
const cars=[];
for(const s of [-1,1])for(let lane=0;lane<3;lane++)for(let i=0;i<14;i++){
 cars.push({x:(i+rand()*.51)*49-343,z:(2.61+lane*3.73)*s,dir:s,v:18+lane*4.5+rand()*1.8,len:7+rand()*14,col:[gun,[46,60,92],[74,37,66],[38,70,87],[64,92,126]][Math.floor(rand()*5)]});
}
function traffic(){
 const a=new Batch();
 for(const car of cars){
  const {z,v,dir:s,len,col,x}=car;
  const p=(u,h,w)=>[x+u*s,24+h,z+w];
  const body=[[-2.34,.81,.22,.74],[-2.06,1.018,.19,.91],[-1.28,1.045,.17,.95],[1.48,1.035,.17,.86],[2.28,.94,.21,.73],[2.43,.8,.24,.61]];
  for(let j=1;j<body.length;j++){
   const [u,w,h,t]=body[j-1],[U,V,H,T]=body[j];
   a.quad(p(u,t,w),p(u,t,-w),p(U,T,-V),p(U,T,V),scale(col,1.37));
   for(const f of [-1,1]){
    a.quad(p(u,h,f*w),p(u,t,f*w),p(U,T,f*V),p(U,H,f*V),col);
    a.line(p(u,t,f*w),p(U,T,f*V),.031,f>0?[150,92,151]:[79,161,205]);
   }
  }
  a.quad(p(-2.34,.22,-.81),p(-2.34,.74,-.81),p(-2.34,.74,.81),p(-2.34,.22,.81),scale(col,.52));
  a.quad(p(2.43,.24,-.8),p(2.43,.61,-.8),p(2.43,.61,.8),p(2.43,.24,.8),gun);
  a.box(x-2.36*s,24.435,z,.045,.126,.42,[115,145,166]);
  a.box(x-2.34*s,24.24,z,.12,.16,1.64,dark);
  for(const j of [-1,1])for(const axle of [-1.46,1.53]){
   const hub=p(axle,.34,j*1.063);
   a.box(x+axle*s,24.23,z+.88*j,.6,.43,.29,[4,7,15]);
   for(let k=0;k<8;k++){
    const rim=(k,r)=>p(axle+r*cos(k*pi/4),.34+r*sin(k*pi/4),j*1.063);
    a.quad(rim(k,.34),rim(k+1,.34),rim(k+1,.225),rim(k,.225),[3,5,12]);
    a.quad(rim(k,.225),rim(k+1,.225),hub,hub,k%2?steel:gun);
   }
  }
  const win=[9,21,40];
  for(const j of [-1,1]){
   a.quad(p(j*1.98,.86,-.95),p(j*1.98,.86,.95),p(j*.82,1.41,.83),p(j*.82,1.41,-.83),j===1?[26,45,71]:win);
   a.quad(p(-1.98,.86,j*.97),p(1.98,.86,j*.97),p(.82,1.41,j*.83),p(-.82,1.41,j*.83),win);
   a.line(p(-.9,1.42,.84*j),p(1,1.42,.84*j),.044,[100,139,180]);
   a.line(p(2.33,.68,.41*j),p(2.33,.69,.99*j),.12,white);
   a.line(p(-2.38,.69,.45*j),p(-2.38,.69,.93*j),.073,[255,37,44]);
   const c=s>0?[255,25,68]:[93,211,255];
   a.line(p(-2.35,.65,.88*j),p(-len,.54,.88*j),.082,c,scale(c,.26));
   a.line(p(-2.35,.44,.93*j),p(-len*.72,.41,.93*j),.042,s>0?gold:ice,scale(c,.16));
   a.line(p(2.35,.65,.81*j),p(5,.13,.8*j),.055,white,blue);
  }
  a.box(x,25.41,z,1.78,.078,1.73,col);
  a.line(p(-2.39,.62,-.82),p(-2.39,.62,.82),.032,red);
  if(car.z>8||car.z< -8){
   a.line(p(-1,25.39-24,13.92*s-z),p(-len*1.2,1.39,13.92*s-z),.11,s>0?hot:ice,s>0?pink:blue);
  }
  while(a.travel.length<a.p.length*2/3)a.travel.push(x,s*v);
 }
 return a.mesh()
}
// Point lights follow continuous trajectories on a rotating 3-D lattice.
const fleet=traffic();
const N=528,pos=new Float32Array(N*3),colors=new Float32Array(N*3),sizes=new Float32Array(N);
const drones=new T.BufferGeometry();
for(const [k,arr,n] of [['position',pos,3],['tint',colors,3],['diameter',sizes,1]])drones.setAttribute(k,new T.BufferAttribute(arr,n));
const bulbs=new T.Points(drones,new T.ShaderMaterial({uniforms,vertexShader:`
 attribute vec3 tint; attribute float diameter; varying vec3 col;
 uniform float mirror,level;
 void main(){vec3 p=position;if(mirror>0.)p.y=2.*level-p.y;
 vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;
 gl_PointSize=clamp(diameter*360.*projectionMatrix[1][1]/-v.z,2.,14.);col=tint/255.;
 }`,fragmentShader:`
 varying vec3 col;uniform float mirror;
 void main(){float r=length(gl_PointCoord-.5)*2.;
 if(r>1.)discard;gl_FragColor=vec4(mix(col,vec3(1.),.56*(1.-smoothstep(.03,.69,r)))*(1.-.52*smoothstep(.68,1.,r)),1.-mirror*.74);}`}));
bulbs.frustumCulled=false;scene.add(bulbs);
const swarms=Array.from({length:N},(_,i)=>[rand(),rand(),rand()]);
function show(t){
 bulbs.visible=t>=4;if(!bulbs.visible)return;
 const k=t-8;
 for(let i=0;i<N;i++){
  const [u,v,b]=swarms[i],start=smooth((t-4.25-u*.94)/3.48);
  const progress=smooth((k+.17-.3*b)/1.7);
  const a=i*tau/N,spin=a*7+t*.71;
  const angle=i<320?tau*(i%160)/160+(i<160?.08:-.12)*k:tau*(i%104)/104;
  let radius= i<160?52:i<320?46: i<424?38:29;
  radius*=1+.025*sin(t*pi*2);
  if(i>=320)radius/=(abs(cos(angle))+abs(sin(angle)));
  let x=radius*cos(angle),y=radius*sin(angle),z=0;
  if(i>=160&&i<320){const h=.44*sin(k*1.7+.32);z=y*sin(h);y*=cos(h)}
  if(i>=320){const h=sin(k*1.6)*.59*(i<424?1:-1);z=x*sin(h);x*=cos(h)}
  const az=.53-.205*k;
  const r=30+23*sin(3*a+t*.9);
  const X=mix(7+76*cos(spin)*(.52+.48*b),x,progress);
  const Y=mix(r*sin(spin)+14*cos(2*spin+k),y,progress);
  const Z=mix(47*sin(spin*2+a),z,progress);
  const at=[X*cos(az)+Z*sin(az),132+Y,Z*cos(az)-X*sin(az)];
  const origin=[-80+200*v,28+u*16,(i%2?1:-1)*(11+5*b)];
  const loc=blend(origin,at,start);
  loc[1]+=sin(start*pi)*(13+v*26);loc[2]+=sin(start*pi)*24*sin(a*17+t);
  pos.set(loc,i*3);
  const phase=.5+.5*cos(angle*4-2*pi*t);
  const rgb=i<160?blend(ice,[98,146,255],.5+.5*cos(angle*3+t)):i<320?blend([171,112,255],hot,.5+.5*cos(2*angle+t)):i<424?hot:ice;
  colors.set(scale(rgb,(.78+.42*phase)*smooth((t-4-u*1.22)/.65)),i*3);
  sizes[i]=mix(.27,1.33,start)*(.85+.45*phase)+(i%13===0?.55:0);
 }
 for(const a of Object.values(drones.attributes))a.needsUpdate=true;
}
function shot(frame){
 const act=Math.floor(frame/96),u=(frame%96)/96;
 let eye,aim,fov;
 if(act===0){
  eye=[-262+120*u,6.3-3.5*u,211-76*u];aim=[-51-23*u,33+10*u,0];fov=43+6*u;
 }else if(act===1){
  eye=[-207+275*u,28.6-2.36*sin(pi*u)+2.2*u**4,5.45+2.55*cos(tau*u+.2)];
  aim=[eye[0]+71,31.3+4*cos(tau*u-1.48)+10*u**4,4-4.2*sin(tau*u)];
  fov=67-5*u;
 }else{
  const az=.53-.82*u,r=318+142*u;
  eye=[sin(az)*r,90+41*u,cos(az)*r];aim=[0,77-7*u,0];fov=43-5*u;
 }
 cam.position.set(...eye);cam.lookAt(...aim);cam.fov=fov;cam.updateProjectionMatrix();cam.updateMatrixWorld();
 const dir=cam.getWorldDirection(new T.Vector3());
 return [frame,360*cam.projectionMatrix.elements[5],Math.asin(dir.y),Math.atan2(dir.x,-dir.z),...eye,act];
}
const canvas=document.createElement('canvas');canvas.width=W;canvas.height=140;
const ctx=canvas.getContext('2d');
function letters(txt,x,y,font,spacing,c){
 ctx.font=font;ctx.fillStyle=c;
 for(const l of txt){ctx.fillText(l,x,y);x+=ctx.measureText(l).width+spacing}
}
ctx.fillStyle='#5ffaff';ctx.fillRect(83,20,43,3);ctx.fillStyle='#ff3889';ctx.fillRect(130,20,10,3);
letters('CYBER HARBOR BRIDGE',81,76,'bold 42px "Liberation Sans"',4.4,'#f1fcff');
letters('—  Procedural Three.js',82,111,'20px "Liberation Sans"',3.1,'#94ecff');
window.film=async frames=>{
 await fetch('/title',{method:'POST',body:ctx.getImageData(0,0,W,140).data});
 let last;
 for(const f of frames){
  const buf=new ArrayBuffer(32+W*H*4);
  new Float32Array(buf,0,8).set(shot(f));
  const run=f>=96&&f<192;
  level.value=run?24:0;clock.value=f/24;show(clock.value);

  lanes.visible=run;baseMesh.visible=!run;
  renderer.clear();mirror.value=0;renderer.render(scene,cam);
  lanes.visible=false;mirror.value=1;renderer.render(scene,cam);
  gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(buf,32));

  await last;last=fetch('/frame',{method:'POST',body:buf});
 }
 await last;
}
