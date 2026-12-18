import * as THREE from './three.module.js';

const PI=Math.PI, TAU=2*PI;
const {sin,cos,exp,min,max,pow}=Math;
const mix=(a,b,t)=>a+(b-a)*t;
function smooth(a,b,t){const f=min(1,max(0,(t-a)/(b-a)));return f*f*(3-2*f)}
const S=smooth;
// C1 trajectory with velocities in world units per second.
function curve(t,keys){
  for(let j=1;j<keys.length;j++){
    const [a,x,v=0]=keys[j-1],[b,y,w=0]=keys[j];
    if(t<=b){const f=max(0,(t-a)/(b-a));return mix(x,y,f*f*(3-2*f))+(b-a)*f*(1-f)*(v*(1-f)-w*f)}
  }
  return keys.at(-1)[1];
}
export function setup(W,H,ss) {
let s=813607;
function random(){s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}
const width=Math.round(W*ss),height=Math.round(H*ss);
const canvas=document.querySelector('canvas');
const renderer=new THREE.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:false});
renderer.setSize(W,H,false);
renderer.autoClear=false;
const gl=renderer.getContext();
renderer.debug.onShaderError=(g,prog,vert,frag)=>{
  const lines=sh=>g.getShaderSource(sh).split('\n').map((x,i)=>(i+1)+' '+x).join('\n');
  for(let sh of [vert,frag])if(!g.getShaderParameter(sh,g.COMPILE_STATUS))console.error(g.getShaderInfoLog(sh),lines(sh));
  throw Error(g.getProgramInfoLog(prog)||'GLSL error')
};
const camera=new THREE.PerspectiveCamera(42,16/9,.015,180);
const screenCam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
const V=THREE.Vector3;
const rt=(w,h,depth=false)=>new THREE.WebGLRenderTarget(Math.round(w),Math.round(h),{type:THREE.HalfFloatType,depthBuffer:depth,generateMipmaps:false});
const main=rt(width,height,true), behind=rt(width/2,height/2), skyTex=rt(width/3,height/3);
const U={};
function variable(name,value){U[name]={value}}
variable('T',0);variable('late',0);variable('timeGrow',0);variable('focal',0);
variable('res',new THREE.Vector2(width,height));variable('outRes',new THREE.Vector2(W,H));
variable('origin',new V());variable('aim',new V());variable('haze',0);
variable('flare',0);variable('flash',0);variable('iris',0);variable('cosmos',0);variable('pulse',0);
variable('refractTex',behind.texture);variable('skyMap',skyTex.texture);
variable('viewRay',new THREE.Matrix3());variable('lens',0);
const common=`
uniform float T,late,timeGrow,focal,haze,flare,flash,iris,cosmos,pulse,lens;
uniform vec2 res,outRes;
uniform vec3 origin,aim;
uniform mat3 viewRay;
uniform sampler2D refractTex,skyMap;
const float PI=3.14159265, TAU=6.28318531;
const vec3 honey=vec3(1.,.39,.055), gold=vec3(1.,.74,.39), ice=vec3(.25,.8,1.), pearl=vec3(.88,.965,1.), azur=vec3(.028,.36,1.), cyan=vec3(.01,.88,1.), violet=vec3(.38,.10,1.), cobalt=vec3(.024,.072,.64), rose=vec3(.96,.23,.49);
float sq(float x){return x*x;}
float sat(float x){return clamp(x,0.,1.);}
float bell(float x){return exp(-x*x);}
float S(float a,float b,float t){return smoothstep(0.,1.,(t-a)/(b-a));}
mat2 turn(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec3 polar(float r,float a,float z){return vec3(r*cos(a),r*sin(a),z);}
float hash(float n){return fract(sin(n*43.379+3.527)*43758.5453);}
float hash3(vec3 p){
 p=fract(p*.1031);
 p+=dot(p,p.yzx+33.33);
 return fract((p.x+p.y)*p.z);
}
float lattice(vec3 v){
 uvec3 p=uvec3(ivec3(v));
 uint x=(p.x*1597334677u)^(p.y*3812015801u)^(p.z*2798796415u);
 x=(x^(x>>16u))*2246822519u;
 x=(x^(x>>13u))*3266489917u;
 x=x^(x>>16u);
 return float(x)*(1./4294967296.);
}
float noise(vec3 x){
 vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 vec2 e=vec2(1,0);
 return mix(mix(mix(lattice(i),lattice(i+e.xyy),f.x),mix(lattice(i+e.yxy),lattice(i+e.xxy),f.x),f.y),
 mix(mix(lattice(i+e.yyx),lattice(i+e.xyx),f.x),mix(lattice(i+e.yxx),lattice(i+1.),f.x),f.y),f.z);
}
vec3 spectrum(float x){return .53+.47*cos(x*TAU+vec3(.0,-2.094,2.094));}
float hair(float d,float w){
 float a=fwidth(d)+.00001;
 return (1.-smoothstep(max(0.,w-.52*a),w+.52*a,abs(d)))*min(1.,1.8*w/a);
}
`;
const makeScene=()=>{const scene=new THREE.Scene();scene.matrixAutoUpdate=false;return scene};
const space=makeScene(), web=makeScene(), petals=makeScene(), nectar=makeScene(), sparks=makeScene(), swarm=makeScene(), lace=makeScene(), glitter=makeScene();
function material(vs,fs,opts={}){return new THREE.ShaderMaterial({uniforms:U,vertexShader:common.split("float hair")[0]+vs,fragmentShader:common+fs,toneMapped:false,...opts})}
const add={transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,forceSinglePass:true};
const glass={transparent:true,depthWrite:false,side:THREE.DoubleSide,forceSinglePass:true};
function put(scene,g,mat,points=false){
 const o=points?new THREE.Points(g,mat):new THREE.Mesh(g,mat);o.frustumCulled=false;o.matrixAutoUpdate=false;scene.add(o);return o
}
function data(n,fn){const d=new Float32Array(n*4);for(let i=0;i<n;i++)d.set(fn(i),4*i);return d}
function grid(n,m,inst){
 const geo=inst?new THREE.InstancedBufferGeometry():new THREE.BufferGeometry();
 let vs=[],ii=[];
 for(let j=0;j<=m;j++)for(let i=0;i<=n;i++){
  vs.push(i/n,j/m,0);
  if(i<n&&j<m){let k=i+j*(n+1);ii.push(k,k+1,k+n+1,k+1,k+n+2,k+n+1)}
 }
 geo.setIndex(ii);geo.setAttribute('position',new THREE.Float32BufferAttribute(vs,3));
 if(inst){geo.setAttribute('seed',new THREE.InstancedBufferAttribute(inst,4));geo.instanceCount=inst.length/4}
 return geo;
}
function cloud(scene,n,vs,fs,opts=add,fn=()=>[random(),random(),random(),random()]){
 const g=new THREE.BufferGeometry();
 g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(3*n),3));
 g.setAttribute('seed',new THREE.BufferAttribute(data(n,fn),4));
 return put(scene,g,material('attribute vec4 seed;\n'+vs,fs,opts),true);
}
const fullVS=`varying vec2 st;
void main(){st=position.xy;gl_Position=vec4(st*2.-1.,0.,1.);}`;
function pass(code,uniforms={}){
 const scene=makeScene();const mat=material(fullVS,'varying vec2 st;\n'+code,{depthTest:false,depthWrite:false,uniforms:{...U,...uniforms}});
 put(scene,grid(1,1),mat);return scene;
}
const downSrc={value:null},px={value:new THREE.Vector2()},direction={value:new THREE.Vector2()};
const copy=pass(`uniform sampler2D src;void main(){gl_FragColor=texture2D(src,st);}`,{src:downSrc});
const sky=pass(`
float fbm(vec3 p){
 float f=0.,g=.52;
 for(int i=0;i<7;i++){
  f+=g*noise(p);g*=.504;p=p*2.055+vec3(16.1,.84,3.);
  p.xy=turn(.92)*p.xy;p.xz=turn(.41)*p.xz;
 }
 return f;
}
void main(){
 vec2 uv=st*2.-1.;
 vec3 dir=normalize(viewRay*vec3(uv*vec2(1.7777778,1.)*lens,-1.));
 vec3 p=dir*3.3+vec3(7.73,11.6,-.018*T);
 float n=fbm(p), w=fbm(p*1.62+1.4*n);
 float l=dir.y-.32*dir.x+.14*sin(dir.x*6.+T*.05)+(n-.46)*.78;
 float band=bell((l-.16)*6.)+.65*bell((l+.35)*8.);
 float gas=fbm(p*3.7+vec3(0.,2.5*w,1.2*n));
 float fog=pow(sat(1.1*w+.43*gas-.26),3.);
 vec3 c=vec3(.0008,.0013,.007)+vec3(.005,.009,.042)*n;
 c+=fog*(.34+1.7*band)*mix(vec3(.13,.029,.34),vec3(.008,.175,.51),S(.25,.62,n));
 c+=vec3(.15,.22,.36)*sq(sat(gas*1.9-.61))*sq(band)*fog;
 c*=cosmos;
 c+=vec3(.003,.01,.042)*haze;
 gl_FragColor=vec4(c,1.);
}`);
const backdrop=pass(`void main(){gl_FragColor=texture2D(skyMap,st);}`);
const shrink=pass(`uniform sampler2D src;uniform vec2 px;
void main(){
 vec2 d=px*.67;
 vec3 v=texture2D(src,st+d).rgb+texture2D(src,st-d).rgb+texture2D(src,st+vec2(-d.x,d.y)).rgb+texture2D(src,st+vec2(d.x,-d.y)).rgb;
 gl_FragColor=vec4(min(.25*v,vec3(14.)),1.);
}`,{src:downSrc,px});
const blur=pass(`uniform sampler2D src;uniform vec2 axis;
void main(){
 vec3 v=texture2D(src,st).rgb*.227027;
 v+=(texture2D(src,st+axis*1.384615).rgb+texture2D(src,st-axis*1.384615).rgb)*.316216;
 v+=(texture2D(src,st+axis*3.230769).rgb+texture2D(src,st-axis*3.230769).rgb)*.07027;
 gl_FragColor=vec4(v,1.);
}`,{src:downSrc,axis:direction});
const levels=[],samplers={film:{value:main.texture}};
for(let i=0;i<6;i++){
 let a=rt(width/(2<<i),height/(2<<i)),b=rt(width/(2<<i),height/(2<<i));
 levels.push([a,b]);samplers['glow'+i]={value:a.texture};
}
const streak=rt(width/8,height/6);
samplers.streak={value:streak.texture};
const finish=pass(`
uniform sampler2D film,glow0,glow1,glow2,glow3,glow4,glow5,streak;
vec3 base(vec2 p){
 vec2 v=(p-.5)*vec2(1.7778,1.);
 vec2 fringe=(p-.5)*(.00035+.0013*dot(v,v));
 vec3 c=texture2D(film,p).rgb;
 c.r=mix(c.r,texture2D(film,p+fringe).r,.65);
 c.b=mix(c.b,texture2D(film,p-fringe).b,.65);
 return c;
}
vec3 grade(vec3 v){
 v=max(v,vec3(0.));
 vec3 x=(v*(2.51*v+.03))/(v*(2.43*v+.59)+.14);
 return pow(clamp(x,0.,1.),vec3(.463));
}
void main(){
 vec2 p=vec2(st.x,1.-st.y);
 vec2 uv=(p-.5)*vec2(1.7777778,1.);
 vec2 d=.30/outRes;
 vec3 rgb=(base(p+d)+base(p-d)+base(p+vec2(d.x,-d.y))+base(p+vec2(-d.x,d.y)))*.25;
 vec3 b=.14*texture2D(glow0,p).rgb+.13*texture2D(glow1,p).rgb+.135*texture2D(glow2,p).rgb+.14*texture2D(glow3,p).rgb+.17*texture2D(glow4,p).rgb+.23*texture2D(glow5,p).rgb;
 vec3 ray=texture2D(streak,p).rgb;
 rgb+=b*vec3(.29,.33,.395)+.016*ray*vec3(.4,.78,1.3);
 vec2 q=(p-aim.xy)*vec2(1.7777778,1.);
 float r=length(q),a=atan(q.y,q.x);
 vec3 light=mix(gold,ice,.16+.5*late);
 float z=flare;
 float scale=.7+.32*min(z,4.);
 float h=r/scale;
 float core=.000024/(h*h+.000002)+.65*bell(h*48.)+.095*exp(-h*9.);
 float beam=bell(q.y*580./scale)*exp(-abs(q.x)*6.)*.38+bell(q.y*145.)*exp(-abs(q.x)*4.)*.081;
 beam+=.09*bell(sin(a*3.-.35*T)*h*385.)*exp(-h*18.);
 float spokes=pow(.5+.5*cos(19.*a+1.5*sin(32.*a)-T*.8),6.);
 core+=.055*spokes*exp(-h*13.);
 rgb+=z*(light*core+beam*vec3(.36,.64,1.));
 rgb+=flash*(mix(vec3(.08,.29,.84),vec3(1.,.94,.79),bell(r*2.15))+.15*spokes);
 rgb*=1.-.56*smoothstep(.16,1.12,length(uv));
 vec3 result=grade(rgb*mix(.86,.49,S(1.42,1.95,T)));
 float gray=dot(result,vec3(.24,.66,.1));
 result=clamp(mix(vec3(gray),result,1.145),0.,1.);
 result=result*result*(.36-.24*result)+.88*result;
 result+=(hash3(vec3(gl_FragCoord.xy,fract(T*.784)))-.5)*.010;
 gl_FragColor=vec4(result,1.);
}`,samplers);
function draw(scene,target=main,cam=camera){renderer.setRenderTarget(target);renderer.render(scene,cam)}
function screen(scene,target){draw(scene,target,screenCam)}
function saveBack(){downSrc.value=main.texture;screen(copy,behind)}
function post(){
 let last=accum;
 for(const [a,b] of levels){
   downSrc.value=last.texture;px.value.set(1/last.width,1/last.height);screen(shrink,a);
   downSrc.value=a.texture;direction.value.set(1/a.width,0);screen(blur,b);
   downSrc.value=b.texture;direction.value.set(0,1/b.height);screen(blur,a);
   last=a;
 }
 downSrc.value=levels[2][0].texture;direction.value.set(.036,0);screen(blur,streak);
 screen(finish,null);
}


