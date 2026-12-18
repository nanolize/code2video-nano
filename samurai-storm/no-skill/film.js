import * as T from './three.module.js';
const W=1920,H=1080,pi=Math.PI,tau=2*pi,{sin,cos,sqrt,abs,exp,pow,min,max,floor}=Math;
let seed=93253;
function rand(a=0,b=1){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return a+(b-a)*seed/4294967296}
const smooth=x=>x<0?0:x>1?1:x*x*(3-2*x),mix=(a,b,f)=>a+(b-a)*f,vec=(...p)=>new T.Vector3(...p);
const R=new T.WebGLRenderer({alpha:false,antialias:false,preserveDrawingBuffer:true,powerPreference:"high-performance"});
R.setSize(W,H);R.autoClear=false;document.body.appendChild(R.domElement);
const gl=R.getContext();
const scene=new T.Scene(), sky=new T.Scene(), staticSet=new T.Group(), camera=new T.PerspectiveCamera(48,W/H,.16,1300);
scene.add(staticSet);
let data=new Uint8Array(256*256*4);for(let i=0;i<data.length;i++)data[i]=rand(0,256);
const tex=new T.DataTexture(data,256,256);
tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;tex.generateMipmaps=true;tex.needsUpdate=true;
const shadow=new T.WebGLRenderTarget(4096,4096,{depthTexture:new T.DepthTexture(4096,4096,T.UnsignedIntType)});
shadow.depthTexture.minFilter=shadow.depthTexture.magFilter=T.LinearFilter;
const lightCam=new T.OrthographicCamera(-98,98,98,-98,1,400);
lightCam.position.set(-112,157,-93);lightCam.lookAt(0,0,0);lightCam.updateMatrixWorld();
const U={previous:{value:new T.Matrix4()},tm:{value:0},flash:{value:0},boltPos:{value:vec()},noiseTex:{value:tex},sun:{value:lightCam.position.clone().normalize()},shadowTex:{value:shadow.depthTexture},lightVP:{value:lightCam.projectionMatrix.clone().multiply(lightCam.matrixWorldInverse)},camRot:{value:new T.Matrix3()},tanF:{value:0},farShot:{value:0},fogBoost:{value:0}};
const lib=`
uniform float tm,flash,farShot,fogBoost;
uniform vec3 boltPos,sun;
uniform mat3 camRot;
uniform float tanF;
uniform sampler2D noiseTex,shadowTex;
uniform mat4 lightVP;
const float PI=3.14159265359, TAU=6.283185307;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float noise(vec2 x){
 vec2 f=fract(x);return textureLod(noiseTex,(floor(x)+f*f*(3.-2.*f)+.5)/256.,0.).r;
}
float fbm(vec2 q){
 mat2 r=mat2(1.64,1.24,-1.24,1.64);
 float a=noise(q)*.52;q=r*q;a+=noise(q)*.26;q=r*q;a+=noise(q)*.13;q=r*q;a+=noise(q)*.065;return a+.032*noise(r*q);
}
vec3 skyTint(vec3 dir){
 float k=pow(sat(dot(dir,normalize(boltPos-cameraPosition))),12.);
 float m=pow(sat(dot(dir,normalize(vec3(-.6,.18,-.8)))),3.);
 return vec3(.057,.171,.255)*(.61+.69*m+.05*k)+vec3(.21,.48,.82)*flash*(.52+k);
}
vec3 mist(vec3 c,vec3 p){
 vec3 v=p-cameraPosition;float d=length(v);
 float farD=max(0.,d-length(cameraPosition)*.71);
 float valley=smoothstep(-4.,-122.,p.y);
 float f=d*(.0039-.00263*farShot)+farD*.00178+valley*min(d*.013,1.45)+fogBoost;
 vec3 air=skyTint(v/d)*(.72+valley*.53);
 return mix(c,air,1.-exp(-f));
}
`;
const shader=(v,f,opt={},u={})=>new T.ShaderMaterial({uniforms:{...U,...u},vertexShader:lib+v,fragmentShader:lib+f,...opt});
const worldVert=`
 attribute vec4 attr;
 varying vec3 wp,nrm;varying vec4 a;
 void main(){wp=position;nrm=normal;a=attr;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}
`;
const worldFrag=`
varying vec3 wp,nrm;varying vec4 a;
float visibility(){
 vec3 q=(lightVP*vec4(wp,1.)).xyz*.5+.5;
 if(max(abs(q.x-.5),abs(q.y-.5))>.498)return 1.;
 float b=.0;
 for(int i=0;i<4;i++){
 vec2 o=(vec2(i%2,i/2)-.5)*.00029;
 float z=texture2D(shadowTex,q.xy+o).r;
 b+=smoothstep(-.00045,.0001,z-q.z+.00033);
 }return b*.25;
}
vec3 lightFire(vec3 p, vec3 n,vec3 v){
 float phi=atan(p.x,p.z);
 float ang=floor(phi*9.5492966+.5)/9.5492966;
 vec3 pt=vec3(sin(ang)*51.6,-5.32,cos(ang)*51.6);
 vec3 b=pt-p;
 if(p.z>32.&&p.z<51.&&p.y>-.94&&abs(p.x)<30.){
 vec3 e=vec3(clamp(floor((p.x+24.)/6.)*6.-21.,-21.,21.),1.6,44.55)-p;
 if(dot(e,e)<dot(b,b))b=e;
 }
 float d=length(b);vec3 l=b/d;
 float br=pow(max(0.,dot(n,normalize(l+v))),39.);
 float energy=(.89+.11*sin(ang*41.+tm*15.3))*(1.-smoothstep(5.,11.,d))/(1.+d*d*.32);
 return vec3(1.0,.112,.022)*energy*(1.3*(sat(dot(n,l))+.17)+br*7.);
}
void main(){
 vec3 p=wp,v=normalize(cameraPosition-p),n=normalize(nrm);
 if(dot(n,v)<0.)n=-n;
 float dist=length(cameraPosition-p);
 vec3 c=a.rgb;float mat=a.w;
 vec2 uv=abs(n.y)>.61?p.xz:abs(n.x)>.65?p.zy:p.xy;
 float grit=texture2D(noiseTex,uv*.46).x-.5;
 float var=noise(uv*2.4);
 float rough=.4, shine=.09;
 if(mat>7.5){
  float g=fbm(p.xz*.11+p.y*vec2(.014,.081));
  c*=.45+g*1.05+grit*.26;rough=.51;shine=.024;
 }else if(mat>6.5){
  float g=fbm(p.xz*.29+p.y*vec2(.12,.37));
  c*=.30+g*1.32+grit*.42;
  n=normalize(n+vec3(grit,g-.55,var-.5)*.31);rough=.51;shine=.065;
 }else if(mat>5.5){
  float g=fbm(vec2(p.x+p.z,p.y)*vec2(1.3,.09)+p.z*.14);
  c*=.26+g*1.1+grit*.33;
  n=normalize(n+vec3(grit,g-.53,var-.5)*.43);rough=.5;shine=.105;
 }else if(mat>4.5){
  c*=.8+.3*var+grit*.3;rough=.75;shine=.015;
 }else if(mat>3.5){
  float q=.92+.08*sin(tm*4.4+floor(p.x*1.2)+floor(p.z*1.2)*7.);
  gl_FragColor=vec4(mist(c*q,p),1.);return;
 }else if(mat>2.5){
  rough=.2;shine=.55;c*=.83+.45*var;
 }else if(mat>1.5){
  rough=.22;shine=.24;
  c*=.76+.4*var+grit*.18;
  n=normalize(n+vec3(grit,var-.5,grit)*.105);
 }else if(mat>.5){
  rough=.26;shine=.22;
  c*=.65+texture2D(noiseTex,uv*vec2(.014,.32)).r*.44;
 }else{rough=.4;shine=.055;c*=.82+var*.25;}
 vec3 key=normalize(boltPos-p);
 float sh=visibility(),h=sat(n.y*.5+.5),ndv=sat(dot(n,v));
 vec3 amb=mix(vec3(.061,.067,.116),vec3(.19,.37,.54),h*h);
 vec3 moon=vec3(.46,.82,1.05);
 vec3 thunder=vec3(.51,.97,1.88)*flash;
 vec3 unlit=c*(amb+sh*moon*sat(dot(n,sun)) + thunder*(.38+h*.54+sat(dot(n,key))*1.42));
 vec3 r=reflect(-v,n);
 float sp=2./(rough*rough);
 vec3 spec=(pow(sat(dot(r,sun)),sp)*moon*sh+pow(sat(dot(r,key)),sp)*thunder*2.)*2.;
 spec+=(amb+thunder*.6)*(.1+pow(1.-ndv,3.)*3.4)*smoothstep(-.13,.45,r.y);
 vec3 outc=unlit+shine*spec;
 if(mat>2.5&&mat<3.5)outc+=c*(.39+.6*pow(1.-ndv,2.));
 if(mat<5.5||mat>6.5)outc+=(.157+c*1.84)*lightFire(p,n,v);
 // Rough reflections on wet boards, pavers and glazed tile
 if(dist<45. && n.y>.78 && (mat<2.5||mat>6.5&&mat<7.5)){
  float pools=noise(p.xz*2.1)+.35*var;
  vec2 wave=texture2D(noiseTex,p.xz*.044+tm*.027).rg-.5;
  vec3 refl=reflect(-v,normalize(n+vec3(wave.x,0.,wave.y)*.13));
  float glint=pow(sat(dot(refl,sun)),16.);
  outc+=vec3(.12,.24,.39)*(.062+.71*glint+.36*pow(1.-ndv,3.))*smoothstep(.24,.93,pools)*smoothstep(45.,29.,dist);
  if(p.y<.6&&n.y>.87&&refl.y>.02&&(abs(p.y+9.12)<.01||abs(p.y+.373)<.01)){
    bool gallery=p.z>39.&&p.y>-.8;
    vec3 projected=p+refl*((gallery?1.62:-5.38)-p.y)/refl.y;
    float aa=atan(projected.x,projected.z);
    aa=floor(aa*9.5493+.5)/9.5493;
    vec2 goal=gallery?vec2(clamp(floor((projected.x+24.)/6.)*6.-21.,-21.,21.),43.89):vec2(sin(aa),cos(aa))*51.6;
    float dis=length((projected.xz-goal)*mix(vec2(1.),vec2(.59,1.),float(gallery)));
    outc+=vec3(1.,.122,.024)*smoothstep(.04,.91,pools)*1.92/(1.+dis*dis*3.);
  }
 }
 if(mat>6.5&&n.y>.8&&abs(p.y+9.12)<.014){
  vec2 vt=vec2(length(p.xz)*1.31,atan(p.x,p.z)*22.9183);
  vt.y+=mod(floor(vt.x),2.)*.5;
  vec2 u=abs(fract(vt)-.5);
  outc*=.73+.39*noise(floor(vt)*17.);
  outc*=1.-.69*smoothstep(.473,.497,max(u.x,u.y));
 }
 gl_FragColor=vec4(mist(outc,p),1.);
}`;
const solid=shader(worldVert,worldFrag,{side:T.DoubleSide});
let pos=[],nor=[],att=[],triangles=0;
function flush(parent=staticSet,mat=solid){
 if(!pos.length)return;
 let geo=new T.BufferGeometry();
 for(const [key,ar,n] of [['position',pos,3],['normal',nor,3],['attr',att,4]])geo.setAttribute(key,new T.Float32BufferAttribute(ar,n));
 let m=new T.Mesh(geo,mat);parent.add(m);triangles+=pos.length/9;
 pos=[];nor=[];att=[];return m
}
let O=[0,0,0],C=1,S=0,K=1;
const point=(x,y,z)=>[O[0]+K*(C*x+S*z),O[1]+y*K,O[2]+K*(C*z-S*x)];
function at(x,y,z,angle,scale,fn){
 const a=O,b=C,c=S,d=K;O=point(x,y,z);C=b*cos(angle)-c*sin(angle);S=b*sin(angle)+c*cos(angle);K*=scale;fn();O=a;C=b;S=c;K=d;
}
const tint=(c,v)=>[c[0]*v,c[1]*v,c[2]*v,c[3]];
const add=(p,q)=>[p[0]+q[0],p[1]+q[1],p[2]+q[2]],sub=(p,q)=>[p[0]-q[0],p[1]-q[1],p[2]-q[2]],mul=(p,k)=>p.map(x=>x*k);
function norm(v){return mul(v,1/(Math.hypot(...v)||1))}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function poly(a,b,c,d,col){
 let n=norm(cross(sub(b,a),sub(c,a)));
 pos.push(...a,...b,...c);nor.push(...n,...n,...n);att.push(...col,...col,...col);
 if(d){pos.push(...a,...c,...d);nor.push(...n,...n,...n);att.push(...col,...col,...col)}
}
const quad=(a,b,c,d,col)=>poly(point(...a),point(...b),point(...c),d?point(...d):null,col);
function box(x,y,z,w,h,d,col,t=w,l=d){
 let a=point(x-w/2,y-h/2,z+d/2),b=point(x+w/2,y-h/2,z+d/2),c=point(x+w/2,y-h/2,z-d/2),e=point(x-w/2,y-h/2,z-d/2);
 let f=point(x-t/2,y+h/2,z+l/2),g=point(x+t/2,y+h/2,z+l/2),i=point(x+t/2,y+h/2,z-l/2),j=point(x-t/2,y+h/2,z-l/2);
 poly(a,b,g,f,col);poly(b,c,i,g,col);poly(c,e,j,i,col);poly(e,a,f,j,col);poly(f,g,i,j,col);poly(e,c,b,a,col)
}
function rod(a,b,r,col,t=r,N=7){
 a=point(...a);b=point(...b);
 let v=norm(sub(b,a)),q=norm(cross(abs(v[1])<.9?[0,1,0]:[1,0,0],v)),u=cross(v,q),A,B;
 for(let i=0;i<=N;i++){
  let ang=tau*i/N,unit=mul(add(mul(q,cos(ang)),mul(u,sin(ang))),K);
  let p=add(a,mul(unit,r)),s=add(b,mul(unit,t));
  if(i){poly(A,p,s,t>0?B:null,col);if(t>0)poly(b,B,s,null,col);poly(a,p,A,null,col)}
  A=p;B=s
 }
}
const post=(x,y,z,r,h,col,t=r,N=8)=>rod([x,y,z],[x,y+h,z],r,col,t,N);
const roof=[.045,.107,.151,2],tile=[.087,.17,.22,2],lac=[.034,.018,.023,1],wood=[.22,.046,.018,1],red=[.61,.038,.012,1],gold=[.94,.395,.057,3],plaster=[.68,.6,.45,0],rock=[.20,.24,.277,7],darkStone=[.064,.086,.125,6],leaf=[.023,.08,.065,5],windowLit=[4.25,1.07,.15,4],amber=[7,1.35,.18,4],coal=[3,.084,.006,4];
const lamps=[],fires=[];
function glow(x,y,z,s,b=1,color=[1,.185,.027]){lamps.push([...point(x,y,z),s*K,...mul(color,b)])}
function railing(L,ornate=false){
 for(const [y,w,h] of [[.13,.16,.2],[.57,.10,.09],[1.01,.185,.15]])box(0,y,0,L,h,w,lac);
 const n=Math.ceil(L/2.1);
 for(let i=0;i<=n;i++){
  let x=L*(i/n-.5);
  box(x,.64,0,.182,1.28,.182,lac);
  if(ornate||i%3==0){
   box(x,1.24,0,.204,.082,.204,gold);
   post(x,1.29,0,.145,.135,gold,.058);
   post(x,1.42,0,.058,.073,gold,0);
   box(x,.25,0,.194,.056,.194,gold)
  }
  if(i<n)for(let j=1;j<4;j++)box(x+L*j/(4*n),.55,0,.052,.84,.052,ornate?lac:wood);
 }
}
function lantern(x,y,z,size){
 at(x,y,z,0,size,()=>{
 post(0,.61,0,.035,.46,lac);
 for(let j=-6;j<6;j++){
  const rad=h=>.453-.168*(h*h/36);
  post(0,j*.093,0,rad(j),.094,[5.5-.094*j*j,.82-.019*j*j,.068,4],rad(j+1),18);
  post(0,j*.093,0,rad(j)+.005,.014,tint(lac,1.6),rad(j)+.005,18)
 }
 for(let n of [-1,1]){post(0,.573*n-.06,0,.31,.12,lac);post(0,.44*n-.02,0,.382,.04,lac)}
 post(0,-.73,0,.089,.122,gold,.089);
 post(0,-1.05,0,.07,.43,red,.026);
 glow(0,0,0,3.7,.58);glow(0,0,0,1.55,1.3)
 })
}
function roofFace(w,d,ridge,rise,up,detail,hip=true){
 const near=detail===3, row=near?12:detail===2?7:detail===1?4:3;
 function uv(u,v){return [u*mix(w,ridge,v),rise*(.39*v+.61*v*v)+up*pow(abs(u),3.6)*sq(1-v),d*(1-v)]}
 const sq=x=>x*x;
 let nx=near?40:detail===2?18:10;
 for(let i=0;i<nx;i++){
 const u=i*2/nx-1,u1=(i+1)*2/nx-1,b=uv(u,0),c=uv(u1,0);
 for(let j=0;j<row;j++){
  let a=j/row,k=(j+1)/row;
  quad(uv(u,a),uv(u1,a),uv(u1,k),uv(u,k),tint(roof,rand(.91,1.04)));
 }
 const off=(b,y,z=0)=>add(b,[0,y,z]);
 quad(b,c,off(c,-.33),off(b,-.33),lac);
 quad(off(b,-.065,.01),off(c,-.065,.01),off(c,-.105,.01),off(b,-.105,.01),gold);
 quad(off(b,-.33),off(c,-.33),off(c,-.33,-1.85),off(b,-.33,-1.85),wood);
 quad(off(b,-.33),off(c,-.33),off(c,-.41),off(b,-.41),red)
 }
 if(detail>=1){
 let N=Math.ceil(w*2/(near?.264:detail===2?.405:.59));
 for(let i=0;i<=N;i++){
  let u=2*i/N-1,r=near?.077:.093,col=tint(tile,rand(.72,1.21));
  const path=(v,dx,dy)=>add(uv(u,v),[dx,dy,0]);
  for(let j=0;j<row;j++){
   let a=j/row,k=(j+1)/row;
   for(let s of [-1,1])quad(path(a,0,r),path(a,r*s,-.018),path(k,r*s,-.018),path(k,0,r),col);
   if(near)quad(path(a,r,-.012),path(a,.264-r,-.012),path(a,.264-r,.015),path(a,r,.015),tile)
  }
  let b=uv(u,0);
  if(near){
   rod(add(b,[0,0,-.12]),add(b,[0,0,.075]),.106,col,.106,9);
   rod(add(b,[0,0,.076]),add(b,[0,0,.087]),.066,lac,.066,8);
   rod(add(b,[0,0,.087]),add(b,[0,0,.097]),.042,i%4==0?gold:tile,.042,7)
  }
  if(i%2==0||near)box(b[0],b[1]-.405,d-.88,.103,.165,1.72,i%4?wood:red)
 }}
 if(hip)for(let i=0;i<row;i++){
  let p=uv(1,i/row),q=uv(1,(i+1)/row);
  rod(p,q,.176,tile,.176,6)
 }
 let b=uv(1,0);
 if(detail>0){
 rod(add(b,[0,0,0]),add(b,[.23,.34,.16]),.176,tile,.144);
 rod(add(b,[.23,.34,.16]),add(b,[.32,.67,.225]),.146,gold,.009)
 }
}
function eaves(w,d,y,rise,up,quality,top=false){
 let ridge=max(w-d,w*.26);
 for(let i=0;i<4;i++){
  at(0,y,0,pi*i/2,1,()=>{
   if(i%2)at(0,0,ridge,0,1,()=>roofFace(d,w-ridge,0,rise,up,quality));
   else roofFace(w,d,ridge,rise,up,quality)
  })
 }
 box(0,y+rise+.12,0,ridge*2+.4,.36,.46,tile);
 if(top||quality>=2){
  box(0,y+rise+.35,0,ridge*2+.62,.115,.49,gold);
  for(let s of [-1,1])at(s*ridge,y+rise+.3,0,0,top?1.34:.74,()=>{
   let x=0,b=0;for(let [l,k,r,t] of [[.44,.21,.34,.235],[.6,.62,.23,.127],[.48,1.1,.138,.043],[.77,1.39,.11,0]]){
    rod([s*x,b,0],[s*l,k,0],r,gold,t);x=l;b=k}
    rod([s*.51,.81,0],[-s*.02,1.35,0],.134,gold,0)
  })
 }
}
function gable(w,h,z,y){
 at(0,y,z,0,1,()=>{
 quad([-w,0,0],[w,0,0],[0,h,0],null,plaster);
 for(let i=-5;i<=5;i++)box(i*w/6,h*(1-abs(i)/6)*.5,.03,.085,h*(1-abs(i)/6),.084,lac);
 box(0,.12,.08,2*w,.17,.15,lac);
 for(let s of [-1,1]){
  const a=[s*(w+.27),-.06,.37],b=[0,h+.18,.37];
  quad(a,b,add(b,[0,.21,-3.95]),add(a,[0,.21,-3.95]),roof);
  rod(a,b,.174,lac);rod(add(a,[0,.037,.17]),add(b,[0,.037,.17]),.051,gold);
  rod(add(a,[0,.09,0]),add(b,[0,.09,0]),.12,tile)
 }
 post(0,h+.14,.32,.2,.54,gold,0);
 rod([0,h*.43,.12],[0,h*.43,.265],.27,gold,.27,8)
 })
}
function facade(w,d,y,quality,deck,level){
 at(0,y,d,0,1,()=>{
  let num=max(3,Math.round(w*.86)),spacing=2*w/num;
  box(0,2.1,-.08,w*2,4.2,.16,level%2?plaster:lac);
  box(0,.42,.045,w*2,.84,.11,wood);
  for(let i=0;i<num;i++){
   let x=-w+spacing*(i+.5), lit=rand()>(level===6?.04:.22);
   let c=lit?tint(windowLit,rand(.33,1.3)):lac;
   box(x,2.01,.06,spacing*.82,2.04,.12,c);
   if(quality>0){
    for(let j=-1;j<=1;j++)box(x+j*spacing*.204,2.02,.145,.06,2.08,.055,lac);
    if(quality==2){
     for(let j of [-1,1])box(x,2.01+.36*j,.15,spacing*.82,.051,.052,lac);
     box(x,3.76,.3,.26,.57,.74,red);box(x,3.96,.59,.48,.16,.91,wood);
    }
   }
   if(lit&&quality>0)glow(x,2.2,.26,4.7,.175);
  }
  for(let i=0;i<=num;i++){
   let x=-w+i*spacing;
   box(x,2,.18,.214,4,.29,level===6?red:lac);
   if(quality>0){
    box(x,3.51,.39,.41,.15,.72,red);box(x,3.72,.54,.63,.2,1.05,wood);
    box(x,3.89,.73,.89,.17,1.46,red);box(x,3.73,1.04,.23,.18,.09,gold);
   }
  }
  for(let l of [.94,2.01,3.1,3.4])box(0,l,.17,w*2,.13,.15,lac);
  if(deck){
   box(0,.02,.8,2*w+3,.28,1.56,lac);box(0,-.14,1.55,w*2+3,.11,.08,red);
   at(0,.12,1.36,0,1,()=>railing(2*w+2.84));
   for(let i=0;i<=num;i++)rod([-w+i*spacing,-.72,0],[-w+i*spacing,-.14,1.24],.105,wood,.105,4)
  }
 })
}
function tower(n,start,q){
 for(let i=0;i<n;i++){
  const main=n===7, w=main?[15,13.4,11.25,9.75,8.0,6.45,5.1][i]:start-i*1.72,d=w*(main?.82:.9),y=i*5.74,top=i===n-1;
  box(0,y+.23,0,w*2,.55,d*2,lac);
  for(let j=0;j<4;j++)at(0,0,0,pi*.5*j,1,()=>facade(j%2?d:w,j%2?w:d,y,q,q>0&&(top||(main&&i%2===0)),i));
  let r=top?4.85:3.16;
  eaves(w+2.54,d+2.54,y+4.32,r,top?1.75:1.35,q,top);
  if(main||top)for(let j=0;j<4;j++){
   if((j%2==0&&(top||i===1||i===3))||(j%2==1&&(i===0||i===2||i===4)))at(0,0,0,pi*.5*j,1,()=>{
    let z=(j%2?w:d)+2.09;
    if(i<2)for(let s of [-1,1])at(s*w*.435,0,0,0,1,()=>gable(w*.273,2.42,z,y+4.42));
    else gable((j%2?d:w)*.66,top?3.42:2.28,z,y+4.42)
   })
  }
  if(pos.length>650000)flush()
 }
}
function masonry(w,d,hi,shrink,rows){
 box(0,hi*.5,0,2*w,hi,2*d,darkStone,(w-shrink)*2,(d-shrink)*2);
 for(let i=0;i<4;i++)at(0,0,0,pi*i/2,1,()=>{
 for(let j=0;j<rows;j++){
  let f=(j+.5)/rows,l=(i%2?d:w)-shrink*f,z=(i%2?w:d)-shrink*f,H=hi/rows;
  let x=-l;
  while(x<l-.02){
   let u=min(l-x,H*rand(1.1,2.37));if(x+u>l-H*.43)u=l-x;
   let dep=rand(.09,.25);
   let pt=(s,h,b)=>[x+(s?u-.033:.033),hi*f+h*H*.473,z-h*shrink*.473/rows+b];
   const a=pt(0,-1,dep),b=pt(1,-1,dep),c=pt(1,1,dep),e=pt(0,1,dep);
   let col=tint(rock,rand(.52,1.36));
   quad(a,b,c,e,col);quad(e,c,pt(1,1,-.05),pt(0,1,-.05),col);
   quad(a,e,pt(0,1,-.05),pt(0,-1,-.05),col);quad(b,c,pt(1,1,-.05),pt(1,-1,-.05),col);
   x+=u
  }
 }})
}
masonry(19.5,17,9,2.65,10);
at(0,9,0,0,1,()=>tower(7,15,2));
flush();
for(let j=0;j<4;j++){
 at(0,0,0,pi*j/2,1,()=>{
  at(24,-1,22,0,1,()=>{
   masonry(6.8,6.8,3,.71,4);
   at(0,3,0,0,.68,()=>tower(j%2?3:2,j%2?8:7.4,1));
  });
  for(let i=-3;i<=3;i++)at(i*5.4,0,25.5,0,.57,()=>{
   box(0,2.1,0,9.5,4.2,4.8,lac);facade(4.75,2.41,0,0,false,0)
  });
  box(0,2.45,25.5,40,.35,3.6,lac);
  at(0,0,25.5,0,1,()=>eaves(21,2.53,2.68,1.38,.69,1));
 })
 flush()
}
at(0,-10,0,0,1,()=>masonry(33,32,10,3,10));flush();
// The outer covered walk and its rain gutter.
at(0,0,35.8,0,1,()=>{
 box(0,-4.72,0,45,7.88,6.52,lac);
 for(let x=-21;x<=21;x+=3){
  box(x,-2.38,3.36,2.44,2.56,.14,tint(windowLit,rand(.22,1)));
  for(let i=-3;i<=3;i++)box(x+i*.32,-2.38,3.46,.055,2.6,.08,lac);
  box(x-1.5,-4.78,3.39,.285,8.3,.45,red)
 }
 for(let z of [-1,1])at(0,.37,0,z<0?pi:0,1,()=>roofFace(24,5.2,20,3.05,1.68,3));
 for(let s of [-1,1])at(s*20,.37,0,s*pi/2,1,()=>roofFace(5.2,4,0,3.05,1.68,2));
 box(0,3.58,0,40,.4,.43,tile);
 for(let x=-22;x<=22;x+=2){
  box(x,-.45,4,.26,.35,1.77,wood);box(x,-.24,4.17,.48,.14,1.81,red);
  box(x,-.42,4.91,.225,.24,.027,gold)
 }
});
box(0,-4.67,42.1,49,8.2,5.55,darkStone);
for(let i=-60;i<=60;i++)box(i*.4,-.453,42.16,.393,.16,5.72,lac);
at(0,-.39,44.55,0,1,()=>railing(48,true));
for(let x=-21;x<=21;x+=6){
 post(x,-.42,44.55,.14,3.07,lac);post(x,2.59,44.55,.18,.16,gold);
 box(x,2.52,44.29,.18,.14,1.3,lac);lantern(x,1.68,43.89,.82)
}
flush();
const polar=(a,r,y)=>[sin(a)*r,y,cos(a)*r];
function ring(rad,y,h,slope,rows,n){
 let dh=h/rows, da=tau/n;
 for(let j=0;j<rows;j++){
  let r=rad+slope*(1-j/rows),s=y-h+j*dh,dr=slope/rows;
  for(let i=0;i<n;i++){
   let a=(i+(j%2)*.5)*da,b=a+da;
   const p=(u,v,w)=>polar(u,r-dr*v+w,s+dh*v);
   quad(p(a,0,-.05),p(b,0,-.05),p(b,1,-.05),p(a,1,-.05),darkStone);
   let dp=rand(.026,.15),col=tint(rock,rand(.47,1.24));
   let a1=a+.00049,b1=b-.00049;
   const A=p(a1,.027,dp),B=p(b1,.027,dp),D=p(a1,.968,dp),E=p(b1,.968,dp);
   quad(A,B,E,D,col);quad(D,E,p(b,1,-.05),p(a,1,-.05),col);
   quad(A,D,p(a,1,-.05),p(a,0,-.05),col);quad(B,E,p(b,1,-.05),p(b,0,-.05),col);
   if(j===rows-1)quad(p(a,1,.18),p(b,1,.18),[0,y,0],null,tint(rock,.56))
  }
 }
}
ring(46,-3.3,6.22,1.46,9,211);
ring(55,-9.12,9.5,1.98,10,178);flush();
for(let i=0;i<120;i++){
 let a=i*tau/120;
 at(...polar(a,45.62,-3.3),a,1,()=>{
  box(0,.67,0,2.46,1.34,.67,plaster);box(0,1.35,0,2.45,.22,.99,lac);
  box(0,1.53,0,2.46,.22,1.24,tile,2.46,.31);
  box(0,.84,.348,.34,.46,.074,lac);
  box(1.19,.71,.34,.09,1.42,.12,wood)
 });
 at(...polar(a,54.57,-9.12),a,1,()=>{
  box(0,.31,0,2.93,.62,.58,rock);box(0,.63,0,2.93,.09,.64,tile);
  box(-1,.91,0,.68,.6,.62,lac);box(-1,1.24,0,.8,.14,.72,red);
  if(i%3==0){box(-1,.9,.32,.46,.31,.11,amber);glow(-1,.9,.42,3.3,.6)}
 });
}
function brazier(){
 box(0,.22,0,.87,.44,.87,rock,.7,.7);box(0,.51,0,.78,.16,.78,lac);
 post(0,.57,0,.17,2.06,red,.134);
 for(let h of [.68,.86,1.97,2.32,2.43])post(0,h,0,.195,.08,gold);
 post(0,2.52,0,.27,.37,lac,.49);
 for(let j=0;j<8;j++){
  let a=j*pi/4;
  rod(polar(a,.28,2.52),polar(a,.53,2.9),.026,gold,.024,4);
  rod(polar(a,.163,.85),polar(a,.15,1.97),.014,wood,.014,4)
 }
 for(let j=0;j<3;j++)post(0,1.02+j*.053,0,.178,.019,lac);post(0,2.87,0,.493,.094,gold);
 post(0,2.975,0,.41,.12,coal);
 for(let j=0;j<8;j++){
 let a=j*tau/8;
 rod(polar(a,.28,2.58),polar(a,.58,3.38),.046,lac,.031,5)
 }
 post(0,3.23,0,.546,.058,lac,.547,9);post(0,3.29,0,.55,.038,gold,.55,9);
 fires.push([...point(0,3.012,0),K,rand(0,80)]);
 glow(0,3.66,0,6.6,.7,[1,.051,.004]);glow(0,3.74,0,2.4,1.02);
}
for(let i=0;i<60;i++){
 let a=i*tau/60;
 at(...polar(a,51.6,-9.1),a,1,brazier)
}
flush();
function house(q){
 let w=rand(3.4,5.4);
 box(0,1.86,0,w*2,3.72,5.52,wood);
 for(let j of [0,pi])at(0,0,0,j,1,()=>{
   for(let x=-w+.88;x<w-.55;x+=1.29){
    if(rand()<.68)box(x,1.86,2.78,.87,1.61,.12,tint(windowLit,rand(.24,1.51)))
   }
   box(0,1.91,2.88,2*w,.13,.11,lac)
 });
 eaves(w+.91,3.52,3.76,2.31,.73,q,false)
}
for(let i=0;i<24;i++){
 let a=i*tau/24;
 if(i>2&&i<22){
  if(i%3===0)at(...polar(a,38,-3.35),a,.66,()=>tower(2,7,0));
  else at(...polar(a,39.5,-3.35),a,.82,()=>house(0))
 }
}
flush();
function pine(h){
 post(0,0,0,h*.042,h,wood,.001,5);
 for(let i=0;i<6;i++){
  let y=h*(.19+i*.125),r=h*(.247-i*.029)*rand(.86,1.11),c=tint(leaf,rand(.66,1.84)),ang=rand(0,6.28);
  for(let j=0;j<8;j++){
   let a=ang+j*tau/8,b=a+tau/8;
   if(i<5){
    let l=r*(1+.21*cos(j*7+i*5));
    quad(polar(a,l,y),polar(a+.25,l*1.09,y+h*.042),[0,y+h*.184,0],null,tint(c,1.17));
    quad(polar(a+.25,l*1.09,y+h*.042),polar(a+.54,l*.77,y-h*.028),[0,y+h*.184,0],null,tint(c,.71))
   }
   quad(polar(a,r,y),polar((a+b)/2,r*.71,y+r*.28),[0,y+h*.33,0],null,c);
   quad(polar((a+b)/2,r*.71,y+r*.28),polar(b,r,y),[0,y+h*.33,0],null,c)
  }
 }
}
function blossomTree(){
 const bark=[.059,.021,.024,1];
 function cloud(x,y,z,h){
  for(let i=0;i<17;i++){
   let q=rand(0,tau),r=rand(.07,h),a=x+r*sin(q),b=y+rand(-.4,.51)*h,d=z+r*cos(q),s=rand(.21,.73)*h;
   for(let k=0;k<10;k++){
    let v=rand(0,tau),w=v+.83,col=tint([1.24,.195,.375,5],rand(.36,1.51));
    quad([a+cos(v)*s,b+rand(-.2,.23)*s,d+sin(v)*s],[a+cos(w)*s,b+rand(-.1,.32)*s,d+sin(w)*s],[a,b+s*rand(.42,.94),d],null,col)
   }
  }
 }
 function branch(p,ang,h,l,th,k){
  let a=add(p,polar(ang,l,h));rod(p,a,th,bark,th*.59,6);
  if(k>0){
   for(let j=0;j<(k==3?5:3);j++)branch(a,ang+rand(-1.57,1.57)+(k===3?j:0),h*rand(.41,.95),k===3?rand(1,2.62):l*rand(.5,.96),th*.52,k-1)
  }else cloud(...a,rand(.64,1.16))
 }
 branch([0,0,0],.65,2.45,.63,.52,3)
}
for(let p of [[25.75,-3.3,33,1.53],[-26,-3,35,1.25],[10,0,29.7,.91],[-13,0,29.5,1.04],[19,0,12,1.7],[-19,0,-6,1.53]]){
 at(p[0],p[1],p[2],0,p[3],blossomTree);flush()
}
for(let i=0;i<120;i++){
 let a=rand(.72,tau-.72);
 at(...polar(a,rand(41.9,45.1),-3.42),a,1,()=>pine(rand(3.3,10)))
}
flush();
// Basalt spurs, lower wards and outlying keeps.
function crag(r,h,lod=1,cl=darkStone){
 let n=lod?13:9;
 let levels=[[-1,1.64],[-.61,1.23],[-.26,1.08],[-.063,.94],[0,lod?.73:.33]];
 let bends=Array.from({length:n},()=>rand(.84,1.17));
 let rings=levels.map(([y,s],i)=>bends.map((k,j)=>polar(j*tau/n,r*k*s*rand(.945,1.06),(y+rand(-1,1)*(i===4?(lod?.002:.093):.052))*h)));
 for(let j=0;j<n;j++){
  let b=(j+1)%n,col=tint(cl,rand(.58,1.26));
  for(let i=0;i<4;i++){
   let p=rings[i],q=rings[i+1];
   quad(p[j],p[b],q[b],null,col);quad(q[b],q[j],p[j],null,tint(col,.79))
  }
  quad(rings[4][j],rings[4][b],[0,0,0],null,tint(leaf,1.13))
 }
}
at(0,-15,0,0,1,()=>crag(44,188,1));
for(let i=0;i<88;i++){
 let a=tau*i/88;
 at(...polar(a,rand(43,54),rand(-42,-18.86)),a,1,()=>crag(rand(5,13),rand(99,196)));
}
for(let i=0;i<12;i++){
 let a=.15+i*tau/12;
 if(i===0||i===5||i===8)continue;
 let h=rand(-35,-22),r=rand(66,74);
 at(...polar(a,r,h),a,1,()=>{
  crag(16,152);
  at(0,-4.44,0,0,1,()=>masonry(13,10.5,4.8,1.2,4));
  for(let x of [-8,0,8])for(let z of [-4.1,4.4]){
   at(x,.35,z,0,.71,()=>x===0&&z<0&&i%2? tower(3,7.65,0):house(0))
  }
  for(let j of [-1,1]){
   at(j*11,.3,9,0,.74,brazier);
   for(let k=0;k<6;k++)at(j*rand(11,14),-1,rand(-10,10),0,1,()=>pine(rand(4,10)))
  }
 });
 flush()
}
for(let i=0;i<7;i++){
 const a=tau*(i+.56)/7,r=rand(96,124),y=rand(-52,-25);
 at(...polar(a,r,y),a,1,()=>{
 crag(16,151);
 at(0,-3,0,0,1,()=>masonry(10.8,10.8,4.1,1,5));
 at(0,1,0,0,.86,()=>tower(i%2?3:2,8.4,1));
 for(let k=0;k<15;k++)at(...polar(k*.49,rand(11,15),-2),0,1,()=>pine(rand(5,13)));
 let L=r-53;
 for(let j=0;j<10;j++){
  let z=-(j+.5)*L/10,b=sin(pi*(j+.5)/10)*4;
  box(0,b,z,5,1.77,L/10+.06,lac);
  for(let s of [-1,1]){
   box(s*2.2,b+1.4,z,.4,1.53,L/10+.07,red);
   box(s*2.2,b+2.14,z,.45,.29,L/10+.2,lac);
   if(j%2){post(2.1*s,b+2.27,z,.275,.83,amber);glow(2.1*s,b+2.6,z,6.5,.72)}
   if(j%3===0)box(s*1.83,b-42,z,.93,84,1.03,wood)
  }
 }
 });
 flush()
}
for(let i=0;i<4;i++){
 const n=92;
 let peaks=[];
 for(let j=0;j<n;j++){
  let a=j*tau/n,rad=rand(186,260)+i*99;
  let h=rand(-68,12)+i*18+cos(a*7+i)*28;
  if(rand()<.14)h+=rand(14,73);
  peaks.push(polar(a,rad,h))
 }
 for(let j=0;j<n;j++){
  let a=peaks[j],b=peaks[(j+1)%n],A=[a[0]*.69,-185,a[2]*.69],B=[b[0]*.69,-185,b[2]*.69];
  quad(a,b,B,A,tint(darkStone,.47));
  at(...a,0,1,()=>crag(rand(18,48),276,0,tint(darkStone,.54)));
  if(i<2)for(let j=0;j<6;j++)at(...add(a,[rand(-12,12),-.22,rand(-10,10)]),0,1,()=>pine(rand(4,12)))
 }
 flush()
}
// Horizontal rock shelves at the head of the falls
const fixedSeed=seed;
for(let [a,r,h,w] of [[-.94,62,-19,8],[.947,65,-21,6],[1.28,57,-13,5],[.21,61,-17,10],[2.69,64,-20,10],[3.85,62,-14,11],[4.98,68,-23,10],[5.13,57,-18,4],[2.04,58,-17,5]]){
 at(...polar(a,r-w*.82,h-.6),a,1,()=>{
  crag(w*1.32,146);
  for(let j of [-1,1]){
   at(w*j,0,-1,0,1,()=>crag(w*.46,106));
   for(let k=0;k<4;k++)at(j*(w+rand(-1,1)),-.2,rand(-5,-2),0,1,()=>pine(rand(3,8)))
  }
 })
}
flush();
seed=fixedSeed;
console.log('Landscape triangles',triangles);
const depMaterial=new T.MeshBasicMaterial({side:T.DoubleSide});
scene.overrideMaterial=depMaterial;
R.setRenderTarget(shadow);R.clear();R.render(scene,lightCam);scene.overrideMaterial=null;
const fullscreen=`varying vec2 tc;void main(){tc=uv;gl_Position=vec4(position.xy,0.,1.);}`;
function screen(mat,s=new T.Scene()){let m=new T.Mesh(new T.PlaneGeometry(2,2),mat);m.frustumCulled=false;s.add(m);return s}
const skyMat=shader(fullscreen,`
varying vec2 tc;
void main(){
 vec3 rd=normalize(camRot*vec3((tc*2.-1.)*vec2(1.777778,1.)*tanF,-1.));
 vec3 mid=normalize(boltPos-cameraPosition);
 float bolt=sat(dot(mid,rd));
 vec2 p=rd.xz/(.24+max(-.096,rd.y))*.94+cameraPosition.xz*.001+tm*vec2(.018,.006);
 float k=fbm(p*2.32), q=fbm(p*4.+k*1.82+tm*.012);
 float clouds=smoothstep(.23,.76,.38*q+.62*k);
 float hi=fbm(p*13.+q*2.);
 float silver=pow(1.-clouds,.9)*(.72+.48*hi);
 vec3 col=vec3(.009,.022,.055)+vec3(.19,.45,.62)*(.06+pow(silver,2.2))*(.38+.42*pow(sat(dot(rd,normalize(vec3(-.3,.71,-.8)))),4.));
 col+=vec3(.218,.49,.96)*flash*(.11+silver*1.3)*(pow(bolt,24.)*3.+pow(bolt,5.)+.24);
 float haze=smoothstep(.27,-.12,rd.y);
 col=mix(col,skyTint(rd)*(.63+k*.84+q*.18),.83*haze);
 gl_FragColor=vec4(col,1.);
}`,{depthTest:false,depthWrite:false});
screen(skyMat,sky);
const alpha={transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true};
const plus={...alpha,blending:T.AdditiveBlending};
function inst(base,arr,fields,mat,order=0){
 let g=new T.InstancedBufferGeometry();
 g.index=base.index;for(let key in base.attributes)g.setAttribute(key,base.attributes[key]);
 let p=0;for(let [name,count] of fields){
  g.setAttribute(name,new T.InstancedBufferAttribute(new Float32Array(arr.flatMap(a=>a.slice(p,p+count))),count));p+=count
 }
 let m=new T.Mesh(g,mat);m.frustumCulled=false;m.renderOrder=order;scene.add(m);return m
}
const plane=new T.PlaneGeometry(1,1);
// Streamers attached to individual battlements
const flags=[];
for(let i=0;i<20;i++){
 let a=i*tau/20;
 if(a<.72||a>tau-.72)continue;
 let base=polar(a,46.27,-1.37);
 flags.push([...base,a]);
 at(...base,a,1,()=>{
   post(0,-1.21,0,.064,4.19,lac);post(0,2.96,0,.118,.32,gold,0);
   box(.64,2.82,.067,1.63,.072,.088,gold);
   rod([0,-.96,0],[0,-.96,-.78],.071,wood)
 })
}
flush();
const cloth=shader(`
attribute vec4 anchor;
varying vec2 tc;varying vec3 wp;
void main(){
 float h=1.-uv.y,a=anchor.w,s=sin(a),c=cos(a);
 float f=tm*5.34-6.4*h+2.8*uv.x+3.*a;
 float gust=(.42*sin(f)+.16*cos(f*2.-h*7.)+.038*sin(f*5.+h))*h;
 float x=uv.x*1.29+gust*.4;
 float z=.153+.22*h+gust*.83;
 wp=anchor.xyz+vec3(x*c+z*s,2.79-h*3.89+.21*gust,z*c-x*s);
 wp.x+=h*h*(.84+sin(f)*.25);
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
 tc=uv;
}`,`
varying vec2 tc;varying vec3 wp;
void main(){
 if(tc.y<.091*(1.-abs(tc.x*2.-1.))) discard;
 vec3 n=normalize(cross(dFdx(wp),dFdy(wp)));
 vec3 c=vec3(.56,.008,.014);
 if(abs(abs(tc.x-.5)-.441)<.011||abs(tc.y-.916)<.009)c=vec3(.92,.43,.076);
 c*=.25+abs(dot(n,sun))*.68+flash*.41+noise(tc*160.)*.13;
 gl_FragColor=vec4(mist(c,wp),1.);
}`,{side:T.DoubleSide});
inst(new T.PlaneGeometry(1,1,10,24),flags,[['anchor',4]],cloth);
let fseed=seed;
let splashes=[];
for(let i=0;i<4350;i++){
 let a=rand(1.29,3.64),r=rand(47.52,54.35);
 let p=i<1730?[rand(-24,24),-.36,rand(40.9,44.78)]:polar(a,r,-9.096);
 if(i<555)p=[rand(-20,20),.46,41.02];
 for(let j=0;j<3;j++)splashes.push([...p,i*.632,rand(),rand(),rand()])
}
seed=fseed;
const spray=shader(`
 attribute vec4 base;attribute vec3 rnd;
 varying float strength;
 void main(){
  float f=fract(base.w+tm*1.67);
  float h=1.-sq(2.*f-1.);
  float a=rnd.x*TAU;
  vec3 p=base.xyz+vec3(cos(a),0.,sin(a))*rnd.y*f*.31;
  p.y+=h*(.025+.113*rnd.z);
  p.x+=.071*f;
  if(base.y>.1){p.z+=.18*f;p.y-=f*f*.72;}
  vec4 view=viewMatrix*vec4(p,1.);
  strength=(1.-f)*smoothstep(21.,2.,-view.z);
  view.xy+=position.xy*vec2(.009,.027)*(.65+rnd.y);
  gl_Position=projectionMatrix*view;
 }`,`
 varying float strength;
 void main(){gl_FragColor=vec4(vec3(.51,.81,.98)*(.8+flash),strength);}
`,plus);
const droplets=inst(plane,splashes,[['base',4],['rnd',3]],spray,4);

