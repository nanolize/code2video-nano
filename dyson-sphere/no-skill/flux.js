import * as T from './three.module.js'
import {V,PI,TAU,U,shader,rnd} from './star.js'
import {Qx,Qy,Qz,vec,X,Y,Z} from './alloy.js'
const plasmaV=`
 precision highp sampler3D;
 uniform sampler3D field;
 uniform float clock;
 attribute vec3 A,B,C;
 attribute vec4 H;
 varying float t,s,power,id;
 vec3 curl(vec3 p){return (texture(field,p*.0078125).xyz-.5)*2.;}
 vec3 path(float u){
   float d=u*2.-1.;
   float l=1.-d*d;
   float phase=clock*.37+H.z;
   vec3 p=A+B*sin(3.14159*(u-.5))+C*(l*(.84+.17*sin(phase+u*2.)));
   vec3 q=p*.28+clock*.194;
   float a=H.w;
   vec3 e=curl(q)+.34*curl(3.*q-clock*.5)+.124*curl(q*8.+H.z*.018+clock*.72);
   vec3 f=curl(q*1.7+H.y*11.+clock*.174)+.35*curl(q*4.8+H.y*34.-clock*.243);
   return p+a*(e+.43*f);
 }
 void main(){
   s=position.y*2.; t=position.x+.5;
   vec3 p=path(t);
   vec3 right=normalize(cross(cameraPosition-p,path(t+.008)-p));
   power=H.x;id=H.y;
   p+=right*s*H.y*(.91+.16*sin(t*23.+clock*1.6+H.z));
   gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
 }`
const plasmaF=`
 varying float t,s,power,id;
 uniform float clock;
 void main(){
   float x=max(0.,1.-abs(s));
   float heat=.62+.38*sin(t*26.-clock*3.65+id*61.)*sin(t*11.+clock*1.76);
   float a=pow(x,2.15)*power*heat;
   gl_FragColor=vec4(vec3(1.76,.078,.003)*a+vec3(.62,.59,.153)*a*a*.52,1.);
 }`
export function prominences(scene){
 const base=new T.PlaneGeometry(1,1,164,1), mesh=new T.InstancedBufferGeometry()
 mesh.index=base.index;mesh.attributes=base.attributes
 const A=[],B=[],C=[],H=[]
 function eruption(axis,tangent,span,height,count,force=1){
    let side=axis.clone().cross(tangent)
    const id=rnd()*19
    for(let i=0;i<count;i++){
      const halo=i<3,scale=span*.083
      let w=halo?(i+1)*1.18:.063+.22*rnd()**2
      let shift=(rnd()-.5)*.33
      let a=axis.clone().multiplyScalar(98-span*span*.005).addScaledVector(side,span*(rnd()-.5)*.47).addScaledVector(tangent,shift*span)
      let b=tangent.clone().multiplyScalar(span*(.68+.55*rnd())).addScaledVector(side,(rnd()-.5)*.32*span)
      let c=axis.clone().multiplyScalar(height*(.74+.39*rnd())+3.).addScaledVector(side,(rnd()-.5)*span*.43).addScaledVector(tangent,(rnd()-.5)*span*.48)
      A.push(...a.toArray());B.push(...b.toArray());C.push(...c.toArray())
      H.push((halo?.28:.46+1.93*rnd())*force,w*scale,id+rnd()*.71,scale*1.36)
    }
 }
 function around(a,x,b,width,height,c,k){
   const q=Qx(a).multiply(Qz(-x)).multiply(Qy(b))
   eruption(Y.clone().applyQuaternion(q),X.clone().applyQuaternion(q),width,height,c,k)
 }
 around(.38,-.078,.25,16,25,94,1.23)
 around(.14,.148,-.46,12,21,70)
 around(-.24,-.067,.46,24,26,90)
 around(.65,.21,-.31,10,19,47)
 for(let i=0;i<104;i++){
   let axis=vec(rnd()-.5,rnd()-.5,rnd()-.5).normalize(), tangent=axis.clone().cross(X).normalize()
   let r=3+rnd()**3*11
   eruption(axis,tangent,r,1.06*r,14,.91)
 }
 for(let [key,arr] of Object.entries({A,B,C,H}))mesh.setAttribute(key,new T.InstancedBufferAttribute(new Float32Array(arr),key==='H'?4:3))
 mesh.instanceCount=A.length/3
 const cloud=new T.Mesh(mesh,shader(plasmaV,plasmaF,{transparent:true,side:T.DoubleSide,forceSinglePass:true,depthWrite:false,blending:T.AdditiveBlending}))
 cloud.frustumCulled=false;scene.add(cloud)
}
