import * as T from 'three'
window.initFilm=async(W,H)=>{
const {sin,cos,PI,max,min,abs,floor,exp,pow}=Math, tau=2*PI,V=(...a)=>new T.Vector3(...a),mix=(a,b,k)=>a+(b-a)*k,
 smooth=x=>(x=min(1,max(0,x)),x*x*(3-2*x)),s=(a,b,x)=>smooth((x-a)/(b-a))
let seed=62
const r=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296),j=()=>r()*2-1
const renderer=new T.WebGLRenderer({powerPreference:'high-performance'}),gl=renderer.getContext(),scene=new T.Scene(),cam=new T.PerspectiveCamera(50,W/H,.08,1550)
renderer.setSize(W,H)
const attr=(g,key,data,n,inst=false)=>g.setAttribute(key,new (inst?T.InstancedBufferAttribute:T.BufferAttribute)(new Float32Array(data),n))
const noise=new T.DataTexture(Uint8Array.from({length:256*256*4},()=>256*r()),256,256)
noise.wrapS=noise.wrapT=T.RepeatWrapping;noise.minFilter=noise.magFilter=T.LinearFilter;noise.needsUpdate=true
const U={},uniform=(k,value)=>U[k]={value}
uniform('tex',noise);uniform('t',0);uniform('flash',0);uniform('bolt',V());uniform('wind',V())
const common=`
uniform float t,flash;
uniform vec3 bolt,wind;
uniform sampler2D tex;
float hash(float f){return fract(sin(f)*4578.29);}
float n(vec2 p){return texture2D(tex,p/256.).r;}
float noise3(vec3 p){
 vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 vec2 u=i.xy+f.xy+vec2(37,17)*i.z+.5;
 return mix(n(u),n(u+vec2(37,17)),f.z);
}
float fb(vec2 p){return .5*n(p)+.28*n(p*2.21)+.14*n(p*4.51)+.08*n(p*9.84);}
vec3 air=vec3(.094,.224,.316),ice=vec3(.32,.72,1.);
vec3 fog(vec3 c,vec3 p,float k){
 float d=length(p-cameraPosition);
 float h=1.-smoothstep(-73.,-17.,p.y);
 float m=1.-exp(-pow(d*.00225,1.56)-h*h*min(3.,d*.022));
 float a=max(0.,dot(normalize(bolt-cameraPosition),normalize(p-cameraPosition)));
 return mix(c,(air*(.55+.5*h+.07*sin(p.y*.27))+flash*ice*(.26+.72*pow(a,9.)))*k,m);
}
float pulse(float a){return .88+.09*sin(a+t*14.)+.06*cos(27.*t+a*5.)+.06*sin(9.*t+a*13.);}
`
function add(g,v,f,opt={},u=U,world=scene){
 const m=new T.Mesh(g,new T.ShaderMaterial({uniforms:u,vertexShader:v,fragmentShader:f,...opt}))
 m.frustumCulled=false;world.add(m);return m
}
const plane=new T.PlaneGeometry(2,2),screen=`varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,1.,1.);}`
uniform('lens',new T.Matrix3())
add(plane,screen,common+`
uniform mat3 lens;
varying vec2 q;
float cloud(vec3 p){
 float a=0.,w=.54;
 for(int i=0;i<6;i++){
  a+=noise3(p)*w;
  p=2.13*p.zxy+vec3(8.4,4.8,14.);
  w*=.49;
 }
 return a;
}
void main(){
 vec3 d=normalize(lens*vec3(2.*q-1.,-1.));
 vec3 p=d*vec3(3.,5.,3.)/(.5+max(.0,d.y))+vec3(t*.065,2.,-.13*t);
 float a=cloud(p),b=cloud(1.6*p+2.*a+vec3(.0,-.18,t*.052));
 float c=smoothstep(.26,.75,a*.54+b*.55);
 float l=max(0.,dot(d,normalize(bolt-cameraPosition)));
 float horizon=1.-smoothstep(-.1,.6,d.y);
 vec3 sky=mix(vec3(.025,.083,.155),vec3(.24,.47,.57),.15+.79*horizon);
 sky+=flash*ice*(.25+1.46*pow(l,18.)+.81*pow(l,87.));
 sky*=mix(1.15,.085,c)+.23*max(0.,b-a)*3.;
 sky+=air*(.52+.18*flash)*horizon;
 gl_FragColor=vec4(sky,1.);
}`,{depthWrite:false}).renderOrder=999
const solidVS=common+`
attribute vec4 dye;
varying vec4 C;
varying vec3 P,N;
varying vec2 st;
void main(){
 C=dye;st=uv;
 if(C.a>15.){
  if(t>=6.){gl_Position=vec4(0.,0.,2.,1.);return;}
  C.a-=16.;
 }
 #ifdef USE_INSTANCING
 mat4 m=modelMatrix*instanceMatrix;
 vec3 p=(m*vec4(position,1.)).xyz;
 mat3 a=mat3(m);N=normalize(a*(normal/vec3(dot(a[0],a[0]),dot(a[1],a[1]),dot(a[2],a[2]))));
 #else
 vec3 p=position;N=vec3(0);
 #endif
 if(C.a==6.)p+=vec3(.85,.1,.64)*st.y*(sin(t*8.+st.x*4.+p.x+p.y)+.6*sin(p.z*6.+t*13.+p.y*3.));
 if(dye.a<16.&&t<6.&&p.z>47.45&&p.z<53.6&&p.x< -7.8)p.y=min(p.y,-2.55);
 P=p;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`