const haloMat=shader(`
 attribute vec4 center;attribute vec3 col;
 varying vec2 coord;varying vec3 lum;
 void main(){
 vec4 p=viewMatrix*vec4(center.xyz,1.);
 float d=length(p.xyz);coord=position.xy*2.;
 lum=col*exp(-d*.0035);
 p.z+=min(center.w*.18,-p.z*.18);
 p.xy+=position.xy*center.w;
 gl_Position=projectionMatrix*p;
 }`,`
 varying vec2 coord;varying vec3 lum;
 void main(){float d=length(coord);float q=max(0.,1.-d);
 gl_FragColor=vec4(lum*(pow(q,3.)*.84+.16*q*q),1.);}
`,plus);
inst(plane,lamps,[['center',4],['col',3]],haloMat,3);
const flameMat=shader(`
 attribute vec4 root;attribute vec2 phase;
 varying float h,seed;varying vec3 world;
 void main(){
 h=position.y+.5;seed=phase.x+phase.y*15.;
 float f=tm*6.3+seed-tm*.5-h*4.,k=phase.y;
 float rad=k==0.?1.:.51;
 vec3 p=vec3(position.x*rad,0.,position.z*rad);
 p.y=h*(k==0.?1.97:1.42)*(.87+.13*sin(f*1.7));
 p.x+=(sin(seed)*k*.14+.26*sin(f*1.82)*h+.41*h*h);
 p.z+=cos(seed)*k*.14+.24*sin(f*2.19)*h-.16*h*h;
 p.xz+=.11*sin(p.y*6.+p.zx*6.-tm*8.);
 world=p*root.w+root.xyz;
 gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
 }`,`
 varying float h,seed;varying vec3 world;
 void main(){
 float f=fbm(vec2(world.x+world.z,h*2.-tm*2.)*3.+seed);
 float a=sat(1.05-h+f*.66-.34);
 vec3 col=mix(vec3(2.3,.008,.001),vec3(5.1,.21,.002),smoothstep(.25,.67,a));
 col+=vec3(6.,3.1,.37)*smoothstep(.66,1.,a);
 gl_FragColor=vec4(col,smoothstep(.02,.33,a));
 }`,alpha);
