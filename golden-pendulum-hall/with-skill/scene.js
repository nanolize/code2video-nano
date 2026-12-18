import * as T from 'three'
const {sin,cos,PI,pow}=Math, tau=PI*2, V=(...a)=>new T.Vector3(...a)
const mix=(a,b,u)=>a+(b-a)*u, ease=(a,b,t)=>{let x=T.MathUtils.clamp((t-a)/(b-a),0,1);return x*x*(3-2*x)}
const shots=[
 u=>[0,1.2+.64*u,26-8.6*u,0,3.7,1,54],
 u=>[8.75+.68*sin(PI*u),5.1-2.1*u,11.85-8.64*u,0,3.25,5.3-6.1*u,56],
 u=>[9.1-4.8*u,8.6+3*u,11+12.5*u,0,2.45,-1+4*u,59]
]
window.initFilm=async(W,H)=>{
 const renderer=new T.WebGLRenderer({antialias:true}),scene=new T.Scene(),cam=new T.PerspectiveCamera(50,W/H,.15,90)
 renderer.setSize(W,H)
 const time={value:0},rise={value:0},fade={value:1}
 const mat=(vertexShader,fragmentShader,opts={})=>new T.ShaderMaterial({uniforms:{t:time,rise,fade},vertexShader,fragmentShader,...opts})
 const head=`uniform float t,rise,fade;
 varying vec3 p,n,col;
 varying float depth;
 const vec3 warm=vec3(1.,.72,.35),mist=vec3(.117,.159,.2);
 float sq(float x){return x*x;}
 `
 const vert=head+`
 void main(){
 mat4 m=instanceMatrix;
 p=(m*vec4(position,1.)).xyz;
 n=normalize(mat3(m)*normal);
 col=instanceColor;
 vec4 v=modelViewMatrix*vec4(p,1.);
 depth=-v.z;
 gl_Position=projectionMatrix*v;
 }`
 const surface=body=>mat(vert,head+`
 uniform mat4 modelMatrix;
 void main(){
 vec3 N=normalize(n),V=normalize(vec3(cameraPosition.x,cameraPosition.y*modelMatrix[1].y,cameraPosition.z)-p);
 vec3 c;
 ${body}
 float fog=min(.86,depth*.016);
 gl_FragColor=vec4(fade*mix(c,mist,fog*fog),1.);
 }`)
 const stone=surface(`
 float y=p.y;
 float d=abs(mod(p.z+3.,6.)-3.);
 float l=.25+.7*abs(N.x*.6+N.z*.8)+.8*max(0.,N.y);
 float a=abs(abs(p.x)-10.6);
 float light=1./(1.+sq(d*1.4)+sq(a*1.3));
 float up=1./(1.+sq(y*.39))+1./(1.+sq((13.-y)*.48));
 c=col*(l*(.47+up)+.45*light)+vec3(.19,.16,.12)*up*light*l;
 c+=vec3(.13,.17,.22)*up/(1.+sq((d-3.)*1.5));
 c*=.38+.62*smoothstep(0.,.65,y);
 `)
 const lit=surface('c=col;')
 const metal=surface(`
 vec3 r=reflect(-V,N);
 float a=atan(r.z,r.x), y=r.y, f=pow(1.-abs(dot(N,V)),3.);
 float window=pow(.5+.5*cos(a*12.),6.);
 float ring=1./(1.+sq((y-.38)*11.));
 float panels=smoothstep(.11,.16,y)*(1.-smoothstep(.8,.88,y));
 float e=.09+.17*y+.56*sq(y)+.22*window+.6*ring;
 e+=panels*(.35+.53*cos(a*4.)+.85*window)+.34/(1.+sq(30.*(y+.12)));
 e+=.25*cos(a*6.)*smoothstep(.25,.88,-y);
 float strip=pow(.5+.5*cos(a*5.+.35),36.)*panels;
 float key=max(0.,dot(r,normalize(vec3(-.52,.72,.46))));
 float hot=pow(key,18.)+2.7*pow(key,170.)+strip*1.55+1.3*pow(max(0.,dot(r,normalize(vec3(.6,.7,-.38)))),60.);
 float ball=step(.95,col.r);
 vec3 base=mix(col,vec3(1.,.61,.135),rise*ball);
 c=base*(e+.09+f*.78)+mix(base,vec3(1.),.64)*hot;
 c+=ball*(base*(.056+.31*rise)+vec3(.17,.09,.035)*sq(sin(p.z*.65+t*2.)));
 c=max(c,vec3(0.));c=c/(.9+.42*c)*1.15;
 `)
 const obj=new T.Object3D(),batch=(geo,material,count,mirror=true)=>{
   let mesh=new T.InstancedMesh(geo,material,count)
   mesh.frustumCulled=false
   scene.add(mesh)
   let other
   return (i,x,y,z,w,h,d,color,rx=0,ry=0,rz=0,dir)=>{
     obj.position.set(x,y,z);obj.scale.set(w,h,d);obj.rotation.set(rx,ry,rz)
     if(dir)obj.quaternion.setFromUnitVectors(V(0,1,0),dir)
     obj.updateMatrix();mesh.setMatrixAt(i,obj.matrix)
     mesh.setColorAt(i,new T.Color(...color))
     if(i===count-1){
       mesh.instanceMatrix.needsUpdate=mesh.instanceColor.needsUpdate=true
       if(mirror&&!other){
         other=mesh.clone();other.scale.y=-1
         other.instanceMatrix=mesh.instanceMatrix;other.instanceColor=mesh.instanceColor
         scene.add(other)
       }
     }
   }
 }
 const box=new T.BoxGeometry(),cyl=new T.CylinderGeometry(1,1,1,28),tor=new T.TorusGeometry(1,.021,6,72)
 const blocks=[],lights=[],bases=[],bands=[],walls=[],halo=[]
 const slate=[.083,.108,.136],dark=[.043,.054,.068],brass=[.72,.46,.17],gold=[1.03,.64,.19],ivory=[1,.933,.78],lamp=[1.4,1.16,.77]
 const both=[-1,1]
 for(let s of both){
   blocks.push([s*15,6.5,0,.3,13,56,slate],[0,6.5,s*27,30,13,.3,slate])
   for(let i=-26;i<=26;i++){
     blocks.push([s*14.65,6.5,i,.55,13,.24,dark])
     if(i%6===3||i%6===-3)lights.push([s*14.34,6.5,i,.05,11,.09,lamp])
     if(i%2===0)lights.push([s*10.58,.08,i,.035,.05,1.96,[.83,.61,.32]])
   }
   for(let i=-36;i<=36;i++){
     blocks.push([i*.4,6.5,s*26.6,.14,13,.62,dark])
     if(i%8===0)lights.push([i*.4,6.5,s*26.25,.054,12,.05,[.63,.51,.34]])
   }
   for(let z=-24;z<=24;z+=6){
     let x=s*10.6
     walls.push([x,6.5,z,.8,13,.8,slate])
     for(let [y,r,h,m] of [[.16,1.08,.32,stone],[.49,.94,.36,stone],[.69,.95,.07,metal],[.83,.85,.16,stone],[1,.815,.035,metal],[12,.84,.09,metal],[12.3,.95,.46,stone],[12.73,1.11,.46,stone]])
        (m===metal?bands:bases).push([x,y,z,r,h,r,m===metal?brass:dark])
   }
   for(let x of [2,6,10,14]){
     blocks.push([x*s,12.84,0,.28,.55,55,slate])
     lights.push([x*s,12.55,0,.044,.02,54,[.75,.64,.46]])
   }
   for(let x of [.18,.32])blocks.push([s*x,12.17,0,.1,.22,28,dark])
   lights.push([s*.18,12.04,0,.045,.03,28,lamp])
 }
 for(let z=-26;z<=26;z+=4)blocks.push([0,12.88,z,30,.56,.29,slate])
 blocks.push([0,13.2,0,30,.2,55,dark])
 for(let r of [3.7,4,4.1,5.35])halo.push([0,6,-26,r,r,r,r===4?lamp:[.65,.43,.19]])
 for(let i=0;i<72;i++){
   let a=tau*i/72
   lights.push([4.65*cos(a),6+4.65*sin(a),-26,i%6?.15:.57,.041,.04,lamp,0,0,a])
 }
 let flutes=new T.CylinderGeometry(1,1,1,112,1,true),pos=flutes.attributes.position
 for(let i=0;i<pos.count;i++)if(i%113%4===2)pos.setXYZ(i,pos.getX(i)*.91,pos.getY(i),pos.getZ(i)*.91)
 flutes.computeVertexNormals()
 const sites=[]
 for(let x of [-7.9,7.9])for(let z of [-15,0,15]){
   sites.push([x,z])
   for(let [y,r,h] of [[.2,2.35,.4],[.69,2.1,.55],[1.03,1.91,.13],[1.25,.46,.4]])bases.push([x,y,z,r,h,r,dark])
   bands.push([x,.4,z,2.16,.055,2.16,brass],[x,.96,z,2.07,.051,2.07,brass])
 }
 for(let [g,m,list] of [[box,stone,blocks],[box,lit,lights],[flutes,stone,walls],[cyl,stone,bases],[cyl,metal,bands],[tor,lit,halo]]){
   let add=batch(g,m,list.length)
   list.forEach((args,i)=>add(i,...args))
 }
 const B=32,sphere=new T.SphereGeometry(1,28,18),bob=batch(sphere,metal,B),cap=batch(new T.CylinderGeometry(1,1,1,12),metal,B),wire=batch(new T.CylinderGeometry(1,1,1,5),lit,B)
 const axle=batch(new T.CylinderGeometry(1,1,1,6),metal,sites.length),rings=batch(tor,metal,sites.length*4),hubs=batch(new T.SphereGeometry(1,16,10),metal,sites.length*3)
 const floor=mat(`
 varying vec3 p;
 void main(){p=position;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,head+`
 float line(float x){float w=fwidth(x);return 1.-smoothstep(.0,.01+w,abs(x));}
 void main(){
 vec2 v=p.xz;
 float x=abs(p.x),z=p.z;
 float d=length(cameraPosition-p);
 float grid=min(abs(fract(x/3.)-.5),abs(fract(z/3.)-.5))*3.;
 float r=length(v);
 float trim=line(x-5.36)+line(x-5.21)+line(r-13.)+line(r-13.2);
 float arch=length(vec2(x-7.9,mod(z+7.5,15.)-7.5));
 float ao=smoothstep(1.95,3.3,arch);
 float pool=exp(-.22*sq(x-1.5-1.25*sin(t*1.57+floor(z/6.+.5)))-.42*sq(mod(z+3.,6.)-3.));
 vec3 c=vec3(.027,.04,.056)+warm*trim*.32+vec3(.23,.205,.17)*pool*(1.+rise);
 c+=vec3(.14,.16,.19)/(1.+sq(x-10.6)+sq(mod(z+3.,6.)-3.));
 c+=warm*line(arch-2.6)*.49;
 c*=1.-.46*line(grid);
 gl_FragColor=vec4(c*fade*ao,1.-ao*(.62-.32*cameraPosition.y/d));
 }`,{transparent:true})
 const slab=new T.Mesh(new T.PlaneGeometry(30,54).rotateX(-PI/2),floor)
 slab.renderOrder=1;scene.add(slab)
 const add={transparent:true,blending:T.AdditiveBlending,depthWrite:false}
 const shaft=mat(head+`varying vec2 q;
 void main(){
 q=uv;
 vec3 a=instanceMatrix[3].xyz,b=instanceMatrix[1].xyz;
 depth=mix(.49,1.,smoothstep(1.,6.,abs(cameraPosition.x-a.x)+.42*abs(cameraPosition.y-a.y)));
 vec3 center=a+q.y*b;
 vec3 side=normalize(cross(cameraPosition-center,b));
 center+=side*(q.x-.5)*(.46+5.8*q.y);
 gl_Position=projectionMatrix*viewMatrix*vec4(center,1.);
 }`,head+`varying vec2 q;
 void main(){
 float x=q.x*2.-1.,h=q.y;
 float a=pow(max(0.,1.-x*x),3.)*(1.-.7*h)*(.18+.25/(1.+h*9.));
 gl_FragColor=vec4(vec3(1.,.904,.73)*depth*a*fade*(1.+rise*.39),1.);
 }`,{...add,side:T.DoubleSide})
 shaft.forceSinglePass=true
 const plane=new T.PlaneGeometry(),beams=new T.InstancedMesh(plane,shaft,14)
 beams.frustumCulled=false;beams.renderOrder=2;scene.add(beams)
 const glow=mat(head+`varying vec2 q;
 void main(){
 q=position.xy*2.;
 col=instanceColor;
 vec4 v=viewMatrix*instanceMatrix[3];
 v.xyz+=vec3(position.xy*instanceMatrix[0].x,instanceMatrix[1].y);
 gl_Position=projectionMatrix*v;
 }`,head+`varying vec2 q;
 void main(){
 float d=dot(q,q);
 float k=sq(max(0.,1.-d));
 gl_FragColor=vec4(col*fade*k/(1.+19.*d),1.);
 }`,add)
 const flare=batch(plane,glow,B+14+sites.length,false)
 let seed=17
 const rand=()=> (seed=seed*16807%2147483647)/2147483647
 const dust=new T.BufferGeometry(),dots=[]
 for(let i=0;i<1700;i++)dots.push(rand()*18-9,rand()*12,rand()*40-20)
 dust.setAttribute('position',new T.Float32BufferAttribute(dots,3))
 const motes=new T.Points(dust,mat(head+`
 void main(){
 vec3 v=position+.23*sin(t*.81+position.yzx);
 vec4 a=modelViewMatrix*vec4(v,1.);
 gl_Position=projectionMatrix*a;
 gl_PointSize=clamp(21./-a.z,1.,2.3);
 depth=.28*sq(sin(t+position.x*8.));
 }`,head+`void main(){gl_FragColor=vec4(warm*depth*fade,1.);}`,add))
 motes.renderOrder=3;scene.add(motes)
 const canvas=document.createElement('canvas')
 canvas.width=1280;canvas.height=240
 const ctx=canvas.getContext('2d'),grad=ctx.createLinearGradient(0,0,0,240)
 grad.addColorStop(0,'transparent');grad.addColorStop(.44,'#030609c0');grad.addColorStop(1,'#03060966')
 ctx.fillStyle=grad;ctx.fillRect(0,0,1280,240)
 ctx.textAlign='center';ctx.shadowColor='black';ctx.shadowBlur=7
 ctx.fillStyle='#fff4da';ctx.font='52px "Liberation Serif",serif';ctx.letterSpacing='7px'
 ctx.fillText('GOLDEN PENDULUM HALL',640,106)
 ctx.font='italic 35px "Liberation Serif",serif';ctx.letterSpacing='1px';ctx.fillStyle='#ffd893'
 ctx.fillText('Procedural Three.js',640,160)
 for(let s of both)ctx.fillRect(640+s*174,149,114*s,1.5)
 let tex=new T.CanvasTexture(canvas)
 tex.colorSpace=T.SRGBColorSpace
 const title=new T.Mesh(plane,new T.MeshBasicMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false}))
 const overlay=new T.Scene(),ortho=new T.OrthographicCamera(-.5,.5,1.5,-1.5,0,2)
 title.position.set(0,-1,-1);overlay.add(title)
 renderer.autoClear=false
 return {gl:renderer.getContext(),draw(t){
   let act=Math.floor(t/4),u=t/4-act,[x,y,z,a,b,c,f]=shots[act](u)
   cam.position.set(x,y,z);cam.lookAt(a,b,c);cam.fov=f;cam.updateProjectionMatrix()
   time.value=t;rise.value=ease(8,10.9,t);fade.value=1-ease(11.4,11.96,t)
   let split=ease(3.6,4.7,t)*(1-ease(7.6,9.5,t)),join=ease(7.85,10.15,t)
   for(let i=0;i<B;i++){
     let h=i/(B-1),z=(h-.5)*26.5
     let phase=PI*t-h*(7.3+1.04*t)+(i%2)*PI*split
     let x=mix((.56+2.82*ease(0,1.85,t)-.97*split)*sin(phase),3.65*sin(h*6.1-1.3-(t-10)*1.26),join)
     let y=mix(2.72+x*x*.054+(.56+split*.99)*cos(phase),3.1+2.16*sin(PI*h)+.67*cos(h*6.1-1.3-(t-10)*1.26),join)
     let dir=V(-x,12.1-y,0),len=dir.length()
     dir.normalize()
     let r=.425
     bob(i,x,y,z,r,r,r,i%4===0?ivory:i%2?gold:gold.map((v,j)=>mix(v,ivory[j],split)))
     cap(i,x+dir.x*r,y+dir.y*r,z,.111,.146,.111,brass,0,0,0,dir)
     wire(i,x*.5,(y+12.1)/2,z,.014,len,.014,[.73,.64,.46],0,0,0,dir)
     let g=.074+.31*rise.value+.16*pow(.5+.5*cos(t*2*PI-z*.6),8)
     flare(i,x,y+.05,z,2.64,.5,1,[g,.65*g,.19*g])
   }
   sites.forEach(([x,z],i)=>{
     let d=t*.92+i*1.3
     for(let j=0;j<4;j++){
       let r=2.39-.376*j
       rings(i*4+j,x,3.86,z,r,r,r,brass,.51*sin(d+j),d*(j%2?1:-1)+j,.3*j)
     }
     axle(i,x,3.86,z,.028,3.96,.028,brass,0,0,d-PI/2)
     for(let j=-1;j<=1;j++){
       let r=j?.124:.49
       hubs(i*3+j+1,x+j*cos(d)*1.98,3.86+j*sin(d)*1.98,z,r,r,r,gold)
     }
     flare(B+14+i,x,3.86,z,2.7,.55,1,[.2,.12,.04])
   })
   for(let i=0;i<14;i++){
     let s=i%2?1:-1,z=(Math.floor(i/2)-3)*6,x=s*6.36
     let v=V(-x+s*(1.5+1.25*sin(t*1.57+z/6)), -12.51, s*1.98*cos(t*.96+z))
     let m=new T.Matrix4().setPosition(x,12.51,z)
     v.toArray(m.elements,4);beams.setMatrixAt(i,m)
     flare(B+i,x,12.43,z,4.4,.06,1,[1.23,1.02,.73])
   }
   beams.instanceMatrix.needsUpdate=true
   renderer.clear();renderer.render(scene,cam)
   if(t<3.68){
     title.material.opacity=ease(.06,.63,t)*(1-ease(2.73,3.68,t))
     renderer.render(overlay,ortho)
   }
 }}
}
