import * as T from 'three'
const {PI,sin,cos,pow,sqrt}=Math, tau=PI*2
const random=s=>()=>((s=Math.imul(1664525,s)+1013904223>>>0)/4294967296)
const sat=x=>Math.min(1,Math.max(0,x)), ease=x=>sat(x)**2*(3-2*sat(x))
const SHOTS=[ // t, radius, orbit, latitude, pan, tilt, roll, fov
 [0,42,-.83,.21,-.082,.038,-.24,43],
 [2.6,28,-.67,.16,-.051,.019,-.18,42],
 [4.7,16,-.4,.109,0,0,-.092,41],
 [6,10.5,.016,.165,.235,-.036,-.21,52],
 [7.5,7.25,1.15,.135,.65,-.13,-.36,65],
 [9.3,5.74,3.07,.1,.86,-.18,-.206,70],
 [10.5,5.36,4.25,.116,.69,-.091,.072,69],
 [12,6.34,5.24,.22,.376,.176,.4,60],
 [13.4,7.7,5.65,.206,.085,.246,.29,53],
 [15,8.76,5.93,.083,-.083,.015,.056,49],
 [16.56,8.95,6.106,.061,-.148,-.187,-.185,48],
 [18,11.26,6.228,.09,-.087,-.081,-.117,47],
 [20.6,16.65,6.424,.064,.012,.013,.029,43],
 [23.4,20.6,6.5,.041,0,0,0,40],
 [24,20.6,6.5,.041,0,0,0,40]]