inst(new T.CylinderGeometry(.004,.42,1,9,9,true),fires.flatMap(p=>[0,1,2,3].map(k=>[...p,k])),[['root',4],['phase',2]],flameMat,2);
const falls=[];
for(let [a,r,h,w] of [[-.94,62,-19,8],[.947,65,-21,6],[1.28,57,-13,5],[.21,61,-17,10],[2.69,64,-20,10],[3.85,62,-14,11],[4.98,68,-23,10],[5.13,57,-18,4],[2.04,58,-17,5]]){
 for(let j=0;j<8;j++)falls.push([a+rand(-w,w)/r,r+rand(-1,1.2),h+rand(-.32,.28),rand(1.4,w*.55),rand(0,9)])
}
const fallMat=shader(`
 attribute vec4 root;attribute float off;
 varying vec2 tc;varying vec3 wp;varying float seed;
 void main(){
 float t=1.-uv.y,a=root.x;vec2 n=vec2(sin(a),cos(a));
 float u=uv.x-.5;
 vec2 xz=n*(root.y+sqrt(t)*13.+sin(uv.x*14.+t*5.+off)*.35)+vec2(n.y,-n.x)*u*root.w*(1.+t*3.);
 wp=vec3(xz.x,root.z-t*135.+.34*cos(off+uv.x*8.),xz.y);
 seed=off;tc=vec2(uv.x,sqrt(t+.001)*27.);
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
 }`,`
 varying vec2 tc;varying vec3 wp;varying float seed;
 void main(){
 float stream=fbm(vec2(tc.x*7.+seed,tc.y*.6-tm*2.19));
 float silk=noise(vec2(tc.x*64.,tc.y*1.46-tm*5.36));
 float alpha=smoothstep(.5,.23,abs(tc.x-.5))*(.41+stream)*smoothstep(25.,12.,tc.y);
 vec3 col=vec3(.43,.76,.92)*(.36+flash*.89)*(.48+stream+silk*.72);
 gl_FragColor=vec4(mist(col,wp),alpha*.77);
 }`,alpha);