const solidFS=common+`
varying vec4 C;
varying vec3 P,N;
varying vec2 st;
float sq(float x){return x*x;}
vec3 fireLight(vec3 v,vec3 l,vec3 nor,vec3 base,float size){
 vec3 u=l-P;
 float d=dot(u,u)/size;
 vec3 dir=normalize(u);
 float sp=pow(max(0.,dot(nor,normalize(dir+v))),28.);
 return vec3(1.,.185,.029)*(.085+2.1*base)*(.15+max(0.,dot(dir,nor))+2.2*sp)*pulse(l.x)/(1.+d);
}
void main(){
 vec3 v=cameraPosition-P;
 float d=length(v);v/=d;
 vec3 nm=normalize(cross(dFdx(P),dFdy(P)));
 vec3 a=length(N)<.1?nm:normalize(N);
 if(dot(a,v)<0.)a=-a;
 int id=int(C.a+.5);
 vec3 c=C.rgb;
 vec2 z=vec2(P.x+.48*P.y,P.z+.83*P.y);
 float f=n(z*9.),g=n(z*36.);
 float spec=.4;
 if(id==1){
   vec2 D=fract(st);
   float crest=cos(6.283*D.x);
   c*=.82+.18*crest;
   c*=.58+.42*smoothstep(.0,.065,D.y);
   c+=.062*step(.965,D.y);
   vec3 tanU=normalize(dFdx(P)*dFdy(st.y)-dFdy(P)*dFdx(st.y));
   a=normalize(a+tanU*.54*sin(st.x*6.283)+.042*(g-.5));
   spec=1.05;
   if(d<21.){
    if(t<6.&&P.z>49.&&P.x< -7.)
      a=normalize(vec3(.035,1.,.32+.114*st.y)+tanU*.62*sin(st.x*6.283)+.049*(g-.5));
    vec2 cell=st*vec2(3.,5.);
    float h=n(floor(cell)),drop=fract(h+t*1.83);
    float ring=abs(length(fract(cell)-.5)-.42*drop);
    c+=(1.-smoothstep(.0,.068,ring))*(1.-drop)*.33;
    c+=.15*pow(f,4.);
    spec+=.42;
   }
 }
 if(id==2||id==8){
   float m=fb(z*1.3);
   c*=.5+.65*m+.29*f+.22*g;
   a=normalize(a+vec3(f-.5,m-.5,g-.5)*.3);
   spec=id==2?.37:.095;
 }
 if(id==9){
   vec2 p=P.xz*vec2(.72,1.38);
   p.x+=.5*mod(floor(p.y),2.);
   vec2 b=abs(fract(p)-.5);
   float joint=smoothstep(.42,.49,max(b.x,b.y));
   c*=(.42+.5*n(floor(p))+.47*f)*(1.-.61*joint);
   a=normalize(a+.073*vec3(g-.5,0.,f-.5));spec=1.-joint*.8;
 }
 if(id==7){
   float h=fb(z*3.)+.23*g;
   if(h<.47-.22*abs(dot(a,v)))discard;
   c*=(.45+1.35*h)*(.9+g*.43);
   a=normalize(a+.66*vec3(f-.5,g-.5,h-.5));
   spec=.062;
 }
 if(id==4)spec=1.45;
 if(id==6){
   vec2 u=(st-vec2(.5,.31))*vec2(1.,3.45);
   if(length(u)<.32&&length(u+vec2(-.106,-.096))>.276||abs(st.x-.5)>.455||st.y>.966)c=vec3(1.,.68,.19);
 }
 if(id==5){
   vec2 u=vec2(st.x*1.1,st.y*.19-t*3.);
   float h=fb(u*vec2(1.1,.34)+n(u*.52))+.26*n(u*vec2(6.,.52));
   vec3 water=mix(vec3(.066,.214,.301),vec3(.53,.86,1.18),smoothstep(.42,.88,h));
   gl_FragColor=vec4(fog(water*(.65+1.4*flash),P,1.),1.);return;
 }
 vec3 b=normalize(bolt-P),light=normalize(vec3(-.42,.72,-.39));
 float sky=.42+.54*max(0.,a.y)+.27*dot(a,light);
 float rim=1.-clamp(dot(a,v),0.,1.);
 vec3 refl=reflect(-v,a);
 float sh=pow(max(0.,dot(refl,light)),16.);
 float elec=.22+max(0.,dot(a,b))*.92+pow(max(0.,dot(refl,b)),13.)*2.;
 vec3 fill=vec3(.32,.68,.88)*sky+ice*flash*elec;
 float wet=(.22+.52*f+.26*g)*spec;
 vec3 col=c*fill+wet*(vec3(.21,.54,.75)*(sh*.77+sq(rim)*(.1+.44*sky)+.1*max(0.,refl.y))+
 flash*ice*(.22*sq(rim)+.37*sh));
 if(id==4)col+=c*vec3(.76,.65,.31)*(.38+.8*sky+sh*1.7);
 if(id==3){
  col=c*(1.05+.07*sin(7.*t+floor(P.z*.3)))+.13*c*flash;
  if(c.r>c.g*3.5)col*=.45+.71*sq(dot(a,v))+.11*f;
 }
 float rad=length(P.xz);
 if(abs(rad-43.)<12.&&P.y<3.&&P.y>-24.){
  float stepA=6.283185/60.,th=floor(atan(P.x,P.z)/stepA+.5)*stepA;
  col+=fireLight(v,vec3(sin(th)*43.,-6.55,cos(th)*43.),a,c,8.);
 }
 if(rad>46.&&rad<60.&&P.y< -13.){
  float b=.15707963,th=floor(atan(P.x,P.z)/b+.5)*b;
  col+=fireLight(v,vec3(sin(th)*52.,-18.85,cos(th)*52.),a,c,4.);
 }
 if(t<6.&&P.z>43.&&P.z<60.&&P.y<5.&&P.y>-6.&&P.x< -5.){
  col+=fireLight(v,vec3(floor((P.x+8.)/4.+.5)*4.-8.,1.22,52.34),a,c,3.8);
 }
 gl_FragColor=vec4(fog(col,P,1.),1.);
}`
const cube=new T.BoxGeometry(),cyl=new T.CylinderGeometry(1,1,1,10),cone=new T.CylinderGeometry(.25,1,1,8),
 floorDisk=new T.CylinderGeometry(1,1,1,80),stone=new T.DodecahedronGeometry(1),ball=new T.SphereGeometry(1,12,8),batch=new Map(),
 key=new T.Object3D(),up=V(0,1,0),Y=new T.Matrix4()