// Depth-sensitive emissive microcrystals. The central spike and diffraction
// rays share the same point spread function at every focus distance.
const pointVS=`
varying vec3 tint;
varying vec2 shape;
void spark(vec3 world,vec3 color,float size,float star,float defocus){
 vec4 v=viewMatrix*vec4(world,1.);
 float z=-v.z;
 gl_Position=projectionMatrix*v;
 float px=size*res.y*.5/(lens*max(.01,z));
 float coc=min(145.,defocus*abs(1.-focal/max(z,.01))*res.y*.015);
 float ds=max(res.y/720.,px+coc);
 float f=px/ds;
 shape=vec2(star*sat(f),coc/ds);
 tint=color*min(1.,f*f*1.5)*S(.025,.15,z);
 gl_PointSize=min(228.,ds*(1.+3.*shape.x));
 if(z<=.02||max(tint.x,max(tint.y,tint.z))<.0006)gl_Position=vec4(2.,2.,2.,1.);
}
`;
const pointFS=`
varying vec3 tint;
varying vec2 shape;
void main(){
 vec2 p=(gl_PointCoord-.5)*2.*(1.+3.*shape.x);
 float d=dot(p,p);
 float core=exp(-6.*d)+.13*exp(-2.2*d);
 core=mix(core,(.24+.26*sq(d))*(1.-smoothstep(.68,1.,d)),shape.y);
 if(shape.x>.005){
  vec2 a=abs(p);
  core+=shape.x*(exp(-a.x*16.-a.y*1.12)+exp(-a.y*19.-a.x*.88));
 }
 gl_FragColor=vec4(tint*core,1.);
}
`;
cloud(space,34000,pointVS+`
void main(){
 vec3 dir=normalize(vec3((seed.xy-.5)*3.6,-1.));
 vec3 world=cameraPosition+dir*(60.+seed.z*35.);
 float big=pow(seed.w,32.);
 float tw=.7+.3*sin(T*(1.+3.*seed.x)+61.*seed.z);
 vec3 c=mix(mix(ice,vec3(.5,.53,1.),seed.y),gold,S(.78,.98,seed.z));
 spark(world,c*cosmos*(.45+3.5*big)*tw,(.080+big*.21)*(1.+.32*seed.w),pow(big,6.),0.);
}`,pointFS);
// Parallax dust and out of focus snow in the near field.
cloud(glitter,10400,pointVS+`
void main(){
 float a=TAU*seed.x+.033*T*(1.+seed.z);
 float r=1.85+18.*seed.y;
 vec3 world=polar(r,a,seed.z*34.-12.+.6*sin(9.*seed.y+.5*T))+origin;
 vec3 c=mix(ice,honey,step(.64,seed.w))*(.22+1.1*pow(seed.w,6.))*(.7+.3*sin(T*1.88+seed.y*54.));
 spark(world,c*S(1.45,3.8,T)*(.20+.8*late),.008+.037*pow(seed.w,8.),.15*seed.w,.64);
}`,pointFS);
const implosion=makeScene();
cloud(implosion,12400,pointVS+`
void main(){
 float age=T-1.42;
 float u=seed.y,s=seed.w,a=seed.x*TAU;
 float r=(.08+pow(u,2.4)*5.)*pow(max(0.,(1.39-T)*.88),1.38);
 a+=1.2*T+u*2.-log(r+.015)*.71;
 vec3 p=polar(r,a,r*(seed.z-.5)*1.3);
 if(u<.65){
  r=(.22+.14*floor(u*5.)+seed.z*.014)*(.6+.42*sin(T*2.7))*S(1.39,.86,T);
  a=seed.x*TAU+T*1.4;
  p=polar(r,a,0.);
  p.yz=turn(.5+floor(u*5.)*1.18+.52*T)*p.yz;
  p.xy=turn(.64*T)*p.xy;
 }
 float size=(.002+.023*pow(s,11.))*S(1.378,1.1,T);
 float power=(.21+pow(s,6.)*3.)*S(0.,.53,T);
 if(age>=0.){
  r=(1.-exp(-age*(1.+s)))*(1.+u*12.)+age*(1.+u);
  a=seed.x*TAU+.37*age+u*.64;
  float z=seed.z*2.-1.;
  p=polar(r*sqrt(1.-z*z),a,r*z);
  power=(.18+1.9*s)*S(3.25,.0,age)*S(.0,.045,age);
  size=(.008+.049*pow(s,9.))*(1.+.85*exp(-age*3.));
 }
 spark(p,mix(ice,gold,step(.35,seed.z))*power,size,pow(s,21.),.09);
}`,pointFS);
cloud(implosion,8000,pointVS+`
void main(){
 float t=T-1.42;
 float a=seed.x*TAU;
 float r=(.84+.20*floor(seed.z*2.))*(8.*t+1.8*sqrt(max(t,0.)))+.42*seed.w*seed.w;
 vec3 p=polar(r,a,.34*seed.y);
 p.yz=turn(.19+.5*floor(seed.z*2.))*p.yz;
 spark(p,ice*S(1.85,.08,t)*S(0.,.12,t)*(.55+seed.y),.009+.026*seed.z,0.,0.);
}`,pointFS);

