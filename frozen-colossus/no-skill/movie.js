import * as T from './three.module.js'
import * as shader from './shader.js'
import {build} from './build.js'
const W=innerWidth,H=innerHeight;
const ren=new T.WebGLRenderer({alpha:false,antialias:false,preserveDrawingBuffer:false,powerPreference:'high-performance'});
ren.setSize(W,H);ren.autoClear=false;ren.info.autoReset=false;
const gl=ren.getContext();
const vec=(...v)=>new T.Vector3(...v);
const scene=new T.Scene(),camera=new T.PerspectiveCamera(52,16/9,.32,1300);
const sun=vec(-.804,.696,.46).normalize()
const U={};
function u(k,v){U[k]={value:v}}
u('sun',sun);u('tm',0);u('eye',camera.position);u('cam',new T.Matrix3());u('tanF',1);u('last',new T.Matrix4());u('dims',new T.Vector2(W,H));
function mat(kind){
 const glass=['shell','split'].includes(kind)
 return new T.ShaderMaterial({vertexShader:shader.solidVert,fragmentShader:shader.solidFrag,uniforms:U,side:T.DoubleSide,transparent:glass,depthWrite:!glass,forceSinglePass:true,defines:kind==='shell'?{SHELL:1,DEBRIS:1}:kind==='chips'?{DEBRIS:1}:kind==='hills'?{HILLS:1}:{}})
}
function target(w,h,z=false,samples=0){
 const a=new T.WebGLRenderTarget(w|0,h|0,{type:T.HalfFloatType,depthBuffer:z,samples});
 if(z)a.depthTexture=new T.DepthTexture(w|0,h|0,T.UnsignedIntType)
 return a
}
const main=target(W,H,true,4),mist=target(W/2,H/2),lit=target(W,H),raw=target(W,H);
u('depthMap',main.depthTexture);u('fog',mist.texture)
const shadow=target(4608,4608,true),sc=new T.OrthographicCamera(-97,97,97,-97,1,480);
sc.position.copy(sun).multiplyScalar(243).add(vec(0,55,10));sc.lookAt(0,55,10);sc.updateMatrixWorld()
u('shadowMatrix',new T.Matrix4().multiplyMatrices(sc.projectionMatrix,sc.matrixWorldInverse))
u('shade',shadow.depthTexture)
const plane=new T.PlaneGeometry(2,2),screenCam=new T.Camera();
function pass(name,materialUniforms=U){
 const mesh=new T.Mesh(plane,new T.ShaderMaterial({vertexShader:shader.screen,fragmentShader:shader[name],depthWrite:false,depthTest:false,uniforms:materialUniforms}))
 mesh.frustumCulled=false;return mesh;
}
const sky=pass('sky'),air=pass('mist'),comp=pass('atmos',{...U,src:{value:main.texture}})
u('focus',21);const lens=pass('lens',{...U,src:{value:raw.texture}})
const snow=(()=>{
 let g=new T.InstancedBufferGeometry().copy(plane);
 let a=[],s=839462;
 for(let i=0;i<119000*4;i++){s=(Math.imul(16807,s)+1)>>>0;a.push(s/4294967296)}
 g.setAttribute('flake',new T.InstancedBufferAttribute(new Float32Array(a),4));
 const obj=new T.Mesh(g,new T.ShaderMaterial({vertexShader:shader.snowVert,fragmentShader:shader.snowFrag,uniforms:U,depthTest:false,depthWrite:false,transparent:true}));obj.frustumCulled=false;return obj
})();
let chain=[],src=lit.texture;
function blur(div,name,dir,high=0){
 const tar=target(W/div,H/div)
 chain.push([pass('blur',{src:{value:src},axis:{value:new T.Vector2(dir[0]/tar.width,dir[1]/tar.height)},high:{value:high}}),tar])
 src=tar.texture;if(name)u(name,src)
}
for(let i=1;i<=4;i++){
 blur(2**i,null,[1.09,0],i===1?1:0);blur(2**i,'b'+i,[0,1.09])
}
src=U.b2.value;blur(5,null,[2.3,0]);blur(6,'line',[6.7,0])
const output=pass('film',{...U,src:{value:lit.texture}})
function draw(obj,dest,cam=screenCam,clean=false){
 ren.setRenderTarget(dest);if(clean)ren.clear();ren.render(obj,cam)
}
// Time, camera xyz, target xyz, vertical angle, bank
const keys=[
 [0,-32.5,-4.75,114,-31,-10.83,87,63,-3.3],
 [1.5,-32.91,.52,94,-29.2,2,64,61,-4.7],
 [3,-29.95,5.82,76,-33.1,10.8,44,58,1.8],
 [4.65,-23.53,10.6,64,-34,13,44,55,4.1],
 [5.55,-18.96,14.69,59,-32,18.3,39,55,2.1],
 [6.4,-14.06,18.93,57.25,-28,32,25,57,-1.7],
 [7.52,-9.3,26.24,60.25,-16,48,13,58,-4.6],
 [8.86,-8.2,37.87,69.8,-2,64,10,55,-1.88],
 [10.12,-12.42,50.82,67.75,0,66.13,9,52,1.4],
 [11.13,-18.4,65.18,52,-.3,75,8,53,2.4],
 [12.2,-20.32,78.58,39.4,0,84.38,7,51,2.8],
 [13.5,-12.8,84.16,34.18,.2,84.1,8,50,1],
 [14.81,2.3,86.4,34.52,0,84.22,8,51,-2.4],
 [16.32,22.9,89.91,34.21,0,84.57,7,53,-4],
 [17.65,43.7,94.71,40.98,0,82.64,4,52,-2.2],
 [18.78,55.21,95.03,71.4,0,75.41,3,50,.46],
 [20.4,51.47,86.12,128.72,0,63,3,48,1.4],
 [22.35,18.42,62.31,194.56,0,54.5,2,45,0],
 [24.05,-19.7,49.1,231.74,0,55,0,44,0]
]
function pose(t){
 let i=0;while(i<keys.length-2&&keys[i+1][0]<t)i++;
 const a=keys[Math.max(0,i-1)],b=keys[i],c=keys[i+1],d=keys[Math.min(keys.length-1,i+2)],dt=c[0]-b[0],s=(t-b[0])/dt;
 const [,x,y,z,cx,cy,cz,f,bank]=b.map((v,j)=>{
   let v0=(c[j]-a[j])/(c[0]-a[0]),v1=(d[j]-b[j])/(d[0]-b[0]);
   return v+(c[j]-v)*s*s*(3-2*s)+dt*s*(1-s)*((1-s)*v0-s*v1)
 });
 const gust=.032+.059*(1-T.MathUtils.smoothstep(t,2,9));
 camera.position.set(x+gust*Math.sin(3.8*t),y+.6*gust*Math.cos(4.3*t),z);
 camera.lookAt(cx,cy+.041*Math.sin(4.3*t),cz);camera.rotateZ(bank*Math.PI/180);
 camera.fov=f;camera.updateProjectionMatrix();camera.updateMatrixWorld();
 U.focus.value=Math.max(6,Math.hypot(cx-x,cy-y,cz-z)-5.9)*(.46+.54*T.MathUtils.smoothstep(t,.6,2.5))
 U.cam.value.setFromMatrix4(camera.matrixWorld);U.tanF.value=Math.tan(f*Math.PI/360)
}
let update;
const depthMaterial=new T.MeshBasicMaterial({side:T.DoubleSide,colorWrite:false})
function cast(){
 const hidden=scene.children.filter(m=>m.material.defines.DEBRIS&&m.visible)
 hidden.forEach(m=>m.visible=false)
 scene.overrideMaterial=depthMaterial;draw(scene,shadow,sc,true);scene.overrideMaterial=null;
 hidden.forEach(m=>m.visible=true)
}
function render(i,buf){
 const t=i/60;U.tm.value=t
 pose(t-1/60);U.last.value.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
 pose(t);update(t);ren.info.reset();if(t>9.32)cast();
 draw(sky,main,screenCam,true)
 draw(scene,main,camera);
 draw(air,mist);draw(comp,raw);draw(lens,lit);
 snow.geometry.instanceCount=Math.floor(119000*(1-.8*T.MathUtils.smoothstep(t,2.8,9.8)))
 draw(snow,lit,camera);
 for(const p of chain)draw(...p)
 draw(output,null);
 gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,buf)
}
window.run=async frames=>{
 const data=new Uint8Array(await (await fetch('/fields.bin')).arrayBuffer());
 const tex=new T.DataTexture(data,1536,1536);
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;tex.generateMipmaps=true;tex.needsUpdate=true;
 u('fields',tex);
 update=build(scene,mat);update(0)
 cast();
 const buf=new Uint8Array(W*H*4);
 const inflight=[];
 for(let i of frames){
   render(i,buf);
   inflight.push(fetch('/frame/'+i,{method:'POST',body:buf}).then(r=>{if(!r.ok)throw Error('Transfer failed')}))
   if(inflight.length>=3)await inflight.shift()
 }
 await Promise.all(inflight)
}