function cameraAt(t){
 const i=SHOTS.findLastIndex(k=>k[0]<=t), a=SHOTS[i], b=SHOTS[i+1], p=SHOTS[i-1]||a, q=SHOTS[i+2]||b
 const h=b[0]-a[0], k=(t-a[0])/h
 return a.map((v,j)=>{
  const m=(b[j]-p[j])/(b[0]-p[0]), n=(q[j]-v)/(q[0]-a[0])
  return v+ease(k)*(b[j]-v)+k*(1-k)*h*((1-k)*m-k*(i>=SHOTS.length-3?0:n))
 })
}
window.initFilm=async(W,H)=>{
 const renderer=new T.WebGLRenderer({antialias:false,alpha:false})
 renderer.setSize(W,H)
 const gl=renderer.getContext(), cam=new T.PerspectiveCamera(45,W/H,.02,150), world=new T.Scene()
 const V=(...a)=>new T.Vector3(...a), U=u=>Object.fromEntries(Object.entries(u).map(([k,value])=>[k,{value}]))
 const material=(vertexShader,fragmentShader,uniforms={},opts={})=>new T.ShaderMaterial({vertexShader,fragmentShader,uniforms,...opts})
 function add(scene,g,m,type=T.Mesh){
  const obj=new type(g,m); obj.frustumCulled=false; scene.add(obj); return obj
 }
 const attr=(g,name,x,n)=>g.setAttribute(name,new T.Float32BufferAttribute(x,n))
 const seed=random(2345), noise=new T.DataTexture(Uint8Array.from({length:512*512*4},()=>seed()*256),512,512)
 noise.wrapS=noise.wrapT=T.RepeatWrapping; noise.generateMipmaps=true
 noise.magFilter=T.LinearFilter; noise.minFilter=T.LinearMipmapLinearFilter;noise.needsUpdate=true
 const common=U({grain:noise,t:0}), field=`
 uniform sampler2D grain;
 uniform float t;
 const float pi=3.14159265;
 float S(float a,float b,float x){return smoothstep(a,b,x);}
 float sq(float x){return x*x;}
 float G(float x){return exp(-x*x);}
 mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
 float f(vec2 x){return texture2D(grain,x/512.).r-.5;}
 vec2 warp(vec2 x){return texture2D(grain,x/512.).gb-.5;}
 float fb(vec2 x){
   mat2 m=mat2(1.84,1.,-1.,1.84);
   float a=f(x);x=m*x;
   a+=.57*f(x);x=m*x;
   return a+.32*f(x)+.19*f(m*x)+.104*f(m*m*x);
 }`
 const sky=new T.Scene(), cube=new T.WebGLCubeRenderTarget(2048,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
 const vault=new T.SphereGeometry(75,48,32), vs=`
 varying vec3 dir;
 void main(){dir=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,0.);gl_Position.z=gl_Position.w;}`
 const backdrop={depthTest:false,depthWrite:false,side:T.BackSide}
 add(sky,vault,material(vs,field+`
 varying vec3 dir;
 void main(){
   vec3 d=normalize(dir);
   vec2 uv=vec2(dot(d,vec3(.88,.48,-.27)),dot(d,vec3(-.48,.88,.06)));
   vec2 p=uv*vec2(3.,6.)+d.z*vec2(.9,.4);
   p+=.37*warp(p*.93)+.111*warp(p*4.9);
   float large=fb(p),gas=fb(p*3.+large),dust=fb(p*8.5+1.8*warp(p*3.5)),fine=fb(p*55.);
   float lat=uv.y+.05*large+.016*gas+.008*dust;
   float belt=G(lat*5.)+.48*G(lat*11.);
   float knots=G((lat-.012)*17.)*(.32+exp2(3.3*gas))+.5*G(lat*4.);
   float mist=exp2(2.7*large+2.4*gas+1.6*dust+fine);
   float speck=exp2(6.*f(p*249.)+5.*f(p*431.)+2.*fine);
   float lane=G((lat+.012*gas+.007*fine)*34.)+.7*G((lat-.067-.026*gas)*49.);
   float att=exp(-lane*exp(1.5*dust+1.2*fine)*2.4);
   vec3 c=mix(vec3(.018,.033,.074),vec3(.124,.073,.05),S(-.6,.6,gas+.61*large+.3*d.z));
   c*=att*(.084*mist*(.09+belt)+knots*(.18+.08*speck)+.12*belt);
   c+=vec3(.022,.041,.085)*exp2(3.2*gas+1.6*dust)*(.03+.32*belt);
   gl_FragColor=vec4(c+vec3(.0007,.001,.003),1.);
 }`,common,backdrop))
 const starG=new T.BufferGeometry(), starR=random(550), pos=[], tint=[]
 for(let i=0;i<298000;i++){
  let a=tau*starR(), y=i<117000?2*starR()-1:(starR()+starR()+starR()-1.5)*.255
  let r=sqrt(1-y*y), x=r*sin(a),z=r*cos(a), h=starR()**10, u=starR()
  pos.push(x*.878-y*.479,x*.479+y*.878-z*.068,z)
  tint.push(u,h,starR())
 }
 attr(starG,'position',pos,3);attr(starG,'data',tint,3)
 const glow={transparent:true,blending:T.AdditiveBlending,depthWrite:false}
 add(sky,starG,material(`
 attribute vec3 data;
 varying vec3 c;
 varying float w;
 void main(){
  vec4 p=viewMatrix*vec4(position,0.);
  gl_Position=projectionMatrix*vec4(p.xyz*20.,1.);
  float s=data.y*data.y;
  c=mix(vec3(.24,.5,1.),vec3(1.,.72,.4),data.x)*(.034+.16*data.z+3.75*s+46.*pow(s,10.));
  w=(2.4+2.4*data.z+4.*s+28.*pow(s,9.))/abs(p.z);
  gl_PointSize=w;
 }`,`
 varying vec3 c;varying float w;
 void main(){
  vec2 p=(gl_PointCoord-.5)*w;
  float d=length(p);
  float a=exp(-dot(p,p)/( .5+w*.012))+.021*exp(-d*11./w);
  if(w>18.)a+=.025*exp(-abs(p.y)*2.6-abs(p.x)*.24);
  gl_FragColor=vec4(c*a,1.);
 }`,{},glow),T.Points)
 new T.CubeCamera(.05,100,cube).update(renderer,sky)
 const lens=material(vs,field+`
 uniform samplerCube stars;
 varying vec3 dir;
 // Null geodesic in the ray's orbital plane. u = Schwarzschild radius / r.
 float acc(float u){return u*(1.5*u-1.);}
 vec2 advance(vec2 a,float h){
   float x=a.x,v=a.y,k=acc(x),l=acc(x+v*h*.5),m=acc(x+h*.5*(v+k*h*.5));
   float n=acc(x+h*(v+.5*h*l));
   return a+h*vec2(v+h*(k+l+m)/6.,(k+2.*l+2.*m+n)/6.);
 }
 float ignite(){return S(2.48,3.68,t);}
 vec3 plasma(float r,vec2 e,float depth,float side){
   float w=log(r/3.45),a=t*pow(4./r,1.22)*.69;
   vec2 v=rot(a+w*.86)*e;
   float l=w+.037*f(v*4.+w*9.)+.013*f(v*9.+w*22.)+.006*sin(27.*w+v.x*4.-t*2.);
   vec2 q=v*2.54+vec2(17.,4.)*(l+.039*t)+12.;
   vec2 k=warp(q*1.4)+.29*warp(q*4.);
   float b=fb(q+1.1*k), fil=fb(q*vec2(4.7,2.1)+k*1.6+b);
   float vein=fb(vec2(l*112.+b*1.9,v.y*3.+v.x*4.+l*8.)+2.*v);
   float lace=f(vec2(l*362.+vein*1.6,v.x*9.+v.y*14.)+b*2.);
   vec2 eddy=rot(t*.26+w*1.84)*e;
   float cloud=fb(eddy*2.8+l*8.+.45*warp(eddy*4.+l*17.));
   float crest=G((vein+.26*fil-.12)*9.);
   float hot=exp2(2.97*b+1.75*fil+1.87*vein+lace+1.86*cloud);
   hot*=.72+.93*crest;
   float lead=2.44+1.01*(.5+.5*e.x)+.19*w+.18*b;
   float pulse=G((t-lead-.28)*3.45);
   float light=(S(lead,lead+.39,t)+pulse*3.4)*S(2.74,3.67,r+.3*b+.15*vein);
   float mass=exp(-2.92*w)*(1.-S(9.,17.4,r+b*2.));
   float inner=G((w-.097+.025*b)*16.);
   float dop=1.+.42*side;
   float g=mass*(.147+1.36*hot)*dop;
   float heat=g+.8*inner+.63*depth;
   vec3 col=vec3(1.,.074+.252*S(.03,1.7,heat)+.34*S(1.7,7.,heat),.009+.082*S(.2,2.4,heat)+.34*S(1.7,7.,heat));
   return col*light*(g+inner*(.41+.88*hot)+.025*mass)*(1.+depth*1.53);
 }
 vec4 disk(vec2 a,vec3 n,vec3 h,float index,float side){
   float r=1./max(.001,a.x);
   if(r>20.||r<2.3)return vec4(0.);
   vec2 p=r*n.xz, delta=(h.xz-n.xz*(a.y*r))/h.y;
   float dz=min(.34,.0045*r*length(delta));
   vec2 off=delta*(dz/max(length(delta),.001));
   vec3 c=plasma(r,n.xz,index,side);
   vec2 pp=p+off,pm=p-off;
   c=.62*c+.19*(plasma(length(pp),normalize(pp),index,side)+plasma(length(pm),normalize(pm),index,side));
   float alpha=S(2.92,3.75,r)*(1.-S(6.65,14.,r))*ignite();
   return vec4(c,alpha*.915);
 }
 vec3 beam(vec3 o,vec3 d,float b){
   float k=-dot(o.xz,d.xz)/dot(d.xz,d.xz);
   vec3 p=o+d*k;
   float y=abs(p.y),w=.114+.072*y,age=t-12.42;
   if(y<2.17||length(p.xz)>7.*w||age<0.)return vec3(0.);
   float speed=age*7.-y+2.6;
   float front=S(-.3,.99,speed)*(1.+2.7*G(speed));
   float lum=S(2.49,3.96,b)*front*(1.-.56*S(17.,22.,t));
   float v=0.,g=0.,wind=sin(y*3.6-t*7.);
   for(int i=0;i<16;i++){
     vec3 a=p+d*w*(float(i)-7.5)*.28;
     float z=abs(a.y),u=z*2.85-t*8.6;
     vec2 r=a.xz/w-.105*vec2(sin(u*.35),cos(u*.41))-.29*warp(vec2(u*.44,7.));
     vec2 q=rot(z*.57-t*2.)*r;
     float m=length(r),l=fb(q*3.4+u*.41);
     float j=exp2(l*2.45+1.22*f(q*11.+u*1.3)+.64*wind);
     vec2 spiral=rot(u*.63-z*1.9)*q;
     float strand=length(vec2(abs(spiral.x)-.66-.126*wind,spiral.y));
     v+=j*(G(m*6.4)+.08*G(m*2.32)+.115*G(strand*6.));
     g+=j*(G((m-.79-.32*l)*6.)*.167+.061*G(m));
   }
   float x=length(p.xz)/w;
   return lum*pow(3.6/y,1.6)*(vec3(.68,.91,1.)*v*2.08+vec3(.03,.27,1.)*(g+.23*G(x*.48)));
 }
 void main(){
   vec3 o=cameraPosition,d=normalize(dir),e=normalize(o);
   float u=1./length(o),co=dot(d,e);
   vec3 m=d-e*co;
   float si=max(1.e-6,length(m));
   vec3 h=m/si;
   float b=si/(u*sqrt(1.-u)),phi=atan(e.y,-h.y),angle=0.;
   vec3 n=e*cos(phi)+h*sin(phi),j=h*cos(phi)-e*sin(phi);
   vec2 a=vec2(u,-co/b);
   vec4 gas=vec4(0.);
   float side=dot(h,normalize(cross(e,vec3(0,1,0))));
   for(int i=0;i<3;i++){
     float stepSize=(i==0?phi:pi)/14.;
     for(int l=0;l<14;l++){
       vec2 prev=a;
       a=advance(a,stepSize);
       if(a.x<=0.){angle+=stepSize*prev.x/(prev.x-a.x);break;}
       angle+=stepSize;
       if(a.x>=1.)break;
     }
     if(a.x<=0.||a.x>=1.)break;
     gas+=(1.-gas.w)*disk(a,n,j,float(i),side);
     n=-n;j=-j;
   }
   float edge=b-2.598076;
   vec3 c=gas.rgb;
   if(edge>0.){
     float bend=mix(acos(clamp(co,-1.,1.)),angle,mix(.22,1.,S(0.,3.38,t)));
     vec3 ray=e*cos(bend)+h*sin(bend);
     c+=textureCube(stars,ray).rgb*(1.-gas.w)*mix(1.04,.376,ignite());
   }
   float width=max(.003,.58*fwidth(b));
   float band=fb(vec2(h.y*9.+h.x*4.+t*.65,edge*31.+h.z*8.));
   float aureole=.007*G(edge*.99)+exp2(band*1.6)*(.26*G(edge*16.)+.69*G((edge-.043)*82.))+
                  3.4*G(edge/(.009+width))*.012/(width+.003);
   c+=vec3(1.,.48,.17)*(1.-gas.w*.89)*aureole*(.008+ignite()*(1.+side*.54)+G((t-2.99)*4.)*1.35);
   c+=beam(o,d,b);
   gl_FragColor=vec4(c,1.);
 }`,{...common,...U({stars:cube.texture})},backdrop)
 add(world,vault,lens).renderOrder=-2
 const orbit=field+`
 attribute vec4 orbit;
 varying float fade;
 vec3 fly(float dt){
   float speed=.16+.38*fract(orbit.x*251.);
   float age=mod(orbit.y*8.+(t-dt)*speed,8.);
   float r=10.8-age;
   float a=orbit.x*6.283185+4.88*log(10.8/r)/speed;
   float y=orbit.z*min(.24*r,1.8)*(.66+.24*sin(a*2.+orbit.x*19.));
   vec3 p=vec3(r*sin(a),y,r*cos(a));
   float dist=length(cameraPosition-p);
   fade=S(4.7,6.37,t)*(1.-S(11.7,13.05,t))*S(3.,3.85,r)*S(0.,.84,age)
       *(1.-S(4.,8.,dist))*S(.17,1.,dist)*S(.01,.23,y);
   return p;
 }`
 function swarm(g,count,size,seed){
   const rand=random(seed), a=[]
   for(let i=0;i<count;i++)a.push(rand(),rand(),pow(rand(),1.8),size*(.038+pow(rand(),7)))
   g.instanceCount=count
   g.setAttribute('orbit',new T.InstancedBufferAttribute(new Float32Array(a),4))
   return g
 }
 const rocks=swarm(new T.InstancedBufferGeometry().copy(new T.IcosahedronGeometry(1,2)),3150,.137,659)
 add(world,rocks,material(orbit+`
 varying vec3 P,R;
 void main(){
   vec3 o=fly(0.);
   vec3 x=position;
   float relief=fb(x.xy*3.+x.z*5.+orbit.x*450.);
   x*=vec3(1.,.7,.6)*(.93+relief*.55);
   R=x;
   x.xy=rot(t*1.28+orbit.x*550.)*x.xy;
   x.yz=rot(t*.9+orbit.z*18.)*x.yz;
   P=o+x*orbit.w*fade;
   gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`,field+`
 varying vec3 P,R;
 varying float fade;
 void main(){
   vec3 n=normalize(cross(dFdx(P),dFdy(P))), v=normalize(cameraPosition-P);
   float heat=fb((R.xz+R.y*.53)*8.);
   float diff=max(0.,dot(n,normalize(-P-vec3(0.,4.,0.)))+.15*heat);
   float rim=pow(1.-abs(dot(n,v)),3.);
   float hot=2.72*diff*diff+.085*diff+rim*.63+S(.26,.78,heat)*2.46;
   gl_FragColor=vec4((vec3(1.,.25,.034)*hot+vec3(.02,.009,.006))*fade,1.);
 }`,common,{side:T.DoubleSide}))
 const tail=swarm(new T.InstancedBufferGeometry(),23500,.009,719)
 const coords=[]
 for(let i=0;i<=6;i++)coords.push(i/6,-1,0,i/6,1,0)
 attr(tail,'position',coords,3)
 tail.setIndex(Array.from({length:36},(_,i)=>2*Math.floor(i/6)+[0,1,2,2,1,3][i%6]))
 add(world,tail,material(orbit+`
 varying vec3 uvw;
 void main(){
   float size=orbit.w/.009;
   vec3 o=fly((.003+.029*size)*position.x);
   vec4 p=viewMatrix*vec4(o,1.), q=viewMatrix*vec4(fly(0.),1.);
   vec2 s=(p.xy*q.z-q.xy*p.z);
   if(position.x==0.)s=(viewMatrix*vec4(o-fly(.002),0.)).xy;
   
   float w=max(orbit.w,.0013*abs(p.z));
   p.xy+=normalize(vec2(s.y,-s.x))*position.y*w;
   uvw=vec3(position.xy,orbit.w/w);
   gl_Position=projectionMatrix*p;
 }`,`
 varying vec3 uvw;
 varying float fade;
 void main(){
   float v=fade*uvw.z*(1.-abs(uvw.y))*pow(1.-uvw.x,2.);
   gl_FragColor=vec4(vec3(5.8,1.65,.29)*v,1.);
 }`,common,{...glow,side:T.DoubleSide}))
 const targets=Array.from({length:7},(_,i)=>new T.WebGLRenderTarget(W>>i,H>>i,{type:T.HalfFloatType,depthBuffer:i===0}))
 const post=(fs,u)=>add(new T.Scene(),new T.PlaneGeometry(2,2),material(`
 varying vec2 p;
 void main(){p=uv;gl_Position=vec4(position.xy,0.,1.);}`,`varying vec2 p;\n`+fs,U(u),{depthTest:false,depthWrite:false}))
 const blur=post(`
 uniform sampler2D tex;
 uniform vec2 dp;
 void main(){
   vec3 c=vec3(0.);
   for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
     vec3 a=texture2D(tex,p+vec2(i,j)*dp).rgb;
     c+=min(a,vec3(18.))*float((2-abs(i))*(2-abs(j)));
   }
   gl_FragColor=vec4(c/16.,1.);
 }`,{tex:null,dp:new T.Vector2()})
 const finish=post(`
 uniform sampler2D maps[7];
 uniform float time;
 void main(){
   vec2 q=p-.5;
   vec3 base=texture2D(maps[0],p).rgb;
   vec3 a=.085*texture2D(maps[1],p).rgb+.069*texture2D(maps[2],p).rgb+
   .071*texture2D(maps[3],p).rgb+.059*texture2D(maps[4],p).rgb+
   .042*texture2D(maps[5],p).rgb+.033*texture2D(maps[6],p).rgb;
   vec3 flare=vec3(0.);
   for(int i=-6;i<=6;i++)flare+=texture2D(maps[4],p+vec2(.029*float(i),0.)).rgb*float(7-abs(i));
   vec3 c=base+a+flare*vec3(.00083,.00058,.0004);
   c*=1.15-.94*dot(q,q);
   c=max(c-.0026,0.);
   c=1.-exp(-c*.8-c/(1.6+c));
   float grain=fract(52.982*fract(dot(gl_FragCoord.xy+time,vec2(.06711056,.00583715))));
   gl_FragColor=vec4(pow(c,vec3(.503))+.008*(grain-.5),1.);
 }`,{maps:targets.map(a=>a.texture),time:0})
 const pass=(obj,buffer)=>{renderer.setRenderTarget(buffer);renderer.render(obj,cam)}
 const shutter=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType})
 const blend=post(`uniform sampler2D tex;
 uniform float gain;
 void main(){gl_FragColor=vec4(texture2D(tex,p).rgb*gain,1.);}`,{tex:shutter.texture,gain:1})
 Object.assign(blend.material,glow)
 function expose(time,target){
   const k=sat(time-22.65),t=time<22.65?time:22.65+k-.25*k**4
   const [,r,a,h,pan,tilt,roll,fov]=cameraAt(t)
   cam.position.set(sin(a)*cos(h),sin(h),cos(a)*cos(h)).multiplyScalar(r)
   cam.lookAt(0,0,0); cam.rotateY(-pan);cam.rotateX(tilt);cam.rotateZ(roll)
   cam.fov=fov;cam.updateProjectionMatrix()
   common.t.value=finish.material.uniforms.time.value=t
   pass(world,target)
 }
 return {gl,draw(time){
   const samples=time<4.9||time>18.4?1:time>6.06&&time<11.89?4:2
   blend.material.uniforms.gain.value=1/samples
   for(let i=0;i<samples;i++){
     expose(time+((i+.5)/samples-.5)*.007,samples===1?targets[0]:shutter)
     if(samples>1){
       renderer.autoClear=i===0; pass(blend,targets[0]);renderer.autoClear=true
     }
   }
   const b=blur.material.uniforms
   for(let i=1;i<targets.length;i++){
     const prev=targets[i-1]
     b.tex.value=prev.texture;b.dp.value.set(1.42/prev.width,1.42/prev.height)
     pass(blur,targets[i])
   }
   pass(finish,null)
 }}
}