// Swept crystal laminae. The parameter across the blade also controls
// its rolled lips, changing thickness and the optical ribs.
const flower=`
float opening(float k){
 return mix(S(1.43+.105*k,3.96+.185*k,T),1.,late);
}
float dissolve(float u,float v,float k,float a){
 return late*S(11.85,12.15,T)*(T-12.12-.23*k-.38*sin(a*4.+k)-1.48*(1.-u)-.32*abs(v));
}
vec3 blade(float u,float v,vec4 id){
 float k=id.y,phase=id.w*TAU;
 float g=opening(k);
 float a=id.x+.148*T+.34*sin(T*.65)+.23*sin(T*.54+k*.85)+.19*k+(1.-g)*1.1;
 float swell=1.+.027*sin(T*3.14-.4*k+u*1.4);
 float L=id.z*swell*(.18+.82*g);
 float width=(.224+.021*k)*L*pow(max(.0,sin(PI*pow(u,1.28))),.72)*(.45+.55*g);
 float stem=.36+.053*(4.-k);
 float fold=(1.-g)*1.17;
 float span=L*u;
 float x=stem+span*cos(fold);
 float y=v*width;
 float z=-.48+.28*k+span*sin(fold)+L*((.22+.045*k)*sin(u*2.89)+(.18+.103*k)*u*u-.11*sin(5.*u));
 z+=L*sq(u)*(.16*sin(.98*T+phase)+.06*cos(3.8*T+phase+k));
 z+=width*(.39*v*v+.11*abs(v)-.11+.25*v*sin(5.8*u+phase+T));
 z+=L*.025*u*pow(abs(v),3.)*sin(18.*u+phase+2.*T);
 a+=.41*u-.114*sin(4.*u)+.06*sin(T*.93+phase)*u;
 float peel=max(0.,dissolve(u,v,k,id.x));
 vec3 p=vec3(x,y,z);
 p.xy=turn(a+.13*peel)*p.xy;
 p.z+=peel*1.5;
 return p*mix((.06+.94*pow(g,.64))*S(1.42,1.68,T),.72,late)+origin;
}
`;
const petalData=[];
[13,13,10,8,7].forEach((n,k)=>{
 for(let i=0;i<n;i++)petalData.push([TAU*(i+.5*(k%2))/n,k,[5.35,4.64,3.85,2.95,2.05][k]*(.954+.09*random()),random()]);
});
const petalInstances=data(petalData.length,i=>petalData[i]);
const glassVS=flower+`
attribute vec4 seed;
varying vec3 wp;
varying vec4 params;
varying vec2 coord;
void main(){
 float u=position.x,v=position.y*2.-1.;
 wp=blade(u,v,seed);
 params=seed;
 coord=vec2(u,v);
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`;
const glassFS=flower+`
varying vec3 wp;
varying vec4 params;
varying vec2 coord;
void main(){
 float u=coord.x,v=coord.y,k=params.y;
 float peel=dissolve(u,v,k,params.x);
 float n=noise(vec3(u*19.,v*4.,params.w*13.));
 if(late>.5&&peel+.32*(n-.5)>.0)discard;
 vec3 V=normalize(cameraPosition-wp);
 vec3 N=normalize(cross(dFdx(wp),dFdy(wp)));
 if(dot(N,V)<0.)N=-N;
 vec3 across=normalize(cross(N,normalize(wp-origin+vec3(0.,0.,.1))));
 float striae=12.*v+sin(u*3.6)*v*3.+sin(4.*u);
 float s1=sin(striae*TAU),s2=sin(striae*2.67);
 N=normalize(N+across*(.026*s1+.063*s2+.032*sign(v)));
 float nv=abs(dot(N,V));
 float edge=pow(1.-nv,3.);
 vec3 R=reflect(-V,N);
 float band=R.x*.61+R.z*.72+.13*sin(6.*R.y+.65*T)+.12*sin(4.*u+T)+.13;
 float spec=bell((band-.62)*10.)*.74+bell((band-.66)*42.)*.56+bell((R.y+.38)*16.)*.26+bell((band+.46)*14.)*.45;
 vec3 L=normalize(origin+vec3(0.,0.,2.8)-wp);
 float back=pow(sat(dot(reflect(-L,N),V)),24.);
 vec3 chroma=spectrum(.44+.42*nv+.24*R.x+.18*R.z+.14*sin(5.*u+T));
 vec3 base=mix(cobalt,vec3(.022,.48,.84),sat(.5+.44*sin(k*2.+4.2*u+params.x)+.37*v));
 base=mix(base,violet,.33*sq(sin(5.*u+4.*k+v)));
 vec3 shade=base*(.042+.28*abs(dot(N,L))+.014*s1+.015*s2);
 shade+=chroma*(.005+.14*edge+.012*n);
 shade+=spec*(ice*.66+.4*chroma)*(.25+.85*edge);
 shade+=edge*(ice*.29+.34*chroma);
 shade+=back*gold*.86;
 shade*=.19+.95*S(.0,.80,u);
 float rim=1.-abs(v);
 float vein=hair(v,.007)+.62*hair(rim-.064,.006)+.6*hair(rim-.101,.0024);
 float rib=abs(fract(striae*.37)-.5);
 float spine=hair(rib,.014)*.18+hair(rib,.047)*.08;
 vec3 tip=mix(ice,gold,.5+.48*cos(k+params.x*3.+u*7.+T));
 float cut=hair(rim,.011)+hair(1.-u,.0045);
 shade+=tip*(.91*vein+.70*spine+2.97*cut+.19*exp(-rim*18.))*(.23+.93*sqrt(u));
 shade+=gold*pow(sat(sin(21.*u-3.*T+k+v*5.)),24.)*(cut+spine+.08)*1.45;
 vec2 sp=gl_FragCoord.xy/res;
 vec2 offset=(mat3(viewMatrix)*N).xy*(.014+.027*nv)*(.32+.68*sin(3.14*u));
 vec3 tx;
 tx.r=texture2D(refractTex,sp+offset*1.13).r;
 tx.g=texture2D(refractTex,sp+offset).g;
 tx.b=texture2D(refractTex,sp+offset*.86).b;
 shade+=tx*(.19+.18*nv)*(.25+.75*base);
 shade+=vec3(.018,.16,.38)*bell((u-.4)*6.)*(1.-abs(v));
 shade+=mix(honey,ice,n)*2.05*S(-.114,.01,peel+.32*(n-.5))*late;
 float opacity=clamp(.66+spec*.22+.5*edge+.65*cut+.38*vein+.14*sin(u*PI),.0,1.);
 gl_FragColor=vec4(shade,opacity*S(.003,.31,opening(k))*mix(S(9.1,7.3,T),1.,late));
}`;
put(petals,grid(112,48,petalInstances),material(glassVS,glassFS,glass));
const dewVS=flower+pointVS+`
void main(){
 float u=seed.x;
 float v=seed.y;
 float k=seed.z;
 vec4 id=vec4(phase.x,k,phase.y,phase.z);
 vec3 p=blade(u,v,id);
 float b=pow(seed.w,7.);
 float d=dissolve(u,v,k,id.x);
 float life=mix(S(9.1,7.3,T),1.,late)*(1.-S(.18,1.8,d))*S(.1,.69,opening(k));
 if(d>0.){p.xy=turn(d*.47)*p.xy*(1.+.31*d);p.z+=(.79+2.*phase.w)*d;}
 float sh=pow(sat(.5+.5*sin(u*42.-T*(3.+3.*seed.w)+phase.x*15.)),12.);
 spark(p,mix(ice,gold,step(.4,phase.w))*(.12+.42*seed.w+1.6*sh)*life,.009+.042*b+sh*b*.061,b*sh,.13);
}`;
const dewN=20600, selections=Array.from({length:dewN},()=>petalData[Math.floor(random()*petalData.length)]);
const dew=cloud(sparks,dewN,'attribute vec4 phase;\n'+dewVS,pointFS,add,i=>[Math.sqrt(random()),(random()<.46?1:random())*(random()<.5?-1:1),selections[i][1],random()]);
dew.geometry.setAttribute('phase',new THREE.BufferAttribute(data(dewN,i=>[selections[i][0],selections[i][2],selections[i][3],random()]),4));


