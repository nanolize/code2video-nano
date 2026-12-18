import * as T from './three.module.js'
import {rnd,TAU,PI,shader,U} from './star.js'
import {Qx,Qy,Qz,workshop,point,vec,Z} from './alloy.js'
import {track} from './orbits.js'
const local=(theta,r,z)=>vec(Math.sin(theta)*r,Math.cos(theta)*r,z)
function rotor(parent,z,radius,num){
 const g=new T.Group()
 g.position.z=z
 parent.add(g)
 const {station,rod,build}=workshop(g)
 const power=num%3===1?10:11
 const n=72,d=TAU/n,r=radius
 for(let i=0;i<n;i++){
    let a=d*i
    const {add,at}=station(local(a,r,0),Qz(-a))
    const tooth=i%6===0, segment=i%6
    const pitch=d*r
    add(0,.66,0,pitch*.997,1.31,2.62,0)
    add(0,2.04,0,pitch*1.14,1.06,1.72,4)
    add(0,-.041,0,pitch*.89,.26,2.16,4)
    if(segment!==1){
       add(0,-.252,0,pitch*.8,.19,1.79,1)
       add(0,-.344,.02,pitch*.61,.041,1.49,5)
    }
    for(let s of [-1,1]){
       add(0,1.1,1.411*s,pitch*.89,.93,.23,1)
       add(0,1.075,1.56*s,pitch*.7,.48,.15,4)
       add(0,1.12,1.64*s,pitch*.43,.086,.07,segment===1?power:15)
       add(0,3.21,s*1.1,pitch*1.29,.28,.25,2)
       add(0,4.97,s*1.12,pitch*1.44,.54,.67,0)
       add(0,5.24,s*1.48,pitch*1.31,.24,.23,1)
       add(0,5.11,s*1.6,pitch*1.19,.08,.04,14)
       rod(at(-pitch*.672,3.27,s*1.16),at(pitch*.71,4.9,s*1.17),.204,1)
       rod(at(pitch*.672,3.27,s*1.16),at(-pitch*.71,4.9,s*1.17),.108,2)
       if(!tooth){
         add(pitch*.34,.4,1.37*s,.061,.41,.14,2)
         if(segment===3||segment===4)add(0,-.42,1.12*s,pitch*.79,.217,.155,power)
       }
    }
    if(tooth){
       add(0,1.7,0,1.54,6.31,3.52,0)
       add(0,-1.47,0,1.82,.61,3.82,4)
       add(0,-1.82,0,1.23,.094,2.8,2)
       add(0,-1.897,0,.68,.097,2.4,power)
       for(let s of [-1,1]){
          add(0,.61,s*1.84,.89,3.62,.36,1)
          add(0,.04,s*2.05,.57,1.46,.19,4)
          add(0,-.407,s*2.17,.43,.81,.09,12)
          add(0,2.9,s*1.973,.95,2.73,.62,4)
          add(0,3.22,s*2.304,.18,1.48,.08,10)
          add(s*.76,1.2,0,.17,4.84,2.,2)
          add(s*.88,.086,0,.07,1.72,1.12,5)
          add(s*.905,.086,0,.071,1.52,.086,power)
       }
    }else if(segment===3){
       add(0,5.6,0,2,1.88,2.89,0)
       add(0,6.89,0,.89,.82,1.72,4)
       add(0,8.29,0,.134,2.55,.18,1)
       add(0,9.59,0,.16,.21,.18,12)
    }
 }
 build()
 for(let s of [-1,1]){
   track(g,r+.148,s*1.34,.071,power===11?1:0,1,1.82)
   track(g,r+.361,s*1.37,.054,power===11?1:0,1,.41)
   track(g,r+2.53,s*1.11,.063,0,z,.92)
   track(g,r-.587,s*.618,.043,1,4,1.6)
   track(g,r+5.68,s*.98,.083,0,z,.72)
 }
 return g
}
function girders(parent){
 const group=new T.Group()
 parent.add(group)
 const {station,rod,build}=workshop(group)
 for(let i=0;i<12;i++){
    let a=TAU*i/12
    const {add,at}=station(local(a,20,30),Qz(-a))
    for(let side of [-1,1]){
       for(let level of [-1,1])add(1.78*side,1.36*level,0,.39,.56,105,1)
       add(1.57*side,-1.58,0,.15,.15,104,15)
       add(1.41*side,-1.79,0,.05,.05,101,10)
       for(let j=0;j<24;j++){
          let z=-50+4.24*j
          rod(at(1.78*side,-1.34,z),at(1.78*side,1.34,z+4.24),.34,4)
          rod(at(1.78*side,1.34,z),at(1.78*side,-1.34,z+4.24),.18,2)
          rod(at(1.78*side,-1.34,z),at(-1.78*side,-1.34,z+4.24),.22,1)
          if(j%4===0)add(0,0,z,4.57,3.92,1.87,4)
          add(1.4*side,-1.37,z,.1,.48,1.05,14)
       }
    }
 }
 build()
 return group
}
const boltV=`
 attribute float offset;
 varying vec2 coord;
 uniform float clock;
 precision highp sampler3D;
 uniform sampler3D field;
 void main(){
   coord=uv;
   float a=offset+.51*uv.x;
   float t=clock*2.;
   vec3 u=vec3(a*37.,t,13.8);
   vec3 j=texture(field,u/128.).rgb-.5;
   j+=.52*(texture(field,u*3./128.).rgb-.5);
   j+=.26*(texture(field,u*9./128.).rgb-.5);
   float r=10.47+j.x*1.47+uv.y*.46;
   vec3 p=vec3(sin(a)*r,cos(a)*r,j.z*.6+uv.y*.26);
   gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
 }`
