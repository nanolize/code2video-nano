import * as T from './three.module.js'
const pi=Math.PI,tau=2*pi,{sin,cos,sqrt,abs,max,min,exp,pow}=Math, V=T.Vector3
const vec=(...x)=>new V(...x), lerp=(a,b,t)=>a+(b-a)*t, clamp=v=>min(1,max(v,0)), smooth=v=>clamp(v)**2*(3-2*clamp(v))
let seed=152204
function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,16/9,.12,125)
scene.background=new T.Color(0.072,0.093,0.126)
const group=new T.Group(); scene.add(group)
const time={value:0},coda={value:0}
const vertex=`
attribute vec3 tint;
varying vec3 p,n,c;
varying float haze;
void main(){
 vec4 m=modelMatrix*vec4(position,1.);
 p=m.xyz;
 n=mat3(modelMatrix)*normal;
 c=tint;
 float d=length(cameraPosition-p);
 haze=smoothstep(5.,66.,d)*.80;
 gl_Position=projectionMatrix*viewMatrix*m;
}`
const head=`varying vec3 p,n,c;
varying float haze;
uniform float time,coda;
vec3 fog(vec3 col){
 return mix(col,vec3(.14,.184,.223),haze*.83);
}`
const stone=new T.ShaderMaterial({vertexShader:vertex,fragmentShader:head+`
void main(){
 gl_FragColor=vec4(fog(c),step(0.,p.y));
}`})
// Reflection probe with skylights, shadow gaps and gallery windows, generated in linear radiance.
function probe(){
 const size=256, faces=[]
 for(let f=0;f<6;f++){
  const data=new Uint8Array(size*size*4)
  for(let i=0;i<size*size;i++){
   const u=(i%size+.5)/size*2-1,v=((i/size|0)+.5)/size*2-1
   let [x,y,z]=[[1,-v,-u],[-1,-v,u],[u,1,v],[u,-1,-v],[u,-v,1],[-u,-v,-1]][f]
   let m=1/sqrt(x*x+y*y+z*z);x*=m;y*=m;z*=m
   const a=Math.atan2(x,z), band=(v,w)=>exp(-v*v/(w*w)), rect=(v,w,s)=>smooth((w-abs(v))/s+.5)
   const window=rect(cos(7*a+.45),.43,.27)*rect(y-.24,.365,.09)
   const soft=band(y-.51,.26)*(.56+.37*cos(3*a-.8))
   let lum=.053+.07*y+.16*band(y+.66,.21)+soft+window*(.18+.26*cos(4*a))+.17*band(y+.24,.07)*(.6+.45*sin(5*a))
   lum+=rect(y-.59,.11,.04)*rect(cos(3*a),.7,.12)*.72
   lum+=band(y-.03,.028)*.31+band(y+.71+.12*cos(2*a),.113)*(.17+.12*cos(5*a))
   lum+=rect(y-.85,.06,.06)*(.42+.4*sin(a*3))
   lum+=rect(cos(a*6),.37,.22)*band(y+.39,.19)*(.18+.13*cos(3*a))+.04*band(y+.9,.17)
   lum+=1.2*band(1-(x*.47+y*.79+z*.394),.022)+.77*band(1-(-x*.79+y*.56-z*.25),.051)
   const cool=max(0,sin(2*a-.25))*.35
   data[4*i]=clamp(lum*(1-cool*.46))*255
   data[4*i+1]=clamp(lum*(.94+cool*.09))*255
   data[4*i+2]=clamp(lum*(.83+cool))*255
   data[4*i+3]=255
  }
  faces.push(new T.DataTexture(data,size,size))
 }
 const tex=new T.CubeTexture(faces);tex.needsUpdate=true;tex.generateMipmaps=false;tex.minFilter=T.LinearFilter
 return tex
}
const metal=new T.ShaderMaterial({uniforms:{env:{value:probe()},time,coda},vertexShader:vertex,fragmentShader:head+`
uniform samplerCube env;
void main(){
 vec3 N=normalize(n),V=normalize(cameraPosition-p);
 float s=sign(p.y);
 N.y*=s; V.y*=s;
 vec3 r=reflect(-V,N);
 float fres=pow(1.-abs(dot(N,V)),3.);
 vec3 room=textureCube(env,normalize(r+vec3(.021*p.x,.018*(abs(p.y)-4.),.025*p.z))).rgb;
 float pearl=step(.89,c.b);
 float key=dot(r,normalize(vec3(-.58,.72,.46)));
 float fill=dot(r,normalize(vec3(.64,.45,-.71)));
 float spec=pow(max(0.,key),140.)+pow(max(0.,fill),95.);
 float lobe=pow(max(0.,key),14.)+pow(max(0.,fill),11.);
 float spot=sin(p.x*.65+time*2.1+p.z*.37);
 float light=.89+.169*spot+.152*coda;
 vec3 gold=(room*1.23+vec3(.147,.104,.041)+lobe*.45)*c;
 gold+=vec3(.14,.079,.016)*max(0.,N.y);
 gold+=vec3(.88,.53,.2)*fres*(.6+room.r);
 vec3 ivory=c*(.585+.244*N.y-.15*N.x)+room*.268+fres*.35;
 vec3 col=mix(gold*light,ivory*(.874+.086*spot+.038*coda),pearl);
 col+=vec3(1.,.98,.82)*spec*1.8+smoothstep(.77,1.,room.r)*vec3(.34,.38,.46);
 col*=1.-.37*smoothstep(14.,18.,-p.z);
 gl_FragColor=vec4(mix(col,vec3(.16,.19,.22),haze*.63),step(0.,p.y));
}`})
const brass=[.82,.55,.24], gold=[1.08,.777,.303], ivory=[1,.97,.91]
const scale=(c,s)=>c.map(x=>x*s), add=(a,b,s=1)=>a.map((x,i)=>x+b[i]*s)
const posY=[0,1,0],negY=[0,-1,0]
class MeshBatch{
 constructor(material=stone){this.mat=material;this.data=[];this.indices=[]}
 point(p,n,c){this.data.push(...p,...n,...c);return this.data.length/9-1}
 face(a,b,c,d){this.indices.push(a,b,c,a,c,d)}
 quad(a,b,c,d,col,n=posY){
  const i=this.point(a,n,col);this.point(b,n,col);this.point(c,n,col);this.point(d,n,col);this.face(i,i+1,i+2,i+3)
 }
 box(x,y,z,w,h,d,c){
  let l=x-w/2,r=x+w/2,u=y+h/2,b=y-h/2,f=z+d/2,k=z-d/2
  this.quad([l,b,f],[r,b,f],[r,u,f],[l,u,f],c,[0,0,1])
  this.quad([r,b,k],[l,b,k],[l,u,k],[r,u,k],scale(c,.93),[0,0,-1])
  this.quad([r,b,f],[r,b,k],[r,u,k],[r,u,f],scale(c,.73),[1,0,0])
  this.quad([l,b,k],[l,b,f],[l,u,f],[l,u,k],scale(c,.85),[-1,0,0])
  this.quad([l,u,f],[r,u,f],[r,u,k],[l,u,k],scale(c,1.32))
  this.quad([r,b,f],[l,b,f],[l,b,k],[r,b,k],scale(c,.54),negY)
 }
 // Turn a profile about the vertical axis. Each level carries its own light value.
 lathe(x,y,z,levels,count=48,flutes=0){
  let base=this.data.length/9
  for(let j=0;j<=count;j++){
   const a=j/count*tau, dx=sin(a), dz=cos(a),f=flutes?cos(flutes*a):0
   for(let k=0;k<levels.length;k++){
    const [h,r,col]=levels[k],rad=r*(1+f*.017)
    const t=a+(flutes?.62*sin(a*flutes):0)
    const nx=sin(t),nz=cos(t)
    let c=col
    if(this.mat===stone){
     const light=max(0,-Math.sign(x)*nx*.86+nz*.4)
     c=scale(c,(.44+.67*light+.27*max(0,-nz))*(1+.22*f))
    }
    const i=this.point([x+dx*rad,y+h,z+dz*rad],[nx,0,nz],c),l=levels.length
    if(j&&k)this.face(i-l-1,i-1,i,i-l)
   }
  }
 }
 cyl(x,y,z,r,h,c,N=48){this.lathe(x,y,z,[[0,.001,c],[0,r,c],[h,r,c],[h,.001,c]],N)}
 // Ring in the XY plane with a rolled edge
 hoop(x,y,z,r,t,c,N=112,M=8,start=0,end=tau){
  for(let j=0;j<=N;j++){
   const a=lerp(start,end,j/N),u=cos(a),v=sin(a)
   for(let k=0;k<=M;k++){
    const b=k/M*tau,rad=r+t*cos(b)
    let i=this.point([x+u*rad,y+v*rad,z+sin(b)*t],[u*cos(b),v*cos(b),sin(b)],c)
    if(j&&k)this.face(i-M-2,i-1,i,i-M-1)
   }
  }
 }
 ball(x,y,z,r,c,N=48,M=32){
  for(let j=0;j<=N;j++){
   const u=cos(tau*j/N),v=-sin(tau*j/N)
   for(let k=0;k<=M;k++){
    const h=pi*(k/M-.5),n=[u*cos(h),sin(h),v*cos(h)]
    let i=this.point(add([x,y,z],n,r),n,c)
    if(j&&k)this.face(i-M-2,i-1,i,i-M-1)
   }
  }
 }
 build(parent=group){
  let geo=new T.BufferGeometry(),buf=new T.InterleavedBuffer(new Float32Array(this.data),9)
  ;['position','normal','tint'].forEach((key,i)=>geo.setAttribute(key,new T.InterleavedBufferAttribute(buf,3,3*i)))
  geo.setIndex(this.indices)
  const mesh=new T.Mesh(geo,this.mat);parent.add(mesh);this.data=[];this.indices=[]
  return mesh
 }
}
const arch=new MeshBatch(),trim=new MeshBatch(metal),black=[.059,.074,.085],slate=[.115,.142,.157],edge=[.25,.26,.245],warm=[1.32,1.04,.629],sky=[.69,.815,.89]
const lights=[],spots=[]
function gallery(){
 // Travertine relief and luminous clerestory panels
 for(let side of [-1,1]){
  for(let z=-18;z<=30;z+=6){
   const x=side*14.5
   arch.box(side*21,7.8,z,1,15.6,6,[.065,.082,.1])
   for(let j=-2;j<=2;j++){
    const zz=z+j*1.1
    arch.box(side*20.35,7.5,zz,.34,14.8,1.06,scale(slate,.82+random()*.36))
    if(j===0||abs(j)===2)arch.box(side*20.14,7,zz,.1,12.5,.1,scale(sky,.55))
   }
   arch.box(side*19.8,.65,z,.9,1.3,6,black)
   arch.box(side*19.45,1.35,z,.36,.08,6,warm)
   // Ribbed columns and bronze collars
   arch.lathe(x,0,z,[[0,1.41,black],[.19,1.41,slate],[.26,1.35,edge],[.35,1.26,slate],[.79,1.24,black],[.87,1.16,edge],[.95,1.09,slate]])
   trim.cyl(x,.27,z,1.365,.055,brass)
   arch.cyl(x,.84,z,1.185,.048,warm)
   arch.lathe(x,0,z,[[.92,1.11,[.59,.454,.278]],[1.48,1.1,[.37,.329,.26]],[2.7,1.09,scale(slate,1.66)],[6.7,1.06,slate],[11,1.04,scale(slate,1.48)],[13.9,1.04,[.46,.49,.48]]],160,32)
   trim.cyl(x,1.01,z,1.14,.11,brass)
   arch.cyl(x,13.84,z,1.23,.24,edge)
   arch.cyl(x,14.08,z,1.45,.39,slate)
   arch.box(x,14.46,z,2.96,.33,6,black)
   arch.box(x-side*1.49,14.4,z,.042,.059,6,warm)
   lights.push([x-side*.94,1.1,z,1.7,.27])
  }
 }
 // Stepped ceiling cassettes and bronze-edged light wells
 for(let j=-4;j<=4;j++) for(let i=-4;i<=5;i++){
  const x=j*4.8,z=3+i*6
  arch.box(x,15.86,z,4.8,.3,6,[.087,.11,.135])
  arch.box(x-2.24,15.12,z,.32,1.36,6,slate)
  arch.box(x,15.09,z-2.84,4.8,1.42,.32,slate)
  for(let s of [-1,1]){
   arch.box(x+s*1.99,15.47,z,.12,.48,5.52,edge)
   arch.box(x,15.47,z+s*2.58,4.1,.48,.12,edge)
   arch.box(x+s*1.92,15.52,z,.035,.12,5.1,scale(warm,.62))
  }
  if(abs(j)<3)arch.box(x,15.56,z,1.54,.25,3.7,scale(sky,.5))
 }
 // End wall and monumental recessed sun dial
 arch.box(0,8,-21.4,44,16,1,black)
 for(let j=-32;j<=32;j++){
  const x=j*.66, d=abs(x)
  const l=d<6?.54+.19*cos(x*.7):.8+.65*cos(x*1.4)
  arch.box(x,7.6,-20.7,.633,15.2,.6,scale(slate,l))
  arch.box(x-.29,7.6,-20.32,.055,15.2,.18,scale(edge,l*.72))
 }
 for(let s of [-1,1]){
  for(let i=0;i<3;i++){
   const x=s*(6.13+i*.51)
   arch.box(x,7.5,-19.87,.43,15,.95,scale(slate,1.28-i*.19))
   arch.box(x-s*.216,7.5,-19.34,.055,15,.085,scale(warm,.85))
  }
  for(let j=0;j<3;j++){
   const x=(9.5+j*3.7)*s
   arch.box(x,7.4,-19.88,1.7,14.8,1.1,black)
   arch.box(x,7.75,-19.29,.67,13.7,.08,scale(sky,.57))
   arch.box(x,7.7,-19.11,.12,13.8,.05,slate)
   lights.push([x,7,-19,6,.126])
  }
 }
 arch.box(0,.43,-19.45,42,.86,2,black)
 arch.box(0,.87,-18.49,42,.039,.17,scale(warm,.49))
 for(let [r,t] of [[5.58,.095],[5.27,.03],[4.53,.04],[4.28,.088],[1.12,.048]])trim.hoop(0,7.7,-19,r,t,brass,160)
 arch.hoop(0,7.7,-19.1,5.34,.039,scale(warm,.67),160,5)
 for(let j=0;j<120;j++){
  const a=j*pi/60,r=4.94,h=j%5===0?.6:.215
  let p=(r,b)=>[r*sin(a)+b*cos(a),7.7+r*cos(a)-b*sin(a),-18.97]
  arch.quad(p(r-h/2,-.024),p(r+h/2,-.024),p(r+h/2,.024),p(r-h/2,.024),scale(warm,j%5===0?.9:.48))
 }
 trim.ball(0,7.7,-18.9,.64,gold)
 trim.box(0,7.7,-19,.064,11,.06,gold)
 lights.push([0,7.7,-18.7,10,.13])
 // Twin bridge and individual suspension points
 for(let s of [-1,1]){
  arch.box(0,13.16,s*1.36,21,.36,.47,black)
  trim.box(0,12.97,s*1.36,21,.065,.52,brass)
  arch.box(0,13.18,s*1.36+.24,20.9,.04,.037,warm)
  for(let j=-2;j<=2;j++)trim.cyl(j*4.8,13.27,s*1.36,.083,2.25,brass,12)
 }
 for(let j=-2;j<=2;j++)arch.box(j*4.8,13.37,0,.23,.19,3.61,slate)
 for(let s of [-1,1])for(let z of [-10,-3,5,13]){
  let x=s*(z===5?9.7:11.4)
  arch.cyl(x,14.08,z,.48,.62,black)
  trim.cyl(x,14,z,.48,.083,brass)
  arch.cyl(x,13.96,z,.385,.05,[1.45,1.37,1.12])
  spots.push([x,13.94,z]); lights.push([x,13.87,z,2.65,.74])
 }
}
const rings=[],bobs=[]
function armillary(x,z){
 const s=Math.sign(x)
 arch.lathe(x,0,z,[[0,2.54,black],[.16,2.54,slate],[.23,2.4,edge],[.29,2.36,black],[.56,2.3,slate],[.59,2.26,edge],[.59,.003,slate]])
 trim.cyl(x,.15,z,2.555,.05,brass)
 arch.cyl(x,.48,z,2.325,.046,warm)
 trim.cyl(x,.55,z,.58,.22,brass)
 trim.cyl(x,.75,z,.13,.63,brass,16)
 for(let j=0;j<4;j++){
  const r=2.36-j*.425,m=new MeshBatch(metal)
  m.hoop(0,0,0,r,j===0?.083:.062,gold,100,8)
  if(j%2===0)m.hoop(0,0,0,r-.133,.016,brass,96,5)
  for(let k of [-1,1]){
   m.ball(0,r*k,0,.126,brass,14,10)
   m.cyl(0,r*k-.22,0,.041,.44,gold,10)
   m.ball(r*k,0,0,.123,k===1?ivory:gold,16,10)
  }
  if(j===3){
   m.cyl(0,-r,0,.033,2*r,brass,10)
   m.ball(0,0,0,.38,gold,32,20)
  }
  const mesh=m.build()
  mesh.position.set(x,3.62,z)
  rings.push({mesh,s,j,z})
 }
 lights.push([x,.63,z,3,.24])
}
function pendulums(){
 for(let s of [1,-1]){
  const m=new MeshBatch(metal)
  m.ball(0,0,0,.535,s>0?gold:ivory,44,28)
  m.lathe(0,0,0,[[.492,.204,brass],[.531,.192,gold],[.56,.127,gold],[.62,.095,brass],[.633,.063,brass],[.71,.053,gold],[.715,.001,gold]],22)
  m.cyl(0,-.555,0,.083,.045,brass,12)
  const model=m.build()
  for(let i=0;i<18;i++){
   const x=(i-8.5)*1.117+s*.274,z=s*1.36
   const mesh=i===0?model:model.clone()
   if(i)group.add(mesh)
   trim.cyl(x,12.72,z,.116,.29,brass,12)
   bobs.push({x,z,s,i,mesh})
  }
 }
}
gallery()
for(let x of [-11.83,11.83])for(let z of [-7.9,3.65])armillary(x,z)
pendulums()
arch.build();trim.build()
// Soft light volumes, flares, and antialiased cable ribbons
const fx=new T.ShaderMaterial({transparent:true,blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,
 vertexShader:`attribute vec3 tint;attribute vec3 info;varying vec3 v,c;
 void main(){v=info;c=tint;gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}`,
 fragmentShader:`varying vec3 v,c;
 void main(){
 float a;
 if(v.z<.5){
   float r2=dot(v.xy,v.xy);
   a=max(0.,1.-r2); a=a*a/(1.+12.*r2)+.85*exp(-r2*120.);
 }else if(v.z<1.5){
   float t=1.-v.y;
   float b=max(0.,1.-v.x*v.x);
   a=b*b*(.46+1.29*t*t)*smoothstep(0.,.095,t);
 }else{
   a=1.-smoothstep(.0,1.,abs(v.x));
 }
 gl_FragColor=vec4(c*a,1.);
 }`})