// Tubular paths are expanded in the camera plane with energy compensation
// for subpixel wires. Their control curves live in world space.
function strands(scene,segments,instances,func){
 const vs=`attribute vec4 seed;
 varying vec3 dye;
 varying float side;
 `+func+`
 void main(){
  float u=position.x;
  side=position.y*2.-1.;
  float w,tmp;vec3 color,c;
  vec3 pp=path3(u+.00012,seed,tmp,c);
  vec3 p=path3(u,seed,w,color);
  vec4 mv=viewMatrix*vec4(p,1.);
  vec3 delta=mat3(viewMatrix)*(pp-p);
  vec2 dir=normalize(delta.xy+mv.xy*delta.z/max(.001,-mv.z)+vec2(1.e-10));
  float pw=max(.0000001,-mv.z)*2.*lens/res.y;
  float wd=max(w,pw*.94);
  mv.xy+=side*wd*vec2(-dir.y,dir.x);
  dye=color*min(1.,w/wd)*S(.02,.34,-mv.z);
  gl_Position=projectionMatrix*mv;
 }`;
 return put(scene,grid(segments,1,instances),material(vs,`
 varying vec3 dye;varying float side;
 void main(){gl_FragColor=vec4(dye*(1.-side*side),1.);}
 `,add));
}
const net=`
vec3 netPos(float u,vec4 id){
 float a=id.x,k=id.y,r=id.z;
 float g=S(1.4,3.62,T);
 float ang=a+.131*T+.19*sin(T*.49);
 float span=.52+.5*k;
 vec3 p=polar(r*(.14+.86*sin(u*PI)),ang+span*(u-.5),-.93+(.69+.34*k)*sin(T*1.2+a*6.+u*TAU)+.88*sin(PI*u*2.));
 p.z+=.51*sin(a*3.+T);
 return p*g;
}`;
strands(web,140,data(108,i=>[(i%18)*TAU/18,Math.floor(i/18)*.21,6.9-.24*Math.floor(i/18),0]),net+`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 c=mix(azur,gold,S(.53,1.,id.y))*(.33+.6*sq(sin(u*PI)))*S(1.43,2.45,T);
 w=.0031*S(9.72,7.64,T);
 return netPos(u,id);
}`);
cloud(web,25000,net+pointVS+`
void main(){
 vec4 id=vec4(floor(seed.y*18.)*TAU/18.,floor(seed.z*6.)*.21,6.9-.24*floor(seed.z*6.),0.);
 vec3 p=netPos(fract(seed.x+T*.083),id);
 spark(p,mix(ice,gold,id.y)*(.23+.89*seed.w)*S(1.45,2.85,T)*S(9.72,7.64,T),.012+.046*pow(seed.w,6.),pow(seed.w,8.),.05);
}`,pointFS);
// Lattice links between sampled nodes.
strands(web,1,data(2304,i=>[i%18,Math.floor(i/18)%32,Math.floor(i/(18*32)),random()]),net+`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 float a=id.x*TAU/18.,f=id.z;
 float t=id.y/32.;
 vec3 p=netPos(t,vec4(a,.21*f,6.9-.24*f,0.));
 vec3 q=netPos(t+.035,vec4(a+TAU/18.,.21*f+.21,6.66-.24*f,0.));
 c=mix(ice,azur,id.w)*.55*S(1.56,2.73,T);
 w=.0015*S(9.72,7.64,T);
 return mix(p,q,u);
}`);

// A logarithmic inflorescence turns smoothly into a hollow helical throat.
const core=`
float bloomSize(){return S(1.42,2.97,T);}
float orbitA(float u,float i){
 float phase=-.36*T-.76*max(0.,T-5.15)*S(5.15,6.9,T);
 return TAU*i/8.+phase+1.6971*u-.71*max(0.,u-3.)+.14*sin(2.7*u+T);
}
float sizeAt(float u){return .392+1.82*exp(-.59*u);}
vec3 orbit(float u,float i,float lane,float r){
 float a=orbitA(u,i);
 float b=sin(2.1*u+i*.7854+T*1.5);
 float R=sizeAt(u)*(.96+.072*b);
 float Z=.39+1.55*(1.-exp(-1.31*u))-.13*u-.49*max(0.,u-2.3)+.12*b*exp(-.6*u);
 float hel=5.9*u+lane+1.5*T;
 R+=r*sizeAt(u)*cos(hel);
 Z+=r*sizeAt(u)*sin(hel);
 a+=.34*r*cos(hel);
 return polar(R,a,Z)*bloomSize();
}
vec3 hue(float arm,float t){
 float f=mod(arm,4.);
 if(f<.5)return mix(gold,honey,.5);
 if(f<1.5)return mix(ice,cyan,.73);
 if(f<2.5)return mix(violet,azur,.55+.38*sin(t));
 return mix(azur,ice,.55);
}
float gate(float u){return S(.0,.23,u)*S(15.74,14.3,u)*S(1.55,2.52,T)*mix(S(5.1,2.45,u),1.,S(5.83,7.26,T));}
`;
strands(web,1024,data(8*13,i=>[i%8,(i%13)*TAU/13,(i%13)*.014,random()]),core+`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 float t=u*15.75;
 float r=sizeAt(t);
 w=r*(.0014+.0015*id.w);
 c=gate(t)*mix(hue(id.x,t),pearl,.15)*(.39+.85*sq(cos(t*2.1+T+id.w)));
 return orbit(t,id.x,id.y,id.z);
}`);
cloud(web,97000,core+pointVS+`
void main(){
 float t=mod(15.74*seed.x+T*.36,15.74);
 float i=floor(seed.y*8.);
 float a=seed.z*TAU;
 float f=seed.w;
 vec3 p=orbit(t,i,a,(.085+.17*f)*(.84+.28*sin(t*7.)));
 float d=fract(127.*seed.z);
 spark(p,mix(hue(i,t),pearl,.45)*gate(t)*(.21+.63*d),sizeAt(t)*(.004+.027*pow(d,6.)),.46*pow(d,8.),.28);
}`,pointFS);
const beadVS=core+`
attribute vec4 seed;
varying vec3 wp,nm;
varying vec4 gem;
varying float alive;
void main(){
 float u=mod(seed.x+T*.318,15.74), i=seed.y;
 float sub=seed.z;
 float wave=.5+.5*cos(u*4.1+i*2.4+seed.z+T*.56);
 float k=sub<.1?1.:.24;
 float r=sizeAt(u)*k*(.048+.074*wave*wave)*gate(u);
 vec3 C=orbit(u,i,sub,sub<.1?0.:.13);
 vec3 tint=hue(i,u);
 wp=C+position*r;
 nm=normal;
 gem=vec4(mix(tint,pearl,sub<.1?.08:.32),r);
 vec4 mv=viewMatrix*vec4(wp,1.);
 alive=min(1.,r*res.y*.75/max(.01,-mv.z));
 
 gl_Position=projectionMatrix*mv;
 if(mv.z>r||r<=.00001||alive<.01)gl_Position=vec4(2.,2.,2.,1.);
}`;
const beadFS=`
varying vec3 wp,nm;
varying vec4 gem;
varying float alive;
void main(){
 vec3 N=normalize(nm),V=normalize(cameraPosition-wp);
 float nv=sat(dot(N,V));
 vec3 q=mat3(viewMatrix)*N;
 vec3 R=mat3(viewMatrix)*reflect(-V,N);
 float f=pow(1.-nv,2.);
 vec3 tint=gem.rgb;
 vec3 opal=spectrum(.81*nv+.34*R.x+.13*sin(T+wp.z)+.23);
 vec3 l=normalize(vec3(-.53,.72,.68));
 float fill=sat(dot(l,q));
 vec3 c=tint*(.028+.15*fill+.41*f)+opal*.018;
 c+=mix(opal,pearl,.36)*(.24*f+.44*bell((R.y-.62)*10.)+.13*bell((R.x-.76)*17.));
 float rad=.5*gem.a/(lens*max(.01,distance(wp,cameraPosition)));
 vec2 coord=gl_FragCoord.xy/res;
 vec2 shift=q.xy*rad*vec2(.5625,1.)*1.81;
 vec3 tex;
 tex.r=texture2D(refractTex,coord-shift*1.088).r;
 tex.g=texture2D(refractTex,coord-shift).g;
 tex.b=texture2D(refractTex,coord-shift*.91).b;
 c+=min(tex,vec3(4.))*.49*(.27+.73*tint);
 float ring=nv-.71-.065*sin(3.*R.x+T+11.*wp.z);
 vec3 fire=spectrum(2.6*ring+.22*R.x+.27*R.y+.62);
 c+=fire*(.47*bell(ring*12.)+.53*bell((nv-.34)*18.))*(.4+.6*sq(R.x));
 c+=tint*(.43*bell((R.y+.6)*14.)+.14*bell((R.y+.52)*6.));
 float cres=bell((nv-.49)*10.)*pow(sat(dot(normalize(-q.xy),l.xy)),1.6);
 c+=(tint*1.3+opal)*cres;
 c+=vec3(1.,.95,.86)*(pow(sat(dot(q,normalize(vec3(-.38,.52,.89)))),85.)*3.6+pow(sat(dot(q,normalize(vec3(.58,-.29,.77)))),140.)*2.2);
 c+=(.62*tint+.36*opal)*bell((nv-.18)*14.)+.47*f;
 c+=tint*.69*pow(nv,10.)+(.39*pearl+tint)*pow(nv,61.)*2.6;
 c+=pearl*4.*pow(sat(dot(q,normalize(vec3(-.29,.53,.96)))),560.);
 gl_FragColor=vec4(c*alive,1.);
}`;
function gemMesh(scene,n,m,instances,vs,fs){
 const b=new THREE.SphereGeometry(1,n,m),g=new THREE.InstancedBufferGeometry();
 g.index=b.index;g.attributes=b.attributes;
 g.setAttribute('seed',new THREE.InstancedBufferAttribute(instances,4));g.instanceCount=instances.length/4;
 return put(scene,g,material(vs,fs));
}
gemMesh(nectar,36,24,data(8*102,i=>[Math.floor(i/8)*15.74/102+(i%8)*.033,i%8,0,random()]),beadVS,beadFS);
const droplets=makeScene();
gemMesh(droplets,14,10,data(8*2*197,i=>[Math.floor(i/16)*15.74/197+(i%8)*.016,i%8,1.3+PI*(Math.floor(i/8)%2),random()]),beadVS,beadFS);
cloud(sparks,816,core+pointVS+`
void main(){
 float u=mod(seed.x+T*.318,15.74), i=seed.y;
 float wave=.5+.5*cos(u*4.1+i*2.4+T*.56);
 float r=sizeAt(u)*(.048+.074*wave*wave)*gate(u);
 vec3 C=orbit(u,i,0.,0.);
 vec3 p=C+viewRay*normalize(vec3(-.38,.52,.91))*r*1.04;
 float g=pow(sat(sin(T*2.73+seed.w*78.)),10.);
 spark(p,pearl*gate(u)*g*1.6,r*.62,g*.9,0.);
}`,pointFS,add,i=>[Math.floor(i/8)*15.74/102+(i%8)*.033,i%8,0,random()]);