let M=new T.Matrix4(),close=false
const color=(c,k=1)=>[c>>16,c>>8&255,c&255].map(i=>i*k/255),point=(...v)=>V(...v).applyMatrix4(M)
function at(x,y,z,a,fn,k=1){
 const m=M;M=m.clone().multiply(Y.makeRotationY(a).setPosition(x,y,z)).scale(V(k,k,k));fn();M=m
}
function piece(g,x,y,z,w,h,d,c,id=0,a=0,b=0,e=0,k=1){
 if(!batch.has(g))batch.set(g,[[],[]])
 const [ma,cl]=batch.get(g)
 key.position.set(x,y,z);key.scale.set(w,h,d)
 if(typeof a=='number')key.rotation.set(b,a,e,'YXZ')
 else key.quaternion.setFromUnitVectors(up,a)
 key.updateMatrix();ma.push(new T.Matrix4().multiplyMatrices(M,key.matrix))
 cl.push(...color(c,k),id+(close?16:0))
}
const box=(...a)=>piece(cube,...a)
function rod(A,B,w,c,id=0,g=cyl){
 let d=V(...B).sub(V(...A)),mid=d.clone().multiplyScalar(.5).add(V(...A))
 piece(g,...mid.toArray(),w,d.length(),w,c,id,d.normalize())
}
const pos=[],uv=[],dy=[],idx=[]
function grid(X,Z,fn,c,id=0,k=1){
 let o=pos.length/3,col=color(c,k)
 for(let i=0;i<=Z;i++)for(let h=0;h<=X;h++){
   const [x,y,z,u=h/X,v=i/Z]=fn(h/X,i/Z,h,i)
   pos.push(...point(x,y,z).toArray());uv.push(u,v);dy.push(...col,id+(close?16:0))
   if(i*h){let a=o+i*(X+1)+h,b=a-X-1;idx.push(b-1,b,a,a,a-1,b-1)}
 }
}
const embers=[],halos=[],mist=[],wood=0x25161a,ink=0x10151d,gold=0xf6ba55,red=0xd12b12,tile=0x1a4961,plaster=0x9ca8a2
function glow(x,y,z,w,k){halos.push([...point(x,y,z).toArray(),w,close?-k:k])}
function lamp(x,y,z,d){
 rod([x,y,z],[x,y+1.9*d,z],.05*d,ink)
 piece(ball,x,y,z,.49*d,.7*d,.49*d,0xff2811,3,0,0,0,1.42)
 for(let i=-4;i<=4;i++){
  let w=d*(abs(i)==4?.33:.501*Math.sqrt(1-(i*.206)**2))
  piece(cyl,x,y+i*.144*d,z,w,d*(abs(i)==4?.14:.021),w,abs(i)==4?ink:0x72100d)
 }
 for(let i=0;i<7;i++){
  let a=i*tau/7
  rod([x,y-.66*d,z],[x+.057*d*sin(a),y-1.44*d,z+.057*d*cos(a)],d*.026,red)
 }
 piece(ball,x,y-.84*d,z,.092*d,.13*d,.092*d,gold,4)
 glow(x,y,z,d*3,1.13)
}
function rail(w){
 for(let i=0;i<3;i++)box(0,[.26,.94,1.24][i],0,2*w,.13,i==2?.22:.14,ink)
 box(0,1.146,0,2*w,.028,.187,gold,4)
 if(close)for(let x=-w;x<w;x++){
  for(let i of [-1,1])box(x+.5,.59,0,.066,.84,.061,wood,0,0,0,.83*i)
  piece(cyl,x+.5,.59,.056,.093,.056,.093,gold,4,0,PI/2)
 }
 for(let x=-w;x<=w;x+=.5){
  const big=!(x%2)
  box(x,big?.726:.6,0,big?.19:.085,big?1.45:.66,big?.19:.09,wood)
  if(big){
   piece(cyl,x,1.435,0,.163,.12,.163,gold,4)
   piece(ball,x,1.57,0,.13,.16,.13,0xb07d3a,4)
  }
 }
}
function facade(w,h,hero=false){
 const m=Math.round(w/1.19),d=2*w/m
 box(0,h*.5,0,2*w,h,.28,plaster,0)
 for(let i=0;i<m;i++){
  let x=-w+(i+.5)*d,y=h*.555,sz=h*.435,lit=r()>.29
  box(x,y,.163,d*.86,sz,.08,lit?0xff8e34:ink,lit?3:0,0,0,0,lit?.4+1.55*r()**1.4:1)
  for(let b=-1;b<=1;b++)box(x+b*d*.217,y,.22,.056,sz,.064,ink)
  if(lit&&r()>.55)glow(x,y,.28,d*1.35,.24)
  box(x-d*.5,y-.04,.225,.21,h+.15,.24,hero?red:wood)
 }
 for(let k of [.24,.42,.68,.825,.982])box(0,h*k,.23,w*2.04,k==.42||k==.68?.055:.148,.19,wood)
}
function eaves(w,d,h,detail=1){
 const rise=(x,u)=>h*(u*.43+u*u*.57+.27*pow(abs(x),5)*(1-.8*u))
 for(let i=0;i<4;i++)at(0,0,0,i*PI/2,()=>{
  let a=i%2?d:w,b=i%2?w:d,m=Math.ceil(a*(detail?6:2)),l=detail?10:4
  const p=(x,u)=>[x*(a-u*d*.999),rise(x,u),b-u*d]
  grid(close?m*6:m,close?32:l,(f,u)=>{let x=2*f-1,q=p(x,u),v=(q[0]+a)*m/(2*a)
   if(close)q[1]+=.044*cos((v-.5)*tau)
   return [...q,v-.5,u*2*d]},tile,1)
  for(let [y,th,c,k] of [[-.6,.54,wood,.21],[-.27,.25,ink,0],[-.29,.046,gold,-.03]]){
   grid(20,1,(v,u)=>{let x=2*v-1;return [x*a,rise(x,0)+y+th*u,b-k]},c,c==gold?4:0)
  }
  for(let n=0;n<l;n++)rod(p(1,n/l),p(1,(n+1)/l),.156,0x263741)
  if(close&&i==0){
   for(let f=0;f<m;f++){
    let x=((f+.5)*2/m-1)*a
    const rib=u=>[x,rise(x/(a-d*u),u)+.068,b-d*u]
    for(let l=0;l<8;l++){
     let u=l/8
     if(abs(x)>a-d*(u+.125))break
     rod(rib(u),rib(u+.125),.079,0x1c4052)
     rod(rib(u),rib(u+.019),.086,0x183247)
    }
   }
  }
  let y=rise(1,0)
  rod([a,y,b],[a+.24,y+.54,b+.24],.19,gold,4,cone)
  if(detail)for(let f=0;f<m;f++){
    let x=(f+.5)*2/m-1,Y=rise(x,0)
    piece(cyl,a*x,Y-.046,b,.127,.23,.127,0x293a46,0,0,PI/2)
    if(close||detail&&f%3==0)piece(cyl,a*x,Y-.046,b+.119,.058,.012,.058,gold,4,0,PI/2)
    if(f%2==0)box(a*x,Y-.65,b-.92,.142,.185,1.53,f%4?red:ink,0,0,.18)
  }
 })
 box(0,h,0,2*(w-d)+.86,.48,.52,ink)
 box(0,h+.22,0,2*(w-d)+1.02,.066,.54,gold,4)
}
function gable(w,h,d){
 for(let sign of [-1,1]){
  let y=u=>h*(1-u*1.58+.72*u*u+.08*u**7)
  grid(16,1,(u,f)=>[sign*w*u,f*y(u),0],plaster)
  grid(16,3,(u,f)=>[sign*w*u,y(u),.46-f*d,2*d*f,w*u*2.6],tile,1)
  for(let [dy,wid,c] of [[0,.52,ink],[-.126,.072,gold],[-.47,.088,gold]])
    grid(16,1,(u,f)=>[sign*w*u,y(u)+dy-wid*f,.48-dy*.05],c,c==gold?4:0)
  for(let n=1;n<8;n++)box(w*sign*n/8,y(n/8)/2,.084,.127,y(n/8),.15,wood)
 }
 box(0,h*.46,.09,.44,h*.92,.22,wood)
 piece(cyl,0,h-.58,.51,.37,.13,.37,gold,4,0,PI/2)
 for(let i=0;i<8;i++)piece(ball,.29*cos(i*PI/4),h-.58+.29*sin(i*PI/4),.6,.1,.1,.065,ink)
}
function crest(w){
 for(let k of [-1,1])at(k*w,0,0,k*PI/2,()=>{
  for(let i=0;i<=9;i++){
   let f=i/9
   piece(ball,0,f*1.86,.84*f*f,.23-.1*f,.36-.12*f,.448-.24*f,gold,4,0,.86*f)
   rod([0,f*1.86,.84*f*f],[0,f*2.1,.84*f*f-.54],.105,gold,4,cone)
  }
  for(let a of [-1,1])rod([0,1.8,.83],[a*.47,2.48,1.41],.24,gold,4,cone)
 })
}
function tower(floors,hero){
 for(let i=0;i<floors;i++)at(0,i*6.14,0,0,()=>{
   let top=i==floors-1,w=4.55+(floors-1-i)*(hero?1.77:1.23),d=.805*w,H=4.45,h=top?5.06:4.66
   box(0,.28,0,2*w+1.26,.67,2*d+1.26,wood)
   box(0,.6,0,2*w+1.16,.12,2*d+1.16,top?gold:ink,top?4:0)
   for(let k=0;k<4;k++)at(0,0,0,k*PI/2,()=>{
    let a=k%2?d:w,b=k%2?w:d
    at(0,0,b,0,()=>facade(a,H,top))
    for(let x=-a;x<a+.1;x+=1.55){
     box(x,3.87,b+.46,.28,.47,1.16,red)
     box(x,3.6,b+.54,.74,.18,.26,ink)
     box(x,3.85,b+.96,.34,.3,.13,gold,4)
    }
    if(hero&&(top||i==2)){
     box(0,.43,b+.67,2*a+3,.24,1.6,ink)
     at(0,.55,b+1.23,0,()=>rail(floor(a+1.38)),.99)
    }
    if(hero)lamp(a+1,3.21,b+1,.86)
    if(top?k%2==0:(i+k)%2==0||hero&&i==0){
     for(let l of i==0?[-.49,.49]:[0])at(l*a,H+.44,b+1.44,0,()=>gable(a*(l?.42:.77),top?4.5:4.79,b*.78))
    }
   })
   at(0,H,0,0,()=>eaves(w+2.19,d+2.19,h,hero))
   if(top)at(0,H+h+.3,0,0,()=>crest(w-d+.55))
 })
}
function blocks(a,b,h,rows){
 box(0,-h/2,-1,2*a,h,1.74,0x111b23)
 let H=h/rows
 for(let m=0;m<rows;m++){
   let z=b*(m+.5)/rows,w=a+z*.25,x=-w
   while(x<w-.01){
    let d=min(w-x,H*(1.14+r()*1.48))
    if(w-x-d<H*.63)d=w-x
    box(x+d*.5,-(m+.5)*H,z-.5,d-.04,H-.053,1+j()*.28,0x495664,2,j()*.065,-Math.atan(b/h),j()*.045,.54+r()*.6)
    x+=d
   }
 }
}
function base(w,d,h){
 for(let a=0;a<4;a++)at(0,0,0,a*PI/2,()=>{
  const X=a%2?d:w,Z=a%2?w:d
  at(0,0,Z,0,()=>blocks(X,h*.31,h,Math.ceil(h/1.14)))
  grid(4,1,(u,v)=>[(2*u-1)*(X+v*h*.31),-h*v,Z+v*h*.31-.32],0x162534,2)
 })
 box(0,-.25,0,w*2,.52,d*2,ink)
}
at(0,8,0,0,()=>{base(17,14.4,11);tower(7,true)})
function torch(x,y,z,d=1){
 at(x,y,z,0,()=>{
  piece(cyl,0,1.25,0,.123,2.5,.123,wood)
  box(0,.41,0,.68,.84,.68,0x38353a,2)
  for(let [y,r,h] of [[.88,.23,.15],[1.96,.166,.22],[2.4,.32,.21],[2.89,.53,.084]])piece(cyl,0,y,0,r,h,r,ink)
  for(let i=0;i<7;i++){
   let x=sin(6.28*i/7),z=cos(6.28*i/7)
   rod([x*.23,2.26,z*.23],[x*.61,3.14,z*.61],.045,ink)
  }
  embers.push([...point(0,2.66,0).toArray(),d,r()*6]);glow(0,3.24,0,d*4.4,1.55)
 },d)
}
function banner(x,y,z){
 at(x,y,z,-.48,()=>{
  rod([0,0,0],[0,7.9,0],.073,wood)
  rod([-.3,7.5,0],[1.79,7.5,0],.052,gold,4)
  grid(9,22,(a,b)=>[.1+1.48*a,7.42-b*5.12,.21*sin(b*12)],0xf22012,6)
 })
}
function house(w){
 box(0,1.36,0,2*w,2.72,4.35,0x382730)
 for(let l of [-1,1]){
  for(let k=-w+.72;k<w-.55;k+=1.26){
   box(k,1.52,2.22*l,.92,1.37,.05,0xff862c,3,0,0,0,.3+1.9*r())
   box(k,1.52,2.3*l,.084,1.4,.09,wood)
  }
  box(0,1.68,2.28*l,2*w,.084,.089,wood)
 }
 at(0,2.86,0,0,()=>eaves(w+1,3.06,1.92,0))
}
function tree(h,pink=false){
 const dark=0x100f19
 rod([0,-.16,0],[.13*h,h,0],.061*h,dark,0,cone)
 for(let i=0;i<(pink?15:9);i++){
  let a=i*2.4,f=i/16,d=(.49-f*.34)*h*(.7+.42*r()),x=cos(a)*d,z=sin(a)*d,y=h*(.34+.61*f),k=d*(pink?.72:.68)
  rod([.1*h,y-.14*h,0],[x,y,z],.022*h,dark,0,cone)
  for(let m=0;m<(pink?8:4);m++){
   let u=x+k*j()*.72,v=y+k*r()*.63,w=z+k*j()*.83
   if(pink)rod([x,y,z],[u,v,w],.008*h,dark,0,cone)
   piece(stone,u,v,w,k*.64,k*(pink?.45:.31),k*.67,pink?0xc23954:0x142f31,7,a,r()*.3,j()*.3,.64+r()*.66)
   for(let n=0;n<3;n++){
    let a=i*2.4+m+n*2.1
    piece(stone,u+k*.54*sin(a),v+k*.11,w+k*.53*cos(a),k*.39,k*(pink?.236:.176),k*.36,pink?0xe96982:0x173938,7,a,.15,.07)
   }
  }
 }
}
seed=93
for(let [R,y,count] of [[27,-1,18],[43,-10,30],[60,-21,40]]){
 const b=PI/count,w=R*Math.tan(b)
 piece(floorDisk,0,y-8,0,R,15.86,R,0x263642,9)
 for(let i=0;i<count;i++)at(0,y,0,2*i*b,()=>{
  at(0,0,R,0,()=>{
   blocks(w,3.45,14,10)
   box(0,-.076,0,2*w+.19,.38,1.14,0x272632,2)
   box(0,.6,-.48,2*w,1.16,.82,0x474e50,2)
   box(0,1.22,-.47,2*w,.18,1.05,ink)
   box(0,1.36,-.48,2*w,.14,1.2,tile)
   for(let u of [-.5,0,.5])box(w*u,1.8,-.49,1.69,1.1,.84,0x414b4f,2)
   if(R==43){torch(0,0,.26);torch(w,0,0);if(i%2==0)banner(-1.94,0,-1.1)}
   else torch(0,0,.22,.83)
  })
  let clear=R==60&&i<19
  if(!clear){
   if(i%(R==27?6:7)==(R==27?1:3)){
    at(0,0,R-6,0,()=>{base(9.7,8,4.6);tower(3,false)},R==60?.82:.72)
   }else if(R>27||i%2)at(0,0,R-6.4,0,()=>house(w-.29))
   if(R>27)at(-w+1,0,R-12,0,()=>tree(5.2+r()*4.8,i%8==2))
  }
  if(clear&&i%5==2)at(0,0,R-4.1,0,()=>house(w-.67))
  if(clear&&i%4==0)at(-3.4,0,R-8.4,0,()=>tree(6))
  if(R==60)at(0,0,52,0,()=>{
   box(0,0,0,w*2,.21,.64,0x606769,2)
   box(0,.34,0,1.05,.68,1.05,0x51565a,2)
   box(0,1.08,0,.53,1.12,.53,0x616161,2)
   box(0,1.76,0,1.15,.2,1.15,0x222939,2)
   box(0,2.16,0,.79,.75,.79,0xff5b21,3,0,0,0,1.64)
   for(let u of [-.42,.42])for(let v of [-.42,.42])box(u,2.16,v,.11,.81,.11,ink)
   piece(cone,0,2.78,0,1.,.55,1.,0x323539,2)
   piece(ball,0,3.14,0,.14,.2,.14,gold,4)
   glow(0,2.1,-.47,3.1,.94)
  })
 })
}
close=true
at(-24,-2,52,0,()=>{
 box(0,-.42,-2.54,32,1,6.12,ink)
 box(0,-9,-3.2,31.8,17.7,5.53,0x25202b,2)
 at(0,0,0,0,()=>rail(16))
 at(0,0,-4.5,0,()=>facade(16,4.5,true))
 for(let i=-16;i<=16;i+=4){
  for(let a of [-1,1])rod([i,3.19,-.86],[i+a*1.26,4.26,-.86],.1,red)
  box(i,3.84,-.65,.74,.17,.62,red)
  for(let j of [-1,0,1])box(i+.22*j,4.016,-.31,.16,.145,.163,gold,4)
  box(i,2,-.86,.34,4.72,.34,wood)
  for(let y of [.22,3.66,3.79])box(i,y,-.86,.39,.08,.39,gold,4)
  box(i,4.04,-1,.58,.22,3,red)
  lamp(i,3.04,.34,.96)
 }
 at(0,4.63,-2.6,0,()=>eaves(17.5,3.99,2.82))
 box(0,4.16,-2.49,34,.32,6.4,ink)
})
close=false
seed=1721
function cliff(R,H,m,k,c){
 const ridge=u=>.16*sin(5*u)+.094*cos(9*u)+.043*sin(18*u)+.048*cos(27*u)+.04*sin(48*u)
 let q=r()*6
 grid(m,20,(u,v,i,l)=>{
  let a=tau*u,d=(i==0||i==m)?0:j(),rad=R*(k==1?.76+v*.6+.15*sin(v*PI)+ridge(a)*.41+.056*d:
    .035+pow(v,.74)*(1.+ridge(a)*1.35)+.076*d)
  return [rad*sin(a),-H*v+H*(.034*d+.073*sin(10*a+q)*v),rad*cos(a)]
 },c,8)
}
at(0,-26,0,0,()=>cliff(79,115,270,1,0x283e47))
for(let i=0;i<170;i++)at(0,-31,0,i*2.39996,()=>{
 let h=4+r()*6
 piece(stone,0,-1,62,4+r()*6,h,6+r()*6,0x202b37,2,r(),.16,j()*.21)
 if(r()<.34)at(0,4,64,0,()=>tree(3+r()*9))
})
for(let a of [-.94,-.09,.68,1.46,2.34,3.37,4.13,4.76])at(0,-22.8,0,a,()=>{
 for(let l=-4;l<=4;l++){
  let x=l*1.47+j()*.62,w=.74+r()*1.45,q=r()*9
  grid(3,36,(u,v)=>{
   let z=63+11*(1-exp(-v*15))+33*v**1.8+q*.43
   return [x*(1.+v*.55)+w*(2*u-1)+sin(v*17+q)*.37,-84*v**1.68,z+u*.67+.55*sin(v*16+q),q+u*w,84*v**1.68]
  },0,5)
 }
 for(let l of [-1,1]){
  piece(stone,l*10,-30,71,6,37,8,0x2e434a,8,l,.19,-l*.07)
  at(l*11,1,72,0,()=>tree(8))
 }
 for(let i=0;i<9;i++)mist.push([...point(j()*11,-28-r()*26,87+j()*7).toArray(),11+16*r(),.45])
})
for(let i=0;i<80;i++){
 let a=i*2.4,d=315+r()*580,h=-41+r()*135
 at(sin(a)*d,h,cos(a)*d,a,()=>cliff(40+r()*150,h+172,48,0,0x243541))
}
for(let [x,y,z,w] of [[167,-13,-54,51],[-126,9,-94,42],[143,26,110,47],[-196,35,56,72],[-28,-22,233,75],[71,-19,-175,63],[-105,-18,166,62]]){
 at(x,y,z,0,()=>{
  cliff(w,y+180,80,0,0x27353c)
  for(let i=0;i<19;i++)at(j()*8,-4-r()*10,j()*8,0,()=>tree(4+r()*12))
 })
}
for(let i=0;i<270;i++){
 let a=i*2.4,d=55+r()*253
 mist.push([sin(a)*d,-60+r()*21+j()*8,cos(a)*d,35+75*r(),.4+r()*.57])
 if(i%4==0)mist.push([sin(a)*(d+200),-27+35*j(),cos(a)*(d+200),190,.37])
}
for(let [g,[mat,cl]] of batch){
 let geom=g.clone()
 attr(geom,'dye',cl,4,true)
 let mesh=new T.InstancedMesh(geom,new T.ShaderMaterial({vertexShader:solidVS,fragmentShader:solidFS,uniforms:U}),mat.length)
 mat.forEach((m,i)=>mesh.setMatrixAt(i,m));mesh.frustumCulled=false;scene.add(mesh)
}
const surf=new T.BufferGeometry()
attr(surf,'position',pos,3);attr(surf,'uv',uv,2);attr(surf,'dye',dy,4);surf.setIndex(idx)
add(surf,solidVS,solidFS,{side:T.DoubleSide})
const alpha={transparent:true,depthWrite:false,side:T.DoubleSide},plus={...alpha,blending:T.AdditiveBlending}
function field(g,items,v,f,opt=plus,order=2){
 let geom=new T.InstancedBufferGeometry().copy(g)
 geom.instanceCount=items.length
 attr(geom,'data',items.map(a=>a.slice(0,4)).flat(),4,true)
 attr(geom,'aux',items.map(a=>a[4]),1,true)
 let mesh=add(geom,common+`
 attribute vec4 data;attribute float aux;
 varying vec2 u;varying vec3 p;varying float k;
 void main(){
  k=aux;u=position.xy;p=data.xyz;
  vec3 across=vec3(viewMatrix[0].x,viewMatrix[1].x,viewMatrix[2].x),above=vec3(viewMatrix[0].y,viewMatrix[1].y,viewMatrix[2].y);
  ${v}
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
 }`,common+`
 varying vec2 u;varying vec3 p;varying float k;
 void main(){${f}}`,opt);mesh.renderOrder=order;return mesh
}
field(plane,mist,`
 p.x-=t*1.8;
 p+=data.w*(across*u.x+above*u.y*.29);
 k*=smoothstep(12.,80.,distance(cameraPosition,data.xyz));
`,`
 vec2 a=(p.xz*.64+vec2(p.y,-p.y)+vec2(t*.73,t*.6))*.047;
 float w=fb(a+fb(a*1.63));
 float den=k*smoothstep(.27,.77,w)*smoothstep(1.,.12,dot(u,u));
 vec3 col=(vec3(.13,.31,.41)+ice*.34*flash)*(.5+w*.91+.24*u.y);
 gl_FragColor=vec4(col,den);
`,alpha,1)
field(plane,halos,`
 float d=distance(p,cameraPosition);
 if(k<0.)k=t<6.?-k:0.;
 k*=pulse(data.x)*exp(-d*.004);
 p+=data.w*(across*u.x+above*u.y);
`,`
 float d=length(u);
 gl_FragColor=vec4(1.,.207,.032,k*.36*pow(max(0.,1.-d),3.2));
`)
field(plane,embers,`
 u.y=.5+.5*u.y;
 float d=data.w;
 p.y+=u.y*2.65*d;
 p+=across*d*u.x*1.02;
 p.x-=d*u.y*u.y*(1.+.5*sin(t*8.+k));
 p.z+=.36*d*u.y*sin(k+t*6.);
`,`
 vec2 a=u*vec2(3.,5.)+vec2(k,-t*6.1);
 float f=fb(a+fb(a*2.)),b=abs(u.x+.86*(f-.5));
 float h=1.45*f-.81*u.y-b*1.23;
 float hot=smoothstep(.08,.62,h);
 gl_FragColor=vec4(mix(vec3(1.8,.041,.003),vec3(4.3,1.83,.17),hot),smoothstep(-.14,.12,h)*smoothstep(1.,.78,u.y));
`)
const list=(n,f)=>Array.from({length:n},(_,i)=>f(i))
field(plane,embers.flatMap(a=>list(46,()=>[...a.slice(0,4),r()*60])),`
 float h=fract(t*(.53+.52*hash(k))+k);
 vec3 vel=vec3(-1.-4.*h,3.+hash(k*2.)*4.,1.8*sin(k*3.));
 p+=data.w*(vec3(sin(k+10.*h),.8,cos(k+7.*h))*.63+h*vel);
 p+=.021*u.x*across+.019*u.y*vel;
 k=2.7*(1.-h);
`,`gl_FragColor=vec4(2.,.53,.056,k*(1.-abs(u.x)));`)
seed=61
field(plane,list(42500,()=>[j(),j(),j(),r(),r()]),`
 float D=mix(12.,53.,step(.34,k));
 vec3 vel=vec3(-8.-k*3.,-28.-k*9.,4.);
 p=mod(data.xyz*D+vel*t-cameraPosition+D,2.*D)-D;
 float d=length(p);
 k=(.22+.77*data.w)*smoothstep(D,D*.59,d)*smoothstep(.58,2.9,d);
 p+=cameraPosition;
 p.x+=.46*sin(t*3.+p.y*.16);
 p+=across*max(.009,.00089*d)*u.x+(.006+.009*data.w)*u.y*(vel-wind);
`,`gl_FragColor=vec4(vec3(.24,.57,.77)+flash*vec3(1.2,1.8,2.),k*(1.-abs(u.x))*(1.-abs(u.y))*.65);`)
const drops=field(plane,list(2200,()=>[j(),r(),r(),r(),r()]),`
 float x=data.x,life=fract(t*1.7+data.y),a=life*7.;
 p=vec3(-24.+17.5*x,2.62+.76*pow(abs(x),5.)-a*life,53.45+.1*data.z);
 p+=vec3(-.43,.0,.46)*life*life;
 if(data.w<.47){
  p.y+=a*life+.46*life*(1.-life);
  p.x-=life*data.w*.83;
  p.z-=.075;
  a=.16;
 }
 p+=u.x*.011*across+vec3(.19,1.,-.09)*a*.031*u.y;
 k=(.22+.53*k)*(1.-life);
`,`gl_FragColor=vec4(.42,.7,.9,k*(1.-abs(u.x)));`)
const petal=new T.PlaneGeometry(2,2,4,4)
field(petal,list(5300,()=>[j(),j(),j(),r(),r()]),`
 float D=t<6.?13.:26.;
 float w=(.025+.077*k*k)*(t<6.?1.12:1.22);
 float a=t*(1.6+3.*k)+data.y*55.,b=t*6.+data.x*34.;
 p=mod(data.xyz*D+vec3((-6.-6.*k)*t,-t*(1.3+k),2.6*t)-cameraPosition+D,2.*D)-D;
 float d=length(p);
 w*=smoothstep(D,.62*D,d)*smoothstep(.39,1.1,d);
 p+=cameraPosition+vec3(sin(a),.76*cos(.68*b),cos(a))*.68;
 vec2 leaf=vec2(.65*u.x*sqrt(max(.02,1.-pow(abs(u.y),2.5))),u.y-.21*exp(-9.*abs(u.x))*max(0.,u.y));
 vec3 A=vec3(cos(a),0,sin(a)),B=vec3(sin(a)*sin(b),cos(b),-cos(a)*sin(b));
 p+=w*(A*leaf.x+B*leaf.y+cross(A,B)*(.38*u.x*u.x+.14*u.y*u.y));
 k=(.53+.71*data.w+.46*abs(cos(b)))*smoothstep(D,.64*D,d);
`,`
 vec3 c=mix(vec3(.96,.084,.21),vec3(1.53,.67,.86),.5+.51*u.y);
 gl_FragColor=vec4(c*(.74+.76*flash),k*.84);
`,alpha,4)
seed=920
function lightning(angle,x,y,z,side){
 let edges=[]
 const world=(x,h,z)=>V(x*cos(angle)+z*sin(angle),h,z*cos(angle)-x*sin(angle))
 const start=world(x,y,z),peak=world(x+side*64,185,z-53)
 function branch(A,B,w,depth){
  let pts=[A,B],L=A.distanceTo(B)
  for(let m=L*.22;m>.36;m*=.54){
   let p=[A]
   for(let i=1;i<pts.length;i++)p.push(pts[i-1].clone().lerp(pts[i],.5).add(V(j()*m,j()*m*.54,j()*m)),pts[i])
   pts=p
  }
  for(let i=1;i<pts.length;i++){
    let a=pts[i-1],b=pts[i],d=b.clone().sub(a)
    edges.push([...a.toArray(),...d.toArray(),w*(1-.53*i/pts.length)*(.69+.64*r())])
  }
  if(depth)for(let i=0;i<4*depth;i++){
   let a=pts[floor((r()*.82+.1)*pts.length)]
   branch(a,a.clone().add(world(j()*L*.36,-L*(.08+r()*.31),j()*L*.18)),w*.35,depth-1)
  }
  return pts
 }
 let spine=branch(peak,start,1.37,3)
 branch(spine[floor(spine.length*.54)],world(x-95*side,-15,z-34),.73,3)
 branch(spine[floor(spine.length*.31)],world(x+113*side,5,z-48),.54,3)
 let geom=new T.InstancedBufferGeometry().copy(plane)
 geom.instanceCount=edges.length
 for(let [k,i,n] of [['A',0,3],['B',3,3],['w',6,1]])attr(geom,k,edges.flatMap(a=>a.slice(i,i+n)),n,true)
 let power={value:0}
 const mesh=add(geom,`
 attribute vec3 A,B;
 attribute float w;
 varying vec2 q;
 void main(){
   vec3 p=A+uv.y*B;
   vec3 v=normalize(cross(B,p-cameraPosition));
   q=position.xy;
   p+=w*(3.*position.x*v+.24*position.y*normalize(B));
   gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
 }`,`
 uniform float power;varying vec2 q;
 void main(){
  float x=abs(q.x);
  gl_FragColor=vec4(power*(vec3(.09,.65,1.45)*exp(-x*3.7)+vec3(2.9,4.,5.)*exp(-x*10.)),1.);
 }`,plus,{power});mesh.renderOrder=2
 return [mesh,power,start.clone().lerp(peak,.23)]
}
const bolts=[lightning(-.5,-73,-13,-65,1),lightning(-.48,-3,55,-16,-1),lightning(-.09,64,-17,-51,1),
 lightning(1.6,-70,-3,-81,-1),lightning(3.06,74,-38,-57,1),lightning(3.26,-65,-19,-48,-1)]
