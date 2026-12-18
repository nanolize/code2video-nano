import * as T from 'three'
const {PI,sin,cos,sqrt}=Math, TAU=2*PI
function rng(s){return ()=>((s=Math.imul(1664525,s)+1013904223>>>0)/4294967296)}
const clamp=x=>Math.min(1,Math.max(0,x))
function ease(a,b,t){let s=clamp((t-a)/(b-a));return s*s*(3-2*s)}
// time, orbit radius, azimuth, height, target radius, lateral drift, target height, roll
const SHOTS=[
 [0,6,-1.96,16,0,0,0,0],[1.04,6,-1.87,14,0,0,0,0],
 [2.4,11,-1.58,16,0,0,.25,.06],[3.85,14,-1.21,15.95,0,0,.21,.05],
 [4.8,10,-.87,10,.25,.14,1.5,-.05],[6,3.3,-.43,4.78,.56,.13,1.78,-.24],
 [7.25,1.5,.26,2.93,.32,-.07,1.82,-.29],[8.4,.46,.95,2.93,0,0,1.12,-.09],
 [9.65,.128,1.6,1.96,0,0,.36,.24],[10.8,.047,2.2,.16,0,0,-1.38,.73],
 [12,0,2.8,-3.24,0,0,-4.9,1.4],
 [12,6.3,-.68,4.8,2.46,-.56,1.85,-.35],[13.25,6.98,-.3,5.24,2.2,.25,2.48,-.17],
 [14.5,9.7,.18,6.65,1.4,1.22,2.5,.16],[16.4,16.8,.91,9.55,.28,.8,1.07,.32],
 [18.1,21.2,1.4,15.6,0,0,-.25,.18],[20.2,11.9,1.98,25.72,0,0,-.12,-.08],
 [22.45,1.7,2.3,30.55,0,0,0,-.16],[24,-1.8,2.38,29.93,0,0,0,-.19]]
