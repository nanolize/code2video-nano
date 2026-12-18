import * as T from '/three.module.js'
import {build} from './street.mjs'
import {camera,lights} from './timing.mjs'
const opt=new URLSearchParams(location.search),W=+opt.get('w')||1920,H=+opt.get('h')||1080
const canvas=document.querySelector('canvas')
const gl=new T.WebGLRenderer({canvas,antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'})
gl.setSize(W,H,false);gl.setClearColor(0xffffff)
const [fs,post,raw,noise]=await Promise.all([fetch('/light.glsl').then(x=>x.text()),fetch('/end.glsl').then(x=>x.text()),...['masonry','grain'].map(s=>fetch('/work/'+s+'.bin').then(x=>x.arrayBuffer()))])
const tiles=new T.DataArrayTexture(new Uint8Array(raw),1024,1024,13)
tiles.generateMipmaps=true;tiles.minFilter=T.LinearMipmapLinearFilter;tiles.magFilter=T.LinearFilter
const grain=new T.DataTexture(new Uint8Array(noise),256,256,T.RedFormat)
for(let a of [tiles,grain]){a.wrapS=a.wrapT=T.RepeatWrapping;a.needsUpdate=true}
const scene=new T.Scene(),V=T.Vector3,cam=new T.PerspectiveCamera(56,W/H,.055,110),other=cam.clone()
const vs=`attribute vec4 tint;uniform int pass;uniform float t;
varying vec3 P,N;
varying vec4 K;
void main(){
 vec4 world=modelMatrix*vec4(position,1.);
 P=world.xyz;
 if(tint.w==19.){
  float u=t-length(cameraPosition-P)*.2;
  P+=vec3(.11*sin(u*1.31+P.z*7.),.137*sin(u+P.x*13.),.12*cos(u+P.y*3.));
  world.xyz=P;
 }
 N=mat3(modelMatrix)*normal;K=tint;
 gl_Position=projectionMatrix*viewMatrix*world;
 if(pass==1)gl_Position.z=P.y-.005-gl_Position.w;
 if(pass==2)gl_Position.z=5.545-P.x-gl_Position.w;
}`
const values={tiles,grain,src:lights.map(l=>new V(...l.p)),power:lights.map(l=>new T.Vector2(l.on,l.off)),pass:0,t:0,screen:new T.Vector2(W,H),reflection:null,moonVP:new T.Matrix4(),moonZ:null,shadow0:null,shadow1:null,shadow2:null,film:null,zbuf:null};
const uniforms=Object.fromEntries(Object.entries(values).map(([k,value])=>[k,{value}]))
const shade=new T.ShaderMaterial({vertexShader:vs,fragmentShader:fs,uniforms,side:T.FrontSide})
const roadMat=new T.ShaderMaterial({vertexShader:vs,fragmentShader:fs,uniforms,defines:{ROAD:1},side:T.FrontSide})
let set=build(scene,shade,roadMat)
console.log('faces',scene.children.reduce((s,m)=>s+m.geometry.index.count/3,0))
const zmat=new T.ShaderMaterial({vertexShader:vs,fragmentShader:`varying vec3 P;varying vec4 K;uniform int pass;
void main(){if(K.a>9.5&&K.a<12.5||K.a==15.||K.a==19.)discard;
gl_FragColor=vec4(pass==4?gl_FragCoord.z:distance(cameraPosition,P)/64.);}`,uniforms,side:T.DoubleSide})
let shadowOpt={type:T.HalfFloatType,format:T.RedFormat,magFilter:T.LinearFilter,minFilter:T.LinearFilter}
scene.overrideMaterial=zmat;
scene.children.forEach(m=>m.visible=m.name!=='alive')
for(let [i,l] of lights.entries()){
 let map=new T.WebGLCubeRenderTarget(768,shadowOpt),eye=new T.CubeCamera(.025,58,map)
 eye.position.fromArray(l.p);eye.update(gl,scene)
 uniforms['shadow'+i].value=map.texture
}
const sun=new T.OrthographicCamera(-21,21,21,-21,1,99)
sun.position.set(-5.75,26,-53.3);sun.lookAt(0,0,-11);sun.updateMatrixWorld()
uniforms.moonVP.value.multiplyMatrices(sun.projectionMatrix,sun.matrixWorldInverse)
uniforms.pass.value=4;
let moon=new T.WebGLRenderTarget(2048,2048,shadowOpt)
gl.setRenderTarget(moon);gl.render(scene,sun)
uniforms.moonZ.value=moon.texture;
scene.overrideMaterial=null;scene.children.forEach(m=>m.visible=true)
const box=new T.BoxGeometry(104,104,104)
let a=new Float32Array(box.attributes.position.count*4);a.fill(20)
box.setAttribute('tint',new T.BufferAttribute(a,4))
let sky=new T.Mesh(box,new T.ShaderMaterial({vertexShader:vs,fragmentShader:fs,uniforms,side:T.BackSide}));sky.renderOrder=50;scene.add(sky)
let options={type:T.HalfFloatType,format:T.RGBAFormat}
const film=new T.WebGLRenderTarget(W,H,{...options,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,depthTexture:new T.DepthTexture(W,H)})
uniforms.film.value=film.texture;uniforms.zbuf.value=film.depthTexture
let pool=new T.WebGLRenderTarget(Math.round(W*.50),Math.round(H*.50),options),bar=new T.WebGLRenderTarget(Math.round(W*.63),Math.round(H*.63),options)
const postScene=new T.Scene(),screenCam=new T.OrthographicCamera(-1,1,1,-1,.01,4)
screenCam.position.z=1
let finish=new T.ShaderMaterial({uniforms,vertexShader:`varying vec2 coord;void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}`,fragmentShader:post})
postScene.add(new T.Mesh(new T.PlaneGeometry(2,2),finish))
let depthOnly=new T.ShaderMaterial({vertexShader:vs,fragmentShader:'void main(){gl_FragColor=vec4(0.);}',uniforms,colorWrite:false})
gl.autoClear=false
function drawScene(eye){
 gl.clear();
 scene.overrideMaterial=depthOnly
 gl.render(scene,eye)
 scene.overrideMaterial=null
 if(eye===cam)uniforms.reflection.value=bar.texture
 gl.render(scene,eye)
}
function mirror(target,id,axis,h){
 const dir=cam.getWorldDirection(new V()),up=new V(0,1,0).applyQuaternion(cam.quaternion)
 other.copy(cam)
 other.position[axis]=2*h-cam.position[axis];dir[axis]*=-1;up[axis]*=-1
 other.up.copy(up);other.lookAt(dir.add(other.position));other.updateMatrixWorld()
 uniforms.pass.value=id;uniforms.reflection.value=null
 let x=0,y=0,w=target.width,b=target.height
 if(id===2){
 let pts=[]
 for(let j of [1.19,2.98])for(let z of [-8.78,-2.02])pts.push(new V(h,j,z).project(other))
 if(pts.every(p=>p.z<=1&&p.z>=-1)){
 let l=Math.min(...pts.map(p=>p.x)),r=Math.max(...pts.map(p=>p.x)),lo=Math.min(...pts.map(p=>p.y)),hi=Math.max(...pts.map(p=>p.y))
 x=Math.max(0,Math.floor((l+1)*.5*w)-5);y=Math.max(0,Math.floor((lo+1)*.5*b)-5)
 w=Math.min(w,Math.ceil((r+1)*.5*w)+5)-x;b=Math.min(b,Math.ceil((hi+1)*.5*b)+5)-y;
 if(w<=0||b<=0)return
 }
 }else{
 // The virtual camera looks up from below the road.
 let cutoff=new V(0,0,-1).applyQuaternion(other.quaternion);cutoff.y=0;cutoff.multiplyScalar(80).add(other.position).project(other)
 b=Math.min(b,Math.ceil((1.+cutoff.y)*.5*b)+57)
 if(b<1)return
 }
 target.scissor.set(x,y,w,b);target.scissorTest=true
 set.move(uniforms.t.value,other.position.toArray());gl.setRenderTarget(target);drawScene(other)
}
set.road.onBeforeRender=()=>{uniforms.reflection.value=pool.texture;roadMat.uniformsNeedUpdate=true}
window.renderAt=function(t){
 const {eye,yaw,tilt,fov}=camera(t)
 cam.position.fromArray(eye);cam.rotation.set(tilt*Math.PI/180,-yaw*Math.PI/180,0,'YXZ')
 cam.fov=fov;cam.updateProjectionMatrix();cam.updateMatrixWorld()
 uniforms.t.value=t;
 set.road.visible=false;
 mirror(bar,2,'x',5.5465);mirror(pool,1,'y',0)
 set.move(t,eye)
 uniforms.pass.value=0;uniforms.reflection.value=bar.texture
 set.road.visible=true;set.road.renderOrder=25
 gl.setRenderTarget(film);drawScene(cam)
 gl.setRenderTarget(null);gl.render(postScene,screenCam)
}
const pixels=new Uint8Array(W*H*4),ctx=gl.getContext()
window.draw=async(t,id)=>{
 let st=performance.now()
 window.renderAt(t)
 ctx.readPixels(0,0,W,H,ctx.RGBA,ctx.UNSIGNED_BYTE,pixels)
 if(ctx.isContextLost())throw Error('context lost')
 await fetch('/pixels/'+id,{method:'POST',body:pixels})
 return performance.now()-st
}
if(!opt.has('driver'))window.renderAt(+opt.get('time')||0)