const SHOTS=[
 [0,6,[[4.94,0,.31]],(u,t)=>{
   let a=s(.48,.78,u),b=s(.61,1,u),X=-37.6+43.6*u,h=6.12-6.27*s(0,.39,u)-.88*s(.32,.54,u)+7.4*s(.56,1,u)
   return [[X,h,50.97+3.66*s(-.04,.257,u)-4*b],[X+12-14*b,h-5.43+5.68*s(.077,.37,u)+3.28*a+18*b,51.4-4.9*s(.08,.31,u)-5*a-34*b],68-12*b,-.054+.087*sin(u*5.5)]
 }],
 [6,12,[[6.19,0,.48],[6.8,1,1],[7.26,1,.65],[9.74,2,.88],[10.07,2,.5]],u=>{
   let d=168-64*u,a=-.6+.86*u
   return [[d*sin(a),-14+32*u,d*cos(a)],[0,2+18*u,0],47.5-4*u,.032*cos(4*u)]
 }],
 [12,18,[[13.78,3,.5],[16.91,3,.51]],u=>{
   let a=.05+2.35*u,d=45.6+10*pow(1-u,3)+1.16*s(.55,.76,u)+10*s(.73,1,u),h=24-30*s(-.18,.52,u)-3.64*s(.44,.76,u)+14*s(.77,1,u)
   let q=.47-.25*s(.04,.54,u)+.45*s(.73,1,u),l=41.8-4*pow(1-u,2)-33*s(.73,1,u)
   return [[d*sin(a),h,d*cos(a)],[l*sin(a+q),-8.7+2.7*u+28*s(.68,1,u),l*cos(a+q)],70-9*s(.75,1,u),.24*cos(5*u)-.055]
 }],
 [18,24,[[19.36,4,.84],[19.69,4,.41],[21.97,5,.98],[22.38,5,.58],[22.82,5,.38]],u=>{
   const m=1-(1-u)**1.62,d=71+138*m,a=2.4+.964*m
   return [[d*sin(a),42+51*m,d*cos(a)],[0,25-33*m,0],49-1.72*m,.09*(1-m)]
 }]
]
function target(w,h,samples=0){
 return new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,samples,depthBuffer:!!samples})
}
let raw=target(W,H,2)
const layers=list(5,i=>list(2,()=>target(W>>(i+1),H>>(i+1))))
const post=new T.Scene()
let source={value:null},axis={value:new T.Vector2()},bright={value:0}
const blur=add(plane,screen,`
 varying vec2 q;
 uniform sampler2D src;
 uniform vec2 axis;
 uniform float bright;
 void main(){
  vec3 c=.227*texture2D(src,q).rgb;
  for(int i=-1;i<=1;i+=2){
    vec2 v=float(i)*axis;
    c+=.3162*(texture2D(src,q+v*1.385).rgb)+.0703*texture2D(src,q+v*3.231).rgb;
  }
  gl_FragColor=vec4(max(vec3(0.),c-bright),1.);
 }`,{depthTest:false},{src:source,axis,bright},post)