// ACT TWO

// The corona reassembles from the inside out. Its twelve-fold outer
// harmonics follow the wavelength of the ribbons during their last turn.
const rosette=makeScene(), metal=makeScene(), jewels=makeScene(), aura=makeScene();
const petalsOfLight=`
float drawIn(float k){
 return S(15.46+.43*k,17.96+.38*k,T);
}
float wheel(float k){
 float t=T-12.;
 if(k<.5)return -.38*t;
 if(k<1.5)return .25*t+.04*sin(T*PI);
 if(k<2.5)return -.12*t;
 if(k<3.5)return .11*t+PI/12.;
 if(k<4.5)return .11*t;
 return .11*t+.26;
}
vec3 lotus(float u,float v,vec4 id){
 float k=id.y;
 float reveal=drawIn(k);
 float a=id.x+wheel(k);
 float p=sin(T*PI-.21*k);
 float phase=u*PI;
 float start=id.z;
 float len=id.w-start;
 float fl=sin(PI*pow(u,.9+.05*k));
 float f=pow(max(0.,fl),k>3.5?.92:.76);
 float halfWidth=.245;
 float warp=.0;
 if(k<.5)halfWidth=.245;
 else if(k<1.5){halfWidth=.342;warp=.24;}
 else if(k<2.5){halfWidth=.192;warp=-.08;}
 else if(k<3.5){halfWidth=.225;warp=-.14;}
 else if(k<4.5){halfWidth=.201;}
 else halfWidth=.091;
 float r=start+len*u;
 float h=(1.-u)*(1.-u);
 float b=.46*v*v+.26*sin(phase*2.+T*.85)*v;
 float z=1.76-.38*k+(.44+.078*k)*sin(phase)*(.58+b)+.39*h;
 z+=.34*p*(1.-v*v)*sin(phase)-.38*u;
 z+=.3*sin(phase*2.+k+p*.49);
 r*=1.+.043*sin(T*PI-u*1.44+k*.52);
 a+=v*halfWidth*f+warp*u*(1.-u)*2.15+1.3*(1.-reveal);
 return polar(r*reveal,a,(z+3.8*(1.-reveal)*sin(phase))*reveal);
}
vec3 ink(float k,float u){
 if(k<.5)return mix(gold,ice,u);
 if(k<1.5)return mix(azur,vec3(.06,1.,.98),u);
 if(k<2.5)return mix(honey,gold,sq(cos(5.*u)));
 if(k<3.5)return mix(violet,ice,u);
 if(k<4.5)return mix(vec3(.018,.16,.87),cyan,u);
 return mix(honey,ice,u);
}
`;
const tiers=[[12,.17,1.94],[12,.48,3.32],[12,1.48,4.55],[12,2.14,5.85],[12,3.09,7.31],[24,5.08,7.56]];
const flowers=[];
for(let k=tiers.length-1;k>=0;k--){
 const [count,a,b]=tiers[k];
 for(let i=0;i<count;i++)flowers.push([i*TAU/count,k,a,b]);
}
put(rosette,grid(100,30,data(flowers.length,i=>flowers[i])),material(petalsOfLight+`
attribute vec4 seed;
varying vec3 local;
varying vec3 wp;
void main(){
 local=vec3(position.x,position.y*2.-1.,seed.y);
 wp=lotus(local.x,local.y,seed);
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`,petalsOfLight+`
varying vec3 local;
varying vec3 wp;
void main(){
 float u=local.x,v=abs(local.y),k=local.z;
 float s=drawIn(k);
 vec3 c=ink(k,u);
 vec3 N=normalize(cross(dFdx(wp),dFdy(wp)));
 vec3 R=reflect(normalize(wp-cameraPosition),N);
 float edge=1.-v;
 float shine=bell((R.z+.22)*7.)*.43+bell((R.y+R.x-.47)*13.)*.19;
 float streak=pow(abs(cos(21.*v+sin(7.*u)+T*1.26)),9.);
 float ripple=pow(abs(cos(48.*v+2.*sin(8.*u+.24*T))),10.);
 float line=hair(edge,.016)*1.81+hair(edge-.089,.007)*.59+hair(v,.012)*.64;
 float scroll=hair(abs(v-.51)-.31*sq(sin(PI*u)),.011);
 float spear=pow(sat(cos(PI*v*.5)),8.)*sq(sin(PI*u));
 float through=pow(1.-abs(dot(N,normalize(wp-cameraPosition))),4.);
 vec3 color=c*(.082+.17*streak+.096*ripple+.39*through+.54*spear+.13*scroll);
 color+=mix(c,pearl,.33)*line;
 color+=mix(c,ice,.54)*shine;
 color+=gold*.24*hair(v-.35*sin(PI*u*1.6),.015);
 color*=mix(.86,1.29,sin(u*PI));
 float shading=1.-.53*sq(v);
 gl_FragColor=vec4(color*(.79+.21*pulse)*s,clamp(shading*.8+line,.0,1.)*S(.001,.35,s));
}`,glass));

