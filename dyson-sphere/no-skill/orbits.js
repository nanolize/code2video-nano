import * as T from './three.module.js'
import {PI,TAU,rnd,shader,U} from './star.js'
import {vec,point,workshop,Qx,Qy,Qz,X,Y,Z} from './alloy.js'
const lead=(start,end,t)=>{let v=Math.max(0,Math.min(1,(t-start)/(end-start)));return v*v*(3-2*v)}
function group(scene){let g=new T.Group();scene.add(g);return g}
const location=(a,r,z=0)=>vec(Math.sin(a)*r,Math.cos(a)*r,z)
const flowV=`
 varying vec2 v;
 void main(){
   v=uv;
   gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
 }`
const flowF=`
 varying vec2 v;
 uniform float clock,code,phase,level;
 void main(){
    float u=v.x;
    float z=.5+.5*cos(6.283185*u*4.-clock*3.+phase);
    float pulse=pow(z,19.);
    float beam=1.-smoothstep(.016,.044,abs(fract(u*128.)-.5));
    vec3 c=mix(vec3(2.94,.72,.056),vec3(.068,1.35,3.41),code);
    gl_FragColor=vec4(c*(.48+beam*.58+4.*pulse)*level,1.);
 }`
export function track(g,r,z,tube,code,phase=0,level=1,arc=TAU){
  let geo=new T.TorusGeometry(r,tube,6,320,arc)
  let m=shader(flowV,flowF,{uniforms:{clock:U.clock,code:{value:code},phase:{value:phase},level:{value:level}}})
  let rail=new T.Mesh(geo,m);rail.position.z=z;g.add(rail)
  return rail
}
// Repeated radiator cassettes and the exposed Warren trusses between them.
function collector(g,R,w,n,model,blue){
 const {station,rod,build}=workshop(g)
 const pitch=TAU/n,l=2*R*Math.tan(pitch/2)
 for(let i=0;i<n;i++){
    const a=pitch*i, {add,at}=station(location(a,R),Qz(-a))
    let bay=i%12
    const solid=bay<9&&bay!==4
    const type=blue?11:10
    if(model===0){
      if(bay<10)add(0,0,0,l*.91,.53,w,i%2===0?0:1,Qx(.13*Math.sin(i*.115)))
      if(bay===0)add(0,.55,0,l*.42,1.16,w*1.25,4)
      continue
    }
    add(0,.03,0,l*1.003,.94,w*.27,5)
    add(0,.56,0,l*.94,.15,w*.22,2)
    for(let sign of [-1,1]){
      add(0,-.51,w*.465*sign,l*1.004,.48,.73,1)
      add(0,.14,w*.36*sign,l*1.004,.29,.25,2)
      if(solid){
        add(0,.28,sign*w*.295,l*.96,.88,w*.345,0)
        add(.06,.77,sign*w*.291,l*.79,.21,w*.29,(i+sign)%3?4:1)
        add(.03,.91,sign*w*.255,l*.75,.069,.128,15)
        add(.06,.24,sign*w*.481,l*.82,.76,.21,5)
      }else{
        rod(at(-l*.48,-.31,sign*w*.094),at(l*.48,-.31,sign*w*.46),.28,1)
      }
    }
    if(bay===0||bay===6){
      add(0,.55,0,l*.65,2.27,w*1.11,4)
      add(0,1.63,0,l*.462,1.44,w*.73,1)
      add(0,2.34,0,l*.31,1.1,w*.49,0)
      add(0,2.931,0,l*.246,.19,w*.38,type)
      for(let sign of [-1,1]){
        add(0,0,sign*w*.599,l*.21,1.16,w*.214,1)
        add(0,0,sign*w*.707,l*.21,1.12,.18,type)
      }
    }
    if(i%24===0){
      for(let z of [-1,1]){
        add(-l*.33,2.75,w*.44*z,.63,6.,1.12,2)
        add(-l*.33,6.1,w*.44*z,.27,2.62,.53,1)
        add(-l*.33,7.44,w*.44*z,.31,.55,.52,12)
      }
    }
 }
 build()
 let c=blue?1:0
 if(model){
    for(let z of [-1,1]){
      track(g,R-.226,z*w*.52,.192,c,z*4.,1.17)
      track(g,R+1.08,z*w*.131,.166,c,5+z,.74)
    }
    track(g,R-1.31,0,.31,c,1.7,1.7)
    track(g,R+1.,0,.22,c,1,1.43)
 } else track(g,R-.41,0,.156,c,.5,.85)
}
// Local Y on the tower is the angular momentum axis of the equatorial collector.
function citadel(base){
 const temple=group(base)
 temple.position.set(0,146,0);temple.rotation.x=PI/2
 const {station,rod,build}=workshop(temple)
 const {add}=station(vec(0,0,0),Qy(0))
 const drum=(y,r,h,m)=>add(0,y,0,2*r,h,2*r,m,null,2)
 drum(0,8.2,13,0)
 for(let s of [-1,1]){
   for(let [y,r,h,m] of [[4,11,1.3,1],[4.9,10,.43,10],[6,9,1.5,5],[8,6.8,2.5,4],
    [8.4,7.91,.7,2],[13,4.56,8,1],[16.1,6.12,1,5],[17.3,5,.59,11],[21,3.6,7,0],
    [23,4.95,.9,1],[24,4.15,.77,2],[28,2.16,8,4],[32,2.3,.71,10],[35,1.04,6,0],
    [38,.82,.53,11],[40,.43,4,2],[42,.38,.58,13]])drum(y*s,r,h,m)
   for(let i=0;i<12;i++){
      const q=Qy(TAU*i/12)
      const deck=station(vec(0,0,0),q)
      deck.add(0,s*8.22,8,1.63,5,1.5,4)
      deck.add(0,s*11.3,8,1.55,1.63,1.4,10)
      deck.add(0,s*12.3,5,1.1,6,2,2)
      deck.add(0,s*12.3,6.03,.46,5,.1,11)
      if(i%2)continue
      deck.add(0,s*11.8,13,2.17,12,2.27,0)
      deck.add(0,s*15.04,14.19,1.07,4.62,.23,10)
      deck.add(0,s*20,13,.64,5,.78,1)
      deck.add(0,s*22.52,13,.49,.4,.66,11)
      rod(deck.at(0,s*7,7),deck.at(0,s*11,13),1.15,1)
      rod(deck.at(0,s*4.5,8),deck.at(0,s*7,13),1.,2)
      deck.add(0,s*21,3.86,.82,5.,.54,11)
      deck.add(0,s*27,2.74,.69,6.19,.67,2)
   }
 }
 build()
 let collars=[]
 for(let s of [-1,1]){
    let ring=group(temple)
    ring.position.y=s*17.3
    ring.rotation.x=PI/2
    track(ring,10,0,.23,1,0,2)
    track(ring,10.83,0,.12,0)
    let w=workshop(ring)
    for(let i=0;i<32;i++){
       let a=i*TAU/32
       w.station(location(a,10.3),Qz(-a)).add(0,0,0,1.54,1.86,.98,i%4?0:1)
    }
    w.build();collars.push(ring)
 }
 return collars
}
const beamVert=`
 attribute vec3 start,end;
 attribute float phase;
 varying float x,y,k;
 void main(){
   x=uv.x;y=uv.y*2.-1.;k=phase;
   vec3 p=mix(start,end,x);
   p+=normalize(cross(end-start,cameraPosition-p))*y*(1.46-.41*x);
   gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
 }`