const boltF=`varying vec2 coord; uniform float clock;
 void main(){
   float s=abs(coord.y-.5)*2.;
   float flash=.7+.3*sin(clock*26.+coord.x*11.);
   vec3 c=vec3(.023,.46,1.74)*exp(-s*2.5)+vec3(2.,5.2,7.81)*exp(-s*13.);
   gl_FragColor=vec4(c*flash,1.);
 }`
export function electricity(parent){
 let geo=new T.InstancedBufferGeometry(),plane=new T.PlaneGeometry(1,1,86,1)
 geo.attributes=plane.attributes;geo.index=plane.index;geo.instanceCount=12
 geo.setAttribute('offset',new T.InstancedBufferAttribute(new Float32Array(Array.from({length:12},(_,i)=>i*TAU/12)),1))
 let m=new T.Mesh(geo,shader(boltV,boltF,{transparent:true,side:T.DoubleSide,forceSinglePass:true,depthWrite:false,blending:T.AdditiveBlending}))
 m.frustumCulled=false
 parent.add(m)
 return m
}
const dustV=`
 attribute vec4 mote;
 varying vec2 coord;
 varying float intensity;
 uniform float clock;
 void main(){
    coord=position.xy*2.;
    vec3 p=mote.xyz;
    p+=vec3(.53*sin(clock*2.+p.z),.37*cos(clock+p.x),2.16*(clock-15.));
    vec4 p1=modelViewMatrix*vec4(p,1.);
    float streak=.044+.22*fract(mote.w*64.);
    p1.z+=coord.x*streak;
    vec2 d=normalize(p1.xy+vec2(.023));
    p1.xy+=(d*coord.x*.024+vec2(d.y,-d.x)*coord.y*.023)*(.58+.92*mote.w);
    intensity=(.31+3.8*mote.w*mote.w)*smoothstep(1.,4.,-p1.z);
    gl_Position=projectionMatrix*p1;
 }`
const dustF=`
 varying vec2 coord;
 varying float intensity;
 void main(){gl_FragColor=vec4(vec3(1.3,.57,.14)*exp(-3.5*dot(coord,coord))*intensity,1.);}
`
function dust(parent){
 let geo=new T.InstancedBufferGeometry(),plane=new T.PlaneGeometry()
 geo.attributes=plane.attributes;geo.index=plane.index;geo.instanceCount=7200
 let p=[]
 for(let i=0;i<geo.instanceCount;i++)p.push(45*rnd()-22,45*rnd()-22,138*rnd()-40,rnd())
 geo.setAttribute('mote',new T.InstancedBufferAttribute(new Float32Array(p),4))
 let m=new T.Mesh(geo,shader(dustV,dustF,{transparent:true,side:T.DoubleSide,forceSinglePass:true,depthWrite:false,blending:T.AdditiveBlending}))
 m.frustumCulled=false;parent.add(m)
}
export function passage(scene){
 const tunnel=new T.Group()
 tunnel.position.set(-84,65,119)
 scene.add(tunnel)
 let rotors=[]
 for(let i=0;i<7;i++){
    let g=rotor(tunnel,69-14*i,12.4+.74*Math.cos(i*1.91),i)
    if(i%3!==1){
       const arc=electricity(g)
       arc.scale.setScalar((12.4+.74*Math.cos(i*1.91)-1.82)/10.7)
       arc.position.z=1.71
    }
    rotors.push(g)
 }
 const long=girders(tunnel)
 dust(tunnel)
 const path=new T.CatmullRomCurve3([
   vec(-22,7,101),vec(-6.7,3.6,79),vec(4.2,3.2,59),vec(6.91,-3.7,41),
   vec(-.67,-7,21),vec(-6.2,1.8,3),vec(4.4,5.2,-21)
 ],false,'catmullrom',.5)
 return (camera,t)=>{
   tunnel.visible=t>=12&&t<18
   if(!tunnel.visible)return
   const time=t-12
   rotors.forEach((g,i)=>g.rotation.z=t*((i%2?-1:1)*.22+.21*Math.sin(i*22.))+.04*t)
   long.rotation.z=-.088*time
   let p=path.getPoint(time/6)
   camera.position.copy(p).add(tunnel.position)
   let roll=-.39*Math.cos(time*1.49)+.21*Math.sin(time*2.31)
   let yaw=.027*p.x-.086*Math.sin(time*1.34)-.29*Math.exp(-((time-6)**2)*1.49)
   let down=.031*p.y+.047+.092*Math.sin(time*1.66)
   camera.quaternion.copy(Qy(yaw)).multiply(Qx(-down)).multiply(Qz(roll))
   camera.fov=69+7*Math.sin(time*.57)
   camera.near=.08
   camera.updateProjectionMatrix()
 }
}