const filaments=[];
for(const row of flowers)for(let j=0;j<6;j++)filaments.push(row);
const strandsObj=strands(metal,144,data(filaments.length,i=>filaments[i]),petalsOfLight+`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 float k=id.y,j=mod(float(gl_InstanceID),6.);
 float v=(mod(j,2.)*2.-1.);
 v*=j<2.?1.02:(j<4.?.79-.39*sin(PI*u):.16*sin(PI*u*2.));
 float energy=drawIn(k);
 float glint=pow(.5+.5*cos(12.*u+T*3.7-k),8.);
 c=mix(ink(k,u),gold,(j<2.?.49:.16))*(.68+1.88*glint)*energy;
 w=(j<2.?.0095:.0036)*energy;
 return lotus(u,v,id);
}`);
const circle=`
vec3 corona(float u,float k,float phase){
 float a=u*TAU;
 float r=1.,z=0.;
 float h=cos(a*12.);
 float beat=sin(PI*T-.24*k);
 if(k<.5){r=1.78+.14*h;z=1.92;}
 else if(k<1.5){r=3.52+.11*h;z=1.1+.32*sin(12.*a);}
 else if(k<2.5){r=4.81+.52*h;z=.4+.52*sin(a*12.);}
 else if(k<3.5){r=5.83+.092*h;z=.28;}
 else if(k<4.5){r=6.61+.61*cos(12.*a+phase);z=.77*sin(a*12.+phase);}
 else if(k<5.5){r=7.26+.28*h;z=-.64;}
 else if(k<6.5){r=8.09+.33*h+.13*cos(24.*a);z=-.77;}
 else if(k<7.5){r=8.73+.058*h;z=-.54;}
 else {r=9.08+.84*pow(.5+.5*cos(24.*a),4.);z=-.9;}
 float g=S(16.46+k*.28,18.6+k*.29,T);
 float rot=.11*(T-12.);
 if(k<.5)rot=-.18*T;
 if(k<1.5&&k>.5)rot=.215*T;
 if(k>1.5&&k<2.5)rot=-.087*T;
 if(k>7.5)rot-=.064*T;
 return polar((r*(1.+.025*beat)+.067*phase)*g,a+rot,(z+.225*beat+.092*phase)*g);
}
`;
strands(metal,1056,data(9*5,i=>[Math.floor(i/5),(i%5)-2,random(),random()]),circle+`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 float k=id.x;
 float gl=pow(sat(.5+.5*cos(T*3.31+u*TAU*24.)),6.);
 float life=S(16.46+k*.28,18.6+k*.29,T);
 float edge=k>7.5?.19:1.;
 w=(id.y==0.?.0105:.0041)*life;
 c=mix(ice,gold,step(.5,mod(k,2.)))*(.63+.88*gl)*(id.y==0.?1.:.49)*edge*life;
 return corona(u,k,id.y);
}`);
cloud(metal,37152,circle+pointVS+`
void main(){
 float k=floor(seed.y*9.);
 float a=fract(T*.026+seed.x);
 float phase=floor(seed.z*5.)-2.;
 float j=seed.w;
 vec3 p=corona(a,k,phase);
 float life=S(16.46+k*.28,18.6+k*.29,T);
 vec3 color=mix(ice,gold,step(.5,mod(k,2.)))*(.28+.92*j);
 spark(p,color*life*(k>7.5?.35:1.),(.017+.047*pow(j,5.))*life,pow(j,18.),0.);
}`,pointFS);

const pins=[];
for(const [i,[count,start,end]] of tiers.entries()){
 for(let j=0;j<count;j++)pins.push([TAU*j/count,i,start,end]);
}
const pinVS=petalsOfLight+`
attribute vec4 seed;
varying vec3 wp,nm;
varying vec4 gem;
varying float alive;
void main(){
 float k=seed.y;
 vec3 p=lotus(.975,0.,seed);
 float r=(k<1.?.064:(k<4.?.108:.135))*drawIn(k)*(1.+pulse*.105);
 nm=normal;
 wp=p+position*r;
 gem=vec4(ink(k,.82),r);
 alive=1.;
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`;
gemMesh(jewels,24,16,data(pins.length,i=>pins[i]),pinVS,beadFS);
cloud(jewels,pins.length,petalsOfLight+pointVS+`
void main(){
 float k=seed.y;
 vec3 p=lotus(.975,0.,seed);
 float power=drawIn(k)*(.34+.65*sq(cos(T*1.57+k+6.*seed.x)));
 spark(p+vec3(0.,0.,.16),mix(ink(k,.73),pearl,.65)*power*3.,.48*power,.72,0.);
}`,pointFS,add,i=>pins[i]);
const drops=cloud(jewels,flowers.length*196,'attribute vec4 id;\n'+petalsOfLight+pointVS+`
 void main(){
 float u=fract(seed.x+.22*T),v=seed.y<.5?-1.:1.;
 float k=id.y;
 vec3 p=lotus(u,v,id);
 vec3 col=mix(ink(k,u),pearl,seed.z*.53);
 float life=drawIn(k);
 float powr=.42+.55*cos(T*2.7+k*.56+seed.z*18.);
 spark(p,col*life*(.33+1.23*seed.w)*(.7+.3*powr),(.016+.064*pow(seed.w,6.))*life,pow(seed.w,10.)*.43,0.);
}`,pointFS);
drops.geometry.setAttribute('id',new THREE.BufferAttribute(data(flowers.length*196,i=>flowers[Math.floor(i/196)]),4));

// Soft rays and outward drifting motes surround the last ring.
strands(aura,32,data(1488,i=>[random(),random(),random(),random()]),`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 float a=TAU*id.x+.062*T;
 float f=S(17.46,21.9,T);
 float r=mix(4.51,9.67+5.4*id.y,u);
 w=(.008+.022*pow(id.z,4.))*f;
 c=mix(azur,violet,id.w)*.15*sq(1.-u)*f*(1.+pulse*.31);
 return polar(r*(1.+pulse*.049),a+.1*u,-1.7-id.w*3.);
}`);
cloud(aura,39200,pointVS+`
void main(){
 float u=fract(seed.x+T*.077);
 float a=seed.y*TAU+.124*T+u*.28;
 float r=6.4+u*u*8.5+.7*cos(a*12.-1.32*(T-12.));
 vec3 p=polar(r,a,-1.+(seed.z-.5)*u*9.);
 float j=seed.w;
 float power=S(17.2,20.51,T)*sin(u*PI)*(.19+.86*j);
 spark(p,mix(ice,gold,step(.74,seed.y))*power,.01+.063*pow(j,5.),.36*pow(j,10.),.21);
}`,pointFS);
cloud(aura,5200,pointVS+`
void main(){
 float u=seed.x;
 float a=seed.z*TAU+T*.19;
 vec3 p=polar(1.9*sqrt(u),a,1.41+.54*sin(a*12.)+.34*seed.z);
 spark(p,mix(gold,ice,seed.w)*(.26+.61*seed.y)*S(15.21,17.71,T),.013+.048*pow(seed.w,5.),pow(seed.w,8.),0.);
}`,pointFS);


// Split the dew into short arcs and clusters of logarithmic curls. A branch
// has 2,000 luminous microspheres. When they project to the same pixel,
// integrate successive samples along the curve into one point.
const micro=makeScene();
const dustVS=core+pointVS+`
void main(){
 int id=gl_VertexID;
 int twig=id/2000;
 int head=twig/10;
 float arm=float(head%8);
 float u=mod(float(head/8)*15.74/64.+arm*.113+T*.318,15.74);
 float b=float(twig%10);
 vec3 c=orbit(u,arm,0.,0.);
 float d=-(viewMatrix*vec4(c,1.)).z;
 float px=sizeAt(u)*res.y/(2.*lens*max(.001,d));
 int stride=px>1450.?2:(px>540.?5:(px>190.?10:(px>60.?40:100)));
 int j=id%2000;
 if(d<-.6||d>8.||gate(u)<.001||j*stride>=2000){
  gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;return;
 }
 float f=(float(j*stride)+.5*float(stride))*.0005;
 float a=orbitA(u,arm);
 float sep=sin(3.*u-.7*T);
 float off=cos(b*2.399963)+.4;
 float l=-1.07+1.99*sep+.21*b;
 float h=TAU*1.42*f;
 float rho=exp(-.306349*h);
 float D=.29+.086*off;
 vec3 q=vec3(.126*b*.074+(.09+D)*(1.-rho*cos(h)),rho*sin(h)*.3,.086*off);
 q.xz=turn(l)*q.xz;
 q.xy=turn(a)*q.xy;
 vec3 p=c+q*sizeAt(u);
 float radius=(.008+.016*pow(.5+.5*cos(h*4.55+b),8.))*pow(rho,.48);
 float intensity=float(stride)*(.006+.011*sq(sep))*(.4+.6*rho)*S(7.,3.,d);
 vec3 color=mix(hue(arm,u),pearl,.42);
 spark(p,color*intensity*gate(u)*S(5.2,6.91,T),radius*sizeAt(u),0.,.14);
}`;
// Non-indexed draw, no per-point attributes are uploaded.
const microGeo=new THREE.BufferGeometry();
microGeo.setDrawRange(0,8*64*10*2000);
const microObj=put(micro,microGeo,material(dustVS,pointFS,add),true);