const beamFrag=`
 varying float x,y,k;
 uniform float clock,farMix;
 void main(){
   float trigger=clock-6.17-k*.082;
   float gain=smoothstep(.0,.29,trigger-x*.46);
   float v=fract(2.*x-clock*1.7+k*.36);
   float l=abs(y), wave=exp(-99.*(v-.51)*(v-.51));
   float core=exp(-l*16.);
   vec3 gold=vec3(7.,2.48,.376)*core+vec3(1.68,.41,.023)*exp(-l*4.);
   gl_FragColor=vec4(gold*(1.+wave*3.)*gain*(.85+.45*farMix),1.);
 }`
function collectorsToHub(scene){
 const geo=new T.InstancedBufferGeometry(),quad=new T.PlaneGeometry()
 geo.attributes=quad.attributes;geo.index=quad.index
 const start=[],end=[],phase=[]
 for(let i=0;i<16;i++){start.push(0,0,0);end.push(0,0,0);phase.push(i)}
 for(let [key,arr] of Object.entries({start,end,phase}))geo.setAttribute(key,new T.InstancedBufferAttribute(new Float32Array(arr),key==='phase'?1:3))
 geo.instanceCount=16
 let m=new T.Mesh(geo,shader(beamVert,beamFrag,{side:T.DoubleSide,transparent:true,forceSinglePass:true,blending:T.AdditiveBlending,depthWrite:false}))
 m.frustumCulled=false;scene.add(m)
 return (i,from,to)=>{
    geo.attributes.start.setXYZ(i,from.x,from.y,from.z)
    geo.attributes.end.setXYZ(i,to.x,to.y,to.z)
    geo.attributes.start.needsUpdate=geo.attributes.end.needsUpdate=true
 }
}
export function orbits(scene){
 let all=group(scene), bands=[]
 for(let [r,w,n,incl,pitch,speed,model,blue] of [
    [146,10,216,0,0,.029,1,0],
    [177,8.4,252,.91,-.12,-.052,1,1],
    [206,9.6,276,-.79,.22,.042,1,0],
    [126,6.3,180,-1.24,-.24,-.074,1,0],
    [159,4.2,216,.135,.03,-.086,0,0],
    [192,3.4,216,.88,-.138,.064,0,1],
    [218,4.63,300,-.76,.212,-.031,0,0],
    [134,2.9,216,-1.21,-.248,.086,0,0]
 ]){
    let frame=group(all), rotor=group(frame)
    collector(rotor,r,w,n,model,blue)
    if(model){
      for(let j of [-1,1]){
         track(frame,r+3.73*j,w*.8*j,.095,blue,j,1)
         track(frame,r+5.51*j,w*.96*j,.076,blue,j+1,.57,TAU*.817).rotation.z=r
      }
    }
    bands.push({r,w,n,incl,pitch,speed,frame,rotor,swarm:model?fleet(frame,r,704,blue):null})
 }
 const tower=group(all),collars=citadel(tower)
 const connect=collectorsToHub(all)
 return (t,on)=>{
   all.visible=on
   if(!on)return
   for(let [i,b] of bands.entries()){
     const {frame,rotor,incl,pitch,speed}=b
     const f=lead(5.8+i*.18,10.1+i*.14,t)
     let sweep=i===0?0:(1-f)*(-.61-pitch)
     frame.quaternion.copy(Qx(pitch+sweep)).multiply(Qy(incl*(.39+.61*f)+.059*Math.sin(t*.34+i)*f*(i===0?0:1)))
     rotor.rotation.z=speed*(t-9.)
     if(b.swarm)b.swarm.rotation.z=-speed*(t-6.)*1.25
   }
   tower.rotation.z=.056*(t-9.6)
   collars.forEach((g,i)=>g.rotation.z=(i-.5)*t*1.4)
   let id=0
   for(let index of [1,2,3,4]){
      const {r,n,rotor,frame}=bands[index]
      for(let side of [-1,1])for(let k=1;k<3;k++){
         let a=side*TAU/n*(k*12)-rotor.rotation.z
         let from=location(a,r+2.9).applyQuaternion(frame.quaternion)
         let to=location(0,146,index%2===0?11.5:-11.5).applyQuaternion(tower.quaternion)
         connect(id++,from,to)
      }
   }
 }
}

// Thin convoys of auxiliary mirrors, arranged in short staggered trains.
function fleet(frame,R,n,blue){
 const group=new T.Group(); frame.add(group)
 const {station,build}=workshop(group)
 for(let j=0;j<6;j++){
   let sign=j>2?-1:1, k=j%3
   let r=R+sign*(5.6+k*.97), z=sign*(7.2+k*2.17)
   for(let i=0;i<n;i++){
      let sector=Math.floor(i/27)
      if((sector+j)%5>2||i%27===26)continue
      let a=(i+j*.38)*TAU/n
      const {add}=station(location(a,r,z),Qz(-a))
      add(0,0,0,r*TAU/n*.83,.24,.81,k===1?1:0)
      if(i%3!==0)add(0,.17,0,r*TAU/n*.63,.134,.27,blue?14:15)
      if(i%27===0)add(0,0,0,.61,.782,.94,blue?11:10)
   }
 }
 build();return group
}