const grade=add(plane,screen,`
 varying vec2 q;
 uniform sampler2D image,b0,b1,b2,b3,b4;
 uniform float t;
 void main(){
  vec2 a=q-.5;
  vec3 c=texture2D(image,q).rgb;
  vec3 bloom=(.29*texture2D(b0,q)+.27*texture2D(b1,q)+.24*texture2D(b2,q)+.26*texture2D(b3,q)+.37*texture2D(b4,q)).rgb;
  c+=bloom*.72;
  c+=.22*max(vec3(0.),c.gbr+c.brg-2.);
  c*=1.14-.68*dot(a,a);
  c=max(vec3(0.),c-.013);
  c=mix(c,1.-.5*exp(-2.*(c-.5)),step(.5,c));
  c+=.016*(fract(52.982*fract(dot(gl_FragCoord.xy+fract(t)*421.,vec2(.06711,.005837))))-.5);
  gl_FragColor=vec4(c,1.);
 }`,{depthTest:false},{image:{value:raw.texture},t:U.t,...Object.fromEntries(layers.map((a,i)=>['b'+i,{value:a[1].texture}]))},post)
function render(s,tg){renderer.setRenderTarget(tg);renderer.render(s,cam)}
return {gl,draw(t){
 let [start,end,cues,move]=SHOTS[floor(t/6)],atTime=x=>move((x-start)/(end-start),x),[pos,aim,fov,roll]=atTime(t)
 drops.visible=t<6;U.t.value=t;U.wind.value.fromArray(pos).sub(V(...atTime(t-.02)[0])).multiplyScalar(50)
 let flash=0,best=0
 bolts.forEach(([m,p])=>{m.visible=false;p.value=0})
 for(let [time,i,str] of cues){
   let x=t-time
   if(x<-.07||x>1.12)continue
   let [m,p]=bolts[i],w=str*(x<0?.12*exp(22*x):.79*exp(-3.8*x)+.46*exp(-27*x)+.55*exp(-45*abs(x-.196)))
   if(x>=0){m.visible=true;p.value+=w*2.1}
   flash+=w
   if(w>best){best=w;U.bolt.value.copy(bolts[i][2])}
 }
 U.flash.value=flash
 cam.fov=fov;cam.updateProjectionMatrix();cam.position.fromArray(pos);cam.lookAt(...aim)
 cam.rotateZ(roll+.008*flash*sin(59*t));cam.updateMatrixWorld()
 let k=Math.tan(fov*PI/360)
 U.lens.value.setFromMatrix4(cam.matrixWorld).multiply(new T.Matrix3().set(k*W/H,0,0,0,k,0,0,0,1))
 render(scene,raw)
 grade.visible=false;blur.visible=true
 let src=raw
 for(let [a,b] of layers){
  source.value=src.texture;axis.value.set(1/a.width,0);bright.value=src===raw?.52:0;render(post,a)
  source.value=a.texture;axis.value.set(0,1/b.height);bright.value=0;render(post,b);src=b
 }
 grade.visible=true;blur.visible=false;render(post,null)
}}
}