const wingScene=makeScene(), wake=makeScene(), hero=makeScene();
const migration=flower+`
vec3 flight(vec4 bird,vec4 id,float t){
 float e=t-bird.x;
 float progress=S(-.36,4.45+.96*bird.z,e);
 float j=bird.y;
 float phi=id.x+.41*j;
 vec3 birth=blade(bird.w,.62*sin(j*49.),id);
 float q=S(-.06,1.88,e);
 float a=phi+1.93+1.78*progress+.52*e+.42*j;
 float spread=.48+.74*sin(j*93.)+.31*cos(e*2.8+phi);
 float ring=7.62+.5*cos(12.*a-t*.69+1.3)+spread;
 float z=.9*sin(12.*a-t*.69)+1.67*cos(j*31.+e*.7);
 vec3 target=polar(ring,a,z);
 vec3 p=mix(birth,target,progress);
 float h=sin(PI*pow(progress,.64));
 p+=polar(h*(.76+1.55*bird.z),a-.52,h*(.8+2.71*j));
 p.z+=q*.24*sin(4.8*e+47.*j);
 p.xy+=.33*q*vec2(sin(2.7*e+94.*j),cos(3.3*e+65.*j));
 float fall=S(16.3,21.7,t)*S(.81,1.,bird.y);
 p+=polar(fall*10.,a+.21,fall*sin(20.*j)*9.);
 return p;
}
float wingspan(vec4 bird,float age){
 float small=.036+.124*pow(bird.z,3.);
 if(bird.z>1.)small=.30+.25*fract(97.*bird.y);
 if(abs(bird.y-.494791)<.00001)small*=1.48;
 return small*S(-.22,.18,age)*(1.-.45*S(16.,20.,T));
}
vec3 pigment(float j){
 if(j<.26)return vec3(1.,.41,.064);
 if(j<.40)return vec3(.76,.21,.86);
 if(j<.69)return vec3(.005,.91,1.);
 return vec3(.079,.39,1.);
}
`;
const wingVS=migration+`
attribute vec4 seed;
attribute vec4 id;
attribute vec4 segment;
varying vec4 detail;
varying vec4 wing;
varying float lum;
void main(){
 float u=position.x,v=position.y;
 float side=segment.x,wingPart=segment.y;
 float age=T-seed.x;
 float j=seed.y;
 float span=wingspan(seed,age);
 vec3 p=flight(seed,id,T);
 // The forewing and hindwing have different root chords, tips and curvature.
 float arch=pow(max(.0,sin(u*PI)),.57);
 float x,y;
 if(wingPart<.5){
  x=u*(1.-.14*sq(1.-v))+.036*arch;
  float fore=.10+.69*u+.32*arch;
  float rear=.035+.69*u-.59*arch;
  y=mix(rear,fore,v)+.027*arch*sin(28.*u)*sq(1.-v);
 }else if(wingPart<1.5){
  x=.765*u;
  y=mix(-.18-.19*u-.455*arch,.09-.46*u+.197*arch,v);
  y-=.235*bell((u-.773)*33.)*pow(1.-v,4.);
  y-=.034*sin(29.*u)*arch*(1.-v);
 }else if(wingPart<2.5){
  x=.032*v*(.08+arch)+.012*v*bell((u-.96)*21.);
  y=u*.96-.58;
 }else{
  x=.22*u*u+v*.009+.037;
  y=.32+.35*u;
 }
 float beat=sin(age*(11.+6.*j)+j*95.-u*.57);
 float flap=.43+.83*beat;
 vec3 w=vec3(side*x*cos(flap),y,x*sin(flap)+.13*v*arch);
 w.xz=turn(.92*sin(age*2.82+j*91.))*w.xz;
 w.yz=turn(.67*cos(2.23*age+j*13.)-.2)*w.yz;
 w.xy=turn(1.34*sin(j*56.)+.68*sin(age*2.31+j*46.)+.2)*w.xy;
 vec3 world=p+viewRay*w*span;
 vec4 mv=viewMatrix*vec4(world,1.);
 detail=vec4(u,v,wingPart,j);
 wing=vec4(pigment(j),span);
 lum=(.85+.15*cos(flap))*S(.32,1.61,-mv.z)*mix(1.,.44,iris);
 gl_Position=projectionMatrix*mv;
 if(span<.00001)gl_Position=vec4(2.,2.,2.,1.);
}`;
const wingFS=`
varying vec4 detail;
varying vec4 wing;
varying float lum;
void main(){
 float u=detail.x,v=detail.y,k=detail.z,j=detail.w;
 vec3 c=wing.rgb;
 float d=min(min(v,1.-v),min(1.-u,u));
 float f=(v-.5)*(3.+5.1*u)+.52*u+.36*sin(4.*u+2.1*v);
 float cell=abs(fract(f)-.5);
 float vein=hair(cell,.029);
 float rim=hair(d,.036);
 float arc=hair(u-.81+.035*sin(6.*f),.014);
 float spots=bell((cell-.08)*7.)*bell((u-.86)*34.);
 float disk=length(vec2(u-.72,(v-.58)*.66));
 float eyes=hair(disk-.115,.017);
 float halo=bell(disk*13.);
 float fiber=pow(sat(.5+.5*cos(f*19.+.42*sin(u*18.))),12.);
 float l=sin(u*3.78+v*.77);
 float gems=pow(noise(vec3(u*82.,v*63.,j*43.)),11.);
 vec3 col=mix(c*.14,c*1.03+pearl*.073,sq(l));
 col+=mix(c,pearl,.34)*(.68*fiber*sq(l)+14.*gems);
 col=mix(col,vec3(.021,.022,.13),.61*S(.58,.84,u)+.39*vein);
 col+=pearl*(2.1*spots+halo+.94*vein)+gold*.33*eyes;
 col+=rim*(gold+pearl)*1.67+arc*c*1.54+pow(l*l,4.)*c*.26;
 col+=c*3.4*bell(10.*(u-.53-.23*sin(j*12.+T*2.5+.8*v)))*sq(l);
 if(k>1.5) col=gold*(.85+1.43*sq(v));
 gl_FragColor=vec4(lum*col,k>1.5?.92:sat(.78+.21*rim+.1*vein-.21*abs(l)));
}`;
const insects=[];
for(let i=0;i<1672;i++){
 const id=petalData[Math.floor(random()*petalData.length)];
 const h=i<32;
 const u=h?.55+.33*random():.34+.64*random();
 const time=12.12+.23*id[1]+.38*sin(4*id[0]+id[1])+1.48*(1-u)+.3*random();
 insects.push({id,seed:[h?12.02+.054*i:time,random(),h?1.01+.11*random():random(),u]});
}
// Three foreground butterflies leave different tiers of the flower.
insects[0]={id:petalData[49],seed:[12.324932,.494791,1.06,.726825]};
insects[2]={id:petalData[16],seed:[12.591037,.052945,1.06,.672601]};
insects[4]={id:petalData[20],seed:[12.13755,.905896,1.06,.565216]};
function butterflies(arr,n,m,scene){
 const seeds=data(arr.length*8,i=>arr[i>>3].seed);
 const g=grid(n,m,seeds);
 g.setAttribute('id',new THREE.InstancedBufferAttribute(data(arr.length*8,i=>arr[i>>3].id),4));
 g.setAttribute('segment',new THREE.InstancedBufferAttribute(data(arr.length*8,i=>[i%2===0?1:-1,(i%8)>>1,0,0]),4));
 return put(scene,g,material(wingVS,wingFS,{...glass,depthWrite:true}));
}
butterflies(insects.slice(32),11,4,wingScene);
butterflies(insects.slice(0,32),42,13,hero);
const tracks=cloud(wake,insects.length*21,'attribute vec4 id;\n'+migration+pointVS+`
void main(){
 float age=T-seed.x;
 float t=fract(float(gl_VertexID)*.047619);
 float j=seed.y;
 float span=wingspan(seed,age);
 vec3 p=flight(seed,id,T-t*.37);
 float w=1.-t;
 float g=pow(.5+.5*sin(8.*age+j*82.),3.);
 vec3 col=mix(pigment(j),pearl,.34);
 float hot=step(t,.046);
 spark(p,col*(hot*.54+.53*w)*(1.-iris*.75)*S(-.12,.25,age)*S(.32,1.61,-(viewMatrix*vec4(p,1.)).z),
 span*(.33*w+1.39*hot),g*hot*.27,.14);
}`,pointFS,add,i=>insects[Math.floor(i/21)].seed);
tracks.geometry.setAttribute('id',new THREE.BufferAttribute(data(insects.length*21,i=>insects[Math.floor(i/21)].id),4));