inst(new T.PlaneGeometry(1,1,10,40),falls,[['root',4],['off',1]],fallMat,1);
// Arc discharge. Each branch is built from a spatially subdivided leader.
let bolts=[];
const boltMat=shader(`
attribute vec3 pt0,pt1;attribute vec4 info;
varying vec2 d;varying float br;
uniform float power,progress;
void main(){
 vec4 a=viewMatrix*vec4(pt0,1.),b=viewMatrix*vec4(pt1,1.);
 vec2 u=normalize(b.xy-a.xy+vec2(.0001));
 float w=info.x*min(1.,power*.64+.52);
 vec4 p=mix(a,b,uv.x);p.xy+=vec2(-u.y,u.x)*position.y*w*13.+u*position.x*w;
 d=vec2(position.y*13.,info.z);br=power*info.y*smoothstep(info.w-.085,info.w,progress);
 gl_Position=projectionMatrix*p;
}`,`
varying vec2 d;varying float br;
void main(){
 float x=abs(d.x);
 vec3 c=vec3(.077,.36,1.)*exp(-.65*x)*2.6+vec3(1.5,2.1,2.84)*exp(-4.*x*x)*3.1;
 gl_FragColor=vec4(c*br,1.);
}`,plus,{power:{value:0},progress:{value:0}});
function lightning(start,end,width,side){
 let el=[];
 function arc(a,b,w,lev,start,span){
  let points=[a,b],dist=Math.hypot(...sub(a,b));
  for(let i=0;i<(lev===0?7:lev===1?5:3);i++){
   let np=[];
   for(let j=0;j<points.length-1;j++){
    let p=points[j],q=points[j+1],s=dist*(.145/(points.length-1));
    np.push(p,add(mul(add(p,q),.5),[rand(-s,s),rand(-s*.52,s*.52),rand(-s,s)]))
   }
   points=[...np,b]
  }
  for(let i=1;i<points.length;i++){
   let f=i/(points.length-1);
   el.push([...points[i-1],...points[i],w*(1-f*.47),pow(.61,lev)*(1-f*.38),lev,start+f*span]);
   if((lev===0&&rand()<.107)||(lev===1&&rand()<.122)){
    let s=dist*rand(.07,.36);
    arc(points[i],add(points[i],[rand(-s,s)*1.28,-s*rand(.24,1.12),rand(-s,s)]),w*rand(.24,.53),lev+1,start+f*span,s/dist*span)
   }
  }
 }
 arc(start,end,width,0,0,.87);
 let mat=boltMat.clone();mat.uniforms.noiseTex=U.noiseTex;
 let b=inst(plane,el,[['pt0',3],['pt1',3],['info',4]],mat,1);bolts.push(b)
}
lightning([-134,127,-65],[-70,-18,-38],1.95);
lightning([81,123,-117],[60,-16,-45],.94);
lightning([27,181,120],[-90,-40,77],1.35);
lightning([113,165,124],[134,-38,45],1.68);
lightning([-41,104,26],[-6,57,0],.63);
// Rain is attached to a moving periodic volume, with world-space velocities.
const rainSeeds=Array.from({length:21700},()=>[rand(),rand(),rand(),rand()]);
const rainMat=shader(`
 attribute vec4 rnd;
 varying float alpha,edge;
 void main(){
 float L=rnd.w<.23?17.:rnd.w<.60?41.:101.;
 vec3 vel=vec3(8.8+rnd.x*2.,-26.-rnd.w*10.,-5.2);
 vec3 p=(rnd.xyz-.5)*L+tm*vel;
 p=cameraPosition+mod(p-cameraPosition+L*.5,L)-L*.5;
 vec4 c=viewMatrix*vec4(p,1.);
 vec3 v=mat3(viewMatrix)*vel;
 float d=max(.1,-c.z);
 vec2 u=normalize(v.xy-v.z*c.xy/c.z);
 float wid=.0057+d*.00054;
 c.xyz+=v*position.y*(.016+rnd.y*.029);
 c.xy+=vec2(-u.y,u.x)*position.x*wid;
 alpha=smoothstep(1.,2.9,d)*smoothstep(.56,.28,length(p-cameraPosition)/L)*(.166+rnd.z*.24)*(.6+flash*1.79);
 edge=position.y*2.;
 gl_Position=projectionMatrix*c;
 }`,`
 varying float alpha,edge;
 void main(){gl_FragColor=vec4(vec3(.48,.76,.94),alpha*(1.-.72*edge*edge));}
 `,plus);
