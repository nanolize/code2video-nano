import * as T from './three.module.js'
import {optics} from './light.js'
const PI=Math.PI, tau=2*PI, sin=Math.sin,cos=Math.cos, v=(...a)=>new T.Vector3(...a)
const clamp=a=>Math.min(1,Math.max(0,a)), ease=a=>(a=clamp(a),a*a*(3-2*a)), mix=(a,b,t)=>a+t*(b-a)
let seed=909101
const rand=(a=0,b=1)=>a+(b-a)*((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
const brass=[.68,.284,.066], gold=[1.01,.526,.128], edge=[1.19,.716,.264], copper=[.55,.164,.045], dark=[.108,.042,.023], blue=[.014,.089,.103],jade=[.013,.198,.176], enamel=[.017,.254,.282], bone=[.84,.72,.45]
const rock=[.026,.074,.089,1],stone=[.083,.151,.16,1], amber=[6.2,2.41,.39,2],hot=[10.5,5.56,1.41,2],aqua=[.13,3.07,3.24,2],mint=[.46,4.6,3.6,2], windowGold=[3.65,1.37,.18,2], glass=[.037,.58,.64,3],bubble=[.1,.1,.1,4]
const mat=(c,k)=>[c[0],c[1],c[2],k]
let lens
const geo=new Map()
function shape(key,make){if(!geo.has(key))geo.set(key,make());return geo.get(key)}
const q=new T.Quaternion(),m=new T.Matrix4(),E=new T.Euler()
const turn=(x=0,y=0,z=0)=>[x,y,z]
const axial=[PI/2,0,0],cross=[0,0,PI/2],unit=[1,1,1],origin=[0,0,0]
const circle=(a,r,h=0)=>[sin(a)*r,h,cos(a)*r]
const plus=(p,d)=>p.map((n,i)=>n+d[i])
const cyl=(n=32,k=1)=>shape('c'+k+'|'+n,()=>new T.CylinderGeometry(k,1,1,n))
const sphere=(n=20)=>shape('s'+n,()=>new T.SphereGeometry(1,n,Math.ceil(n*.65)))
const box=()=>shape('b',()=>new T.BoxGeometry())
const tor=(k,n=56,arc=tau)=>shape('t'+k+'|'+n+'|'+arc,()=>new T.TorusGeometry(1,k,8,n,arc))
const ball=(n=0)=>shape('i'+n,()=>new T.IcosahedronGeometry(1,n))
const lathe=(path,n=32,arc=tau)=>shape('l'+path.join()+'|'+n+'|'+arc,()=>new T.LatheGeometry(path.map(p=>new T.Vector2(...p)),n,0,arc))
class Batch extends T.Group{
 constructor(parent,xyz=origin,rot=origin,scale=1){
   super();parent?.add(this);this.position.set(...xyz);this.rotation.set(...rot);this.scale.setScalar(scale)
   this.batch=new Map()
 }
 put(g,c,p=origin,s=unit,r=origin){
   let k=c[3]||0,layer=k===3||k===4?1:(k===11?2:k===12?3:0)
   let id=g.id*4+layer, a=this.batch.get(id)
   if(!a){a={g,layer,ms:[],colors:[]};this.batch.set(id,a)}
   if(r.isQuaternion)q.copy(r);else q.setFromEuler(E.set(...r,'YXZ'))
   m.compose(v(...p),q,v(...s));a.ms.push(m.clone());a.colors.push(new T.Color(c[0]+k*16,c[1],c[2]))
 }
 finish(){
   for(const {g,layer,ms,colors} of this.batch.values()){
     let obj=new T.InstancedMesh(g,layer===2?lens.lightBeam:layer===1?lens.trans:lens.basic,ms.length)
     ms.forEach((m,i)=>{obj.setMatrixAt(i,m);obj.setColorAt(i,colors[i])})
     if(layer)obj.layers.set(1)
     if(layer===1||layer===2){obj.frustumCulled=false;obj.renderOrder=layer===1?2:1}
     this.add(obj)
   }
   this.batch.clear()
   for(let child of this.children)if(child.batch)child.finish()
 }
 box(c,p,s,r){this.put(box(),c,p,s,r)}
 orb(c,p,s,n=16,r){this.put(sphere(n),c,p,typeof s==='number'?[s,s,s]:s,r)}
 col(c,p,r,h,k=1,n=32,a){this.put(cyl(n,k),c,p,[r,h,r],a)}
 disk(c,p,r,h,n=32){this.col(c,p,r,h,1,n,axial)}
 ring(c,p,r,d,rot=axial,n=56,arc=tau){this.put(tor(Math.max(.002,Math.round(1000*d/r)/1000),n,arc),c,p,[r,r,r],rot)}
 rod(c,a,b,s,n=10,k=1){
   let A=v(...a),B=v(...b),L=B.clone().sub(A)
   this.col(c,A.lerp(B,.5).toArray(),s,L.length(),k,n,new T.Quaternion().setFromUnitVectors(v(0,1,0),L.normalize()))
 }
 pipe(c,pts,d,n=32,edges=8){
   this.put(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(a=>v(...a))),n,d,edges,false),c)
 }
}
function radial(n,fn,off=0){for(let i=0;i<n;i++)fn(tau*(i+off)/n,i)}
function lamps(b,p,r,c=amber){
 b.orb(c,p,[r,r*1.5,r],12)
 for(let j of [-1,1])b.col(brass,plus(p,[0,j*r*1.23,0]),r*.88,r*.34,1,12)
 b.ring(dark,p,r,.083*r,axial,16)
}
function bubbles(b,x,z,n,range=.18,high=0){
 for(let i=0;i<n;i++){
   let f=rand(-1,21),o=range+f*.024,r=rand(.024,.09)*(i%6===0?1.78:1)
   b.orb(bubble,[x+rand(-o,o),f+high,z+rand(-o,o)],[r,r*rand(.96,1.19),r],10)
 }
}
function wheel(scene,side,z,R,tilt,anim){
 let fixed=new Batch(scene,[side*(R*1.02+.82),7.6,z],[0,-side*tilt,0],R/10)
 let b=new Batch(fixed)
 anim.push(t=>b.rotation.z=side*(t*.172+z*.34))
 fixed.disk(dark,[0,0,-2.3],1.66,9)
 fixed.disk(brass,[0,0,1.86],1.04,1.1)
 fixed.disk(jade,[0,0,2.42],.74,.12)
 fixed.disk(amber,[0,0,2.51],.4,.1)
 fixed.ring(gold,[0,0,2.56],.56,.115,origin)
 fixed.box(blue,[0,-4.6,-4.9],[4.2,10,3.4])
 for(let j of [-1,1]){
   for(let [r,s,c] of [[9.56,.23,gold],[8.77,.23,brass],[7.92,.16,copper],[7.67,.074,edge],[6.75,.17,brass],[3.18,.21,brass],[2.63,.14,gold],[1.88,.21,brass]])
    b.ring(c,[0,0,j*1.14],r,s,origin,96)
   for(let [r,h,c] of [[.99,.27,edge],[1.27,.35,copper],[1.54,.32,gold],[1.92,.24,blue],[2.29,.26,brass]])
    b.disk(c,[0,0,j*(2.2-r*.35)],r,h,40)
 }
 b.disk(blue,origin,2.48,2.54)
 b.ring(amber,[0,0,1.51],2.1,.058,origin)
 radial(16,(a,i)=>{
   const pt=(r,h,add=0)=>[cos(a+add)*r,sin(a+add)*r,h]
   for(let j of [-1,1]){
     b.box(i%2?copper:brass,pt(5.48,j*.99),[6.9,.43,.34],[0,0,a])
     b.box(blue,pt(5.36,j*1.19),[5.57,.21,.1],[0,0,a])
     b.box(edge,pt(5.33,j*1.26),[4.3,.052,.08],[0,0,a])
     for(let k of [-1,1])b.rod(brass,pt(4.46,j*1.01),pt(8.85,j*1.01,k*.14),.108)
     for(let r of [2.88,6.72,8.84]){
       b.disk(dark,pt(r,j*1.28),.3,.21,8);b.disk(gold,pt(r,j*1.44),.181,.136,6)
     }
   }
   b.rod(blue,pt(7.6,-1.2),pt(7.6,1.2),.16)
   b.rod(gold,pt(2.32,-1.34),pt(2.32,1.34),.1)
 })
 radial(40,(a,i)=>{
   const pt=(r,h)=>[cos(a)*r,sin(a)*r,h]
   b.box(i%5===0?brass:copper,pt(9,.0),[1.98,.249,2.54],[0,0,a+.29])
   b.box(gold,pt(9.92,0),[.27,.43,2.69],[0,0,a+.29])
   for(let j of [-1,1]){
     b.box(blue,pt(9.15,j*1.14),[.85,1.33,.24],[0,0,a])
     b.disk(i%5?gold:amber,pt(9.16,j*1.33),.109,.14,8)
     b.rod(brass,pt(7.81,j*1.14),pt(8.76,j*1.14),.108,8)
   }
 })
 bubbles(scene,side*4.6,z,92,.54)
}
function portal(b,z,r,h){
 for(let [i,c] of [[0,brass],[1,blue],[2,copper],[3,brass]]){
   let R=r+i*.66,Z=z+(i===1?-.58:0),th=[.386,.659,.45,.19][i]
   b.ring(c,[0,h,Z],R,th,origin,60,PI)
   for(let side of [-1,1]){
     let x=R*side
     b.col(c,[x,h/2-1,Z],th,h+2,1,18)
     for(let y of [.31,1.1,3.3,h-.46])b.col(i===1?copper:gold,[x,y,Z],th*1.23,.25,1,18)
   }
 }
 for(let i=0;i<=14;i++){
   let a=PI*i/14
   let pos=(w,v)=>[cos(a)*(w+r),h+sin(a)*(w+r),z+v]
   for(let k=0;k<3;k++)b.col(k===1?gold:dark,pos(k*.66,k===1?-.58:0),[.462,.76,.539][k],.213,1,20,[0,0,a])
   b.box(brass,pos(1,.54),[3.19,.23,.2],[0,0,a])
   b.disk(gold,pos(.09,.685),.16,.19,6)
   if(i%2===1){
     b.disk(blue,pos(1.01,.69),.474,.3,16)
     b.ring(gold,pos(1.01,.89),.385,.072,origin,20)
     b.orb(amber,pos(1.01,.88),[.34,.34,.16],14)
   }
 }
 for(let side of [-1,1]){
   let x=side*(r-.16)
   b.col(blue,[x,.57,z],1.02,3,1,10)
   b.col(gold,[x,2,z],1.09,.21,1,10)
   b.pipe(brass,[[x,3.4,z],[x*.84,3.42,z],[x*.765,3.87,z],[x*.765,4.46,z]],.25,14)
   b.col(dark,[x*.765,4.46,z],.338,.24)
   b.col(aqua,[x*.765,4.58,z],.245,.075)
   bubbles(b,x*.765,z,135,.126,2)
   b.rod(gold,[x,h,z],[x,h,z+.95],.123)
   lamps(b,[x,h,z+.95],.468)
 }
}
function seagrass(b,x,y,z,h){
 let c=rand()<.5?[.014,.185,.125,6]:[.094,.312,.184,6]
 for(let j=0;j<7;j++){
   let a=j*2.4
   let blade=shape('blade',()=>{
     let g=new T.PlaneGeometry(1,1,2,10),p=g.attributes.position
     for(let i=0;i<p.count;i++){
       let t=p.getY(i)+.5
       p.setXYZ(i,p.getX(i)*Math.pow(sin(PI*t),.56)+.14*sin(11*t),t,.39*t*t+.033*sin(t*13)+.088*Math.abs(p.getX(i)))
     }g.computeVertexNormals();return g
   })
   b.put(blade,c,[x+rand(-.25,.25),y,z+rand(-.25,.25)],[h*.135,h*rand(.54,1.2),h],[rand(-.22,.57),a,0])
 }
}
function shoal(parent,anim,where,n,span,speed,scale){
 let b=new Batch(parent,where)
 const fish=shape('fish',()=>{
   let g=new T.SphereGeometry(1,14,9)
   let a=g.attributes.position
   for(let i=0;i<a.count;i++){
     let z=a.getZ(i),y=a.getY(i)
     a.setXYZ(i,a.getX(i)*.177*(1.-z*.6),y*.36*(1.-z*.86),z)
   }
   let tri=Array.from(g.toNonIndexed().attributes.position.array)
   tri.push(0,.053,.77, 0,.421,1.39, 0,.0,1.19, 0,.053,.77, 0,.0,1.19, 0,-.06,.79, 0,-.06,.79, 0,.0,1.19, 0,-.373,1.39, 0,.321,-.37, 0,.543,.27, 0,.28,.2)
   let f=new T.BufferGeometry();f.setAttribute('position',new T.Float32BufferAttribute(tri,3));f.computeVertexNormals();return f
 })
 for(let j=0;j<n;j++){
   let size=rand(.65,1.18)*scale
   let dx=rand(-span,span),p=[dx,rand(-1.38,1.38)+sin(j*.44)*.53+.25*dx,rand(-2,2)],a=speed>0?-PI*.5:PI*.5
   b.put(fish,[.023,.108,.147,10],p,[size,size,size],[0,a,0])

 }
 anim.push(t=>{b.position.x=where[0]+t*speed;b.position.y=where[1]+.5*sin(t*1.4)})
}
function trench(scene,anim){
 let b=new Batch(scene)
 wheel(b,-1,11,10,.82,anim)
 wheel(b,1,1.5,11,.84,anim)
 wheel(b,-1,-10.5,10.3,.78,anim)
 wheel(b,1,-21.6,10.2,.87,anim)
 wheel(b,-1,-33.5,11,.94,anim)
 portal(b,6.5,5.7,7.4);portal(b,-15,5.9,7.3);portal(b,-36.3,6.1,7.6)
 b.box(rock,[0,-1.2,0],[115,2,180])
 for(let side of [-1,1]){
   for(let j=0;j<5;j++){
     let x=side*(2.58+j*.69),h=.3+.18*j
     b.rod(j%2?brass:blue,[x,h,40],[x,h,-60],.31)
     for(let i=0;i<21;i++)b.disk(j%2?dark:gold,[x,h,25-i*4],.389,.21,12)
   }
   for(let i=0;i<62;i++){
     let x=side*rand(4.7,21),z=rand(-57,24)
     b.put(ball(1),rock,[x,-1,z],[rand(1,4),rand(1,4),rand(1,3)])
     seagrass(b,side*rand(2.8,6.1),.33,z,rand(.8,3.3))
   }
   for(let i=0;i<13;i++){
     let z=21-i*5.83
     b.col(blue,[side*15.5,5,z],1.43,rand(25,48),1,16)
     b.col(copper,[side*14,5,z],.42,36)
     b.col(brass,[side*15.5,13,z],1.63,.58)
     b.col(brass,[side*15.5,14,z],1.68,.27)
     lamps(b,[side*3.14,1.3,z],.21,aqua)
   }
   for(let i=0;i<6;i++){
     let x=side*rand(7,24), z=rand(-68,-49)
     tower(b,x,-1,z,rand(1.62,3.8),rand(12,30),i%3,1)
   }
 }
 for(let i=0;i<3;i++)b.ring(brass,[0,8,-47-i*4],12+i*2,.45,origin,52,PI)
 b.add(lens.dust(11900,93))
 shoal(b,anim,[-7.5,12,-9],42,4,2.65,.205)
 shoal(b,anim,[13,10,-38],62,6,-2.63,.27)
 b.finish()
}
// City on a set of concentric terraced breakwaters.
function tower(b,x,y,z,r,h,style=0,detail=0){
 const col=(c,k,s,t,top=1,n=16)=>b.col(c,[x,y+h*k,z],s*r,t*h,top,n)
 const n=style===1?8:style===0?16:12, base=style===1?blue:style===2?jade:dark
 col(base,.46,1,.92,.81,n)
 col(brass,.075,1.24,.15,.89,n)
 col(blue,.555,.945,.66,.95,n)
 for(let j of [.2,.56,.84,.91]){
   col(j===.56?brass:gold,j,j===.91?1.07:1.012,detail?.023:.034,.96,n)
   if(!detail)col(copper,j-.024,1.061,.022,1,n)
 }
 let count=detail===2?6:detail?8:12
 radial(count,(a,i)=>{
   let pos=(s,u)=>plus([x,y,z],circle(a,r*s,h*u))
   let rot=[0,a,0]
   b.box(i%3===0?brass:gold,pos(.947,.51),[.102*r,.656*h,.108*r],rot)
   let w=rand(),light=w>.84?aqua:w>.27?windowGold:blue
   let pp=(u)=>plus([x,y,z],circle(a+PI/count,r*.925,h*u))
   b.box(light,pp(.713),[.185*r,h*(.124+.06*(i%2)),.066*r],[0,a+PI/count,0])
   if(detail!==2)b.box(w<.68?amber:jade,pp(.382),[.17*r,h*.184,.074*r],[0,a+PI/count,0])
   if(detail!==2){
     for(let u of [.38,.728])b.box(brass,plus(pp(u),circle(a+PI/count,r*.047)),[.23*r,.015*h,.047*r],[0,a+PI/count,0])
     b.box(dark,plus(pp(.685),circle(a+PI/count,.049*r)),[.026*r,.226*h,.047*r],[0,a+PI/count,0])
   }
   if(detail===0){
     b.rod(gold,pos(1.22,.07),pos(.99,.49),.087*r,6)
     b.orb(amber,pos(1.09,.92),r*.05,8)
     b.col(brass,pos(1.066,.896),.059*r,h*.23,0,6)
   }
 })
 col(brass,.946,.92,.067,.87,n)
 if(style===1){
   col(copper,1.042,.832,.175,.49,n)
   col(gold,1.142,.58,.036,.9,n)
   col(blue,1.212,.394,.139,1,n)
   col(gold,1.314,.46,.097,.18,n)
   col(amber,1.296,.235,.085,.9,n)
 }else{
   const roof=style===2?[[1,0],[1.07,.24],[.94,.55],[.64,.89],[.29,1.2],[.14,1.49]]:[[1,0],[.85,.42],[.56,.61],[.31,1.13],[.05,1.72]]
   b.put(lathe(roof,18),style===2?gold:brass,[x,y+h*.975,z],[r*.89,r,r*.89])
   if(detail!==2){
     b.ring(gold,[x,y+h*.975+.17*r,z],.91*r,.067*r,axial,24)
     if(style===2)b.ring(brass,[x,y+h*.975+.55*r,z],.86*r,.034*r,axial,24)
   }
 }
 let s=style===1?y+h*1.346:y+h*.975+1.54*r
 b.col(gold,[x,s+r*.35,z],r*.14,r*1.27,.06,8)
 b.orb(amber,[x,s+r*.86,z],.106*r,8)
}
function dome(b,p,r,h,n,main=false){
 let center=new Batch(b,p)
 let profile=[]
 for(let i=0;i<=32;i++)profile.push([cos(i*PI/64),sin(i*PI/64)])
 center.put(lathe(profile,main?112:40),glass,origin,[r,h,r])
 for(let i of (main?[0,.08,.27,.43,.78,1.13,1.365]:[0,.29,.7,1.18])){
   let R=r*cos(i),y=h*sin(i)
   center.ring(brass,[0,y,0],R,r*.005,axial,main?108:44)
   center.ring(main?aqua:windowGold,[0,y+.008*r,0],R,r*.00134,axial,main?108:44)
 }
 let mer=shape('mer'+main,()=>new T.TubeGeometry(new T.CatmullRomCurve3(profile.map(([x,y])=>v(0,y,x))),main?46:18,main?.0052:.013,8))
 let strip=shape('strip',()=>new T.TubeGeometry(new T.CatmullRomCurve3(profile.map(([x,y])=>v(0,y,x))),36,.00133,5))
 radial(n,(a,i)=>{
   center.put(mer,main?gold:brass,origin,[r,h,r],[0,a,0])
   if(main){
     for(let sign of [-1,1]){
       center.put(strip,edge,origin,[r,h,r],[0,a+sign*.012,0])
       let pts=[]
       for(let j=0;j<=18;j++){
         let t=j/18,lat=.03+.41*t
         pts.push(circle(a+sign*.193*(1.-Math.pow(t,1.72)),r*cos(lat),h*sin(lat)))
       }
       center.pipe(brass,pts,.096,24)
     }
     for(let lat of [.08,.27,.43,.78,1.13]){
       let pos=circle(a,r*cos(lat),h*sin(lat))
       center.orb(brass,pos,.46,10)
       center.orb(aqua,circle(a,r*cos(lat)+.29,h*sin(lat)+.17),.235,10)
     }
     let [x,,z]=circle(a,r)
     tower(center,x,0,z,1.05,7.8+(i%2)*1.45,2,1)
     for(let j=0;j<16;j++)center.orb(amber,circle(a+j*tau/n/16,r,1.1),.098,8)
   }
 })
 center.col(brass,[0,h,0],r*.105,r*.035,1,36)
 center.col(gold,[0,h+.075*r,0],r*.071,r*.12,.126,20)
 center.orb(aqua,[0,h+r*.14,0],r*.016)
}
function bridge(b,a,r0,r1,y,w){
 let mid=(r0+r1)/2,len=r1-r0
 b.box(blue,circle(a,mid,y),[w,.82,len],[0,a,0])
 for(let i of [-1,1]){
   let pt=(r,h)=>plus(circle(a,r,h),circle(a+PI/2,i*w*.47))
   b.rod(brass,pt(r0,y+.34),pt(r1,y+.34),.17,8)
   b.rod(gold,pt(r0,y+1.07),pt(r1,y+1.07),.064,6)
   for(let j=r0;j<r1;j+=3.2){
     b.rod(gold,pt(j,y+.34),pt(j,y+1.1),.074,6)
     b.orb(amber,pt(j,y+1.14),.153,8)
     b.col(dark,pt(j,y-3.6),.33,7.44,1,8)
     b.rod(brass,pt(j,y-.42),pt(j+1.6,y-2.05),.132,6)
     b.rod(brass,pt(j+1.6,y-2.05),pt(j+3.2,y-.42),.132,6)
   }
 }
}
function plaza(b){
 const floor=(r,y,c,h)=>b.col(c,[0,y-h*.5,0],r,h,1,112)
 floor(36.3,-1.7,rock,5.2);floor(31.7,-.56,mat(jade,13),1.41)
 floor(24,.0,mat(blue,13),1.2);floor(16,.35,mat(stone,13),.31)
 floor(10.9,.61,dark,.49)
 for(let r of [8.4,10.83,12,15.8,16.31,21.84,23.91,24.32,31.49,32.18,34.3,36.21]){
   let y=r<11?.61:r<16?.35:r<24?0:r<32?-.58:-1.6
   b.ring(brass,[0,y,0],r,.18,axial,112)
   b.ring(r<16?aqua:gold,[0,y+.12,0],r-.18,.048,axial,112)
 }
 radial(24,(a,i)=>{
   b.box(brass,circle(a,17,.35),[.15,.07,12],[0,a,0])
   let p=circle(a,15.4,0)
   b.col(brass,plus(p,[0,1.66,0]),.15,2.8,.61,12)
   lamps(b,plus(p,[0,3.25,0]),.24)
   if(i%3!==0&&cos(a)<.80){
     let [x,,z]=circle(a,19.67)
     tower(b,x,0,z,rand(1.26,1.86),rand(4.3,8.42),i%3)
   }
   if(i%3===0)bridge(b,a,11,36,.49,2.95)
   let [x,,z]=circle(a+.115,27.66)
   if(cos(a+.115)<.86){
     tower(b,x,-.69,z,rand(1.38,2.33),rand(5.71,12.53),i%3)
     let [X,,Z]=circle(a,30.51)
     tower(b,X,-.61,Z,1.26,rand(5,9),2,1)
   }
 })
 radial(120,(a,i)=>{
   b.box(i%5?gold:amber,circle(a,13.64,.38),[.136,.073,i%5?.66:1.46],[0,a,0])
   if(i%2===0){
     b.col(jade,circle(a,23.35,1.29),.147,2.56,1,8)
     lamps(b,circle(a,23.35,2.63),.22)
   }
 })
 b.ring(brass,[0,2.24,0],23.35,.129,axial,112)
 dome(b,origin,36,32,16,true)
}
function outerCity(b){
 b.col(rock,[0,-9,0],84,7,.78,88)
 for(let r of [37.1,40.4,54.5,57.8,66.4]){
   b.ring(dark,[0,-2.42,0],r,1.31,axial,148)
   b.ring(brass,[0,-1.3,0],r,.46,axial,148)
   b.ring(amber,[0,-.89,0],r,.08,axial,148)
   radial(88,(a,i)=>{
     b.col(blue,circle(a,r,-4.8),.54,6.91,1,7)
     if(i%2===0)b.orb(hot,circle(a,r,-.64),.225,8)
   })
 }
 radial(16,(a,i)=>{
   bridge(b,a,34,67,-.11,3.41)
   let [x,,z]=circle(a,48.1)
   b.col(blue,[x,-4.15,z],7.7,7.9,.98,28)
   b.col(brass,[x,-.4,z],8,.44,1,36)
   let h=(cos(a)>.65?9.4:rand(11.4,21.5))
   if(i%4===0){
     dome(b,[x,0,z],7.94,7.13,10)
     tower(b,x,-.2,z,1.78,4.83,2,1)
   }else{
     tower(b,x,-.2,z,2.92,h,i%3,0)
   }
   radial(7,(u,j)=>{
     let d=plus([x,0,z],circle(u,5.2))
     tower(b,d[0],-.2,d[2],rand(.91,1.34),i%4===0?rand(2,3.7):rand(3,h*.63),j%3,2)
   })
   let [X,,Z]=circle(a+.16,61)
   b.col(jade,[X,-4,Z],5.4,6,.94,18)
   tower(b,X,-1,Z,2.07,rand(6.2,14),i%3,1)
   for(let j=0;j<4;j++){
     let d=plus([X,0,Z],circle(j*PI*.5,3.45))
     tower(b,d[0],-1,d[2],1.09,rand(3.3,9),j%3,2)
   }
 })
 radial(85,a=>{
   let g=shape('reef'+Math.floor(12*a)%5,()=>{
     let g=new T.IcosahedronGeometry(1,4),p=g.attributes.position
     for(let j=0;j<p.count;j++){
       let x=p.getX(j),y=p.getY(j),z=p.getZ(j)
       let w=.96+.19*sin(5*x+z*4+a)*cos(z*6-y*3)+.122*sin(13*z+4*x+7*y)+.072*cos(42*x+6*y)
       p.setXYZ(j,x*w,y*w,z*w)
     }
     g.computeVertexNormals();return g
   })
   b.put(g,rock,circle(a,rand(68,83),-10),[rand(4,12),rand(3,9),rand(4,13)],[a,a,0])
 })
}
function crystal(b){
 // Prismatic stepped cuts with alternating facet directions.
 let rings=[[-5.53,.043,.0],[-3.1,2.13,.12],[-2.62,2.56,.0],[1.66,2.55,.0],[2.77,2.16,.16],[5.42,.025,0]]
 let pts=[],count=8
 for(let i=1;i<rings.length;i++){
   let at=(j,l)=>{let [y,r,off]=rings[j];return circle(l*tau/count+off,r,y)}
   for(let l=0;l<count;l++){
     pts.push(...at(i-1,l),...at(i-1,l+1),...at(i,l),...at(i,l),...at(i-1,l+1),...at(i,l+1))
   }
 }
 let g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(pts,3));g.computeVertexNormals()
 b.put(g,[.83,1,1,5])
 let wires=new T.EdgesGeometry(g,6).attributes.position
 for(let j=0;j<wires.count;j+=2)b.rod(mint,v().fromBufferAttribute(wires,j).toArray(),v().fromBufferAttribute(wires,j+1).toArray(),.021,5)
}
function engine(b,anim){
 const stage=new Batch(b)
 for(let [y,r,h,c,k] of [[1.12,9,1,brass,.97],[1.81,8.7,.49,gold,.92],[2.46,8,1.11,jade,.9],[3,7.44,.4,brass,.95],[3.79,6.76,1.38,blue,.77],[5,5.37,1.2,brass,.74],[7.3,3.91,4.2,blue,.9],[9.61,4.04,.46,brass,1.2],[10.38,4.85,1.1,dark,.82],[11.33,3.8,1.1,brass,.73],[12.23,2.92,.82,jade,.78],[12.88,2.51,.57,gold,.87],[13.16,1.84,.41,aqua,.72]])
   stage.col(c,[0,y,0],r,h,k,56)
 for(let [y,r] of [[1.6,8.9],[2.7,7.72],[3.6,6.43],[5,4.97],[6.22,4.1],[8.7,3.86],[9.91,4.94],[11.02,4.34],[12.19,2.93],[13.07,2.48]]){
   stage.ring(gold,[0,y,0],r,.18,axial,80)
   stage.ring(y>5?aqua:amber,[0,y-.22,0],r-.04,.069,axial,80)
 }
 radial(32,(a,i)=>{
   stage.col(gold,circle(a,3.95,7.42),.158,4.25,1,8)
   stage.col(i%2===0?mint:amber,circle(a+.095,3.72,7.42),.116,3.46,1,8)
   stage.box(brass,circle(a,7.98,2.34),[.55,1.51,.55],[0,a,0])
   stage.orb(hot,circle(a,8.29,2.45),.151,8)
   if(i%2===0){
     let pts=[[9.6,.68],[8.61,1.54],[7.86,3.63],[5.37,5.25],[4.69,8.21],[4.79,9.53]].map(([r,h])=>circle(a,r,h))
     stage.pipe(brass,pts,.241,28)
     stage.pipe(gold,pts.map(p=>plus(p,circle(a,.21))),.063,28)
     stage.rod(gold,circle(a,4.62,9.58),circle(a,4.04,13.31),.26,8,.06)
     stage.orb(amber,circle(a,4.04,13.31),.142,10)
   }
 })
 let heart=new Batch(b,[0,19,0])
 crystal(heart)
 anim.push(t=>{heart.rotation.y=.45*t;heart.position.y=19+.19*sin(t*2.22)})
 for(let j=0;j<4;j++){
   let pivot=new Batch(b,[0,19,0]),g=new Batch(pivot)
   let R=[4.04,5.25,6.45,7.15][j]
   for(let [dr,dy,s,c] of [[.0,0,.22,brass],[.19,.123,.057,edge],[.19,-.123,.057,gold],[-.225,0,.048,aqua]])
     g.ring(c,[0,dy,0],R+dr,s,axial,104)
   radial(72,(a,i)=>{
     g.box(i%6===0?edge:copper,circle(a,R+.123),[.072,.34,i%6===0?.66:.31],[0,a,0])
     if(i%3===0)g.orb(i%6===0?hot:aqua,circle(a,R+.332),.089,10)
     if(i%9===0){
       g.col(blue,circle(a,R),.31,.57,1,8);g.col(gold,circle(a,R),.245,.69,1,8)
       for(let r of [-1,1])g.orb(amber,circle(a,R,.34*r),.17,10)
     }
   })
   anim.push(t=>{
     let f=t-12
     pivot.rotation.order='YXZ'
     pivot.rotation.y=[.4,.1,1.3,.2][j]+f*[.36,-.42,.33,-.17][j]
     pivot.rotation.z=[.28,1.31,-.87,.15][j]+.24*sin(t*1.21+j)
     pivot.position.y=19+[-1.38,0,.0,1.53][j]+.53*sin(t*1.65+j*3)
     g.rotation.y=t*[.71,-.49,.31,-.33][j]
   })
 }
 const crown=new Batch(b,[0,25.27,0])
 for(let j=0;j<5;j++){
    crown.ring(j===2?mint:gold,[0,.38*j,0],2.01+j*.45,.127,axial,64)
 }
 radial(12,(a,i)=>{
    crown.rod(brass,circle(a,1.83,-.21),circle(a,4.43,1.87),.103)
    crown.rod(gold,circle(a,4.43,1.87),circle(a,3.1,5.39),.172,8,.09)
    crown.orb(amber,circle(a,4.43,1.87),.174)
 })
 anim.push(t=>crown.rotation.y=-.25*t)
 let motes=new Batch(b,[0,13,0])
 for(let i=0;i<230;i++){
   motes.put(ball(0),i%4?mint:hot,circle(rand(0,tau),rand(2.71,4.04),rand(.0,12)),[.021,.062,.021])
 }
 anim.push(t=>{motes.rotation.y=.83*t;motes.position.y=13+.54*sin(t)})
}
function submarine(b,anim,track,sz,phase){
 let g=new Batch(b,origin,origin,sz)
 const profile=[[-3.75,.21],[-3.36,.34],[-2.83,.52],[-2.2,.71],[-1.34,.91],[-.4,1],[.67,1.02],[1.37,.96],[1.88,.83],[2.25,.61],[2.46,.16],[2.47,0]]
 g.put(lathe(profile.map(([x,r])=>[r,x]),40),brass,origin,unit,[0,0,-PI/2])
 const hoop=(x,r,d,c=gold)=>g.ring(c,[x,0,0],r,d,[0,PI/2,0],32)
 for(let [i,[x,r]] of profile.entries()){
   if(i>0&&i<10)hoop(x,r,.054,i%2?gold:dark)
 }
 g.orb(enamel,[1.87,0,0],[.91,.873,.872],28)
 hoop(1.89,.885,.116);hoop(2.48,.635,.061)
 radial(8,a=>{
   let ps=[[1.84,.865],[2.3,.781],[2.641,.49],[2.829,.08]].map(([x,r])=>[x,r*sin(a),r*cos(a)])
   g.pipe(gold,ps,.043,14)
   let pts=profile.slice(0,7).map(([x,r])=>[x,r*sin(a),r*cos(a)])
   g.pipe(iCopper(a),pts,.036,24,6)
 })
 function iCopper(a){return cos(a)<-.5?copper:gold}
 for(let side of [-1,1]){
   for(let [x,z,r] of [[-2.43,.64,.129],[-1.79,.851,.192],[-.96,.952,.228],[-.08,1,.26],[.821,1,.25],[1.53,.928,.18]]){
     g.disk(dark,[x,.03,z*side],r*1.37,.149,20)
     g.ring(edge,[x,.03,(z+.093)*side],r,.041,origin,20)
     g.orb(hot,[x,.03,(z+.086)*side],[r*.91,r*.91,.094],12)
   }
   g.orb(copper,[-2.369,.0,.82*side],[.66,.084,.831],16,[.14,.48*side,0])
   g.rod(gold,[-2.79,0,1.46*side],[-1.71,.0,.58*side],.069)
   g.orb(aqua,[-2.79,0,1.46*side],.088)
   g.pipe(dark,[[-2.77,-.12,.43*side],[-1.64,-.47,.822*side],[.57,-.59,.949*side],[1.61,-.35,.83*side]],.082,24)
   g.orb(blue,[1.994,-.34,.746*side],[.396,.283,.28])
   g.orb(hot,[2.262,-.34,.746*side],[.18,.216,.216])
   g.col([.75,1.33,1.24,11],[5.24,-.81,.746*side],1.145,6,.118,24,[0,0,1.419])
 }
 g.orb(copper,[-2.72,.47,0],[.501,.822,.124],16,[0,0,.523])
 g.orb(gold,[-2.95,1.14,0],[.343,.079,.094])
 g.orb(dark,[-.484,.864,0],[1.03,.379,.588])
 g.col(brass,[-.37,1.16,0],.571,.51,.94)
 g.orb(jade,[-.37,1.432,0],[.48,.39,.48])
 g.ring(gold,[-.37,1.474,0],.496,.051,axial,20)
 radial(8,a=>{
   g.orb(windowGold,plus([-.37,1.24,0],circle(a,.543)),[.108,.109,.06],10,[0,a,0])
 })
 g.pipe(gold,[[-.88,1.13,0],[-.88,1.968,0],[-.81,2.08,0],[-.53,2.08,0]],.094,20)
 g.orb(amber,[-.52,2.08,0],.112)
 g.col(brass,[-3.824,0,0],.13,.822,1,12,cross)
 hoop(-3.81,.78,.058)
 let prop=new Batch(g,[-3.82,0,0])
 radial(5,a=>prop.orb(gold,[0,.39*sin(a),.39*cos(a)],[.086,.152,.35],10,[-a,.36,.25]))
 g.orb(amber,[-4.24,0,0],.123)
 let stream=new Batch(g)
 for(let i=0;i<65;i++){
   let x=rand(0,5),s=x*.111+.073
   stream.orb(glass,[-4.06-x,rand(-s,s)+x*.15,rand(-s,s)],rand(.023,.082),8)
 }
 anim.push(t=>{
   let p=track(t),d=track(t+.02).sub(p)
   g.position.copy(p);g.position.y+=.152*sin(t*1.96+phase)
   g.rotation.order='YXZ';g.rotation.y=-Math.atan2(d.z,d.x);g.rotation.z=.046*sin(t*1.83+phase)+Math.atan2(d.y,Math.hypot(d.x,d.z))
   g.rotation.x=.113*sin(t*1.43+phase)
   prop.rotation.x=t*16;stream.rotation.x=.84*sin(t*3.4);stream.position.x=-.41*(1.+sin(t*4.6))
 })
}
function ray(b,anim,track,size,phase){
 let g=new Batch(b,origin,origin,size)
 let shell=mat(blue,7),bronze=mat(brass,8),trim=mat(gold,8),glint=mat(aqua,9),orange=mat(amber,9)
 for(let sign of [-1,1]){
   function at(u,w,lift=0){
     let len=(1.-Math.pow(u,.71))*2.56+.032
     return [sign*(.222+u*2.855),.05+.163*cos(PI*u*1.77)+sin(w*PI)*.207*(1-u)+lift,
        -1.22+1.99*Math.pow(u,1.61)+w*len]
   }
   let pts=[],edgePath=[]
   for(let i=0;i<30;i++){
     let u=i/30,U=u+1/30
     for(let j=0;j<9;j++){
       let w=j/9,W=w+1/9
       pts.push(...at(u,w),...at(U,w),...at(U,W),...at(U,W),...at(u,W),...at(u,w))
     }
   }
   let surf=new T.BufferGeometry();surf.setAttribute('position',new T.Float32BufferAttribute(pts,3));surf.computeVertexNormals();g.put(surf,shell)
   for(let w of [0,.15,.76,1]){
     let path=Array.from({length:21},(_,i)=>at(i/20,w,.016))
     g.pipe(w===.15?glint:trim,path,w===0?.064:.021,28,6)
   }
   for(let i=1;i<11;i++){
     let f=i/11
     let line=Array.from({length:9},(_,j)=>at(f+.077*sin(PI*j/8),j/8,.02))
     g.pipe(bronze,line,.021,16,6)
     g.orb(i%3?glint:orange,at(f,.28,.037),.045,8)
   }
   g.pipe(trim,[[sign*.363,.23,-.776],[sign*.65,.24,-1.436],[sign*.61,.3,-1.773],[sign*.437,.316,-1.9]],.076,18)
   g.orb(orange,[sign*.386,.28,-.935],.103,10)
   g.orb(trim,[sign*.37,.165,-.804],[.177,.208,.361],14)
 }
 g.orb(bronze,origin,[.484,.336,1.421],20)
 g.orb(shell,[0,.177,0],[.432,.307,1.154],20)
 for(let j=0;j<7;j++){
   let z=.203*j-.46
   g.orb(j===0?glint:trim,[0,.402-.1*z*z,z],[.373-.107*z,.094,.051],10)
 }
 g.pipe(trim,[[0,.096,.63],[0,.013,1.319],[0,-.16,2.146],[0,.11,3.226],[0,.06,4.42]],.045,46)
 g.orb(glint,[0,.06,4.42],[.074,.074,.247],12)
 anim.push(t=>{
   let p=track(t),d=track(t+.037).sub(p)
   g.position.copy(p);g.position.y+=.316*sin(t*2.13+phase)
   g.rotation.order='YXZ';g.rotation.y=Math.atan2(-d.x,-d.z);g.rotation.z=.22*sin(t*1.29+phase);g.rotation.x=.122*cos(t*1.84+phase)
 })
}
function convoy(b,anim){
 submarine(b,anim,t=>v(-10.91+2.87*(t-6)+.362*(t-6)**2,10.49+.39*(t-6),21.4-.95*(t-6)),1.07,2)
 submarine(b,anim,t=>v(18-3.67*(t-6),7.61+.28*(t-6),8.51+.54*(t-6)),.68,4)
 for(let i=0;i<5;i++){
   let j=[0,-1,1,-2,2][i]
   ray(b,anim,t=>v(8.6-1.38*(t-6)+j*4.35,14.97+j*.91-.17*(t-6)+.8*ease((t-10.26)/1.17),6.4+1.83*(t-6)-Math.abs(j)*2.27),i===0?1.12:.76,i*2.365)
 }
}
function vista(b,anim){
 const surface=new T.PlaneGeometry(800,800,240,240)
 surface.rotateX(-PI/2)
 b.put(surface,[1,1,1,12],[0,78,0])
 radial(79,(a,i)=>{
   let r=rand(121,189),s=rand(21,43),h=rand(12,42)
   let g=shape('ridge'+(i%7),()=>{
     let g=new T.ConeGeometry(1,1,36,18,1,true),p=g.attributes.position
     for(let j=0;j<p.count;j++){
       let x=p.getX(j),z=p.getZ(j),y=p.getY(j)+.5
       let jitter=1+.14*cos(x*8+z*13+i*31)+.12*sin(x*29+z*7)+.08*cos(z*47-x*27)
       p.setXYZ(j,x*jitter+.32*y,y*1.24*jitter,z*jitter)
     }g.computeVertexNormals();return g
   })
   b.put(g,rock,circle(a,r,-15),[s,h,s],[rand(-.21,.21),a,rand(-.21,.21)])
 })
 b.col(rock,[0,-17,0],399,6,1,64)
 for(let i=0;i<5;i++)ray(b,anim,t=>v(-27+(t-18)*7.53-i*5.42,28+i*2.78,39-(t-18)*3.1+i*5.17),1.18+i*.1,2.45*i)
 submarine(b,anim,t=>v(38-5.4*(t-18),22+.9*(t-18),31-(t-18)*2.83),1.26,2)
 shoal(b,anim,[-140,30,41],92,12,8.42,.246)
}
function setTrench(){
 const scene=new T.Scene(),anim=[]
 trench(scene,anim)
 return {scene,anim}
}
function setCity(){
 const scene=new T.Scene(),anim=[],main=new Batch(scene),outside=new Batch(scene),traffic=new Batch(scene),back=new Batch(scene)
 plaza(main);engine(main,anim)
 outerCity(outside);vista(back,anim);convoy(traffic,anim)
 let sea=new Batch(scene)
 for(let i=0;i<14;i++){
   let a=i*2.4
   bubbles(sea,sin(a)*14.86,cos(a)*14.86,47,.341)
 }
 shoal(sea,anim,[-36.6,15,-8],81,8,3.78,.209)
 shoal(sea,anim,[36,6,11],56,6,-4.35,.153)
 sea.add(lens.dust(8400,71));back.add(lens.dust(22240,226))
 for(let t of [main,outside,traffic,back,sea])t.finish()
 anim.push(t=>{traffic.visible=t<14.3;back.visible=t>=18;sea.visible=t<18;outside.visible=t>=18})
 return {scene,anim}
}
export function makeFilm(w,h){
 lens=optics(w,h)
 const a=setTrench(),b=setCity(),cam=lens.camera
 const route=new T.CatmullRomCurve3([[.95,5.34,24],[-1.86,5.57,15.3],[-.56,7.36,6.38],[1.59,7.04,-3.71],[.52,5.94,-13.37],[-1.51,7.69,-23.5],[-.46,9.58,-34.1]].map(p=>v(...p)),false,'catmullrom')
 return t=>{
   let current=t<6?a:b
   for(let f of current.anim)f(t)
   let target,roll=0,source=v(.26,.67,-1),heart=v(0,19,0),density=.029,flash=0,ignition=0,gain=.78
   if(t<6){
      heart=v(0,11,-53)
      cam.position.copy(route.getPoint(t/6))
      target=cam.position.clone().add(v(-4.13*cos(t*1.7)*Math.exp(-t*.42)+.52,1.79+sin(t*1.44)*1.33,-13))
      roll=-.097*cos(t*1.59)
      cam.fov=66.3-4*ease(t/4)
      density=.048;gain=.75
   }else if(t<12){
      let x=(t-6)/6
      cam.position.set(-12+17.31*x,19.5-7.3*x+1.58*sin(x*PI),38.5-22*x)
      target=v(-4.6+x*7.4,10.1+3.23*x+1.98*ease((x-.64)/.36),10-4*x)
      roll=.043*cos(x*PI*1.38);cam.fov=56.5+4*x
      density=.029
   }else if(t<18){
      let x=(t-12)/6,u=.555+1.52*x,r=20.34-11.26*x-8.54*Math.pow(x,5)
      cam.position.set(r*sin(u),9.1+10.1*ease(x*1.36),r*cos(u))
      target=v(0,15.7+3.55*ease(x*1.66),0)
      let dt=t-12,s=ease(dt/1.69)
      cam.position.lerp(v(5.31+2.885*dt,12.2-2.04*dt,16.5-3.67*dt),1-s)
      target.lerp(v(2.8+1.23*dt,15.31+.54*dt,6-.67*dt),1-s)
      cam.fov=61-10*sin(x*PI)+10*ease((x-.76)/.24)-.5*(1-s)
      roll=-.0158*(1-s)-.089*sin(x*5.1)+.19*ease((x-.62)/.38)
      density=.025+.004*(1-s);gain=.78
      ignition=ease((t-15.42)/2.58)*1.11
      flash=Math.pow(ease((t-17.36)/.581),3)*8
   }else{
      let x=(t-18)/6,d=1-Math.pow(1-x,1.48),r=45.4+96.5*d,u=.5-.833*d
      cam.position.set(r*sin(u),24.4+39.4*d,r*cos(u))
      target=v(0,17.81-4.11*d,0)
      cam.fov=59-4*d
      source.set(4,78,-43).sub(cam.position)
      density=.0148-.00792*d
      flash=8*Math.pow(1-ease(x/.121),4)
      roll=-.061*(1-d)
      gain=.83
   }
   cam.lookAt(target);cam.rotateZ(roll)
   return lens.render(current.scene,t,+(t>=18),source,heart,density,flash,ignition,gain)
 }
}