function track(t){
 let i=SHOTS.findLastIndex(r=>r[0]<=t), a=SHOTS[i], b=SHOTS[i+1], h=b[0]-a[0],s=(t-a[0])/h
 function slope(j,k){
   let l=SHOTS[j-1],m=SHOTS[j],r=SHOTS[j+1]
   if(!l||!r||l[0]==m[0]||m[0]==r[0])return 0
   let x=(m[k]-l[k])/(m[0]-l[0]),y=(r[k]-m[k])/(r[0]-m[0])
   return x*y>0?2*x*y/(x+y):0
 }
 return a.map((x,k)=>x+(b[k]-x)*s*s*(3-2*s)+h*s*(1-s)*((1-s)*slope(i,k)-s*slope(i+1,k)))
}
const common=`
uniform float t,openF,rebirth,burst,crossing,focus;
uniform vec2 res;
uniform vec3 center;
const float PI=3.14159265,TAU=6.2831853;
const vec3 gold=vec3(1.,.52,.14),ice=vec3(.045,.74,1.),pearl=vec3(.9,.98,1.),iris=vec3(.32,.115,1.);
float sat(float x){return clamp(x,0.,1.);}
float S(float a,float b,float x){float q=sat((x-a)/(b-a));return q*q*(3.-2.*q);}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec2 polar(float a){return vec2(cos(a),sin(a));}
float hash(vec3 p){
 uvec3 v=uvec3(ivec3(p))*uvec3(1597334677u,3812015801u,2798796415u);
 uint n=v.x^v.y^v.z;
 n=(n^(n>>16u))*2246822519u;
 return float(n^(n>>13u))/4294967295.;
}
float noise(vec3 p){
 vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
 mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+1.),f.x),f.y),f.z);
}
vec3 tint(float h){return .51+.48*cos(TAU*(h+vec3(.0,.66,.35)));}
float sq(float x){return x*x;}
float breath(){return 1.+.042*sin(4.18879*(t-18.4));}
`
window.initFilm=async(W,H)=>{
 const renderer=new T.WebGLRenderer({powerPreference:'high-performance',alpha:false}),scene=new T.Scene(),cam=new T.PerspectiveCamera(43,W/H,.012,160)
 renderer.setSize(W,H)
 renderer.autoClear=false
 const U={},set=(k,value)=>U[k]?U[k].value=value:U[k]={value}
 set('res',new T.Vector2(W,H))
 for(let k of 't openF rebirth burst crossing focus center'.split(' '))set(k,0)
 const plane=new T.PlaneGeometry(2,2)
 function material(v,f,opts={}){
  return new T.ShaderMaterial({uniforms:U,vertexShader:common+v,fragmentShader:common+f,...opts})
 }
 function add(g,v,f,mode,order,Kind=T.Mesh){
   let m=material(v,f,{side:T.DoubleSide,transparent:!!mode,depthWrite:!mode,blending:mode==2?T.AdditiveBlending:T.NormalBlending})
   m.forceSinglePass=true
   let obj=new Kind(g,m)
   obj.frustumCulled=false;obj.renderOrder=order;scene.add(obj);return obj
 }
 function instances(g,n,make,seed){
   const geo=new T.InstancedBufferGeometry().copy(g),rnd=rng(seed),a=[]
   for(let i=0;i<n;i++)a.push(...make(i,rnd))
   geo.setAttribute('data',new T.InstancedBufferAttribute(new Float32Array(a),4))
   geo.instanceCount=n
   return geo
 }
 const sky=add(plane,`
 varying vec3 ray;
 void main(){
  ray=vec3(position.x/projectionMatrix[0][0],position.y/projectionMatrix[1][1],-1.)*mat3(viewMatrix);
  gl_Position=vec4(position.xy,1.,1.);
 }`,`
 varying vec3 ray;
 void main(){
   vec3 d=normalize(ray),p=d*4.8+vec3(13.,7.,t*.014);
   float f=0.,a=.51;
   p+=noise(p*1.45)*.76;
   for(int i=0;i<7;i++){f+=a*noise(p);p=p.yzx*2.14+9.;a*=.48;}
   float cloud=pow(sat(f*1.57-.42),3.)*(.48+.52*sin(d.x*6.+d.z*3.+3.*f));
   vec3 col=vec3(.00083,.0013,.009)+vec3(.003,.016,.093)*f*f+mix(vec3(.27,.11,.87),ice,.45+.48*d.x)*cloud*.28;
   gl_FragColor=vec4(col*S(.8,3.,t)*(.42+.85*S(13.,20.,t)),1.);
 }`,0,-10)
 sky.material.depthWrite=false
 const petal=`
 float spin(){return .22*t+.42*S(1.,5.,t)+.36*S(12.,16.,t);}
 vec3 leaf(float u,float v,float a,float k,float seed,float g){
   float outer=k<.5?1.:0.,h=k/3.;
   float l=(7.55-1.39*k)*(.96+.04*sin(seed*15.+t*1.18))*(1.+rebirth*(breath()-1.));
   float w=.87*pow(max(.00002,sin(PI*pow(sat(u),1.26))),.77)*(.30+.035*h);
   float fold=1.-g, wave=sin(5.*u+t*1.7+seed*TAU);
   float bend=fold*1.38+(.08+.58*h)*(.8+.2*wave);
   float phi=bend*(1.25-.7*u);
   float x=.41+l*u*cos(phi),y=l*v*w*(.9+.1*g);
   float z=.12+.42*h+l*(u*sin(phi)+.085*sin(u*TAU-.1)+.49*w*v*v+.034*wave*u+.042*v*sin(u*4.+seed*9.+t)*u);
   z+=.07*l*w*sin(10.*v+u*3.);
   vec2 q=rot(a+spin()+(.24+.16*h)*u+.05*wave*u)*vec2(x,y);
   return vec3(q,z)*g;
 }
 float shed(float u,float a){return 12.01+1.47*(1.-u)+.24*sin(3.*a+2.*u)+.22*sin(8.*a);}
 `
 const petals=add(instances(new T.PlaneGeometry(1,1,88,44),45,(i,r)=>{
  let k=Math.floor(i/12)
  return [(i%12+.5*(k%2))*TAU/(k==3?9:12),k,r(),0]
 },42),'attribute vec4 data; varying vec3 P,N; varying vec4 info;'+petal+`
 void main(){
   float k=data.y,g=max(.001,t<12.?S(1.03+k*.107,3.36+.15*k+.38*data.z,t):mix(1.,.9,rebirth));
   float u=uv.x,v=2.*uv.y-1.,a=data.x;
   P=leaf(u,v,a,k,data.z,g);
   N=normalize(cross(leaf(u+.001,v,a,k,data.z,g)-leaf(u-.001,v,a,k,data.z,g),
     leaf(u,v+.002,a,k,data.z,g)-leaf(u,v-.002,a,k,data.z,g)));
   info=vec4(u,v,shed(u,a),k);
   gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`,`
 varying vec3 P,N; varying vec4 info;
 float line(float x,float w){float aa=max(fwidth(x),.0001);return (1.-S(w,w+aa,abs(x)))*min(1.,2.4*w/aa);}
 void main(){
   float u=sat(info.x),v=clamp(info.y,-1.,1.),k=info.w,e=abs(v);
   float phase=t-info.z+.55*(noise(6.*P)-.5);
   float show=t<12.?1.-S(6.4,8.74,t):max(1.-S(-.09,.17,phase),S(.04+.64*u,.66+.88*u,rebirth));
   if(show<.002)discard;
   vec3 n=normalize(N),V=normalize(cameraPosition-P),r=reflect(-V,n);
   float nv=sat(abs(dot(n,V))),fr=pow(1.-nv,3.);
   float p=.65*n.y+.38*n.x+.25*r.z+.16*noise(2.1*P);
   float rib=v*(1.12-.37*u)+.08*sin(4.*u+v*3.+k);
   float vein=rib*14.+.26*sin(rib*8.+u*9.);
   float fil=line(fract(vein+.5)-.5,.029)*(.33+.67*sq(cos(rib*13.)));
   float edge=line(1.-e,.008)+line(v,.004)+line(e-.935,.0025);
   float caustic=pow(.5+.5*cos(18.*p+v*4.+u*7.),12.);
   float glint=pow(sat(dot(r,normalize(vec3(-.4,.7,.58)))),27.)+pow(sat(dot(r,normalize(vec3(.7,-.1,.2)))),56.);
   float strip=exp(-46.*abs(r.y+.35*r.x-.18))+exp(-90.*abs(r.z+.26));
   vec3 spectral=tint(p*.72+.24*nv+.5+.25*u);
   vec3 glass=mix(vec3(.009,.013,.16),vec3(.002,.31,.92),sq(sin(6.*p+v+2.*u)));
   vec3 col=glass*(.29+fr*1.89)+spectral*(.029+.28*caustic)+(.19+.81*spectral)*(glint*3.4+strip*1.55);
   vec3 rim=mix(ice,vec3(1.,.72,.32),S(.43,.92,u+.22*sin(k*3.+v*8.)));
   col+=rim*(edge*1.96+fil*(.21+.51*caustic)+.34*exp(-36.*(1.-e)))+fr*ice*.48;
   col+=gold*(.015+.37*exp(-31.*e))*pow(1.-u,2.)*2.;
   float macro=S(4.85,6.96,t)*(1.-S(13.2,16.35,t));
   col*=mix(.2,1.,S(0.,.73,u))*(1.-.967*macro);
   if(t>=12.&&rebirth<.01)col+=vec3(1.,.52,.09)*exp(-abs(phase)*35.)*.85;
   float alpha=sat(.60+fr*.29+fil*.35+edge*.55+strip*.53+glint+.14*caustic);
   gl_FragColor=vec4(col,alpha*show*openF*(1.-.12*rebirth));
 }`,1,2)
 const coil=`
 float turn(){return t*.5+1.08*max(0.,min(t-5.,7.))+.23*sin(t*2.1);}
 vec4 spiral(float arm,float h,float strand,float seed){
   float x=fract(h-.029*t),r=.042*exp(4.14*x);
   float a=arm*PI*.25+log(r)*3.26425+turn();
   float z=2.01-1.26*pow(max(0.,log(.86/r)),1.58)-.52*pow(max(r-.9,0.),1.1)+.12*r*sin(15.*x+arm*2.+t*2.);
   float w=131.*x-6.*t+arm*5.+strand*2.4;
   float d=strand==0.?0.:.124+.024*sin(w*2.);
   if(strand>3.)d+=.052*cos(w*7.+seed*TAU);
   vec3 p=vec3(r*polar(a),z)+d*r*vec3(cos(w)*polar(a-.30),sin(w));
   float g=t<12.?openF:mix(1.-S(12.,14.5,t),1.04*breath(),rebirth);
   float rad=r*(strand==0.?.081:strand<4.?.024:.009)*(.82+.29*seed)*S(0.,.025,x)*S(1.,.96,x);
   return vec4(p,rad)*max(.0001,g);
 }`
 const refraction=`
 varying vec4 nextA,nextB;
 vec3 lens(vec3 v,vec3 n,vec4 adj){
    vec3 inside=refract(-v,n,.71);
    vec3 exitP=normalize(n-2.*inside*dot(n,inside));
    vec3 ray=refract(inside,-exitP,1./.71);
    vec3 to=adj.xyz-exitP;
    float d=length(cross(to,ray))/max(.04,adj.w);
    return (tint(.45*d+.45)*(.52+2.7*exp(-sq((d-.87)*8.)))+.23*pearl)*(1.-S(.92,1.14,d))*step(0.,dot(ray,to));
 }`
 const stars=new T.InstancedBufferGeometry()
 stars.setAttribute('position',new T.BufferAttribute(new Float32Array(30000),3))
 stars.instanceCount=1000
 const micro=add(stars,coil+`
 varying vec3 C;
 void main(){
   float i=float(gl_InstanceID),j=float(gl_VertexID);
   float x=fract(.0001*j-.029*t),r=.025*exp(x*4.65),h=floor(i/8.);
   float a=mod(i,8.)*PI*.25+log(r)*3.26425+turn();
   float b=mod(h,5.)*1.25664+log(r)*6.-t;
   float c=floor(h/5.)*.25133-2.*t+121.*x;
   float z=1.87-1.26*pow(max(0.,log(.86/r)),1.58)-.52*pow(max(r-.9,0.),1.1);
   vec2 v=.31*polar(b)+.074*polar(c)+.022*polar(j*2.4+i);
   vec3 q=vec3(r*(1.+v.x)*polar(a+.29),z+v.y*r);
   vec4 p=viewMatrix*vec4(q,1.);
   gl_Position=projectionMatrix*p;
   float sz=res.y*.002*r/max(.008,-p.z);
   gl_PointSize=clamp(sz,1.,3.);
   C=(mod(h,5.)==0.?gold:ice)*(.0012+.006*S(7.,10.75,t))*S(5.94,6.6,t)*(1.-S(11.85,12.,t))*min(1.,sz*5.);
 }`,`
 varying vec3 C;
 void main(){
  vec2 xy=gl_PointCoord*2.-1.;
  float z=sqrt(max(0.,1.-dot(xy,xy)));
  gl_FragColor=vec4(C*z*(.81+.45*xy.x),1.);
 }`,2,3,T.Points)
 const balls=[]
 for(let j=0;j<3;j++){
  let count=[64,184,270][j],strands=[1,3,12][j],seg=[28,10,5][j]
  balls.push(add(instances(new T.SphereGeometry(1,seg,Math.ceil(seg*.69)),count*8*strands,
   (i,r)=>[i%8,Math.floor(i/8)%count/count,Math.floor(i/8/count)+[0,1,4][j],r()],57+j),coil+(j?'':refraction)+`
   attribute vec4 data; varying vec3 V,N; varying float seed;
   void main(){
    vec4 b=spiral(data.x,data.y,data.z,data.w);
    ${j?'':`nextA=(spiral(data.x,data.y+1./64.,0.,.5)-vec4(b.xyz,0.))/max(.00001,b.w);
    nextB=(spiral(data.x,data.y-1./64.,0.,.5)-vec4(b.xyz,0.))/max(.00001,b.w);`}
    vec3 pos=b.xyz+position*b.w;
    V=cameraPosition-pos; N=normal;seed=data.w;
    gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
   }`,(j?'':refraction)+`
   varying vec3 V,N;varying float seed;
   void main(){
    vec3 n=normalize(N),v=normalize(V),r=reflect(-v,n),l=normalize(vec3(-.51,.77,.49));
    float a=sat(dot(n,v)),f=pow(1.-a,2.2),u=dot(n,l);
    float dots=pow(sat(dot(r,l)),43.);
    vec3 base=seed>.69?vec3(1.,.57,.16):seed>.14?vec3(.09,.64,1.):vec3(.56,.24,1.);
    vec3 irid=tint(.67+.41*r.y+.31*r.x+.2*r.z+seed*.55-.067*t);
    float caustic=pow(sat(1.-abs(u+.48+.15*r.x)),11.);
    float halo=pow(1.-abs(a-.31),21.);
    float bands=exp(-35.*abs(r.y-.42*r.x+.24*sin(r.z*5.+t*.7)))+.66*exp(-17.*abs(r.y-.51));
    vec3 col=base*(.038+.17*sat(u)+2.16*f+.34*pow(a,14.))+(irid+.09)*(caustic*1.86+bands*.7+halo*.68);
    col+=pearl*(7.*dots+1.37*pow(sat(-r.x),23.)+.39*halo)+(.52+.48*irid)*f;
    ${j?'':'col+=lens(v,n,nextA)+lens(v,n,nextB);'}
    float macro=S(4.65,7.1,t)*(1.-S(11.97,12.,t));
    gl_FragColor=vec4(col*(.21+.76*macro)*(.69+.42*seed),1.);
   }`,0,0))
 }
 function curves(n,steps,attrs,v,f,order,points=false){
   let g=new T.InstancedBufferGeometry(),p=[],ix=[]
   for(let j=0;j<=steps;j++){p.push(j/steps,0,0);if(j)ix.push(j-1,j)}
   g.setAttribute('position',new T.Float32BufferAttribute(p,3))
   if(!points)g.setIndex(ix)
   const a=[],rnd=rng(554)
   for(let i=0;i<n;i++)a.push(...attrs(i,rnd))
   g.setAttribute('data',new T.InstancedBufferAttribute(new Float32Array(a),4));g.instanceCount=n
   return add(g,'attribute vec4 data; varying vec3 C;'+v,'varying vec3 C;void main(){gl_FragColor=vec4(C*('+f+'),1.);}',2,order,points?T.Points:T.LineSegments)
 }
 const wires=curves(32,880,i=>[i%8,0,Math.floor(i/8),.5],coil+`
 void main(){
  float x=position.x;
  vec4 b=spiral(data.x,clamp(x,.0001,.9999)+.029*t,data.z,.5);
  C=mix(gold,ice,step(.5,data.z))*(data.z<.5?.88:.21)*S(1.,.95,x);
  gl_Position=projectionMatrix*viewMatrix*vec4(b.xyz,1.);
 }`,'1.',4)
 const lace=`
 void main(){
  float x=position.x,i=data.x,k=data.y,h=data.z;
  float a=x*TAU,r,z,alpha=1.;
  vec3 color=mix(ice,vec3(1.,.66,.24),h);
  if(k<1.){
    float c=x*12.,s=fract(c);
    a+=.36+.14*t+.18*sin(t*1.3+i*TAU)+.22*sin(x*TAU*3.+TAU*i);
    r=2.2+(4.9+.76*sin(i*TAU))*pow(abs(sin(PI*c)),.69);
    z=.26+1.5*sin(i*TAU+3.*PI*s)+1.66*sin(PI*s);
    float g=S(1.14,3.2,t)*(1.-S(12.15,14.45,t));r*=g;z*=g;alpha=g*.18*(1.-S(4.6,6.3,t));
  }else{
    a+=.063*t;
    float s=abs(sin(6.*a)),c=cos(a*12.),b=sin(a*12.);
    if(k==1.){
      r=8.35+(2.29-i*1.92)*(1.-s)+.26*sin(24.*a);
      z=.33+sin(12.*a)*(.33+i)+.16*i;
    }else if(k==2.){
      a-=.14*t;r=5.9+(1.44+i*.48)*sin(a*12.+i*PI*.65);z=1.48*cos(12.*a+i*PI*.65);
    }else if(k==3.){
      r=3.45+i*.74+1.78*abs(c);z=1.63+b*cos(i*TAU);
    }else if(k==4.){
      r=9.25+.48*i+.14*sin(a*72.)*step(.75,i);z=-.29+.6*i;
    }else{
      r=2.36+1.63*(1.-abs(b))+.3*i;z=2.2+.13*cos(a*24.+i*TAU);
    }
    r*=rebirth*breath();z*=rebirth;alpha=rebirth*(.23+.75*pow(abs(sin(12.*a+i+t)),4.));
  }
  C=color*alpha*(.8+.42*cos(x*TAU*12.-t*3.+i*4.));
  vec4 p=viewMatrix*vec4(r*polar(a),z,1.);
  gl_Position=projectionMatrix*p;
  #ifdef GEMS
    float spark=pow(max(0.,cos(12.*a+i*6.-t*3.)),18.);
    gl_PointSize=clamp(res.y*(.02+.028*spark+data.w*.043)/max(.12,-p.z),1.6,27.);
    C*=2.1+7.*spark;
  #endif
 }`
 const rings=[]
 for(let pts of [false,true])rings.push(curves(53,pts?240:1200,(i,r)=>i<18?[i/18,0,r(),r()]:[i%7/7,1+Math.floor((i-18)/7),i%3?.92:.06,r()],(pts?'\n#define GEMS\n':'')+lace,pts?'sq(sat(1.-length(gl_PointCoord-.5)*2.))':'1.',5,pts))
 const jewels=curves(2,23,i=>[i,0,0,0],`
 void main(){
   float i=round(position.x*23.),a=i*PI/12.-.063*t;
   float s=mod(i,2.),r=mix((10.65-2.21*s)*breath(),4.9+1.18*s,data.x);
   vec3 p=vec3(r*polar(a+data.x*PI/24.),1.1+1.8*data.x)*rebirth;
   vec4 v=viewMatrix*vec4(p,1.);
   float glint=pow(.5+.5*cos(i*2.61799+t*3.4),6.);
   gl_Position=projectionMatrix*v;
   gl_PointSize=res.y*(.93+1.38*glint)/max(.1,-v.z);
   C=mix(gold,ice,s)*(.65+4.9*glint)*rebirth;
 }`,'S(.49,.17,length(gl_PointCoord-.5))*(exp(-12.*length(gl_PointCoord-.5))+.72*exp(-100.*min(abs(gl_PointCoord.x-.5),abs(gl_PointCoord.y-.5))-8.*length(gl_PointCoord-.5)))',8,true)
 const stream=`
 vec3 orbit(float a,float k,float w){
   float b=6.*a-t*.87, c=k+3.*a+t*1.22;
   float r=(8.12+.47*sin(b)+w*cos(c)+.23*cos(12.*a+t*.8))*mix(1.,breath(),rebirth);
   return vec3(r*polar(a),1.48*sin(b*.5)+w*sin(c)*1.3+.4*cos(b*2.));
 }
 vec3 flight(float a,float phase,float w,float d,float x,vec3 p){
   float s=S(12.+d,16.6+d,t);
   float ang=a+2.25*s+(t-12.)*(.19+.10*w)+x;
   vec3 q=orbit(ang,phase,w);
   vec3 turn=p;turn.xy=rot(ang-a)*p.xy;
   return mix(turn,q,s)+sin(s*PI)*vec3((.3+w)*polar(ang+phase),2.4+w*sin(ang*4.+t*2.));
 }`
 const ribbons=add(instances(new T.PlaneGeometry(1,1,360,12),48,(i,r)=>[i*TAU/12,Math.floor(i/12)*1.571,r(),r()],234),stream+`
 attribute vec4 data;varying vec3 C;varying vec2 tc;
 void main(){
  float u=uv.x,v=uv.y*2.-1.,a=data.x+.6+.22*data.z,b=data.y,k=data.w;
  float tail=(u-1.)*(.5+1.18*k)*S(12.,16.,t);
  float w=.44+k*.96+v*(.06+.18*k)*sin(PI*u);
  vec3 p=flight(a,b+.36*v,w,.44+data.z,tail,vec3(3.4*polar(a),.86));
  C=(b<1.?gold:b<2.?iris:ice)*S(12.4+data.z,15.,t)*(.58+.42*k);
  tc=uv;
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
 }`,`
 varying vec3 C;varying vec2 tc;
 void main(){
  float u=sat(tc.x),v=sat(tc.y),x=TAU*(v*6.+.21*sin(9.*u-t*3.));
  float light=pow(abs(2.*v-1.),16.)+.63*pow(.5+.5*cos(x),7.);
  gl_FragColor=vec4(C*(.076+light)*(.33+.67*u)*pow(max(0.,sin(PI*u)),.54)*(.57+.43*sq(sin(8.*u+v*3.-4.*t))),1.);
 }`,2,6)
 function wing(){
  const xyz=[],idx=[]
  for(let k=-3;k<=3;k++){
   let n=Math.abs(k)==3?15:k?48:12,m=Math.abs(k)==3?1:k?10:6,o=xyz.length/3
   for(let j=0;j<=n;j++)for(let i=0;i<=m;i++){
    xyz.push(i/m,j/n,k)
    let a=o+j*(m+1)+i
    if(i*j)idx.push(a-m-2,a-m-1,a,a,a-1,a-m-2)
   }
  }
  let g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));g.setIndex(idx);return g
 }
 const flock=add(instances(wing(),1350,(i,r)=>[r()*TAU,r(),r(),r()],455),petal+stream+`
 attribute vec4 data; varying vec4 coord; varying float shine;
 void main(){
   float a=data.x,h=data.y,k=data.z,b=data.w;
   float u=.23+.77*h,layer=floor(b*3.);
   float A=floor(a*12./TAU)*TAU/12.+mod(layer,2.)*PI/12.;
   float start=shed(u,A)+.59*fract(k*16.);
   vec3 p=leaf(u,(fract(12.*a/TAU)-.5)*1.6,A,layer,b,1.);
   float angle=atan(p.y,p.x);
   float w=(.22+k*1.39);
   vec3 q=flight(angle,b*TAU,w,start-11.83,0.,p);
   float dt=t-start,g=S(0.,.54,dt),id=float(gl_InstanceID),heroic=(1.-step(5.,id))*(1.-S(13.8,16.48,t));
   if(id<5.){
     vec3 hero=vec3(rot(-.39)*vec2(3.22+.32*sin(2.*id),(id-2.)*1.61),2.98+.48*sin(id*3.77)+.6*(t-13.));
     q=mix(hero,q,S(13.16,15.8,t));g=S(12.03,12.84,t);
   }
   float phase=TAU*b+2.*t;
   q+=g*vec3(.36*cos(phase+4.*h),.38*sin(phase*1.1+k*6.),.46*sin(phase*1.56));
   float sc=g*(mix(.068+.228*pow(b,3.),.52+.14*cos(id*3.),heroic))*(1.-.36*rebirth);
   float x=position.x,y=position.y,l=position.z,side=sign(l);
   vec2 end;
   if(abs(l)<.5){
    end=vec2((x-.5)*(.032+.073*sin(PI*y)+.088*exp(-sq((y-.92)*20.))),y*.92-.49);
   }else if(abs(l)>2.5){
    end=vec2(.24*y*y+.012*(x-.5),.37+.35*y);
   }else{
    float r=abs(l)<1.5?.32+.51*y+1.03*exp(-sq((y-.47)*3.54))-.115*exp(-sq((y-.21)*6.)):
      .94-.37*y*y+.27*exp(-sq((y-.58)*23.));
    float angleW=abs(l)<1.5?1.44-1.59*y:-.10-1.31*y;
    end=vec2(.022,.012)+x*polar(angleW)*(r+.031*sin(46.*y));
   }
   float flap=mix(.4+.72*sin((10.+5.*h)*t+TAU*b),.24+.77*sin((t-13.)*10.+id*2.8+.53),heroic)+.16*end.y;
   vec3 local=vec3(end.x*(l==0.?1.:side*cos(flap)),end.y,end.x*sin(flap));
   local.xy=rot(mix(angle-PI*.33+.43*sin(phase),.37*sin(phase)+.24*(id-2.),heroic))*local.xy;
   local.xz=rot((1.26-.96*heroic)*cos(phase*.64))*local.xz;
   local.yz=rot(mix(.41+.64*cos(phase+6.*k),1.04+.16*sin(phase),heroic))*local.yz;
   local.xy=rot(1.18*heroic)*local.xy;
   coord=vec4(x,y,abs(l),b);shine=.6+.4*sq(sin(phase*1.49));
   gl_Position=projectionMatrix*viewMatrix*vec4(q+local*sc,1.);
 }`,`
 varying vec4 coord; varying float shine;
 void main(){
   float u=sat(coord.x),v=sat(coord.y),k=coord.z,b=coord.w;
   float w=v*7.+.29*sin(5.*u+v*3.);
   float cell=sin(w*PI), vein=pow(abs(cos(w*PI)),15.);
   float border=u+.037*sq(cell);
   vec3 c=mix(iris,ice,.56+.43*sin(4.*u-3.*v+b*6.));
   if(b<.28)c=mix(gold,vec3(1.,.24,.056),v);
   c*=.043+1.23*sq(cell)*sin(PI*u);
   c+=mix(gold,pearl,b)*(.36*vein+.83*exp(-sq((border-.7)*35.)));
   c=mix(c,vec3(.005,.012,.051),S(.73,.795,border));
   float eye=length(vec2(u-.61,(v-.483)*1.34));
   c=mix(c,vec3(.006,.04,.113)+gold*1.37*exp(-sq((eye-.079)*90.))+ice*exp(-sq(eye*43.)),1.-S(.083,.102,eye));
   c+=vec3(1.,.78,.46)*(1.9*exp(-sq((u-.968)*64.))+2.4*exp(-sq((border-.894)*38.))*pow(abs(cell),4.)+1.66*pow(1.-u,3.));
   if(k<.5||k>2.5)c=gold*(.11+pow(abs(2.*u-1.),3.)+exp(-sq((u-.56)*16.)));
   gl_FragColor=vec4(c*shine*1.32,1.);
 }`,0,1)
 const fields=[]
 for(let j=0;j<4;j++){
  let n=[12500,17000,67000,44000][j],arr=new Float32Array(4*n),r=rng(261+j)
  for(let i=0;i<arr.length;i++)arr[i]=r()
  let geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.BufferAttribute(new Float32Array(3*n),3))
  geo.setAttribute('data',new T.BufferAttribute(arr,4))
  fields.push(add(geo,'\n#define FIELD '+j+'\n'+stream+coil+`
  attribute vec4 data;varying vec3 C;varying float blur;
  void main(){
   float h=data.x,b=data.y,k=data.z,w=data.w,a=h*TAU;
   vec3 q;
   float size,light;
   C=mix(ice,pearl,b);
   if(k<.32)C=mix(gold,pearl,k);
   float twinkle=pow(.5+.5*cos(t*(1.+5.*w)+254.*b),6.);
   #if FIELD==0
     float y=2.*k-1.;
     q=vec3(sqrt(1.-y*y)*polar(a),y)*(37.+68.*b);
     size=(.039+.23*pow(w,15.));light=(.38+2.6*twinkle)*S(.7,3.,t);
   #elif FIELD==1
     float f=1.-exp(-max(t-1.037,0.)*(.5+1.8*b));
     float r=(.025+9.3*pow(k,2.))*(1.-S(.07,1.04,t))+f*(1.6+18.*b);
     q=vec3(r*polar(a+t*.44+b*2.+k*4.*(1.-f)),r*(k-.5)*1.3);
     q+=f*vec3(.37*cos(a*9.+t),.52*sin(t+a*12.),sin(t*2.+a*9.));
     size=.008+.043*pow(w,6.);light=(.08+twinkle*1.65)*mix(.035,.79,S(.67,1.08,t))*(1.-S(3.,9.,t));
   #elif FIELD==2
     vec4 bead=spiral(floor(h*8.),b,4.+k*13.,w);
     q=bead.xyz+length(bead.xy)*(.062+.35*pow(w,6.))*vec3(sin(a*90.),cos(k*162.),cos(b*468.));
     size=length(bead.xy)*(.0035+.009*pow(w,8.)); light=(.036+.88*twinkle)*openF*(.16+.84*S(6.,8.,t)*(1.-S(11.95,12.,t)));
   #else
     float d=.37+1.66*b;
     q=flight(a,TAU*k,d,.38+1.4*w,0.,vec3((2.+k*4.)*polar(a),1.9));
     q+=pow(w,4.)*vec3(2.4*cos(h*173.+t),2.3*sin(244.*b+t),2.*cos(62.*k+t));
     size=.015+.062*pow(b,14.);light=(.13+1.2*twinkle)*S(12.17,14.55,t);
   #endif
   vec4 p=viewMatrix*vec4(q,1.);
   float z=max(.01,-p.z),d0=res.y*size/z;
   blur=clamp(abs(1.-focus/z)*.004*res.y-.9,0.,.043*res.y);
   #if FIELD==0
    blur=0.;
   #endif
   gl_PointSize=clamp(d0+blur,1.55,98.);
   C*=light*min(1.,pow(d0/gl_PointSize,1.74))*S(.04,.26,z)*3.;
   gl_Position=projectionMatrix*p;
  }`,`
  varying vec3 C;varying float blur;
  void main(){
    float r=length(gl_PointCoord-.5)*2.;
    gl_FragColor=vec4(C*mix(exp(-5.*r*r),(.34+.35*pow(r,5.))*(1.-S(.84,1.,r)),S(2.,13.,blur)),1.);
  }`,2,7,T.Points))
 }
 const star=add(new T.IcosahedronGeometry(1,4),`varying vec3 n;void main(){
   n=normal;float radius=.077*(1.-.81*S(.48,1.,t))+.36*burst;
   gl_Position=projectionMatrix*viewMatrix*vec4(normal*radius,1.);
 }`,`varying vec3 n;void main(){gl_FragColor=vec4(vec3(16.,12.,7.)*(1.+n.x*.4),1.);}`,0,1)
 const target=(s,samples=0)=>new T.WebGLRenderTarget(Math.ceil(W/s),Math.ceil(H/s),{type:T.HalfFloatType,samples,depthBuffer:!!samples})
 const base=target(1,4),mips=Array.from({length:6},(_,i)=>target(2**(i+1)))
 const quad=new T.Mesh(plane),screen=new T.Scene()
 screen.add(quad);quad.frustumCulled=false
 function post(f){return material('varying vec2 coord;void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}','varying vec2 coord;uniform sampler2D src;'+f,{depthWrite:false,depthTest:false})}
 set('src',base.texture)
 mips.forEach((m,i)=>set('m'+i,m.texture))
 const down=post(`
 void main(){
   vec2 d=1./vec2(textureSize(src,0));
   vec3 s=texture2D(src,coord).rgb*4.;
   for(int i=0;i<4;i++)s+=texture2D(src,coord+d*vec2((i&1)*2-1,(i>>1)*2-1)*1.16).rgb;
   gl_FragColor=vec4(s*.125,1.);
 }`)
 const finish=post(`
 uniform sampler2D m0,m1,m2,m3,m4,m5;
 void main(){
   vec2 uv=coord,q=uv-.5;
   vec2 d=q*dot(q,q)*(.003+.03*crossing);
   vec3 c=vec3(texture2D(src,uv+d).r,texture2D(src,uv).g,texture2D(src,uv-d).b);
   c+=.33*(.12*texture2D(m0,uv).rgb+.105*texture2D(m1,uv).rgb+.14*texture2D(m2,uv).rgb+.22*texture2D(m3,uv).rgb+.265*texture2D(m4,uv).rgb+.29*texture2D(m5,uv).rgb);
   vec2 p=(q-center.xy*.5)*vec2(res.x/res.y,1.);
   float r=length(p),a=atan(p.y,p.x);
   float spark=(1.-S(.64,1.,t)*.74)*(1.-S(1.02,1.46,t));
   float glow=spark*.92+burst*6.+crossing*4.+rebirth*.47;
   float streak=exp(-abs(p.y)*580./(1.+burst*2.)-abs(p.x)*5.)+.17*exp(-abs(p.y)*111.-abs(p.x)*3.);
   float rays=pow(abs(cos(a*6.+.23*t)),31.)+.26*pow(abs(cos(19.*a-t)),7.);
   vec3 hot=mix(vec3(1.,.72,.39),vec3(.46,.81,1.),S(1.,1.7,t));
   c+=hot*glow*(.00053/(r*r+.000009)+streak+.49*rays*exp(-r*13.));
   c+=mix(ice,pearl,.34)*(burst*.82+crossing*2.5)*exp(-r*3.);
   c+=pearl*2.6*pow(crossing,10.);
   float ring=abs(r-1.1*max(t-1.04,0.));
   c+=vec3(.46,.7,1.)*exp(-92.*ring)*S(1.03,1.1,t)*(1.-S(1.18,1.74,t))*.62;
   c*=.66*(1.-.97*dot(q,q));
   c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
   c=pow(max(c,vec3(0)),vec3(.51));
   c+=(hash(vec3(gl_FragCoord.xy,t*60.))-.5)*.009;
   gl_FragColor=vec4(c,1.);
 }`)
 function pass(m,dst,src){
   set('src',src.texture);quad.material=m;renderer.setRenderTarget(dst);renderer.render(screen,cam)
 }
 return {gl:renderer.getContext(),draw(t){
   let [,r,a,z,x,y,h,roll]=track(t)
   cam.position.set(r*cos(a),r*sin(a),z);cam.up.set(-cos(a),-sin(a),0)
   const aim=new T.Vector3(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),h)
   cam.lookAt(aim);cam.rotateZ(roll);cam.updateMatrixWorld()
   let reb=ease(16.6,20.58,t),seed=new T.Vector3(0,0,t<9||t>=12?0:-5.7).project(cam)
   const hit=Math.exp(-Math.abs(t-1.067)*(t<1.067?49:6.8)),flash=Math.exp(-(((t-12)*5.6)**2))
   set('center',t>11&&t<12.8?new T.Vector3():seed);set('t',t);set('focus',cam.position.distanceTo(aim))
   set('openF',ease(1.04,1.94,t));set('rebirth',reb);set('burst',hit);set('crossing',flash)
   star.visible=t<1.77;micro.visible=t>=6&&t<12
   const core=t>1.05&&(t<14.42||reb>.01)
   for(let o of [...balls,wires,fields[2]])o.visible=core
   petals.visible=rings[0].visible=rings[1].visible=t>1.07&&(t<8.84||t>=12&&t<14.5||reb>.04)
   fields[1].visible=t<9
   jewels.visible=reb>.03
   ribbons.visible=flock.visible=fields[3].visible=t>=12
   renderer.setRenderTarget(base);renderer.clear();renderer.render(scene,cam)
   mips.forEach((dst,i)=>pass(down,dst,i?mips[i-1]:base))
   pass(finish,null,base)
 }}
}