inst(plane,rainSeeds,[['rnd',4]],rainMat,6);
const sparkMat=shader(`
 attribute vec4 base,rnd;
 varying vec3 col;
 void main(){
 float a=fract(rnd.x+tm*(.46+rnd.y*.55));
 vec3 p=base.xyz+base.w*vec3((rnd.y-.24)*a*3.+a*a*1.92,sqrt(a)*(1.72+rnd.z*3.67),-a*(rnd.w*3.-.52));
 p.x+=.32*sin(a*13.+rnd.w*14.);p.z+=.31*cos(a*18.+rnd.x*11.);
 vec4 c=viewMatrix*vec4(p,1.);
 c.xy+=position.xy*vec2(.018,.039)*base.w*(.97+rnd.z);
 c.xy+=mat2(viewMatrix[0].xy,viewMatrix[1].xy)*vec2(.082*a,.067)*position.y;
 col=vec3(6.,.16+rnd.y*.85,.057)*(1.-a)*smoothstep(90.,5.,-c.z);
 gl_Position=projectionMatrix*c;
 }`,`
 varying vec3 col;
 void main(){gl_FragColor=vec4(col,1.);}
 `,plus);
inst(plane,fires.flatMap(p=>Array.from({length:56},()=>[...p.slice(0,4),rand(),rand(),rand(),rand()])),[['base',4],['rnd',4]],sparkMat,4);
// Cupped, notched cherry petals tumble around their stems.
const petal=new T.BufferGeometry(),pp=[],uvs=[];
for(let i=0;i<12;i++){
 const corner=j=>{
 let a=j*tau/12,x=.47*sin(a)*(.78+.26*cos(a)),y=.54*cos(a)-(j%12===0?.16:0);
 pp.push(x,y,x*x*.73+y*y*.49);uvs.push(x+.5,y+.5)
 };
 pp.push(0,0,-.032);uvs.push(.5,.5);corner(i);corner(i+1)
}
petal.setAttribute('position',new T.Float32BufferAttribute(pp,3));petal.setAttribute('uv',new T.Float32BufferAttribute(uvs,2));
const petalMat=shader(`
 attribute vec4 rnd;varying vec3 col;varying vec2 coord;
 mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
 void main(){
 float l=rnd.w<.54?19.:51.;
 vec3 p=rnd.xyz*l+tm*vec3(4.5+3.*rnd.z,-1.32-rnd.w*.98,-2.83);
 p+=vec3(sin(tm*3.2+rnd.x*53.),sin(tm*2.5+rnd.z*77.)*1.22,sin(tm*3.+rnd.y*61.)*.75);
 p=mod(p-cameraPosition+.5*l,l)-.5*l;
 float d=length(p);
 float s=(.089+.175*rnd.x)*smoothstep(.5,.27,d/l)*smoothstep(.38,1.96,d);
 vec3 v=position;
 float angle=tm*(rnd.y*5.+3.1)+rnd.x*57.;
 v.xz=rot(angle)*v.xz;v.yz=rot(tm*3.6+rnd.z*64.)*v.yz;v.xy=rot(rnd.w*61.+tm*3.)*v.xy;
 vec3 q=cameraPosition+p+v*s;
 gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);
 col=mix(vec3(1.06,.057,.144),vec3(2.12,.71,.93),rnd.z)*(.37+.54*abs(sin(angle))+.59*flash);
 coord=uv;
 }`,`
 varying vec3 col;varying vec2 coord;
 void main(){gl_FragColor=vec4(col*(.51+coord.y*.63),1.);}
 `,{side:T.DoubleSide});
