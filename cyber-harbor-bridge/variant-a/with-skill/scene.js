import * as T from 'three'
const {PI,sin,cos,abs,min,max,pow,floor}=Math, tau=2*PI, V=T.Vector3, v=(...p)=>new V(...p)
const rand=s=>()=>((s=Math.imul(s,1664525)+1013904223>>>0)/4294967296)
const sat=x=>min(1,max(0,x)), smooth=x=>sat(x)**2*(3-2*sat(x)), mul=(c,k)=>c.map(a=>a*k)
const ice=[.2,1.2,1.6],pink=[1.6,.09,.55],white=[1.6,1.8,2],gold=[1.5,.72,.26],blue=[.25,.42,1.4]
window.initFilm=async(W,H)=>{
const renderer=new T.WebGLRenderer({alpha:false}),gl=renderer.getContext()
renderer.setSize(W,H)
renderer.debug.onShaderError=(g,p,a,b)=>{throw Error(g.getProgramInfoLog(p)+g.getShaderInfoLog(a)+g.getShaderInfoLog(b))}
const scene=new T.Scene(),cam=new T.PerspectiveCamera(50,W/H,.25,1400),mirror=cam.clone()
const target=k=>new T.WebGLRenderTarget(W/k,H/k,{generateMipmaps:true,minFilter:T.LinearMipMapLinearFilter})
const main=target(1),ref=target(2), U={},uniform=(k,value)=>U[k]={value}
uniform('frame',main.texture);uniform('reflection',ref.texture)
uniform('res',new T.Vector2(W,H))
for(let k of ['time','cut','title','fade'])uniform(k,0)
const canvas=(w,h,f,wrap=true)=>{
 let a=document.createElement('canvas');a.width=w;a.height=h;f(a.getContext('2d'))
 let t=new T.CanvasTexture(a)
 if(wrap)t.wrapS=t.wrapT=T.RepeatWrapping
 return t
}
uniform('typeMap',canvas(900,150,c=>{
 c.fillStyle='#65f9ff';c.fillRect(1,6,105,4)
 for(let i=0;i<3;i++){c.fillStyle=i==2?'#ff3688':'white';c.fillRect(114+i*11,6,6,4)}
 c.fillStyle='white'; c.font='bold 52px sans-serif';c.letterSpacing='5px'
 c.fillText('CYBER HARBOR BRIDGE',0,73)
 c.fillStyle='#a9efff';c.font='40px sans-serif';c.letterSpacing='2px'
 c.fillText('— Procedural Three.js',0,129)
},false))
let r=rand(15)
uniform('grain',canvas(512,512,c=>{
 let a=c.createImageData(512,512)
 for(let i=0;i<a.data.length;i+=4){for(let j=0;j<3;j++)a.data[i+j]=r()*256;a.data[i+3]=255}
 c.putImageData(a,0,0)
}))
uniform('cloud',canvas(1024,1024,c=>{
 for(let n=4;n<=512;n*=2){
 let a=document.createElement('canvas');a.width=a.height=n
 let b=a.getContext('2d')
 for(let j=0;j<n*n;j++){b.fillStyle='hsl(0,0%,'+r()*100+'%)';b.fillRect(j%n,j/n|0,1,1)}
 c.globalAlpha=n==4?1:.35*(4/n)**.22
 c.drawImage(a,0,0,1024,1024)
 }
}))
uniform('rings',canvas(512,512,c=>{
 c.fillStyle='#808080';c.fillRect(0,0,512,512)
 for(let i=0;i<450;i++){
 let x=r()*512,y=r()*512,d=2+r()*13
 for(let j=0;j<2;j++){
 c.strokeStyle='rgba('+(j?'0,0,0':'255,255,255')+','+(1-d/16)*.8+')'
 c.beginPath();c.arc(x,y,d+j,0,tau);c.stroke()
 }}
}))
uniform('windows',canvas(512,512,c=>{
 c.fillStyle='black';c.fillRect(0,0,512,512)
 for(let y=0;y<512;y+=8){
 let a=r()**2
 for(let x=0;x<512;x+=6){
 if(r()<.45)continue
 c.fillStyle=['#5aaaff','#87faff','#ffbe83','#e5ccff'][r()*4|0]
 c.globalAlpha=.1+a*r()
 c.fillRect(x,y,4,4)
 }}
}))
const header=`
uniform float time,cut,title,fade;
uniform vec2 res;
uniform sampler2D frame,reflection,grain,rings,cloud,windows,typeMap;
varying vec3 col,pos;
varying vec2 uv0;
vec3 haze(vec3 d){
 float p=.5+.5*sin(d.x*6.+d.z*2.);
 return mix(vec3(.085,.32,.49),vec3(.46,.17,.41),p);
}
`
function mesh(geo,vs,fs,order,extra={},group=scene){
 let m=new T.ShaderMaterial({uniforms:U,vertexShader:header+vs,fragmentShader:header+fs,side:T.DoubleSide,...extra})
 let o=new T.Mesh(geo,m);group.add(o);o.frustumCulled=false;o.renderOrder=order;return o
}
const screen=`void main(){uv0=uv;gl_Position=vec4(position.xy,1.,1.);}`, flat={depthWrite:false,depthTest:false}
mesh(new T.PlaneGeometry(2,2),`void main(){
 pos=vec3(position.xy/vec2(projectionMatrix[0][0],projectionMatrix[1][1]),-1.)*mat3(viewMatrix);
 gl_Position=vec4(position.xy,1.,1.);}`,`void main(){
 vec3 d=normalize(pos);
 vec2 p=.5+.43*d.xz/(1.+max(d.y,-.11)*1.5)+vec2(.0008*time,0.);
 float h=max(0.,d.y),n=texture2D(cloud,p).r-.5;
 vec3 sky=mix(vec3(.012,.021,.073),haze(d),exp(-5.*h)*(.83+1.06*n));
 sky+=vec3(.04,.075,.14)*smoothstep(-.12,.31,n);
 gl_FragColor=vec4(sky,1.);
}`,-10,flat)
const solidVS=`
attribute vec3 tint;
void main(){
 pos=position;uv0=uv;
 float dist=length(pos-cameraPosition);
 col=mix(tint,haze((pos-cameraPosition)/dist)*.54,1.-exp(-.00165*dist));
 gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
}`
const solidFS=`void main(){
 if(pos.y<cut)discard;
 vec3 c=col;
 if(uv0.x>0.)c+=texture2D(windows,uv0).rgb*1.13;
 gl_FragColor=vec4(c,1.);
}`
const lightVS=`
attribute vec3 tint,other;
attribute vec2 size;
void main(){
 vec4 a=projectionMatrix*viewMatrix*vec4(position,1.),b=projectionMatrix*viewMatrix*vec4(other,1.);
 vec2 dir=(a.xy*b.w-b.xy*a.w)*res;
 float w=size.x*res.y*projectionMatrix[1][1]*.5/max(.1,a.w);
 
 if(size.x<0.){
 float l=max(-size.x*res.y/720.,size.y*res.y/max(1.,a.w));
 a.xy+=uv*l*a.w/res;
 col=tint;
 }else{
 a.xy+=vec2(-dir.y,dir.x)*inversesqrt(dot(dir,dir)+.0001)*uv.y*max(1.1*a.w,size.x*res.y*projectionMatrix[1][1]*.5)/res;
 col=tint*min(1.,w/1.1)*exp(-.00095*abs(a.w));
 }
 pos=position;uv0=size.x<0.?uv:vec2(0.,uv.y*uv.x);
 gl_Position=a;
}`
const lightFS=`void main(){
 if(pos.y<cut)discard;
 float f=max(0.,1.-dot(uv0,uv0));
 gl_FragColor=vec4(col*f,1.);
}`
const add={blending:T.AdditiveBlending,transparent:true,depthWrite:false}
function batch(){
 let data=[],lines=[]
 
 function face(a,b,c,d,C,u=-1,w=0,h=0){
 data.push(...a,u,0,...C,...b,u+w,0,...C,...c,u+w,h,...C,...d,u,h,...C)
 }
 function box(x,y,z,w,h,d,C,u=-1){
 let a=x-w/2,b=x+w/2,l=y-h/2,t=y+h/2,f=z+d/2,g=z-d/2
 for(let [i,j,k,m,q] of [[a,f,b,f,1],[b,g,a,g,.73],[a,g,a,f,.62],[b,f,b,g,.49]])
 face([i,l,j],[k,l,m],[k,t,m],[i,t,j],mul(C,q),u,u>0?(abs(k-i)+abs(m-j))*.009:0,h*.006)
 face([a,t,g],[a,t,f],[b,t,f],[b,t,g],mul(C,1.45))
 face([a,l,g],[a,l,f],[b,l,f],[b,l,g],mul(C,.39))
 }
 function line(a,b,w,C,D=C){
 const p=(x,y,s,c)=>[...x,x===a?1:-1,s,...c,...y,w,0]
 lines.push(...p(a,b,-1,C),...p(a,b,1,C),...p(b,a,-1,D),...p(b,a,1,D))
 }
 function dot(a,w,C,d=0){
 for(let [x,y] of [[-1,-1],[1,-1],[1,1],[-1,1]])lines.push(...a,x,y,...C,...a,-w,d)
 }
 function build(arr,lit){
 let g=new T.BufferGeometry(),stride=lit?13:8,n=arr.length/stride
 let buf=new T.InterleavedBuffer(new Float32Array(arr),stride)
 for(let [k,s,i] of [['position',3,0],['uv',2,3],['tint',3,5],...(lit?[['other',3,8],['size',2,11]]:[])])
 g.setAttribute(k,new T.InterleavedBufferAttribute(buf,s,i))
 let idx=[]
 for(let i=0;i<n;i+=4)idx.push(i,i+1,i+2,i,i+2,i+3)
 g.setIndex(idx)
 return lit?mesh(g,lightVS,lightFS,3,add):mesh(g,solidVS,solidFS,0)
 }
 return {box,face,line,dot,finish:()=>[build(data,false),build(lines,true)]}
}
const steel=[.074,.14,.24],dark=[.014,.028,.062],edge=[.12,.29,.4]
function city({box,line,dot,finish}){
 let r=rand(94)
 for(let j=0;j<3;j++)for(let i=0;i<92;i++){
 let x=(i-46)*14,z=-210-j*67-r()*45
 if(abs(x)>376){z+=r()*430}
 let w=8+r()*15,h=10+pow(r(),2)*(44+j*25),d=9+r()*14,C=[pink,ice,blue,gold][r()*4|0]
 box(x,h/2,z,w,h,d,mul(dark,.4+r()),1+r())
 if(r()<.6)box(x,h+2,z,w*.67,4,d*.6,steel)
 if(r()<.36){
 line([x-w/2,h,z+d/2],[x+w/2,h,z+d/2],.55,C)
 line([x-w/2,h,z+d/2],[x-w/2,h*.42,z+d/2],.38,C)
 }
 if(r()<.35){
 box(x,h+5,z,.53,11,.53,dark)
 dot([x,h+11,z],3,pink)
 }
 for(let k=0;k<3;k++)dot([x+w*r(),2,z+15],5,r()>.5?gold:ice)
 }
 finish()
}
city(batch())
function bridge({box,line,dot,face,finish}){
 box(0,14.2,0,800,3.55,24,dark)
 for(let s of [-1,1]){
 let z=s*12,C=s==1?ice:pink
 for(let y of [12.5,15.8,16.9])box(0,y,z,800,.35,.5,edge)
 for(let x=-400;x<400;x+=5){
 line([x,12.6,z],[x+2.5,15.7,z],.36,steel)
 line([x+2.5,15.7,z],[x+5,12.6,z],.36,steel)
 box(x,16.4,z,.14,1,.15,steel)
 }
 for(let x=-400;x<400;x+=20){
 for(let [y,c] of [[12.55,blue],[15.7,pink],[16.88,C]])line([x,y,z+s*.31],[x+20,y,z+s*.31],.43,c)
 box(x,19,s*11.5,.15,6,.15,steel)
 line([x,22,s*11.5],[x,22.55,s*9.9],.21,edge)
 line([x,22.55,s*9.9],[x,22.55,s*8.55],.33,white)
 dot([x,22.55,s*9.2],5,[.18,.37,.5],1.65)
 }
 for(let x=206;x<400;x+=35){
 box(x*s,6.2,0,4,13,18,steel)
 box(x*s,1,0,7,2,21,dark)
 }
 }
 for(let X of [-102,102]){
 box(X,1,0,17,2.6,43,dark)
 box(X,2.7,0,13,1.8,40,steel)
 for(let s of [-1,1]){
 let C=s>0?ice:pink,z=y=>s*(16.8-y*.131)
 box(X,6.4,s*16,9,7,7,steel)
 line([X-8,2,s*21.6],[X+8,2,s*21.6],.6,C)
 for(let k of [-1,1]){
 let p=(y,i,j)=>[X+i*(3.55-.016*y),y,z(y)+j*(2.32-y*.01)]
 face(p(7,k,-1),p(7,k,1),p(90,k,1),p(90,k,-1),k==1?steel:edge)
 face(p(7,-1,k),p(7,1,k),p(90,1,k),p(90,-1,k),dark)
 for(let y=8;y<89;y+=3){
 line(p(y,k*1.02,s*1.02),p(y+2.88,k*1.02,s*1.02),1.04,k<0?C:pink)
 line(p(y,k*1.02,-s),p(y+2.91,k*1.02,-s),.51,k<0?pink:ice)
 line(p(y,k*1.02,s),p(y,k*1.02,-s),.15,edge)
 }
 for(let i=0;i<19;i++){
 let y=49+1.92*i,x=X+k*(11+4.7*i),a=[X+k*2.4,y,z(y)],b=[x,16,s*12]
 line(a,b,.26,mul(C,.85),mul(C,.56))
 dot(b,3,C,.36)
 }
 }
 for(let y of [11,47,86,88,90]){
 box(X,y,z(y),7.8-.029*y,.66,5.1-y*.02,steel)
 line([X-2.7,y+.39,z(y)+s*1.85],[X+2.7,y+.39,z(y)+s*1.85],.49,white)
 }
 box(X,93,z(90),.36,6,.36,dark)
 dot([X,96,z(90)],5,pink,.8)
 dot([X,88,z(88)+2*s],26,mul(C,.19),6)
 }
 for(let y of [43,84]){
 box(X,y,0,4.6,3.2,2*abs(16.8-.131*y),steel)
 for(let k of [-1,1]){
 line([X+k*2.36,y+1.2,-10],[X+k*2.36,y+1.2,10],.31,ice)
 for(let s of [-1,1])line([X+k*2.36,y-1,5*s],[X+k*2.36,y-9,(y==43?11:7)*s],1.5,steel)
 }}
 }
 finish()
}
bridge(batch())
const surfaces=[]
for(let road of [0,1]){
 let g=new T.PlaneGeometry(road?800:1800,road?24:1800).rotateX(-PI/2).translate(0,road*16.01,0)
 surfaces.push(mesh(g,`void main(){pos=position;gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);}`,`
 #define ROAD ${road}
 void main(){

 vec2 uv=gl_FragCoord.xy/res;
 
 vec2 p=pos.xz;
 float n=texture2D(grain,p*.11).g;
 #if ROAD
 vec2 a=texture2D(grain,p*vec2(.033,.004)).rg-.5;
 vec3 c=textureLod(reflection,vec2(uv.x,1.-uv.y)+a*vec2(.016,.056),1.).rgb;
 c=c*vec3(.46,.5,.56)*(.6+n)+vec3(.018,.029,.057);
 float z=abs(pos.z);
 if(abs(z-10.9)<.11||abs(z-.16)<.085)c+=vec3(.34,.51,.56);
 if(abs(mod(z+.1,3.6)-.1)<.085&&mod(p.x,6.)<3.)c+=vec3(.5,.57,.65);
 c+=.13*vec3(.8,.1,.38)*pow(z/12.,5.);
 #else
 vec2 b=texture2D(grain,p*vec2(.009,.054)+vec2(.012,-.032)*time).rg-.5;
 vec2 a=texture2D(grain,p*vec2(.002,.015)-time*.009).rg-.5;
 float ripple=texture2D(rings,p*.103).r-.5;
 vec2 delta=(b*.68+a*.77+ripple)*vec2(.045,.14);
 vec2 q=vec2(uv.x,1.-uv.y)+delta;
 vec3 c=textureLod(reflection,q,abs(delta.y)*16.).rgb*.92+
 textureLod(reflection,q+delta*.15,2.).rgb*.32;
 c=c*vec3(.82,.87,.97)*(.7+n*.38+b.y*.42)+vec3(.003,.016,.038);
 c+=vec3(.16,.38,.57)*(abs(ripple)+max(0.,a.y+b.y-.42)*.37);
 #endif
 gl_FragColor=vec4(c,1.);
 }`,2))
}
function traffic({line,face,box,dot,finish},t,deck){
 let r=rand(18)
 for(let s of [-1,1])for(let i=0;i<55;i++){
 let z=s*(1.8+i%3*3.6),x=s*((i*11+r()*5+t*(25+i%3*4))%600-300),c=r()>.55?steel:dark
 if(deck&&s>0&&i%3==0)continue
 box(x,16.47,z,4.61,.53,1.94,c)
 box(x,16.77,z,4.45,.12,1.89,mul(c,1.4))
 box(x-.31*s,17,z,1.94,.45,1.56,dark)
 box(x-.33*s,17.28,z,2,.09,1.66,edge)
 for(let k of [-1,1]){
 let X=x+k*s*2.35,C=k==1?white:pink
 for(let j of [-1,1]){
 let a=[X,16.68,z+j*.81]
 line(a,[X,16.68,z+j*.32],.19,C)
 dot(a,3,mul(C,.8),.34)
 dot(a,7,mul(C,.115),1.4)
 line(a,[X-s*(k<0?15:8),16.51,z+j*.81],.16,k<0?pink:ice,[0,0,0])
 box(x+1.43*k,16.32,z+j*.93,.69,.61,.23,[.004,.009,.013])
 if(k==1){
 let a=[x-1.36*s,17.28,z+j*.8],b=[x+.7*s,17.28,z+j*.8],d=[x+1.6*s,16.83,z+j*.89],e=[x-2.08*s,16.83,z+j*.89]
 face(a,b,d,e,[.016,.04,.09])
 line(a,b,.043,edge);line(b,d,.044,edge);line(a,e,.04,steel)
 line([x-1.87*s,16.28,z+j*.982],[x+1.88*s,16.28,z+j*.982],.044,mul(ice,.68))
 }
 }
 line([X,16.25,z-.74],[X,16.25,z+.74],.09,C)
 face([x+s*(k*1.01-.33),17.29,z-.8],[x+s*(k*1.01-.33),17.29,z+.8],[x+s*(k*1.83-.25),16.83,z+.89],[x+s*(k*1.83-.25),16.83,z-.89],dark)
 }}
 for(let X of [-102,102])for(let s of [-1,1])for(let k of [-1,1]){
 let y=9+(t*40%80)
 for(let j=0;j<4;j++,y-=1.3){
 let z=s*(16.8-.131*y),x=X+k*(3.76-.016*y)
 line([x,y,z-2],[x,y,z+2],.62,mul(j?ice:white,1-j*.23))
 }
 }
 return finish()
}
function swarm({dot,finish},t){
 for(let i=0;i<432;i++){
 let j=i%72,u=j/72,a=u*tau,l=i/72|0,h=(t-4)*.26-.21*u
 let b=a*1.6+t+l*1.0472,x=120-20*(t-4)+cos(b)*48,y=21+max(0,h)*103+sin(b*2)*7+l*2,z=48*sin(b)
 let m=smooth((t-6.86)*.85),q=smooth((t-8.1)*.64)
 let A=a+t*.49+l*1.0472,R=42+6*sin(a*3+t*3)+l*.9
 let X=R*cos(A),Y=R*sin(A)*.74,Z=R*cos(A+.45)*.56
 let f=a+(t-9)*.29,r=46,p=0,C=ice
 if(l<2){r=49-3*l;C=l?blue:ice}
 else if(l<4){
 C=l==2?pink:white
 f=a+PI/2;r=(l==2?41:36)/(abs(cos(f))+abs(sin(f)))
 p=.65*sin(t*2)
 }else{
 C=l==4?ice:pink;p=(l==4?1:-1)*1.13
 r=31+4*sin(PI*t)
 }
 let dx=r*cos(f),dy=r*sin(f),dz=dx*sin(p)
 dx*=cos(p)
 if(l>=4){let c=l==4?.65:-.65;[dx,dy]=[dx*cos(c)-dy*sin(c),dx*sin(c)+dy*cos(c)]}
 let e=smooth((t-4.05)*1.3-u*.84)
 let P=[x*(1-m)+m*(X*(1-q)+dx*q),y*(1-m)+m*(134+Y*(1-q)+dy*q),z*(1-m)+m*(Z*(1-q)+dz*q)]
 let k=e*(.93+.21*cos(4*PI*t-4*a)),w=2.45+1.55*k
 dot(P,w,mul(C,k*1.36))
 dot(P,w*3,mul(C,k*.084))
 if(i%5==0)dot(P,w*.56,mul(white,k))
 }
 return finish()
}
let rain=new T.BufferGeometry(),drops=[],seeds=[],random=rand(333)
for(let i=0;i<1600;i++)for(let j of [-1,1]){
 if(j==-1)seeds=[random(),random(),random()]
 drops.push(...seeds,j)
}
let attr=new T.InterleavedBuffer(new Float32Array(drops),4)
rain.setAttribute('position',new T.InterleavedBufferAttribute(attr,3,0))
rain.setAttribute('endPt',new T.InterleavedBufferAttribute(attr,1,3))
const rainFX=new T.LineSegments(rain,new T.ShaderMaterial({uniforms:U,...flat,...add,
 vertexShader:header+`attribute float endPt;
 void main(){
 float w=position.z;
 vec2 p=fract(position.xy+time*vec2(-.18,-1.)*(.51+w)*1.65);
 gl_Position=vec4(p*2.1-1.05+vec2(.0035,.02)*endPt*w*w,0.,1.);
 col=vec3(.14,.25,.36)*(.22+w*w)*(time>8.?.26:.84);
 }`,fragmentShader:header+`void main(){gl_FragColor=vec4(col,1.);}`}))
rainFX.frustumCulled=false;rainFX.renderOrder=6;scene.add(rainFX)
const post=new T.Scene()
mesh(new T.PlaneGeometry(2,2),screen,`
vec3 blur(float l){
 vec2 d=exp2(l)*.57/res;
 vec3 v=textureLod(frame,uv0+d,l).rgb+textureLod(frame,uv0-d,l).rgb+
 textureLod(frame,uv0+vec2(d.x,-d.y),l).rgb+textureLod(frame,uv0+vec2(-d.x,d.y),l).rgb;
 return v*.27;
}
void main(){
 vec3 c=texture2D(frame,uv0).rgb;
 c+=.61*max(vec3(0.),blur(2.)-.19)+.46*max(vec3(0.),blur(4.)-.147)+.28*blur(6.);
 c=max(vec3(0.),(c-.042)*1.05);
 c*=1.-.74*dot(uv0-.5,uv0-.5);
 c+=.019*(texture2D(grain,uv0*res/512.+time).g-.5);
 if(title>0.){
 vec2 p=(uv0*vec2(1280.,720.)-vec2(72.,69.))/vec2(900.,150.);
 c*=1.-title*.6*(1.-smoothstep(.11,.65,uv0.y))*(1.-uv0.x);
 if(all(greaterThan(p,vec2(0)))&&all(lessThan(p,vec2(1)))){
 vec4 tx=texture2D(typeMap,p);
 c=mix(c,tx.rgb,tx.a*title);
 }}
 gl_FragColor=vec4(c*fade,1.);
}`,0,flat,post)
const shots=[
 u=>[[-218+112*u,3+3*u,203-112*u],[-40-34*u,27+11*u,0],55+11*u,0],
 u=>[[-186+214*u,19.1+1.4*sin(PI*u),2.02+sin(tau*u)],[-132+214*u,28+11*u,1.8],79,-.045*sin(tau*u)],
 u=>{let a=.62-.88*u,d=348+124*u;return [[sin(a)*d,82+45*u,cos(a)*d],[0,69,0],40-6*u,0]}
]
return {gl,draw(t){
 let i=floor(t/4),[p,g,f,roll]=shots[i](t/4-i),deck=i==1
 U.time.value=t;U.title.value=smooth((t-.16)*1.8)*smooth((3.8-t)*1.7)
 U.fade.value=smooth((12-1/24-t)/.56)
 let objs=traffic(batch(),t,deck)
 if(i)objs.push(...swarm(batch(),t))
 for(let c of [mirror,cam]){
 let m=c===mirror,h=deck?16:0
 let reflect=([x,y,z])=>v(x,m?2*h-y:y,z)
 c.fov=f;c.updateProjectionMatrix();c.position.copy(reflect(p));c.lookAt(reflect(g));c.rotateZ(m?-roll:roll)
 U.cut.value=m?h+.02:-2;rainFX.visible=!m
 for(let surface of surfaces)surface.visible=!m
 renderer.setRenderTarget(m?ref:main)
 renderer.render(scene,c)
 }
 renderer.setRenderTarget(null);renderer.render(post,cam)
 for(let o of objs){scene.remove(o);o.geometry.dispose();o.material.dispose()}
}}
}
