import * as THREE from 'three'
const {sin,cos,PI,max,min,tan}=Math,TAU=2*PI,FOV=55,BG=0x05070f,CY=0x00e5ff,MG=0xff2bd6
// [t0, cam from, cam to, look from, look to, caption, sub]
const SHOTS=[
 [0,[-75,1.6,160],[-28,4,62],[0,26,0],[12,34,0],'CYBER HARBOR BRIDGE','— Procedural Three.js'],
 [4,[-112,12.6,.6],[6,13.4,-.6],[-70,17,0],[50,40,0],'DECK & CABLES','High-Speed Tracking Run'],
 [8,[75,24,118],[-55,56,185],[0,46,0],[0,62,0],'DRONE CONSTELLATION','Elevated Harbor Panorama']]
let s=7
const R=()=>(s=s*16807%2147483647)/2147483647,V=(x,y,z)=>new THREE.Vector3(x,y,z),wrap=(v,m)=>(v%m+m)%m
const sst=(a,b,x)=>(x=min(1,max(0,(x-a)/(b-a))))*x*(3-2*x)
const canvas=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'));return new THREE.CanvasTexture(c)}
window.initFilm=async(W,H)=>{
 THREE.ColorManagement.enabled=false
 const rdr=new THREE.WebGLRenderer({antialias:true});rdr.outputColorSpace=THREE.LinearSRGBColorSpace
 rdr.setSize(W,H);document.body.appendChild(rdr.domElement)
 const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(FOV,W/H,.5,3000),mir=cam.clone(),rt=new THREE.WebGLRenderTarget(W/2,H/2)
 scene.background=new THREE.Color(BG);scene.fog=new THREE.FogExp2(BG,.0035);scene.add(cam);cam.layers.enable(1)
 const BOX=new THREE.BoxGeometry()
 const beam=(a,b,w,h,color)=>{const m=new THREE.Mesh(BOX,new THREE.MeshBasicMaterial({color}));m.position.lerpVectors(a,b,.5);m.scale.set(w,h,a.distanceTo(b));m.lookAt(b);scene.add(m);return m}
 const glow=canvas(64,64,g=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.3,'rgba(255,255,255,.6)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)})
 const pts=(pos,col,size)=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('color',new THREE.Float32BufferAttribute(col,3))
  const p=new THREE.Points(g,new THREE.PointsMaterial({size,map:glow,vertexColors:true,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}));p.frustumCulled=false;scene.add(p);return p}
 const lines=(pos,color,opacity)=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3))
  const l=new THREE.LineSegments(g,new THREE.LineBasicMaterial({color,transparent:true,opacity}));l.frustumCulled=false;scene.add(l);return l}

 const sky=new THREE.Mesh(new THREE.CylinderGeometry(900,900,440,48,1,true),new THREE.MeshBasicMaterial({side:THREE.BackSide,fog:false,map:canvas(2048,512,g=>{
  const gr=g.createLinearGradient(0,0,0,512);gr.addColorStop(.35,'#05070f');gr.addColorStop(.85,'#231040');gr.addColorStop(1,'#5a1f6a');g.fillStyle=gr;g.fillRect(0,0,2048,512)
  for(let i=0;i<150;i++){const w=10+R()*26,h=20+R()*R()*150,x=R()*2048,c=['#ffd27a','#00e5ff','#ff2bd6'][i%3];g.fillStyle='#070b18';g.fillRect(x,512-h,w,h)
   g.fillStyle=c;for(let y=512-h+4;y<508;y+=6)for(let u=x+2;u<x+w-3;u+=5)if(R()<.4)g.fillRect(u,y,3,3)
   if(i%4==0)g.fillRect(x,512-h,w,2)}})}))
 sky.material.map.wrapS=THREE.RepeatWrapping;sky.material.map.repeat.x=3;sky.position.y=220;scene.add(sky)

 beam(V(-130,9.6,0),V(130,9.6,0),10.6,.8,0x0d1322)
 const cab=[],lampP=[],lampC=[],bands=[],cars=[],Y=x=>24+36*(x/45)**2
 for(const sz of[-1,1]){
  beam(V(-130,10.2,sz*5.2),V(130,10.2,sz*5.2),.25,.25,CY);beam(V(-130,10.02,sz*.2),V(130,10.02,sz*.2),.12,.05,MG)
  for(let x=-125;x<=125;x+=10)lampP.push(x,11.3,sz*5.2),lampC.push(1,.7,.35)
  for(let x=-45;x<45;x+=5){beam(V(x,Y(x),sz*5),V(x+5,Y(x+5),sz*5),.3,.3,0xbff6ff);if(x>-45)cab.push(x,Y(x),sz*5,x,10,sz*5)}
  for(const sx of[-1,1]){
   const a=V(sx*45,0,sz*8),b=V(sx*45,62,sz*5);beam(a,b,2.4,2.4,0x18233c)
   for(const[dx,dz,c]of[[1.25,0,CY],[-1.25,0,CY],[0,1.25,MG],[0,-1.25,MG]]){const o=V(dx,0,dz);beam(a.clone().add(o),b.clone().add(o),.3,.3,c)}
   for(let k=0;k<9;k++){const p=a.clone().lerp(b,.2+k*.09);bands.push(beam(p,p.clone().lerp(b,.02),3,3,0));lampP.push(p.x,p.y+3,p.z);lampC.push(...k%2?[0,.6,.7]:[.7,.1,.6])
    cab.push(sx*45,30+3.5*k,sz*5.3,sx*(53+8*k),10,sz*5.2)}
   lampP.push(sx*45,63.5,sz*5);lampC.push(1,.1,.1)
   beam(V(sx*45,60,sz*5),V(sx*128,10,sz*5),.4,.4,0xbff6ff)
   if(sz>0)for(const y of[8,40,60])beam(V(sx*45,y,-8+y*.048),V(sx*45,y,8-y*.048),2,1.6,0x18233c)
  }
 }
 lines(cab,0x8fe4ff,.75);pts(lampP,lampC,4)
 for(let i=0;i<44;i++){const d=i%2?1:-1,z=d*(1.4+2*(i%4>1)),m=beam(V(0,10.3,z),V(3+R()*6,10.3,z),.35,.16,[0xff3355,0xeaf6ff,MG,CY][i%4]);m.userData=[R()*260,d*(34+R()*30)];cars.push(m)}

 const NR=1400,rs=Array.from({length:NR*3},R),rain=lines(new Float32Array(NR*6),0xa9c4e8,.32);rain.layers.set(1)
 const ND=420,NRING=250,dr=Array.from({length:ND*3},R),dc=[];for(let i=0;i<ND;i++)dc.push(...i<NRING?i%5?[.1,.85,1]:[1,1,1]:[1,.25,.8])
 const drones=pts(new Float32Array(ND*3),dc,2.4)

 const water=new THREE.Mesh(new THREE.PlaneGeometry(4000,4000),new THREE.ShaderMaterial({uniforms:{R:{value:rt.texture},t:{value:0},res:{value:new THREE.Vector2(W,H)}},
  vertexShader:'varying vec3 P;void main(){P=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}',
  fragmentShader:`uniform sampler2D R;uniform float t;uniform vec2 res;varying vec3 P;void main(){
float d=distance(P,cameraPosition);vec2 q=P.xz,c=floor(q/4.),f=fract(q/4.)-.5;
float ph=fract(t*.8+fract(sin(dot(c,vec2(127.1,311.7)))*43758.5)),r=length(f)-ph*.42,ring=sin(r*50.)*smoothstep(.07,0.,abs(r))*(1.-ph)*40./(40.+d);
vec2 n=vec2(sin(q.y*.8+t*1.3+sin(q.x*.5)),sin(q.x*.6-t*1.1)+.4*sin(q.y*2.1+q.x*1.3+t*2.)+sin(q.y*.23+t*.7))+ring*2.,u=gl_FragCoord.xy/res;
vec3 col=texture2D(R,vec2(u.x,1.-u.y)+n*vec2(.003,.012)*20./(20.+d)).rgb;
gl_FragColor=vec4(col*.82+vec3(.008,.016,.03)+ring*.06,1.);}`}))
 water.rotation.x=-PI/2;water.layers.set(1);scene.add(water)

 const px=2*tan(FOV*PI/360)/720
 const hud=(map,x,y,w,h)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(w*px,h*px),new THREE.MeshBasicMaterial({map,color:map?0xffffff:0,transparent:true,depthTest:false,fog:false}));m.position.set(x*px,y*px,-1);m.renderOrder=9;m.layers.set(1);cam.add(m);return m}
 const caps=SHOTS.map(sh=>hud(canvas(1600,280,g=>{g.fillStyle=g.shadowColor='#00e5ff';g.fillRect(0,20,12,240);g.shadowBlur=24;g.fillStyle='#fff';g.font='bold 112px sans-serif';g.fillText(sh[5],44,130);g.shadowColor=g.fillStyle='#ff6be0';g.font='80px sans-serif';g.fillText(sh[6],44,240)}),-190,-250,800,140))
 const fade=hud(null,0,0,1300,740)

 return{gl:rdr.getContext(),draw(t){
  const a=min(2,t/4|0),sh=SHOTS[a],k=(t-sh[0])/4,e=k*(1.5-.5*k),L=(p,q)=>V(...p).lerp(V(...q),e),p=L(sh[1],sh[2]),l=L(sh[3],sh[4])
  cam.position.copy(p);cam.lookAt(l);mir.position.set(p.x,-p.y,p.z);mir.lookAt(l.x,-l.y,l.z)
  caps.forEach((c,i)=>c.material.opacity=i==a?sst(.1,.2,k)*(1-sst(.8,.92,k)):0);fade.material.opacity=max(1-t/.5,(t-11.4)/.6,0)
  bands.forEach((b,i)=>b.material.color.setHSL(i%2?.52:.87,1,.06+.5*max(0,sin(t*6-i%9*.8))**3))
  for(const c of cars)c.position.x=wrap(c.userData[0]+c.userData[1]*t,260)-130
  const rp=rain.geometry.attributes.position;for(let i=0;i<NR;i++){const x=p.x+wrap(rs[i*3]*90-p.x-7*t,90)-45,y=p.y+wrap(rs[i*3+1]*60-p.y-48*t,60)-30,z=p.z+wrap(rs[i*3+2]*90-p.z,90)-45;rp.setXYZ(i*2,x,y,z);rp.setXYZ(i*2+1,x+.3,y+2,z)}
  rp.needsUpdate=true
  const dp=drones.geometry.attributes.position,pulse=1+.07*sin(t*7),rot=t*.7,E=j=>V(19*cos(j*PI/2+rot),0,19*sin(j*PI/2+rot))
  for(let i=0;i<ND;i++){const r0=dr[i*3],r1=dr[i*3+1],r2=dr[i*3+2],an=r0*TAU+t*1.6,up=sst(0,1,(t-4-r1*1.6)/2.4)
   const A=V(-120+r0*250+3*sin(an),11.5+up*(34+42*r2)+sin(an*1.7),(i%2?1:-1)*(9+4*r1)+3*cos(an));let B
   if(i<NRING){const th=i/NRING*TAU+t*.25;B=V(42*cos(th),42*sin(th),0)}else{const j=i-NRING,ed=j%12;B=(ed<8?V(0,ed<4?32:-32,0):E(ed+1)).lerp(E(ed),(j/12|0)/14)}
   A.lerp(B.multiplyScalar(pulse).add(V(0,92,0)),sst(0,1,(t-7.3-r2*.9)/1.3));dp.setXYZ(i,A.x,A.y,A.z)}
  dp.needsUpdate=true;drones.material.size=a==2?5+1.2*sin(t*7):2.4;drones.material.opacity=sst(3,5,t)*.75+.25
  water.material.uniforms.t.value=t
  rdr.setRenderTarget(rt);rdr.render(scene,mir);rdr.setRenderTarget(null);rdr.render(scene,cam)
 }}
}