const blossoms=inst(petal,Array.from({length:3650},()=>[rand(),rand(),rand(),rand()]),[['rnd',4]],petalMat);
function cameraMove(t){
 let p,look,fov,roll;
 if(t<6){
  let q=t/6,s=smooth((q-.59)/.41),x=-24+q*43;
  p=[x,1.04+1.14*exp(-q*11)+.18*cos(q*8)+6.9*s,42.28+.57*cos(q*7)+1.97*s];
  look=add(p,[10-12*s,-.97+.88*sin(q*3.4)+6.8*s,-.57-8.55*s]);
  fov=57-5*q;roll=-.073*cos(q*7)+.021;
 }else if(t<12){
  let q=(t-6)/6,a=.58-q*.68;
  p=polar(a,131+q*23,-3+q*34);
  look=[0,12.6-q*9,0];fov=46+q*1.7;roll=-.037*cos(q*3.14)
 }else if(t<18){
  let q=(t-12)/6,a=1.27+2.22*q;
  let dive=1-smooth(q/.52),up=smooth((q-.72)/.28);
  p=polar(a,53.64+6.2*dive+8.6*up, -6.51+22*dive+18.6*up);
  look=polar(a+.36+.14*dive+.21*up,50.39-14*up,-5.41+3.76*dive+19*up);
  fov=61.5+3*sin(q*pi);roll=.235*cos(q*4.87)-.07
 }else{
  let q=(t-18)/6,s=q*(1.39-.39*q),a=3.31+.55*s;
  p=polar(a,146+141*s,46+s*107);
  look=[0,5-s*19,0];fov=46.8-q*5.1;roll=.044*(1-q)
 }
 camera.position.set(...p);camera.fov=fov;camera.updateProjectionMatrix();
 camera.lookAt(...look);camera.rotateZ(roll);camera.updateMatrixWorld();
 U.camRot.value.setFromMatrix4(camera.matrixWorld);U.tanF.value=Math.tan(fov*pi/360);
 U.farShot.value=t<6?0:t<12?.79:t<18?0:1;
 blossoms.geometry.instanceCount=t<6?3650:t<12?158:t<18?1573:69
}
const strikes=[
 [2.41,-1,.43],[5.51,-1,.46],[6.045,0,2.56],[6.258,0,1.27],[6.847,0,1.64],[7.38,0,.55],[8.92,1,1.77],[9.16,1,.91],[10.63,0,.76],[11.38,-1,.36],
 [12.48,-1,.54],[15.69,-1,.34],[17.48,4,.86],[18.06,2,1.73],[18.31,2,.87],[19.02,3,1.15],[20.84,3,1.43],[21.09,3,.98],[22.47,2,2.05],[22.79,3,1.06],[23.71,2,.74]
];
function storm(t){
 let flash=0,maxPower=0,pos=[-62,89,-49];
 for(let b of bolts)b.visible=false;
 for(let [time,n,amp] of strikes){
  let a=t-time;
  if(a<0||a>1.4)continue;
  let k=amp*(exp(-a*11)*.76+.24*exp(-a*3.2))*(.82+.18*cos(a*60));
  flash+=k;
  if(k>maxPower){
   maxPower=k;
   pos=[[-63,66,-40],[67,63,-68],[-85,78,67],[100,71,66],[0,86,0]][n]||[-50,70,5]
  }
  if(n>=0&&a<1.08){
   let b=bolts[n];b.visible=true;
   b.material.uniforms.power.value=amp*1.46*exp(-a*3.3)*(.85+.15*sin(a*58));
   b.material.uniforms.progress.value=a*14
  }
 }
 U.boltPos.value.set(...pos);U.flash.value=flash;U.tm.value=t;
}
function rt(w,h,samples=0){
 return new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,samples,depthBuffer:!!samples,depthTexture:samples?new T.DepthTexture(w,h,T.UnsignedIntType):null})
}
let color=rt(W,H,4),haze=rt(W/2,H/2),blurs=Array.from({length:5},(_,i)=>rt(W>>(i+1),H>>(i+1)));
const postlib=`
 varying vec2 tc;
 uniform sampler2D frame,zbuf;
 float depth(vec2 uv){float z=texture2D(zbuf,uv).r;return .16/(1.-z*(1.-.16/1300.));}
`;
let vol=screen(shader(fullscreen,postlib+`
void main(){
 vec3 ray=camRot*vec3((tc*2.-1.)*vec2(1.777778,1.)*tanF,-1.);
 float d=min(568.,depth(tc));
 float stepL=d/42.;
 vec3 p=cameraPosition+texture2D(noiseTex,gl_FragCoord.xy/256.).x*ray*stepL;
 float sum=0.;
 for(int i=0;i<42;i++){
 float val=smoothstep(-3.,-100.,p.y);
 float len=length(p.xz);
 float h=p.y+46.-17.*sin(len*.039);
 float e=exp(-h*h*.00064)*smoothstep(58.,128.,len);
 if(e+val>.01){
 vec2 xz=p.xz*.015+tm*vec2(.043,-.013)+p.y*vec2(.007,.005);
 float n=noise(xz)*.53+noise(xz*2.4+.13)*.28+noise(xz*5.1)*.14+noise(xz*12.4)*.05;
 sum+=stepL*(.0016*val+(.06*e+.036*val)*smoothstep(.44,.79,n));
 }
 p+=ray*stepL;
 }
 vec3 c=skyTint(normalize(ray))*(1.44+.53*min(sum,1.));
 gl_FragColor=vec4(c,1.-exp(-sum));
}`,{depthTest:false},{zbuf:{value:color.depthTexture}}));
let downMat=shader(fullscreen,`
varying vec2 tc;uniform sampler2D src;uniform vec2 pixel;uniform float first;
void main(){
 vec2 k=pixel*.83;
 vec3 c=texture2D(src,tc).rgb*4.;
 c+=texture2D(src,tc+k).rgb+texture2D(src,tc-k).rgb+texture2D(src,tc+vec2(k.x,-k.y)).rgb+texture2D(src,tc+vec2(-k.x,k.y)).rgb;
 c*=.125;
 if(first>.5)c=max(vec3(0),c-.26)*.92;
 gl_FragColor=vec4(c,1.);
}`,{depthTest:false},{src:{value:null},first:{value:0},pixel:{value:new T.Vector2()}});
const down=screen(downMat);
const grade=screen(shader(fullscreen,postlib+`
uniform mat4 previous;uniform sampler2D b0,b1,b2,b3,b4,fog;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
vec3 bloom(sampler2D m,vec2 u,float s){
 vec2 a=s*vec2(.00062,.001103);
 return (texture2D(m,u+a).rgb+texture2D(m,u-a).rgb+texture2D(m,u+vec2(a.x,-a.y)).rgb+texture2D(m,u+vec2(-a.x,a.y)).rgb)*.25;
}
void main(){
 vec2 v=tc-.5;vec2 u=tc;
 vec3 c=texture2D(frame,u).rgb;
 vec2 f=vec2(.00079,.0014);
 vec4 mist=.25*(texture2D(fog,u+f)+texture2D(fog,u-f)+texture2D(fog,u+vec2(f.x,-f.y))+texture2D(fog,u+vec2(-f.x,f.y)));
 float d=depth(u);
 vec3 loc=cameraPosition+camRot*vec3((tc*2.-1.)*vec2(1.777778,1.)*tanF,-1.)*d;
 vec4 prev=previous*vec4(loc,1.);
 vec2 motion=prev.xy/prev.w*.5+.5-u;
 float move=length(motion);
 if(move>.00083){
  motion*=min(1.,.011/move);
  vec3 total=c;float w=1.;
  for(int i=-4;i<=4;i++){
   vec2 sampleUV=u+motion*float(i)*.119;
   float weight=smoothstep(.36,.075,abs(depth(sampleUV)-d)/d);
   total+=texture2D(frame,sampleUV).rgb*weight;w+=weight;
  }
  c=total/w;
 }
 c=mix(c,mist.rgb,mist.a);
 float coc=clamp(3.8/max(.01,d)-.63,0.,5.);
 if(coc>.26){
 vec3 g=c;
 for(int i=0;i<9;i++){
 float a=float(i)*2.4;
 g+=texture2D(frame,u+vec2(cos(a)*.00052,sin(a)*.000926)*coc*sqrt((float(i)+1.)*.1)).rgb;
 }c=g*.1;
 }
 vec3 glow=bloom(b0,u,1.)*.09+bloom(b1,u,2.)*.16+bloom(b2,u,4.)*.22+bloom(b3,u,8.)*.25+bloom(b4,u,17.)*.32;
 c+=glow*.51;
 c*=1.-.87*dot(v,v);
 c=aces(max(vec3(0.),(c-.003)*vec3(1.10,1.014,1.05)*.78));
 c=pow(c,vec3(.503,.498,.48));
 float grain=texture2D(noiseTex,(gl_FragCoord.xy+floor(tm*60.)*vec2(71.,131.))/256.).x;
 c+=.017*(grain-.5);
 gl_FragColor=vec4(c,1.);
}`,{depthTest:false},{frame:{value:color.texture},zbuf:{value:color.depthTexture},fog:{value:haze.texture},...Object.fromEntries(blurs.map((b,i)=>['b'+i,{value:b.texture}]))}));
function draw(t){
 cameraMove(t%6>.01?t-.007:t);
 U.previous.value.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
 cameraMove(t);storm(t);
 droplets.visible=t<6||t>=12&&t<18;
 R.setRenderTarget(color);R.clear();R.render(sky,camera);R.render(scene,camera);
 R.setRenderTarget(haze);R.render(vol,camera);
 let src=color;
 for(let b of blurs){
 downMat.uniforms.src.value=src.texture;downMat.uniforms.pixel.value.set(1/src.width,1/src.height);
 downMat.uniforms.first.value=src===color?1:0;
 R.setRenderTarget(b);R.render(down,camera);src=b
 }
 R.setRenderTarget(null);R.render(grade,camera)
}
window.makeFilm=async list=>{
 let preview=list.length>0,bytes=new Uint8Array(W*H*4),pending=Promise.resolve();
 for(let i of preview?list:Array.from({length:1440},(_,i)=>i)){
  draw(i/60);
  let body;
  if(preview)body=await new Promise(r=>R.domElement.toBlob(r,'image/jpeg',.97));
  else{gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,bytes);body=bytes}
  await pending;
  pending=fetch('/'+i,{method:'POST',body}).then(r=>{if(!r.ok)throw Error('frame rejected')})
 }
 await pending
};