// A travelling fold moves across each swept ribbon as it coils into a torus.
const river=`
float silkOpen(float a){return S(12.+.17*sin(6.*a),17.23+.41*cos(a*4.),T);}
vec3 silk(float u,float v,vec4 id){
 float i=id.x;
 float a=i*TAU/8.;
 float life=silkOpen(a);
 float reach=S(11.8,14.,T);
 float lock=S(15.25,19.87,T);
 float dt=T-12.;
 float d=a+.39*dt+.36*sin(3.8*u+a+.81*dt)+u*3.27-.35;
 float r=.91+life*(.76+6.94*u)+.67*sin(u*TAU+1.26*dt+a);
 float z=1.1+1.1*life+1.31*sin(u*7.8-dt*1.4+a*2.)-2.4*life*u;
 float w=sin(PI*u);
 float twist=10.*u+1.51*dt+a+id.y*.68;
 float angle=a+.11*dt+u*PI*.75;
 float cycle=(angle-.11*dt)*12.+id.y*1.13;
 d=mix(d,angle,lock);
 r=mix(r,7.79+.61*cos(cycle)+.096*pulse,lock);
 z=mix(z,.93*sin(cycle)-.61+.33*pulse,lock);
 float breadth=mix(.36+.33*life,.22,lock)*pow(abs(w),.63)*reach;
 float f=v*breadth+id.y*.124;
 float b=twist+v*.63;
 return polar(r+f*sin(b),d+.059*f*cos(b),z+f*cos(b))*reach;
}
vec3 silkTint(vec4 id){
 int n=int(mod(id.x,4.));
 if(n==0)return mix(honey,gold,id.z);
 if(n==1)return mix(azur,cyan,id.z);
 if(n==2)return mix(cobalt,vec3(.58,.33,1.),id.z);
 return mix(cyan,ice,id.z);
}
`;
const sash=makeScene();
put(sash,grid(244,24,data(8,i=>[i,0,random(),0])),material(river+`
attribute vec4 seed;
varying vec3 wp,stitch;
varying vec2 co;
void main(){
 co=vec2(position.x,position.y*2.-1.);
 wp=silk(co.x,co.y,seed);stitch=silkTint(seed);
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`,`
varying vec3 wp,stitch;
varying vec2 co;
void main(){
 float u=co.x,v=co.y;
 vec3 n=normalize(cross(dFdx(wp),dFdy(wp)));
 float facing=abs(dot(n,normalize(cameraPosition-wp)));
 float band=pow(abs(sin(4.31*v+u*7.-T*1.6)),9.);
 float fibre=pow(abs(cos(65.*v+.76*sin(u*15.+v+T*1.53))),12.);
 float width=(.066+.11*band+.092*fibre+.31*pow(1.-facing,3.));
 vec3 col=stitch*width+mix(stitch,pearl,.42)*hair(1.-abs(v),.013)*1.29;
 float energy=(.88+.62*sq(sin(6.*u+T*2.1)))*S(12.35,14.4,T)*(1.-iris*.59);
 gl_FragColor=vec4(col*energy*S(.0,.05,u)*S(1.,.95,u),1.);
}`,add));
strands(sash,294,data(8*24,i=>[i%8,(i%3)-1,random(),random()]),river+`
vec3 path3(float u,vec4 id,out float w,out vec3 c){
 float lane=(id.w*2.-1.)*1.34;
 w=(.002+.006*pow(id.z,4.))*S(12.55,14.86,T);
 float flick=.5+.5*cos(u*22.-T*3.+lane);
 c=mix(silkTint(id),gold,step(.86,id.w))*(.32+1.86*sq(flick))*pow(abs(sin(u*PI)),.56)*(1.-iris*.56);
 return silk(u,lane,id);
}`);
cloud(sash,51600,river+pointVS+`
void main(){
 float u=fract(seed.x+.19*T);
 vec4 id=vec4(floor(8.*seed.y),floor(seed.z*3.)-1.,fract(seed.x*67.),seed.w);
 float v=seed.w*2.-1.;
 vec3 p=silk(u,1.29*v,id);
 p+=vec3(cos(seed.z*61.),sin(47.*seed.x),cos(87.*seed.y))*(.042+.52*pow(seed.w,5.));
 float j=fract(67.*seed.y);
 vec3 c=mix(silkTint(id),pearl,.22)*S(12.57,14.91,T)*(.28+1.47*j)*sin(u*PI)*(1.-iris*.42);
 spark(p,c,.013+.059*pow(j,5.),pow(j,8.)*.5,.14);
}`,pointFS);


function track(t){
 const after=t>=11.96;
 const t0=t-1.42;
 const burst=t0>=0?exp(-t0*4.8):0;
 let pos,look,roll,fov,focus;
 if(!after){
  const d=curve(t,[[0,6.3,-1.1],[1.38,4.32,-1.6],[1.9,7.82,7.9],[3.98,16.95,1.28],[4.52,17.31],[5.36,15.43,-5.8],[6.12,9.05,-7.5],[7,4.71,-3.08],[7.82,2.78,-1.77],[8.86,1,-1.55],[10,-1.05,-2.08],[12,-6.61,-3.13]]);
  const tilt=curve(t,[[0,.2,.055],[1.38,.31,.127],[2.87,.85],[4.86,.54,-.28],[6.75,.227,-.17],[8.25,0]]);
  const az=-.97+.52*t+.37*sin(.82*t);
  const drift=S(6.5,8.48,t);
  let v=1.-S(5.1,8.22,t);
  let z=.37*v*S(1.49,2.95,t);
  pos=new V(d*sin(tilt)*cos(az),d*sin(tilt)*sin(az),z+d*cos(tilt));
  pos.x+=drift*(.098*cos(t*2.37)+.045*sin(t*3.1));
  pos.y+=drift*.119*sin(t*2.37);
  look=new V(.081*sin(1.47*t)*v+.043*drift*cos(t*2.37+1.),.17*v*sin(t*1.4)*S(1.5,2.7,t)+.08*drift*sin(t*2.37+1.),z+min(0,d-1.5));
  roll=.15*sin(.9*t)-t*.068+S(5.,12.,t)*2.25;
  fov=41+S(5.68,8.55,t)*24+3*burst+S(9.6,12.,t)*6;
  focus=max(.82,d-1.18);
 }else{
  const d=curve(t,[[11.96,4.5,2.3],[13,6.65,1.55],[15,10.85,2.38],[18.4,19.7,3.2],[21.6,28.63,.84],[24,29.11,-.36]]);
  const tilt=curve(t,[[11.96,.48,.54],[13.55,1.04],[15.35,.73,-.34],[16.8,.48],[18.36,.68],[20.87,.24,-.235],[22.67,.028,-.045],[24,-.077,-.07]]);
  const az=-2.45+(t-12)*.54;
  pos=new V(d*sin(tilt)*cos(az),d*sin(tilt)*sin(az),d*cos(tilt));
  look=new V(1.14*cos(az+.3),1.14*sin(az+.3),1.59).multiplyScalar(1.-S(12.6,16.6,t));
  roll=.22*sin(.98*t)+.22-.44*S(14,22,t);
  fov=45-3*S(16,22,t);
  focus=d;
 }
 camera.position.copy(pos);camera.fov=fov;camera.updateProjectionMatrix();camera.lookAt(look);camera.rotateZ(roll);camera.updateMatrixWorld();
 U.viewRay.value.setFromMatrix4(camera.matrixWorld);
 U.lens.value=Math.tan(fov*PI/360);
 U.T.value=t;U.focal.value=focus;U.late.value=+after;
 U.cosmos.value=.22*S(1.45,4.21,t)+.10*S(6.,8.,t)+.68*S(11.5,18.4,t);
 U.haze.value=S(1.43,2.97,t)*.42;
 U.flash.value=burst*2.51+3.34*exp(-(((t-11.96)/.167)**2))+16*exp(-(((t-11.96)/.056)**2));
 U.flare.value=curve(t,[[0,.41,1.2],[.45,1.18],[1.06,1.64],[1.235,2.52],[1.39,.01],[1.43,5.6],[2.68,1.6],[4.28,1.85],[5.7,1.41],[7.7,.15],[9.61,.32],[10.86,.56],[11.96,7.4],[12.96,1.09],[15.7,.52],[17.8,2.28],[19.4,1.86],[21.64,1.55],[24,2.15]])*(1+.072*sin(9.*t));
 U.pulse.value=sin((t-.18)*PI);
 U.iris.value=S(15.1,19.74,t);
 const sourceZ=after?2.15*S(15.46,17.96,t):1.21*S(1.55,2.95,t)-8.58*S(6.52,8.9,t);
 U.aim.value.set(0,0,sourceZ).project(camera).multiplyScalar(.5).addScalar(.5);
 U.aim.value.lerp(new V(.5,.5,.5),S(11.55,11.96,t)*S(12.53,11.96,t));
}
const buffer=new Uint8Array(W*H*4);
const accum=rt(width,height);
const shutter={value:1};
const resolve=pass(`uniform sampler2D frame;uniform float weight;
void main(){gl_FragColor=vec4(texture2D(frame,st).rgb*weight,1.);}`,{frame:{value:main.texture},weight:shutter});
Object.assign(resolve.children[0].material,add);
samplers.film.value=accum.texture;
function sample(t,jx,jy){
 track(t);
 camera.projectionMatrix.elements[8]+=jx/width;camera.projectionMatrix.elements[9]+=jy/height;
 renderer.setRenderTarget(main);renderer.clear();
 screen(sky,skyTex);screen(backdrop,main);
 draw(space);
 if(t<4.79)draw(implosion);
 if(t>1.42&&t<11.96){
  draw(web);if(t>5.2)draw(micro);saveBack();
  if(t<9.1)draw(petals);
  saveBack();draw(droplets);saveBack();draw(nectar);draw(sparks);
 }
 if(t>=11.96){
  if(t>15.21)draw(aura);saveBack();
  if(t>15.46){draw(rosette);draw(metal);saveBack();draw(jewels)}
  if(t<16)draw(petals);
  draw(sash);if(t<17.6)renderer.render(dew,camera);draw(wake);draw(wingScene);draw(hero);
 }
 if(t>1.45)draw(glitter);
 screen(resolve,accum);
}
return t=>{
 // Integrate exposure in HDR before the optical passes. Faster movement
 // through the stamens calls for a shorter shutter and more samples.
 const n=t<1.4?3:t<3.28?5:t<5.96?3:t<11.98?5:t<16.8?4:3;
 const arc=t<6?.36:t<11.98?.21:t<16.8?.26:.37;
 renderer.setRenderTarget(accum);renderer.clear();
 shutter.value=1/n;
 for(let k=0;k<n;k++){
  const a=TAU*(k+.2)/n;
  sample(max(0,t+((k+.5)/n-.5)*arc/60),.54*cos(a),.54*sin(a));
 }
 post();
 gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,buffer);
 if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR)throw Error('GPU error at '+t);
 return buffer;
}
}