const stream=new Float32Array(9*4*240),attrib=new T.InterleavedBuffer(stream,9).setUsage(T.DynamicDrawUsage),g=new T.BufferGeometry(),idx=[]
;['position','info','tint'].forEach((key,i)=>g.setAttribute(key,new T.InterleavedBufferAttribute(attrib,3,i*3)))
for(let i=0;i<stream.length/9;i+=4)idx.push(i,i+1,i+2,i,i+2,i+3)
g.setIndex(idx)
const sheet=new T.Mesh(g,fx);sheet.frustumCulled=false;group.add(sheet)
let idx0,side,up,lens
function vertexFX(p,u,v,k,c){
 stream.set([p.x,p.y,p.z,u,v,k,...c],idx0);idx0+=9
}
function flare(p,r,c,aspect=1){
 const h=side.clone().multiplyScalar(r),v=up.clone().multiplyScalar(r*aspect)
 for(let [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]])
  vertexFX(p.clone().addScaledVector(h,a).addScaledVector(v,b),a,b,0,c)
}
function ribbon(a,b,wa,wb,c,type){
 const dir=b.clone().sub(a).cross(camera.position.clone().sub(a)).normalize()
 vertexFX(a.clone().addScaledVector(dir,-wa),-1,0,type,c)
 vertexFX(a.clone().addScaledVector(dir,wa),1,0,type,c)
 vertexFX(b.clone().addScaledVector(dir,wb),1,1,type,c)
 vertexFX(b.clone().addScaledVector(dir,-wb),-1,1,type,c)
}
function dust(){
 const pts=[],colors=[]
 for(let j=0;j<2450;j++){
  const x=random()*30-15,y=random()*13,z=random()*28-16
  pts.push(x,y,z);colors.push(random()**3,random(),random())
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(pts,3));geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 const mat=new T.ShaderMaterial({uniforms:{time},transparent:true,depthWrite:false,blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor,
 vertexShader:`attribute vec3 color;varying float c;uniform float time;
 void main(){vec3 p=position;p.y+=time*.067;p.x+=.18*sin(time*.75+p.z);vec4 q=modelViewMatrix*vec4(p,1.);
 gl_Position=projectionMatrix*q;gl_PointSize=clamp((24.+color.y*16.)/-q.z,1.,4.);
 c=color.x*(.15+.12*sin(p.x*2.+time*2.))*smoothstep(1.,7.,-q.z);}`,
 fragmentShader:`varying float c;void main(){vec2 d=gl_PointCoord-.5;gl_FragColor=vec4(vec3(1.,.83,.54)*c*max(0.,1.-4.*dot(d,d)),1.);}`})
 group.add(new T.Points(geo,mat))
}
dust()
const mirror=group.clone();mirror.scale.y=-1;scene.add(mirror)
const linked=[...bobs,...rings].map(({mesh})=>[mesh,mirror.children[group.children.indexOf(mesh)]])
// The suspension winches vary the effective length while the two banks
// swing in depth. Cache paths for the whole performance so clearance can
// be solved across time, independent of frame submission order.
function pathAt(f){
 const t=f/24
 const merge=smooth((t-8.06)/2.68),helix=smooth((t-2.45)/2.27)
 return bobs.map(({x,z,s,i})=>{
  const a=(i-8.5)/17
  const theta=(pi*2.72+helix*.49)*a-pi*t+.162*t*a+.34
  const phase=theta+(s===1?0:lerp(1.45,pi,helix))
  const yy=3.54+(1.18+.28*helix)*sin(phase)
  const zz=lerp(z+.97*cos(phase),1.59*cos(phase),helix)
  const amp=1.25+.59*merge
  const crest=3.62+amp*cos(x*.339-(t-10.86)*1.42)
  const y=lerp(yy,crest+s*.41,merge)
  const depth=lerp(zz,s*.69+1.36*sin(x*.339-(t-10.86)*1.42),merge)
  return vec(x,y,depth)
 })
}
const paths=Array.from({length:288},(_,f)=>pathAt(f))
function separate(){
 // Only adjacent cables on opposite banks are closer than one diameter.
 // At each near pass, distribute a rounded detour over the approach and exit.
 for(let pass=0;pass<16;pass++){
  let corrected=false
  for(let i=0;i<18;i++)for(let j=i+18;j<=Math.min(i+19,35);j++){
   let closest=1.096**2,at=-1
   for(let f=0;f<288;f++){
    const d=paths[f][i].distanceToSquared(paths[f][j])
    if(d<closest){closest=d;at=f}
   }
   if(at<0)continue
   corrected=true
   const q=paths[at][i].clone().sub(paths[at][j]),dx=q.x
   q.x=0
   const change=.5*(sqrt(1.104**2-dx**2)-q.length())
   q.normalize()
   for(let k=-14;k<=14;k++){
    const weight=change*(1+cos(k*pi/14))*.5, pair=paths[at+k]
    pair[i].addScaledVector(q,weight);pair[j].addScaledVector(q,-weight)
   }
  }
  if(!corrected)return
 }
}
separate()
for(const frame of paths)for(let i=0;i<18;i++)for(let j=18;j<36;j++){
 if(frame[i].distanceTo(frame[j])<1.07)throw Error('Insufficient sphere clearance')
}
function setup(f){
 const t=f/24,u=(f%96)/96,act=Math.floor(f/96)
 let target
 if(act===0){
  camera.position.set(0,1.24+u*.47,28.6-9.4*u);target=vec(0,3.09+.38*u,0);camera.fov=42
 }else if(act===1){
  camera.position.set(11.1-16.6*u,4.2+1.66*sin(pi*u)-1.8*u,9.8+1.75*u)
  target=vec(2.54-4.85*u,3.62-.37*u,0);camera.fov=40
 }else{
  camera.position.set(-10.7+6.95*u,8.25+4.49*u,12.6+14*u);target=vec(-1.8+2.75*u,3.14+.32*u,-.3-1.1*u);camera.fov=45.5
 }
 camera.lookAt(target);camera.updateProjectionMatrix();camera.updateMatrixWorld()
 side=vec().setFromMatrixColumn(camera.matrixWorld,0);up=vec().setFromMatrixColumn(camera.matrixWorld,1)
 lens=360/Math.tan(camera.fov*pi/360)
 time.value=t;coda.value=smooth((t-8)/2.5)
 idx0=0
 const merge=coda.value,helix=smooth((t-2.45)/2.27)
 for(const [index,{x,z,s,mesh}] of bobs.entries()){
  const p=paths[f][index],anchor=vec(x,12.74,z),dir=anchor.clone().sub(p).normalize()
  mesh.position.copy(p);mesh.quaternion.setFromUnitVectors(vec(0,1,0),dir)
  const w=max(.013,camera.position.distanceTo(p)*1.07/lens)
  ribbon(anchor,p.clone().addScaledVector(dir,.645),w,w,scale([.86,.743,.53],min(.9,.016/w)),2)
  const intensity=pow(max(0,cos(x*1.32+t*pi)),14)
  if(s>0){
   let glint=p.clone().addScaledVector(camera.position.clone().sub(p).normalize().add(vec(-.58,.72,.46)).normalize(),.55)
   flare(glint,.8,scale([1,.72,.32],.13+.27*intensity+.17*merge))
   if(intensity>.03)flare(glint,1.36,scale([1,.78,.43],intensity*.69),.033)
  }
 }
 for(const {mesh,s,j,z} of rings){
  mesh.rotation.order='YXZ'
  mesh.rotation.set(.19*sin(t+j)+j*.246,s*(-.59+.21*sin(t*.76+z)+j*.69+t*(.127+j*.215)*(j%2?-1:1)),t*.36+j*.4)
 }
 for(let [x,y,z,r,l] of lights)flare(vec(x,y,z),r,scale([1,.77,.46],l))
 const pools=[]
 for(let [x,y,z] of spots){
  const s=Math.sign(x),swing=sin(t*.84+helix*.62+z*.45+s*.48),q=vec(x,y,z)
  const dest=vec(x*.16+swing*3.37,-.24,z-2.55+cos(t*.84+x)*1.65)
  const width=2.43+.5*sin(z)+merge*.49, v=(.196+.039*merge)*(1-.18*merge*(s<0?1:0))*(.95+.17*swing)
  const col=scale(z===-3||z===13?[.74,.872,1]:[1,.853,.59],v)
  ribbon(q,dest,.22,width,col,1)
  ribbon(q,dest,.49,width*1.85,scale(col,.41),1)
  pools.push(dest.x,dest.z,width,v)
 }
 g.setDrawRange(0,idx0/6);attrib.needsUpdate=true
 for(const [a,b] of linked){b.position.copy(a.position);b.quaternion.copy(a.quaternion)}
 return [f,lens,...camera.position.toArray(),...side.toArray(),...up.toArray(),...camera.getWorldDirection(vec()).toArray(),...pools]
}
window.film=async function(id,f,w,h){
 const renderer=new T.WebGLRenderer({antialias:false,alpha:true,premultipliedAlpha:false,preserveDrawingBuffer:false})
 renderer.setSize(w,h)
 const gl=renderer.getContext(),buf=new ArrayBuffer(w*h*4+256),pixels=new Uint8Array(buf,256),header=new Float32Array(buf,0,64)
 while(f>=0){
  header.set(setup(f))
  renderer.render(scene,camera)
  gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
  const reply=await fetch('/'+id+'/'+f,{method:'POST',body:buf})
  f=+(await reply.text())
 }
 renderer.dispose()
}
