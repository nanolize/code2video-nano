import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
const {PI,sin,cos,sqrt,abs,max,min,pow}=Math,tau=2*PI,half=PI/2,V=(...v)=>new T.Vector3(...v)
const loop=(n,f)=>{for(let i=0;i<n;i++)f(i,tau*i/n)},sat=x=>min(1,max(0,x)),smooth=x=>sat(x)**2*(3-2*sat(x))
const rng=s=>()=>((s=Math.imul(1664525,s)+1013904223>>>0)/4294967296)
function ripples(){
 const r=rng(928),n=512,data=new Uint8Array(n*n*4),table=Float32Array.from({length:n*n},r)
 function noise(x,y,k){
  x*=k;y*=k
  let a=Math.floor(x),b=Math.floor(y),u=smooth(x-a),v=smooth(y-b)
  const f=(i,j)=>table[(i+a&k-1)+n*(j+b&k-1)]
  return (1-v)*(f(0,0)*(1-u)+f(1,0)*u)+v*(f(0,1)*(1-u)+f(1,1)*u)
 }
 function wave(x,y){return noise(x,y,4)*.4+noise(x,y,8)*.27+noise(x,y,16)*.17+noise(x,y,32)*.1+noise(x,y,64)*.06}
 loop(n*n,i=>{
  let x=(i%n)/n,y=Math.floor(i/n)/n,h=wave(x,y),j=wave(y,x),a=x*9+h*2.8,b=y*9+j*2.8,u=8,v=8
  for(let m=-1;m<2;m++)for(let l=-1;l<2;l++){
   let X=Math.floor(a)+l,Y=Math.floor(b)+m,k=(X%9+9)%9+(Y%9+9)%9*9,d=(a-X-.1-.8*table[k])**2+(b-Y-.1-.8*table[k+200])**2
   if(d<u){v=u;u=d}else v=min(v,d)
  }
  data.set([255*h,255/(1+380*(v-u)**2),255*noise(x,y,32),255*table[i]],i*4)
 })
 let tex=new T.DataTexture(data,n,n)
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.generateMipmaps=true;tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;tex.needsUpdate=true
 return tex
}
window.initFilm=async(W,H)=>{
 const R=new T.WebGLRenderer({powerPreference:'high-performance',antialias:false})
 R.setSize(W,H);R.autoClear=false;R.setClearColor(0,0)
 R.debug.onShaderError=(gl,p,v,f)=>{throw Error(gl.getProgramInfoLog(p)+gl.getShaderInfoLog(v)+gl.getShaderInfoLog(f))}
 const world=new T.Scene(),cam=new T.PerspectiveCamera(58,W/H,.07,260),light=new T.OrthographicCamera(-1,1,1,-1,.5,190)
 const depth=new T.DepthTexture(3072,3072),shadow=new T.WebGLRenderTarget(3072,3072,{depthTexture:depth}),depthMat=new T.MeshDepthMaterial({side:T.DoubleSide})
 const U=o=>Object.fromEntries(Object.entries(o).map(([k,value])=>[k,{value}]))
 const uniforms=U({t:0,dawn:0,foam:ripples(),sunMap:depth,sunProj:new T.Matrix4(),basis:cam.matrixWorld,aspect:new T.Vector2(),flash:0,iris:0})
 const common=`
 uniform float t,dawn;
 uniform sampler2D foam;
 const vec3 sun=vec3(.477,.81,-.342);
 float sat(float x){return clamp(x,0.,1.);}
 vec3 trans(float d){return exp(-mix(vec3(.068,.039,.029),vec3(.012,.0096,.0077),dawn)*d);}
 `
 const solid=new T.ShaderMaterial({uniforms,side:T.DoubleSide,vertexShader:common+`
 attribute vec4 paint;
 varying vec3 P,N,Q;
 varying vec4 M;
 void main(){
  M=paint; Q=position;
  mat4 m=modelMatrix*instanceMatrix;
  P=(m*vec4(position,1.)).xyz;
  mat3 a=mat3(m);
  N=normalize(a*(normal/vec3(dot(a[0],a[0]),dot(a[1],a[1]),dot(a[2],a[2]))));
  gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`,fragmentShader:common+`
 uniform sampler2D sunMap;
 uniform mat4 sunProj;
 varying vec3 P,N,Q;
 varying vec4 M;
 float visibility(vec3 p){
  vec3 s=(sunProj*vec4(p,1.)).xyz*.5+.5;
  if(max(abs(s.x-.5),abs(s.y-.5))>.498)return 1.;
  vec2 uv=s.xy*3072.-.5,f=fract(uv);
  float v=0.;
  for(int i=0;i<=1;i++)for(int j=0;j<=1;j++){
   vec2 b=vec2(i,j);
   float d=texture2D(sunMap,(floor(uv)+.5+b)/3072.).r;
   vec2 w=1.-abs(f-b);
   v+=w.x*w.y*smoothstep(s.z-.00021,s.z-.00004,d);
  }
  return v;
 }
 void main(){
  float dist=length(cameraPosition-P);
  vec3 v=(cameraPosition-P)/dist,n=normalize(N)*(gl_FrontFacing?1.:-1.);
  vec2 xz=P.xz-sun.xz*P.y/sun.y;
  vec2 coords=vec2(.82*P.x-.61*P.z+.15*P.y,.33*P.x+.43*P.z+P.y);
  vec4 coarse=texture2D(foam,coords*.113),fine=texture2D(foam,coords*.52);
  float ca=texture2D(foam,xz*.074+vec2(.018*t,.08*coarse.r)).g;
  ca*=.28+texture2D(foam,xz*.091-.024*t).r*1.6;
  ca+=texture2D(foam,xz*.158-vec2(.016*t,.023*t)).g*.37;
  float rough=M.a;
  vec3 c=M.rgb;
  n=normalize(n+(fine.rba-.5)*.093+(coarse.rba-.5)*.043);
  float rim=pow(1.-sat(dot(n,v)),3.),up=sat(n.y*.5+.5);
  if(rough<0.){
   c*=(-rough)*(.64+.36*up+rim+ca*.38);
   if(rough< -8.){
    vec3 ref=refract(-v,n,.64);
    float a=atan(ref.x,ref.z)+.53*sin(t*.81+Q.y)+.17*Q.x;
    float fil=pow(1.-abs(sin(a*4.8+Q.y*1.6)),6.);
    float pulse=sin(t*3.7+Q.y*4.);
    vec2 p=ref.xy*1.4+vec2(Q.y*.2,Q.x*.3-t*.09);
    float glint=texture2D(foam,p).g;
    float e=sat(.34+.41*sin(12.*n.x+4.*n.y+8.*n.z)+.22*coarse.b+.15*pulse);
    c=vec3(.008,.21,.47)+vec3(.013,1.67,1.35)*e+vec3(.37,1.42,1.1)*(glint+fil*2.6)+vec3(.57,1.,.81)*(rim+pow(e,7.))*3.;
   }
  }else{
   float l=dot(n,sun),vis=visibility(P+n*.037),lit=sat(l)*(.036+.964*vis);
   float patina=smoothstep(.512,.73,coarse.r*.6+fine.r*.24+coarse.b*.16);
   c=mix(c,vec3(.018,.16,.143),patina*.83*step(.1,rough));
   c*=.34+.56*fine.r+.36*coarse.b+.13*fine.a;
   vec3 r=reflect(-v,n);
   float gloss=texture2D(foam,.2*r.xz+.06*coords+.125*r.y).b;
   vec3 key=mix(vec3(1.17,1.34,1.46),vec3(3.58,2.81,1.39),dawn);
   vec3 base=c*(vec3(.038,.088,.129)*(.24+up)+key*lit*(1.+ca*4.3)+vec3(.24,.091,.035)*pow(1.-up,2.));
   float e=dot(r,sun);
   vec3 spec=(.081+c*1.27)*((pow(sat(e),86.)*7.+pow(sat(e),10.)*.75)*key*(.14+.86*vis)
    +vec3(.32,.86,1.)*(smoothstep(.3,.99,r.y)*(.067+gloss*.43)+rim*.43)
    +vec3(1.3,.68,.27)*(pow(sat(dot(r,normalize(vec3(-.56,.26,.81)))),22.)*1.8+smoothstep(.925,.99,1.-abs(r.y+.26))*(.075+gloss*.69)));
   vec3 toCore=vec3(0.,21.,0.)-P;
   vec3 local=vec3(.115,.98,.91)*min(2.5,32./(dot(toCore,toCore)+.6))*sat(dot(n,normalize(toCore)));
   base+=dawn*(c*vec3(1.17,.84,.44)+vec3(.056,.034,.001)*rough)*(.21+up*up+rim*.4);
   c=base+rough*spec+c*vec3(1.,.33,.06)*.122+local*(c+.28);
   c+=vec3(.006,.06,.106)*rim*(1.+.5*up);
   c+=vec3(.06,.23,.22)*rough*pow(sat(dot(r,normalize(vec3(-.71,.2,-.42)))),18.);
   c*=mix(.49,1.,smoothstep(-3.,4.,P.y));
  }
  gl_FragColor=vec4(c*trans(dist),dist);
 }`})
 const sky=common+`
 uniform mat4 basis;
 uniform vec2 aspect;
 uniform sampler2D frame;
 varying vec2 uv0;
 float water(vec2 p){
  return texture2D(foam,p*.045+vec2(.018,.027)*t).r*.71+texture2D(foam,p*.09-.028*t).r*.29;
 }
 void main(){
  vec4 src=texture2D(frame,uv0);
  vec3 eye=basis[3].xyz,ray=normalize(mat3(basis)*vec3((uv0*2.-1.)*aspect,-1.));
  vec3 s=normalize(vec3(.657,.163,-.737));
  float top=(56.-eye.y)/max(.001,ray.y),dist=src.a>.01?src.a:min(180.,top);
  float facing=dot(s,ray),h=smoothstep(-.63,.47,ray.y),a=sat(facing);
  vec3 sea=mix(vec3(.002,.008,.034),vec3(.003,.204,.356),pow(h,2.38));
  sea*=.48+.66*a*a+dawn*.15;
  sea+=vec3(.02,.117,.128)*dawn*pow(a,6.);
  vec3 col=src.rgb+(1.-trans(dist))*sea;
  if(src.a<.01&&ray.y>0.){
   vec2 p=eye.xz+ray.xz*top*(.49+.24*dawn);
   float w=water(p);
   vec2 dv=(vec2(water(p+vec2(.17,0)),water(p+vec2(0,.17)))-w)*4.3;
   vec3 dir=normalize(ray+vec3(dv.x,dv.y,-dv.x)*.79);
   float hl=sat(dot(dir,s));
   vec3 waves=vec3(.008,.24,.43)*(.63+w+dv.y)*(.25+.77*sin(32.*w))+vec3(.15,.69,.66)*pow(hl,19.)+vec3(6.,5.2,2.5)*pow(hl,165.);
   col+=waves*exp(-top*(.034-.015*dawn))*smoothstep(0.,.085,ray.y);
  }
  float len=min(dist,90.),shafts=0.;
  float dither=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  for(int i=0;i<18;i++){
   float d=(float(i)+dither)*len/18.;
   vec3 p=eye+ray*d;
   vec2 f=(p.xz-eye.xz+sun.xz*(eye.y-p.y)*.81)/(1.+max(0.,eye.y-p.y)*.018)+eye.xz*.33;
   float u=textureLod(foam,.026*f+.006*t,0.).r;
   float j=textureLod(foam,vec2(.035,.014)*f-.008*t,0.).b;
   shafts+=pow(sat((u-.32)*2.2),3.)*(.09+j*j)*exp(-d*.032);
  }
  vec3 beam=mix(vec3(.054,.612,.91),vec3(.77,1.15,.96),dawn);
  col+=beam*shafts*len*.0023*(.23+h*.6+pow(a,8.)*.94)*(1.+dawn*.38);
  col+=vec3(1.,.96,.66)*dawn*(.134*pow(a,68.)+1.64*pow(a,777.))*sat(dist/40.);
  gl_FragColor=vec4(col,1.);
 }`
 const passScene=new T.Scene(),quad=new T.Mesh(new T.PlaneGeometry(2,2))
 quad.frustumCulled=false;passScene.add(quad)
 const target=(k=1,samples=0)=>new T.WebGLRenderTarget(W/k|0,H/k|0,{type:T.HalfFloatType,samples,depthBuffer:!!samples})
 const frame=target(1,4),lit=target(),levels=[2,4,8,16,32].map(k=>target(k))
 const pass=(to,frag,inputs)=>{let m=new T.ShaderMaterial({uniforms:{...uniforms,...U(inputs)},depthWrite:false,depthTest:false,
  vertexShader:'varying vec2 uv0; void main(){ uv0=uv; gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:frag})
  return ()=>{quad.material=m;R.setRenderTarget(to);R.render(passScene,cam)}
 }
 const fog=pass(lit,sky,{frame:frame.texture}),blur=levels.map((b,i)=>{
  let a=i?levels[i-1]:lit
  return pass(b,`varying vec2 uv0; uniform sampler2D src; uniform vec2 stepUV;
  void main(){
   vec3 c=vec3(0.);
   for(int j=-1;j<=1;j++)for(int k=-1;k<=1;k++){
    vec3 p=texture2D(src,uv0+vec2(j,k)*stepUV).rgb;
    ${i?'':'p*=smoothstep(.48,1.85,max(p.r,max(p.g,p.b)));'}
    c+=min(p,vec3(6.))*float((2-abs(j))*(2-abs(k)));
   }
   gl_FragColor=vec4(c/16.,1.);
  }`,{src:a.texture,stepUV:new T.Vector2(1.33/a.width,1.33/a.height)})
 })
 const finish=pass(null,`varying vec2 uv0; uniform sampler2D src,b0,b1,b2,b3,b4; uniform float flash,iris,t;
 void main(){
  vec2 p=uv0-.5;
  vec3 c=texture2D(src,uv0).rgb+.14*texture2D(b0,uv0).rgb+.12*texture2D(b1,uv0).rgb+.16*texture2D(b2,uv0).rgb+.16*texture2D(b3,uv0).rgb+.24*texture2D(b4,uv0).rgb;
  c*=.968-1.21*dot(p,p);
  c+=flash*vec3(.68,1.,.91)*(2.-dot(p,p)*3.);
  c=max(c-.005,0.);
  c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
  c=pow(c,vec3(.47,.47,.46));
  c+=.025*(fract(52.982*fract(dot(gl_FragCoord.xy+t,vec2(.06711056,.00583715))))-.5);
  gl_FragColor=vec4(c*iris,1.);
 }`,{src:lit.texture,...Object.fromEntries(levels.map((v,i)=>['b'+i,v.texture]))})
 const moves=[],batches=new Map(),raw=new T.Object3D(),mat=new T.Matrix4(),id=new T.Matrix4()
 function transform(x=0,y=0,z=0,w=1,h=1,d=1,rx=0,ry=0,rz=0){
  raw.position.set(x,y,z);raw.rotation.set(rx,ry,rz);raw.scale.set(w,h,d);raw.updateMatrix();return raw.matrix
 }
 const root={node:world,m:id}
 function at(p,x,y,z,rx,ry,rz,s=1){return {node:p.node,m:new T.Matrix4().multiplyMatrices(p.m,transform(x,y,z,s,s,s,rx,ry,rz))}}
 function mobile(p,fn){
  let node=new T.Group(),base=new T.Group()
  base.applyMatrix4(p.m);p.node.add(base);base.add(node)
  if(fn)moves.push(t=>fn(node,t))
  return {node,m:id}
 }
 function add(p,g,c,...a){
  if(!batches.has(p.node))batches.set(p.node,new Map())
  let map=batches.get(p.node)
  if(!map.has(g))map.set(g,{ms:[],cols:[]})
  let {ms,cols}=map.get(g)
  ms.push(mat.multiplyMatrices(p.m,transform(...a)).clone());cols.push(...c)
 }
 const paint=(hex,k=.72)=>[...new T.Color(hex),k]
 const gold=paint(0xe99132),brass=paint(0xb6672b,.62),copper=paint(0x9d4927,.55),iron=paint(0x273b41,.46),jade=paint(0x18635f,.52),dark=paint(0x112333,.23),rock=paint(0x1f3e49,.04)
 const fire=paint(0xff9d35,-2.95),aqua=paint(0x2af1ef,-2.12),white=paint(0xffdf93,-4.82),blue=paint(0x16adcf,-1.6)
 const bevel=new RoundedBoxGeometry(1,1,1,1,.086),B=new T.BoxGeometry(),S=new T.SphereGeometry(1,24,16),ball=new T.IcosahedronGeometry(1,0),C=new T.CylinderGeometry(1,1,1,32),rod=new T.CylinderGeometry(1,1,1,10),tip=new T.CylinderGeometry(.06,1,1,12)
 const cache=new Map(),geo=(k,f)=>{if(!cache.has(k))cache.set(k,f());return cache.get(k)}
 const box=(p,c,...a)=>add(p,B,c,...a),orb=(p,c,x,y,z,r,b=r,d=r)=>add(p,S,c,x,y,z,r,b,d)
 const cyl=(p,c,x,y,z,r,h,g=C)=>add(p,g,c,x,y,z,r,h,r)
 const ring=(p,c,x,y,z,r,w,rx=0,ry=0,rz=0,arc=tau)=>{
  let v=+(w/r).toPrecision(2),n=arc===tau?(r<.5?24:64):40
  add(p,geo([v,n,arc].join(),()=>new T.TorusGeometry(1,v,8,n,arc)),c,x,y,z,r,r,r,rx,ry,rz)
 }
 const belt=(p,c,y,r,w)=>ring(p,c,0,y,0,r,w,half)
 function line(p,c,a,b,w,g=rod){
  let A=V(...a),D=V(...b).sub(A),h=D.length()
  A.addScaledVector(D,.5)
  let E=new T.Euler().setFromQuaternion(new T.Quaternion().setFromUnitVectors(V(0,1,0),D.normalize()))
  add(p,g,c,A.x,A.y,A.z,w,h,w,E.x,E.y,E.z)
 }
 function hose(p,c,pts,w,n=20){
  add(p,new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(a=>V(...a))),n,w,8),c)
 }
 const polar=(p,n,r,y,f)=>loop(n,(i,a)=>f(at(p,r*sin(a),y,r*cos(a),0,a),i,a))
 const radial=(p,n,r,z,f)=>loop(n,(i,a)=>f(at(p,r*cos(a),r*sin(a),z,0,0,a),i,a))
 const sides=f=>[-1,1].forEach(f)
 const port=(p,r,lamp)=>{
  let q=at(p,0,0,0,half)
  cyl(q,iron,0,0,0,r,.27*r)
  orb(p,lamp,0,0,.09*r,.81*r,.81*r,.34*r)
  ring(p,gold,0,0,.21*r,.9*r,.118*r)
  radial(p,8,.91*r,.32*r,q=>add(q,ball,brass,0,0,0,.065*r,.065*r,.065*r))
 }
 const pillar=(p,r,h)=>{
  cyl(p,iron,0,h/2,0,r,h)
  for(let y of [0,.14*h,.87*h,h])cyl(p,brass,0,y,0,r*1.18,.25*r)
  polar(p,8,r,0,q=>cyl(q,copper,0,.5*h,0,.119*r,h,rod))
 }
 const fx={uniforms,transparent:true,depthWrite:false,blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor}
 function veil(p,g,k){
  const obj=new T.Mesh(g,new T.ShaderMaterial({...fx,side:T.DoubleSide,vertexShader:`
   varying vec3 P,N;varying vec2 st;
   void main(){
    P=(modelMatrix*vec4(position,1.)).xyz;
    N=mat3(modelMatrix)*normal; st=uv;
    gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
   }`,fragmentShader:common+`
   varying vec3 P,N;varying vec2 st;
   void main(){
    vec3 v=cameraPosition-P;
    float edge=1.-abs(dot(normalize(v),normalize(N)));
    float f=texture2D(foam,P.xz*.055+t*.018).g;
    vec3 c=${k===0?'vec3(0.,.52,.94)*(.009+.37*pow(edge,3.)+.041*f+.036*pow(abs(sin(10.*P.y+t*.6)),85.))':'vec3(1.,.76,.33)*pow(st.y,2.)*.2*(.73+f)'};
    gl_FragColor=vec4(c*trans(length(v)),0.);
   }`}))
  obj.applyMatrix4(p.m);obj.layers.set(1);p.node.add(obj)
 }
 const fogSeed=rng(772)
 function motes(p,n,k,r=1,h=10){
  let g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(Array.from({length:n*3},fogSeed),3))
  const pts=new T.Points(g,new T.ShaderMaterial({...fx,defines:{K:k},vertexShader:common+`
   varying float lum;
   void main(){
    vec3 a=position,p;
    float w;
    #if K==0
     p=mod(a*50.+vec3(.23*t+.25*sin(a.y*26.+t),.3*t,.14*t)-cameraPosition+25.,50.)-25.;
     lum=(1.-smoothstep(13.,25.,length(p)))*(.15+.68*pow(a.y,3.))*(.57+.42*sin(135.*a.x+1.8*t));
     p+=cameraPosition;
     w=.016+.042*pow(a.y,4.);
    #else
     float y=mod(a.y*${h.toFixed(3)}+t*(1.05+1.5*a.z),${h.toFixed(3)});
     p=vec3(cos(y*2.+a.x*16.)*.14+(a.x-.5)*(.45+y*.11),y,sin(23.*a.z-y)*.16+(a.z-.5)*(.38+y*.12));
     p=(modelMatrix*vec4(p,1.)).xyz;
     lum=smoothstep(0.,.44,y)*(1.-smoothstep(.7,1.,y/${h.toFixed(3)}))*exp(-.03*length(p-cameraPosition));
     w=(.025+.21*pow(a.z,4.))*${r.toFixed(3)};
    #endif
    vec4 v=viewMatrix*vec4(p,1.);
    float size=w*projectionMatrix[1][1]*${H/2+'.0'}/max(.1,-v.z);
    lum*=smoothstep(.28,1.3,-v.z)*sat(size*.45);
    gl_Position=projectionMatrix*v;gl_PointSize=clamp(size,1.,160.);
   }`,fragmentShader:`varying float lum;
   void main(){
    vec2 p=gl_PointCoord*2.-1.;
    float d=length(p);
    if(d>1.)discard;
    #if K==0
     vec3 c=mix(vec3(.28,.79,1.),vec3(1.,.93,.63),lum)*pow(1.-d*d,2.);
    #else
     vec3 c=vec3(.31,.88,1.)*(.055+.84*pow(d,6.)+1.23*exp(-110.*((d-.79)*(d-.79)))*max(0.,p.y));
     c+=vec3(3.)*exp(-28.*dot(p+vec2(.34,.61),p+vec2(.34,.61)));
    #endif
    gl_FragColor=vec4(lum*c,0.);
   }`}))
  pts.applyMatrix4(p.m);pts.layers.set(1);pts.frustumCulled=false;p.node.add(pts)
 }
 motes(root,12500,0)
 function gear(p,r,rate,teeth=44,spokes=10){
  let q=mobile(p,(o,t)=>o.rotation.z=rate*t),s=at(q,0,0,0,0,0,0,r)
  for(let z of [-.079,.079]){
   let a=at(s,0,0,z,half)
   for(let [R,w,c] of [[.97,.028,gold],[.889,.072,brass],[.808,.023,gold],[.764,.014,copper],[.34,.022,brass],[.308,.009,fire]])belt(a,c,0,R,w)
   radial(s,spokes,.52,z,b=>{
    add(b,bevel,brass,0,0,0,.62,.062,.051)
    sides(j=>box(b,copper,.098,j*.078,0,.55,.032,.045,0,0,j*.22))
    box(b,gold,0,0,.029,.48,.012,.011)
    add(b,ball,iron,.19,0,.032,.027,.027,.022)
   })
  }
  radial(s,teeth,.94,0,(b,i)=>{
   add(b,bevel,i%2?copper:brass,.024,0,0,.158,.086,.249,.19)
   box(b,gold,.051,0,.129,.025,.09,.019,.19)
   for(let y of [-.03,.03])add(b,ball,iron,.02,y,.14,.009,.009,.011)
   box(b,iron,-.086,0,0,.095,.1,.178)
   add(b,ball,gold,-.044,0,.155,.023,.023,.019)
   if(i%4===0)box(b,fire,-.085,0,.151,.017,.049,.018)
  })
  let ax=at(s,0,0,0,half)
  for(let [R,z,h,c] of [[.28,0,.31,iron],[.245,.04,.28,copper],[.195,.075,.28,brass],[.12,-.31,1.01,iron]])cyl(ax,c,0,z,0,R,h)
  port(at(s,0,0,.204),.21,blue)
  ring(s,brass,0,0,.268,.121,.011)
  radial(s,8,.084,.279,b=>box(b,brass,0,0,0,.16,.012,.018))
  orb(s,gold,0,0,.28,.05,.05,.023)
 }
 const road=mobile(root)
 for(let [x,y,z,r,a] of [[-7.4,5.6,76,6.65,.34],[7.7,6.3,65,7.1,-.36],[-8.9,5,53,7,.32],[10,6,47,7.8,-.54],[-15.1,10,71,4.1,.36],[15,3,61,4.5,-.4]]){
  let p=at(road,x,y,z,0,a)
  gear(p,r,x<0?-.248:.22)
  pillar(at(p,0,-y-2,-2.6),1.12,y+2)
  line(p,copper,[0,0,-3.9],[0,0,-1.2],1)
 }
 for(let z of [71,56,41]){
  let p=at(road,0,2.6,z)
  for(let [r,w,c,d] of [[5.6,.53,copper,0],[5.54,.135,gold,.51],[6.4,.23,brass,0],[5,.082,fire,0],[5.18,.138,brass,.42],[7,.1,jade,0]]){
   ring(p,c,0,0,d,r,w,0,0,0,PI)
   sides(j=>cyl(p,c,j*r,-3,d,w,6))
  }
  loop(13,i=>{
   let a=i*PI/12,b=at(p,5.6*cos(a),5.6*sin(a),0,0,0,a)
   cyl(b,iron,0,0,0,.71,.36)
   sides(j=>cyl(b,brass,0,j*.17,0,.73,.061))
   port(at(b,0,0,.674),.213,i%3?aqua:fire)
   box(b,copper,.83,0,0,.92,.123,.22)
  })
  sides(j=>{
   let a=at(p,4.41*j,-2.65,.88)
   pillar(a,.51,2.47)
   cyl(a,jade,0,2.62,0,.38,.46)
   belt(a,gold,2.85,.44,.106)
   motes(at(a,0,2.76,0),175,1,1.26)
   for(let y of [.29,1.56])line(a,copper,[0,y,0],[j*2,y,0],.227)
   let b=at(p,j*3.77,-2.64,1.02)
   cyl(b,brass,0,.55,0,.19,1.1)
   orb(b,fire,0,1.24,0,.215,.38,.215)
   belt(b,gold,1.56,.16,.055)
   for(let x of [4.8,5.32,6.1])line(p,x<5?brass:copper,[x*j,-2.9,-15],[x*j,-2.9,z===71?22:0],.214)
  })
 }
 const plaza=at(root,0,0,18),glass=at(plaza,0,.34,0)
 veil(glass,new T.SphereGeometry(12.97,96,56,0,tau,0,half),0)
 for(let [y,r,h,c] of [[-1,14,2.65,iron],[.25,13.7,.21,brass],[.39,12.8,.1,jade],[.51,7,.14,iron],[.63,6.5,.14,brass],[.76,6,.14,jade],[.89,5.5,.14,dark],[1,3,.13,brass]])cyl(plaza,c,0,y,0,r,h)
 for(let r of [2,4.9,6.45,7.1,8,10.1,12.8,13.61])belt(plaza,r<5?fire:gold,r<5?.961:r<7?.71:.44,r,.063)
 polar(plaza,48,9.97,.448,q=>box(q,brass,0,0,0,.095,.036,5.53))
 polar(at(glass,0,0,0,0,.558),6,0,0,(q,i)=>{
  ring(q,brass,0,0,0,13,.113,0,-half,0,half)
  ring(q,blue,0,0,0,12.86,.043,0,-half,0,half)
  pillar(at(q,0,0,12.76),.36,2.3)
  orb(q,i%2?fire:aqua,0,2.6,12.76,.223,.56,.223)
 })
 for(let a of [.182,.94,1.25,1.46]){
  belt(glass,brass,13*sin(a),13*cos(a),.11)
  belt(glass,aqua,13*sin(a)+.13,13*cos(a),.042)
 }
 polar(plaza,12,5.18,1,(q,i)=>{
  pillar(q,.21,1.47)
  orb(q,fire,0,1.76,0,.155,.48,.155)
  cyl(q,gold,0,2.21,0,.16,.31,tip)
 })
 pillar(at(plaza,0,1,0),.78,1.6)
 let ast=mobile(at(plaza,0,3.4,0),(o,t)=>o.rotation.y=t)
 ring(ast,gold,0,0,0,1.35,.076,.51)
 ring(ast,brass,0,0,0,1.17,.095,-.9)
 orb(ast,aqua,0,0,0,.57)
 const city=rng(323)
 function palace(p,h,r,rich){
  const k=rich?12:8
  for(let [y,w,d,c] of [[.33,.98,.72,dark],[.76,.83,.47,jade],[.54,1.06,.081,copper],[.59,1.12,.035,brass],[.92,1,.055,brass],[.96,1.15,.027,gold],[.98,1.07,.05,iron]])cyl(p,c,0,y*h,0,r*w,d*h)
  polar(p,k,r*.982,0,(q,i)=>{
   box(q,brass,0,h*.305,0,r*.089,h*.56,r*.138)
   box(q,copper,0,h*.764,-.14*r,r*.126,h*.32,r*.15)
   let a=at(q,0,0,0,0,PI/k)
   for(let j=0;j<(rich?5:2);j++){
    let upper=j===0
    box(a,city()<.16?blue:fire,r*(upper?-.208:-.238),h*(upper?.748:.12+.113*j),r*(upper?-.181:-.063),r*.111,h*(upper?.199:.057),r*.068)
   }
  })
  orb(p,rich?brass:city()>.45?copper:jade,0,h,0,r,r*1.12,r)
  if(rich){
   polar(p,12,0,h,q=>ring(q,gold,0,0,0,r*1.051,.033*r,0,-half,0,half))
   belt(p,gold,h,r*1.09,r*.047)
   belt(p,fire,.61*h,1.051*r,.028*r)
   polar(p,6,r*1.05,h*.6,q=>{
    cyl(q,iron,0,r*.36,0,r*.123,r*.72,rod)
    cyl(q,gold,0,r,0,r*.16,r*.64,tip)
   })
  }
  cyl(p,gold,0,h+r*1.2,0,r*.254,r*.56)
  cyl(p,brass,0,h+r*1.85,0,r*.155,r*1.22,tip)
  orb(p,fire,0,h+1.53*r,0,r*.114)
 }
 for(let [D,n] of [[16,8],[25,14],[34,22],[44,26],[59,32]]){
  polar(at(root,0,-2,0,0,city()),n,D,0,(q,i)=>{
   let p=at(q,city()*3-1,0,city()*3-1)
   if(p.m.elements[14]>4&&abs(p.m.elements[12])<13)return
   let tall=i%3===1&&D<40,h=3+city()**2*9+(tall?6:0),r=1.02+city()*1.74+(tall?.68:0)
   if(D===16&&p.m.elements[14]>0)h=5
   if(D>=34&&p.m.elements[14]<-4)h*=1.45
   palace(p,h,r,tall)
   if(D<=34)for(let j of [-1,1])palace(at(p,j*r*1.24,0,-r*.42),h*(.37+city()*.29),r*.46,false)
  })
  if(D<44){
   let s=at(root,0,0,0,0,-half-.36)
   for(let [y,w,c] of [[.3,.68,copper],[1,.25,gold],[1.23,.093,fire]])ring(s,c,0,y,0,D,w,half,0,0,tau-.72)
  }
 }
 for(let j of [-1,1])for(let z of [-9,9,24]){
  let q=at(root,j*(z===24?17:12),-1,z)
  palace(q,z===24?9:z===9?7:16,2.13,true)
  gear(at(q,0,6,2.34,0,-j*.32),2.55,j*.31,32,8)
 }
 for(let [radius,n,h] of [[31,18,6.3],[47,22,11.3]]){
  let arc=at(root,0,0,0,0,-half-.86)
  let w=radius*sin(PI/n),z=radius*cos(PI/n)
  for(let [dy,c,r] of [[0,iron,.62],[.54,brass,.18],[.8,fire,.041]])ring(arc,c,0,h+dy,0,radius,r,half,0,0,tau-1.72)
  for(let i=0;i<n;i++){
   if(abs((i+.5)/n-.5)>.346)continue
   let p=at(root,0,0,0,0,(i+.5)*tau/n),q=at(p,0,h-w*.73,z)
   ring(q,copper,0,0,0,w,.38,0,0,0,PI)
   ring(q,gold,0,0,.25,w-.31,.082,0,0,0,PI)
   pillar(at(q,-w,-h,0),.53,h+4.31)
   orb(q,fire,-w,w*.73+1.02,0,.32)
   for(let x of [-.73,0,.73])cyl(q,brass,x*w,w*.78,0,.115,w*.51,rod)
  }
 }
 for(let j of [-1,1]){
  gear(at(root,j*28,10,-11,0,-j*.54),7.6,j*.135,48,12)
  for(let i of [0,1,2,3]){
   let h=13.4+6*sin(i*1.31),p=at(root,j*(24+1.48*i),0,-15+1.8*i)
   pillar(p,.83,h)
   cyl(p,jade,0,h+1,0,1.14,1.4)
   belt(p,brass,h+1.9,1.18,.22)
   belt(p,fire,h+.43,1.18,.096)
   motes(at(p,0,h+2,0),80,1,1.83,13)
  }
 }
 const tower=at(root,0,-1,0)
 for(let [y,r,h,c] of [[.07,10,2,iron],[1.18,9.5,.4,brass],[1.45,8.9,.24,copper],[1.67,8.3,.22,gold],[3,7.7,2.5,iron],[4.15,7.94,.31,brass],[4.47,7.71,.3,copper],[5,6,.97,jade],[6,5.62,1,brass],[8,4.27,4,jade],[10.3,5.02,.7,brass],[10.86,4.79,.42,copper],[12,3.85,2.27,iron],[13.37,4,.46,brass],[13.8,4.58,.43,copper],[14.13,4.96,.21,gold],[14.35,3.96,.21,iron],[14.63,3.21,.4,gold],[14.93,2.74,.3,iron],[15.2,2.32,.28,aqua]])cyl(tower,c,0,y,0,r,h)
 for(let [y,r] of [[2.1,7.83],[5.43,6.28],[9.61,4.51],[11.13,4.42],[13.12,4.07],[14.5,3.48],[15.53,2.23]])belt(tower,y>10?aqua:fire,y,r,.087)
 polar(tower,24,0,0,(q,i)=>{
  for(let [y,z,h] of [[3.15,7.68,1.34],[8,4.25,2.7],[12.1,3.84,1.52]])box(q,y>10?blue:fire,0,y,z,.33,h,.13)
  let a=at(q,0,0,0,0,PI/24)
  cyl(a,brass,0,8,4.3,.18,3.24,rod)
  cyl(a,gold,0,12,3.86,.13,2.27,rod)
  if(i%2)return
  pillar(at(a,0,1.34,7.5),.36,5.43)
  cyl(a,gold,0,8,7.5,.42,2.54,tip)
  line(a,copper,[0,6,7.5],[0,10,4.53],.27)
  line(a,gold,[0,6.63,7.55],[0,10.3,4.57],.081)
  cyl(a,brass,0,15.24,4.55,.28,2.18,tip)
  orb(a,fire,0,16.31,4.55,.118)
 })
 const core=at(root,0,21,0)
 const gem=mobile(core,(o,t)=>{o.rotation.y=t*.68;o.position.y=.22*sin(1.9*t)})
 let crystal=new T.BufferGeometry(),verts=[]
 loop(8,(j,a)=>{
  const point=(r,y,u)=>[r*sin(u),y,r*cos(u)]
  const b=a+PI/4,A=point(.84,-.45,a),B=point(.84,-.45,b),C=point(1,.29,a+.38),D=point(1,.29,b+.38)
  verts.push(...A,...B,...C,...B,...D,...C,...C,...D,0,1,0,...B,...A,0,-1,0)
 })
 crystal.setAttribute('position',new T.Float32BufferAttribute(verts,3));crystal.computeVertexNormals()
 add(gem,crystal,paint(0x16cbbf,-9),0,0,0,1.88,4.51,1.88)
 polar(gem,8,0,0,(q,i)=>{
  let a=at(q,0,0,2.61,0,0,0,.74+.26*sin(4*i))
  add(a,crystal,aqua,0,.62*sin(i*4),0,.225,1.68,.235,.16)
  line(q,white,[0,-4.5,0],[0,-2.03,1.58],.023)
  line(q,white,[.7,1.31,1.745],[0,4.5,0],.023)
 })
 for(let i=0;i<4;i++){
  let r=3.68+.88*i
  let q=mobile(core,(o,t)=>{
   o.rotation.set(i===3?.32+.21*sin(t):half+.61*sin(t*.58+i*2.37),i===3?.4*sin(t*.5):.4*cos(i+t*.71),t*(i%2?-.42:.56))
  })
  ring(q,i%2?copper:brass,0,0,0,r,.19)
  sides(j=>ring(q,gold,0,0,j*.166,r,.062))
  ring(q,i%2?fire:aqua,0,0,0,r-.198,.028)
  radial(q,60,r+.165,0,(a,j)=>{
   box(a,j%5?brass:gold,0,0,0,j%5?.14:.32,.13,.27)
   if(j%5===0){
    cyl(at(a,0,0,0,half),iron,0,0,0,.248,.42,rod)
    sides(z=>orb(a,i%2?fire:aqua,0,0,z*.215,.143,.143,.063))
   }
  })
 }
 loop(4,i=>{
  let q=mobile(at(core,0,0,0,.17*i,0,.29*i),(o,t)=>o.rotation.y=(.57+i*.19)*t)
  loop(114,(j,a)=>{
   let r=2.6+i*.25
   add(q,ball,j%4?aqua:white,r*sin(a),3.4*sin(a*2+i),r*cos(a),.023,.045,.017)
  })
 })
 function sub(scale,trajectory){
  let p=at(mobile(root,trajectory),0,0,0,0,0,0,scale)
  orb(p,brass,0,0,0,2.72,.96,.91)
  orb(p,copper,-1.41,0,0,1.77,.686,.624)
  for(let x of [-2.72,-2.27,-1.79,-1.15,-.38,.42,1.24,1.93,2.23]){
   let r=x< -1.77?.66*sqrt(1-((x+1.41)/1.8)**2):.947*sqrt(1-(x/2.73)**2)
   ring(p,x< -2?copper:gold,x,0,0,r,.049,0,half)
  }
  sides(j=>{
   for(let i=0;i<4;i++){
    let x=1.57-i*.782
    port(at(p,x,.047,j*.882*sqrt(1-(x/2.72)**2),0,(j<0?PI:0)+.17*j*x),.313,i===0?white:aqua)
   }
   hose(p,copper,[[-2.99,-.08,.33*j],[-1.86,-.34,.63*j],[.32,-.49,.8*j],[2,-.27,.59*j],[2.33,.12,.36*j]],.072)
   line(p,gold,[-1.21,.68,.49*j],[1.1,.68,.49*j],.051)
   for(let i=0;i<28;i++){
    let x=i*.158-2
    add(p,ball,iron,x,.47,j*.79*sqrt(1-x*x/5),.034,.034,.034)
   }
   for(let a of [at(p,-2.57,0,0,j*half),at(p,-2.62,0,0,j<0?PI:0)]){
    orb(a,copper,0,.64,0,.41,.59,.061)
    line(a,gold,[-.42,1.07,0],[.28,.52,0],.052)
   }
  })
  orb(p,iron,2.23,0,0,.56,.614,.6)
  port(at(p,2.59,.02,0,0,half),.472,white)
  veil(at(p,5.21,0,0,0,0,half),new T.CylinderGeometry(.22,1.29,5,24,1,true),1)
  const tail=mobile(at(p,-3.23,0,0),(o,t)=>o.rotation.x=t*14)
  radial(at(tail,0,0,0,0,half),4,.369,0,a=>orb(at(a,0,0,0,.56),gold,0,0,0,.36,.14,.036))
  line(p,iron,[-2.92,0,0],[-3.44,0,0],.156)
  ring(p,brass,-3.19,0,0,.781,.065,0,half)
  let a=at(p,-.37,.86,0)
  for(let [y,r,h,c] of [[0,.675,.21,iron],[.21,.463,.38,copper],[.43,.418,.168,fire],[.58,.536,.129,gold]])cyl(a,c,0,y,0,r,h)
  polar(a,10,.432,.401,q=>cyl(q,brass,0,0,0,.034,.217,rod))
  hose(a,brass,[[0,.58,0],[0,1.1,0],[.12,1.27,0],[.45,1.27,0]],.095)
  port(at(a,.42,1.27,0,0,half),.166,aqua)
  motes(at(p,-3.5,0,0,0,0,1.36),99,1,.62,4)
 }
 sub(1.28,(o,t)=>{
  o.position.set(2.33*(t-9),4.82+.42*sin(1.17*t),22.15+.21*(t-9)-.227*(t-9)**2)
  o.rotation.set(.04*sin(t*2),-.12+.161*(t-9),.041*cos(t*1.17))
 })
 sub(.73,(o,t)=>{o.position.set(1.62*(8-t),4.2+.53*sin(t),12.6);o.rotation.y=PI+.28})
 sub(1.18,(o,t)=>{o.position.set(1.9*(t-22),13.7+sin(t),34);o.rotation.y=-.51})
 function manta(i,dx,dz,y,s){
  let p=mobile(root,(o,t)=>{
   o.position.set(1.1-1.53*(t-9)+dx,y+.48*sin(1.86*t+i),21.4+2.15*(t-9)+dz)
   o.rotation.set(.17+.21*sin(t+i),-.43-.09*cos(t),.32*sin(.94*t+i*.3))
  })
  p=at(p,0,0,0,0,0,0,s)
  orb(p,jade,0,0,0,.625,.274,1.42)
  orb(p,gold,0,.137,.08,.389,.19,1.21)
  for(let z of [-1,-.64,-.25,.16,.55])ring(p,brass,0,0,z,.32,.041)
  sides(j=>{
   orb(p,white,j*.367,.028,1.015,.124,.124,.164)
   hose(p,brass,[[.31*j,0,.9],[.53*j,.04,1.28],[.58*j,.17,1.62],[.44*j,.21,1.81]],.077)
   orb(p,aqua,.44*j,.21,1.81,.083)
   let wing=at(p,.32,0,0)
   if(j<0)wing=at(p,-.32,0,0,0,0,PI)
   const width=.438,zf=k=>1.25-.134*k-.019*k*k,zb=k=>-1.51+.255*k-.035*k*k
   loop(6,k=>{
    let q=mobile(wing,(o,t)=>o.rotation.z=j*(k?.224:.35)*sin(2.65*t-k*.49+i*1.31))
    let g=geo('fin'+k,()=>{
     let v=[]
     for(let x of [0,1])for(let z of [zb(k+x),zf(k+x)])for(let y of [-1,1])v.push(width*x,y*(.112-(k+x)*.015),z)
     let h=new T.BufferGeometry()
     h.setAttribute('position',new T.Float32BufferAttribute(v,3));h.setIndex([1,3,7,7,5,1,0,4,6,6,2,0,0,1,5,5,4,0,2,6,7,7,3,2])
     h.computeVertexNormals();return h
    })
    add(q,g,k%3?jade:brass)
    let f=zf(k),b=zb(k)
    line(q,gold,[0,0,f],[width,0,zf(k+1)],.069)
    line(q,brass,[.016,0,b],[.016,0,f],.113-k*.012)
    line(q,aqua,[0,0,b],[width,0,zb(k+1)],.043)
    for(let z of [.15,.34,.57])orb(q,blue,.19,0,b+(f-b)*z,.063,.146-k*.016,.091)
    wing=at(q,width,0,0)
   })
  })
  let q=at(p,0,0,-1.04)
  loop(9,j=>{
   let a=mobile(q,(o,t)=>o.rotation.set(.087*sin(2.5*t-.57*j),.128*cos(2*t-.71*j),0))
   line(a,j%2?brass:iron,[0,0,0],[0,0,-.372],.114-j*.009)
   orb(a,aqua,0,0,-.35,.066)
   q=at(a,0,0,-.356)
  })
 }
 manta(0,0,0,8.24,1.25);manta(1,-4.08,-4.72,7.82,.87);manta(2,5.08,-1.42,8.14,.93);manta(3,1.48,-7.07,9.36,.69)
 const reef=rng(67)
 cyl(root,rock,0,-5,0,145,4)
 const stone=new T.DodecahedronGeometry(1,0)
 for(let D of [48,68,88,109]){
  polar(root,46,D,-5,(p,i)=>{
   let h=(4+19*reef()**2)*(D<60?.35:1)
   if(p.m.elements[14]>0&&abs(p.m.elements[12])<16)return
   add(p,stone,rock,0,0,0,7+7*reef(),h,8,.23*reef(),i)
   add(p,stone,dark,4,0,0,6,h*.72,9,.12,i)
  })
 }
 const frond=new T.BufferGeometry(),leaves=[],idx=[]
 loop(14,j=>{
  let u=j/13,w=pow(sin(PI*u),.7)*.077
  sides(d=>leaves.push(d*w+.112*sin(5*u),u,u*u*.32+.037*sin(9*u)))
  if(j){let k=j*2;idx.push(k-2,k,k+1,k+1,k-1,k-2)}
 })
 frond.setAttribute('position',new T.Float32BufferAttribute(leaves,3));frond.setIndex(idx);frond.computeVertexNormals()
 loop(105,i=>{
  let p=at(road,(i%2?1:-1)*(3.22+reef()*4),-2.85,41+reef()*46)
  loop(13,j=>{
   let r=1+reef()**2*5
   add(p,frond,j%3?jade:dark,reef()-.5,0,reef()-.5,r,r,r,.23*reef(),reef()*tau,.46*reef())
  })
  polar(p,6,.35,0,(q,j)=>{
   let h=1.67+sin(j*5)*.88
   line(q,copper,[0,0,0],[0,h,.5],.117)
   orb(q,j%3?blue:fire,0,h,.5,.131,.186,.141)
  })
 })
 loop(400,i=>{
  let j=i%2?1:-1,x=(3.7+reef()*21)*j,z=30+reef()*66,r=.34+reef()**3*4
  add(road,stone,rock,x,-2.47,z,r,r*(.51+reef()),r*1.32,.5,reef()*6)
  if(i%6)return
  for(let k=0;k<6;k++){
   let h=.9+reef()*3.8
   line(road,jade,[x,-1.93,z],[x+reef()*1.5-.75,h-2,z+reef()],.151,tip)
  }
 })
 for(let [x,y,z,n,d] of [[-5,7,57,82,1],[20,11,32,134,-1],[6,18,-12,113,-1],[22,25,18,119,-1],[-34,33,30,106,1],[-32,14,-6,120,1]]){
  let q=mobile(at(root,x,y,z),(o,t)=>{o.position.x=d*(t-10)*1.28;o.position.y=sin(t*1.34)*.6})
  loop(n,i=>{
   let a=reef()*18-9,b=reef()-.5,s=.095+reef()*.265,p=at(q,a,b*(6-.38*abs(a))+sin(a*.64),reef()*5,0,d<0?PI:0,.16*cos(i),s)
   add(p,ball,iron,0,0,0,1,.323,.26)
   add(p,ball,jade,-.95,0,0,.392,.47,.089)
  })
 }
 for(let [node,map] of batches)for(let [g,{ms,cols}] of map){
  let inst=new T.InstancedMesh(g.clone(),solid,ms.length)
  inst.geometry.setAttribute('paint',new T.InstancedBufferAttribute(new Float32Array(cols),4))
  ms.forEach((m,i)=>inst.setMatrixAt(i,m));node.add(inst)
 }
 batches.clear()
 const SHOTS=[
  [0,6,61,18,u=>{
   let a=tau*u
   return [[1.08*sin(a*1.31-.68),4.24+.85*cos(a-.6),85-41*u],[-1.7*sin(a+.71),5.62+.64*sin(a),72-42*u],.058*sin(a+.5)]
  }],
  [6,12,54,19,u=>{
   let x=(u-.5)*14
   return [[-2.14+3.9*u*u,9.7-3.93*u,41-17*u+2*u*u],[x*.59+.46,6.01+.62*u,20.5-1.1*u],.039*cos(PI*u)]
  }],
  [12,18,57,14,u=>{
   let a=1.09-1.5*u,r=20.8-13.2*u-7.4*u**4
   return [[r*sin(a),14.6+6.4*sin(u*half),r*cos(a)],[0,20.6+.4*u,0],-.14*sin(u*PI)]
  }],
  [18,24,60,58,u=>{
   let r=43+68*u-17*u*u,a=-.64+.31*u
   return [[r*sin(a),23+31*(1.33*u-.33*u*u),r*cos(a)],[0,11+11.5*u,0],.039*(1-u)]
  }]
 ]
 cam.layers.enable(1)
 return {gl:R.getContext(),draw(t){
  const [start,end,fov,k,shot]=SHOTS.find(([s,e])=>t>=s&&t<e),u=(t-start)/(end-start),[pos,aim,tilt]=shot(u)
  cam.position.set(...pos);cam.lookAt(...aim);cam.rotateZ(tilt);cam.fov=fov;cam.updateProjectionMatrix();cam.updateMatrixWorld()
  const h=Math.tan(fov*PI/360)
  uniforms.aspect.value.set(h*W/H,h);uniforms.t.value=t
  uniforms.dawn.value=t<18?0:.72+.28*smooth(u*1.6)
  uniforms.flash.value=1.68*smooth(1-abs(t-18)/.56)
  uniforms.iris.value=.68+.32*smooth(t/.47)
  road.node.visible=start===0||start===18
  moves.forEach(f=>f(t))
  let focus=V(...aim)
  light.position.copy(focus).addScaledVector(V(.477,.81,-.342),94);light.lookAt(focus)
  light.left=light.bottom=-k;light.right=light.top=k;light.updateProjectionMatrix();light.updateMatrixWorld()
  uniforms.sunProj.value.multiplyMatrices(light.projectionMatrix,light.matrixWorldInverse)
  world.overrideMaterial=depthMat;R.setRenderTarget(shadow);R.clear();R.render(world,light)
  world.overrideMaterial=null;R.setRenderTarget(frame);R.clear();R.render(world,cam)
  fog();blur.forEach(f=>f());finish()
 }}
}
