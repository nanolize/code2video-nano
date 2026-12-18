import * as T from 'three'
const shots=[
[0,3.61,3.47,5.34,-52,24,30,[-3.85,7.55,.18,34.1]],
[1.85,3.38,3.13,5.51,-51,24,32],
[2.25,3.25,3.04,5.68,-50,23,34],
[4.02,1.64,1.52,8.34,-27,5,59],
[6.4,.56,1.32,9.94,-18,4,57],
[10,1.8,1.18,8.35,-6,4,52],
[13.5,.65,.87,6.55,0,5,56],
[16,-1.12,1.06,4.96,10,4,57,[-2.92,3.65,-6,35.9]],
[19,-1.95,1.14,3.88,13,2,55],
[20.9,-1.74,1.48,3.08,16,3,57,[3.01,3.68,-3.7,34.95]],
[24,-.64,2.18,2.34,11,2,59],
[28,1.38,4.05,3.56,-10,-5,62],
[32,2.43,5.46,6.56,-25,-8,65],
[35.5,1.56,5.1,8.82,-19,-7,61],
[37.8,.16,4.04,9.26,-7,-10,54],
[40.3,-.8,2.46,7.32,-2,-7,44],
[45,-.46,1.14,4.45,1,2,29]]
const lamps=shots.filter(r=>r[7]).map(r=>[...r[7].slice(0,3),r[0],r[7][3]])
const {PI,sin,cos,sqrt,hypot,floor,exp}=Math,tau=2*PI,rad=PI/180
function pose(t){
 let i=0;while(i<shots.length-2&&shots[i+1][0]<t)i++
 let a=shots[i],b=shots[i+1],p=shots[i-1]||a,n=shots[i+2]||b,d=b[0]-a[0],f=(t-a[0])/d
 return a.slice(1,7).map((x,k)=>{k++;return x+(b[k]-x)*f*f*(3-2*f)+d*f*(1-f)*((1-f)*(b[k]-p[k])/(b[0]-p[0])-f*(n[k]-x)/(n[0]-a[0]))})
}
let seed
const R=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),pick=a=>a[floor(R()*a.length)],V=(...p)=>new T.Vector3(...p)
function texture(n,fun){
 let data=new Uint8Array(n*n*4)
 for(let y=0,i=0;y<n;y++)for(let x=0;x<n;x++,i+=4)data.set(fun(x,y,i/4),i)
 let m=new T.DataTexture(data,n,n)
 m.wrapS=m.wrapT=T.RepeatWrapping;m.generateMipmaps=true;m.magFilter=T.LinearFilter;m.minFilter=T.LinearMipMapLinearFilter;m.needsUpdate=true
 return m
}
function maps(){
 let n=1024,F=Float32Array.from({length:n*n},R)
 const I=(x,y)=>(x&1023)+(y&1023)*n
 function noise(x,y,s){
  x/=s;y/=s
  let a=floor(x),b=floor(y),u=x-a,v=y-b
  u*=u*(3-2*u);v*=v*(3-2*v)
  let j=n/s-1,g=(x,y)=>F[I(x&j,y&j)]
  return (1-v)*((1-u)*g(a,b)+u*g(a+1,b))+v*((1-u)*g(a,b+1)+u*g(a+1,b+1))
 }
 let h=new Float32Array(n*n),l=h.slice(),wet=h.slice()
 let cloud=texture(n,(x,y,i)=>{
  let a=noise(x,y,2),b=noise(x,y,8),c=noise(x,y,32),d=noise(x,y,128),e=noise(x,y,256),r=F[i],f=.34*d+.24*c+.15*b+.08*a+.05*r+.14*e
  let row=floor(y/32),u=x+F[row]*64+1.7*(a+b+3*c)+.7*r,v=y%32+.9*(a+b+c-1.5),k=I(floor(u/64)&15,row+15),w=u%64
  let edge=Math.min(w,64-w,v,32-v,Math.min(w,64-w)*.69+Math.min(v,32-v)*.69-1.8)+1.6*(a+b-1)
  let bevel=Math.max(0,Math.min(1,(edge-.6)*.163))
  h[i]=3.6*(1-(1-bevel)**2)+.15*r+.42*a+.63*b+1.1*c
  l[i]=(.25+.75*Math.min(1,bevel*2))*(.48+.38*F[k]+.36*(f-.5)+.23*(r-.5))
  wet[i]=e*.5+d*.29+c*.11+b*.05+a*.05
  return [255*f,255*(.5*e+.25*d+.15*c+.1*b),r*255,255*(.5*b+.25*a+.25*r)]
 })
 const clamp=v=>Math.max(0,Math.min(255,v))
 let stones=texture(n,(x,y,i)=>[clamp(128+86*(h[I(x-1,y)]-h[I(x+1,y)])),clamp(128+86*(h[I(x,y-1)]-h[I(x,y+1)])),clamp(255*l[i]),255*wet[i]])
 let grain=texture(128,(x,y,i)=>[clamp(128+176*(F[i]-.25*(F[(i-1)&16383]+F[(i+1)&16383]+F[(i+128)&16383]+F[(i-128)&16383]))),0,0,255])
 return [cloud,stones,grain]
}
window.initFilm=async(W,H)=>{
 const renderer=new T.WebGLRenderer({antialias:false,alpha:false}),gl=renderer.getContext(),scene=new T.Scene(),cam=new T.PerspectiveCamera(50,W/H,.06,105)
 renderer.setSize(W,H)
 seed=814
 const [cloud,stone,grain]=maps(),U={},uniform=(k,value)=>U[k]={value}
 for(let [k,v] of Object.entries({cloud,stone,grain,time:0,eye:V(),pass:0,size:new T.Vector2(W,H)}))uniform(k,v)
 const vs=`
 uniform float time;
 attribute vec4 tint;
 varying vec4 ink;
 varying vec3 P,N;
 void main(){
  P=(modelMatrix*vec4(position,1.)).xyz;
  N=mat3(modelMatrix)*normal;
  ink=tint;
  float m=ink.w;
  if(m==7.)P.z+=.104*sin(P.x*3.+time*1.82+P.y)*sin(2.*P.y+time*.71);
  if(m==6.)P.x+=.022*sin(P.y*3.+time*1.4+P.z*2.);
  if(m==17.){
   float k=ink.r,t=time*1.53+k*25.;
   P.y*=sin(45.*time+76.*k);
   P+=mix(vec3(-3.85,7.55,.18),vec3(-2.92,3.65,-6.),step(.45,k))+vec3(.41+.48*sin(1.8*t),.62*cos(t*2.5)+.16*sin(t*7.),.71*sin(2.*t)+.3*cos(1.7*t));
   ink.rgb=vec3(1.,.84,.59);
  }
  if(m==18.){
   P.y-=4.905*pow(mod(time+ink.r,4.23),2.);
   ink.rgb=vec3(.11,.46,.62);
  }
  gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`
 const mat=(vertexShader,fragmentShader)=>new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:U,side:T.DoubleSide})
 const S=new T.ShaderMaterial()
 let pos=[],norm=[],col=[],idx=[],frame=(x,y,z)=>V(x,y,z),C=0,M=0
 const paint=(c,m)=>{C=typeof c=='number'?[(c>>16)/255,((c>>8)&255)/255,(c&255)/255]:c;M=m}
 function vert(p,n){pos.push(p.x,p.y,p.z);norm.push(n.x,n.y,n.z);col.push(...C,M)}
 function flush(){
  let g=new T.BufferGeometry()
  for(let [a,b,d] of [['position',pos,3],['normal',norm,3],['tint',col,4]])g.setAttribute(a,new T.Float32BufferAttribute(b,d))
  g.setIndex(idx);pos=[];norm=[];col=[];idx=[]
  let obj=new T.Mesh(g,S);scene.add(obj);return obj
 }
 const wall=(s,z)=>frame=(u,y,d)=>V(s*(4.6-d),y,z+s*u),world=()=>frame=V
 function face(a,b,c,d,t,m=0){
  paint(t,m)
  let i=pos.length/3,v=[a,b,c,d].map(p=>frame(...p)),n=V().subVectors(v[1],v[0]).cross(V().subVectors(v[3],v[0])).normalize()
  v.forEach(p=>vert(p,n));idx.push(i,i+1,i+2,i,i+2,i+3)
 }
 const boxGeo=new T.BoxGeometry(),ballGeo=new T.SphereGeometry(1,10,7),bud=new T.SphereGeometry(1,6,4)
 function mesh(g,x,y,z,a,b,d,t,m,r=0){
  paint(t,m)
  let i=pos.length/3,{position:p,normal:n}=g.attributes,o=frame(0,0,0)
  const rot=(x,y,z)=>frame(cos(r)*x-sin(r)*y,sin(r)*x+cos(r)*y,z)
  for(let j=0;j<p.count;j++)vert(rot(a*p.getX(j),b*p.getY(j),d*p.getZ(j)).add(frame(x,y,z)).sub(o),rot(n.getX(j)/a,n.getY(j)/b,n.getZ(j)/d).sub(o).normalize())
  for(let j of g.index.array)idx.push(i+j)
 }
 const B=(...p)=>mesh(boxGeo,...p),E=(...p)=>mesh(ballGeo,...p),e=(...p)=>mesh(bud,...p)
 function rod(p,q,r,c,m=5,b=r,L=7){
  paint(c,m)
  p=frame(...p);q=frame(...q)
  let ax=V().subVectors(q,p).normalize(),u=V().crossVectors(ax,Math.abs(ax.y)<.98?V(0,1,0):V(1,0,0)).normalize(),v=V().crossVectors(ax,u),i=pos.length/3
  for(let j=0;j<L;j++){
   let n=u.clone().multiplyScalar(cos(tau*j/L)).addScaledVector(v,sin(tau*j/L))
   vert(p.clone().addScaledVector(n,r),n);vert(q.clone().addScaledVector(n,b),n)
   let a=i+j*2,h=i+2*((j+1)%L);idx.push(a,h,h+1,a,h+1,a+1)
   if(j>0&&j<L-1)idx.push(i,a,h,i+1,h+1,a+1)
  }
 }
 const Y=(x,y,z,h,r,c,m,b=r,l)=>rod([x,y,z],[x,y+h,z],r,c,m,b,l)
 const path=(ps,...p)=>ps.slice(1).forEach((q,i)=>rod(ps[i],q,...p))
 const arc=(x,y,z,r,h,a=0,b=tau,n=20)=>Array.from({length:n+1},(_,i)=>[x+r*cos(a+(b-a)*i/n),y+h*sin(a+(b-a)*i/n),z])
 const iron=0x20212a,brass=0xc68638,olive=0x285350,trim=0xc6af91,tile=0x653334,oak=0x653221,black=0x100d15,glass=0x285170,stoneC=0x95847b
 const sides=[-1,1]
 function vine(x,y,z,n=23){
  let g=pick([0x416834,0x7b8e41,0x255340,0x305632])
  for(let i=0;i<n;i++){
   let a=i%2?1:-1,w=.043+R()*.085
   e(x+.11*a+sin(i*.53)*.092,y-i*.078,z+R()*.09,w,w*1.32,.04,i%3?g:0x648244,6,a*.74)
  }
 }
 function planter(x,y,z,w=1.5){
  B(x,y,z,w,.24,.28,0x974526,3);B(x,y+.12,z,w+.05,.055,.32,0xcc6845)
  for(let i=0;i<18;i++){
   let u=x+w*(R()-.5),v=y+.18+R()*.14
   e(u,v,z,.12,.13,.15,pick([0x43672d,0x799443,0x304722]),6,R()-.5)
   e(u,v+.11,z+.086,.059,.069,.061,pick([0xf44b38,0xff8576,0xffc564,0xd3223f]),6)
  }
  vine(x-w*.35,y+.14,z+.19,8)
 }
 function ironwork(x,y,z,w){
  B(x,y+1,z,w,.055,.06,iron,5);B(x,y+.13,z,w,.035,.04,iron,5)
  for(let u=-w*.5;u<=w*.5+.01;u+=.22){
   Y(u+x,y,z,1,.015,iron);e(u+x,y+.48,z,.038,.07,.038,brass,5)
   if(u<w*.5-.1)path(arc(x+u+.11,y+.69,z,.103,.174,0,tau,9),.012,iron,5,.012,4)
  }
 }
 function windowBay(x,y,w,open,bal,sh,near){
  let h=open?2.42:bal?2.24:1.93,b=y-h/2
  if(!open){
   B(x,y,.04,w,h,.12,oak,3)
   B(x,y,.115,w-.12,h-.13,.035,R()<.13?0xeba15e:glass,R()<.13?20:4)
   for(let a of [0,.45])B(x,y+a,.145,w,.057,.058,trim,3)
   B(x,y,.15,.061,h,.06,trim,3)
  }
  for(let a of sides){
   B(x+a*(w/2+.08),y,.099,.16,h+.22,.23,trim,14)
   if(sh){
    let u=x+a*(w*.74+.25),c=open?olive:sh
    B(u,y,.117,w*.45,h,.15,c,3)
    for(let j=0;j<(near?16:6);j++)B(u,b+.12+j*(h-.2)/(near?16:6),.214,w*.39,.059,.058,c,3)
    for(let i of sides)B(u+i*w*.196,y,.218,.062,h,.06,c,3)
   }
  }
  for(let a of sides)B(x,y+a*(h/2+.07),.14,w+.56,.16,.39,trim,14)
  B(x,y+h/2+.19,.12,w+.64,.071,.4,stoneC,14)
  if(bal){
   B(x,b-.14,.55,w+1.22,.2,1.28,stoneC,14)
   ironwork(x,b,1.13,w+1)
   for(let a of sides){
    let u=x+a*(w*.5+.5)
    rod([u,b+1,0],[u,b+1,1.14],.032,iron)
    rod([u,b-.94,0],[u,b-.2,1],.058,iron)
   }
   if(near)planter(x+.19,b+.94,1.2)
  }else if(near&&(open||R()<.54))planter(x+(open?-.32:0),b+.02,.34,open?1.15:w)
 }
 function roof(w,h){
  rod([-w/2,h,.43],[w/2,h,.43],.098,iron)
  B(0,h-.04,.08,w+.12,.21,.63,trim,14)
  for(let j=0;j<2;j++)face([-w/2,h,-7.2*j],[w/2,h,-7.2*j],[w/2,h+2.55,-3.6],[-w/2,h+2.55,-3.6],tile,2)
  for(let j=0;j<w;j++)B(j-w/2+.22,h-.23,.23,.21,.32,.39,stoneC)
  for(let a of sides){
   B(w*.34*a,h+1.52,-2.05,.62,2.04,1.04,0x874e37,2)
   B(w*.34*a,h+2.56,-2.05,.76,.18,1.18,stoneC)
   Y(w*.34*a,h+2.65,-2.05,.48,.185,tile)
  }
 }
 function block(s,z,w,h,type=''){
  wall(s,z)
  let near=z>-14,sh=pick([olive,0x3e3640,0x612723,0x283d43]),c=type=='bulb'?0xd89962:type?0xad5841:pick([0xc68f72,0xb09e80,0xcaad81,0x9e624b,0xa15436,0x989376]),m=(type=='cafe'||!type&&R()<.38)?2:1
  let base=type=='cafe'?4.45:3.62
  function slab(x,y,b,a){B(x,(y+b)/2,-.34,a,b-y,.68,c,m)}
  if(type=='bulb'){
   for(let a of sides)slab(a*(w/4+.62),base,h,w/2-1.24)
   slab(0,base,5.96,2.48);slab(0,8.38,h,2.48)
  }else slab(0,base,h,w)
  if(!type){
   slab(0,0,base,w)
   let door=-w*.244
   B(door,1.48,.03,1.88,2.96,.25,stoneC,14)
   B(door,1.39,.18,1.55,2.78,.14,oak,3)
   for(let a of sides)for(let j=0;j<3;j++)B(door+a*.352,.59+j*.81,.265,.55,.65,.047,0x422221,3)
   E(door+.58,1.27,.32,.074,.074,.074,brass,5)
   windowBay(-door,1.91,1.45,false,false,sh,near)
  }
  for(let i=0;i<3;i++)B(0,[.24,base-.06,base+.13][i],.07,w,[.48,.22,.085][i],.35,i?trim:stoneC,14)
  let bays=type=='bulb'?3:2
  for(let y=base+1.59;y<h-.9;y+=3.05)for(let j=0;j<bays;j++){
   let x=(j-(bays-1)/2)*w/bays,open=type=='bulb'&&j==1&&y>7
   if(type=='bulb'&&j==1&&y<7){
    for(let a of sides){B(a*.74,4.75,.1,.16,1.34,.21,stoneC,14);B(a*.74,5.26,.26,.22,.32,.45,trim,14)}
    B(0,4.669,.031,1.37,.98,.124,olive,3)
    for(let k=-2;k<=2;k++)B(k*.275,4.669,.12,.034,.98,.082,iron)
    continue
   }
   windowBay(x,open?7.17:y,open?2.48:1.46,open,!open&&near&&R()<.37,sh,near)
  }
  for(let a of sides){
   let x=a*(w/2-.17)
   for(let y=.24;y<h-.4;y+=.47)B(x,y,.053,y%.94<.47?.46:.29,.444,.23,trim,14)
   if(near&&a==1){
    Y(x-.18,0,.32,h,.081,iron);for(let y=.4;y<h;y+=1.5)Y(x-.18,y,.32,.076,.113,brass)
    for(let j=0;j<6;j++)vine(x-.35-R()*.7,h-R()*3,.34,16+R()*32)
   }
  }
  roof(w,h);flush()
 }
 seed=745
 block(-1,0,11,9.34,'bulb');block(1,-1,8.8,10.6,'cafe')
 for(let s of sides){
  let z=s<0?-5.5:-5.4
  for(let w of [7.7,6.55,7.5,8.7]){
   block(s,z-w/2,w,z<-15?7.1:pick([7.36,10.37,10.27]));z-=w
  }
  block(s,s<0?9.5:11.35,8,10.44)
 }
 wall(-1,0)
 const skin=0x925039,hair=0x251a24,coat=0x263857
 B(0,7.12,-2.01,4.8,3.6,.1,0x25456a,16)
 for(let a of sides){
  B(1.6*a,7.12,-1,.14,3.55,2.12,0x85462c)
  B(0,7.17+1.28*a,-.79,2.5,.13,2.2,oak)
  B(1.19*a,7.17,.03,.115,2.44,.29,oak,3)
  for(let j=0;j<7;j++)E(a*(1.06-.048*j),7.18,-.24+.056*sin(3*j),.075,1.57,.093,0xb35f34,7)
 }
 B(0,8.23,.13,2.44,.087,.25,oak)
 B(-.18,8.32,.35,.083,.075,.86,iron)
 Y(-.18,7.7,.75,.61,.013,black)
 Y(-.18,7.69,.75,.15,.084,brass,5,.063,12)
 for(let i=0;i<4;i++)Y(-.18,7.653+i*.023,.75,.014,.057,iron)
 Y(-.18,7.57,.75,.089,.074,0xffedc4,8,.05)
 E(-.18,7.55,.75,.102,.112,.102,0xffefb9,8)
 B(.36,7.08,.15,.113,.18,.047,0xebe6d4)
 B(.36,7.09,.186,.054,.066,.04,brass)
 E(.78,6.27,-.103,.325,.685,.225,coat,3,.084)
 E(.75,6.77,-.1,.307,.205,.212,coat)
 Y(.7,6.79,-.09,.37,.106,skin,0,.092)
 E(.672,7.193,-.04,.195,.256,.201,skin)
 E(.638,7.094,-.001,.153,.158,.16,skin)
 E(.54,7.155,.091,.077,.053,.044,skin,0,.22)
 E(.699,7.304,-.071,.22,.204,.222,hair,3)
 E(.838,7.18,-.095,.133,.226,.183,hair,3)
 E(.984,7.3,-.145,.138,.149,.136,hair)
 E(.787,7.146,.125,.047,.071,.035,skin)
 E(.598,7.21,.134,.028,.013,.01,hair)
 rod([.34,7.86,.02],[.34,7.16,.02],.008,black)
 flush()
 const arm=(p,q,r,c)=>{rod(p,q,r,c,0,r*.73,10);E(...q,r*.76,r*.76,r*.76,c)}
 arm([.91,6.78,.01],[.805,6.48,.226],.115,coat)
 arm([.805,6.48,.226],[.468,6.98,.25],.089,coat)
 E(.436,7.006,.247,.061,.103,.061,skin,0,-.53)
 for(let j=0;j<4;j++)rod([.431,7.03-j*.015,.257],[.358+j*.013,7.09-j*.031,.218],.014,skin,0,.011)
 const hand=flush(),pivot=frame(.91,6.78,.01)
 function bottle(x,y,z,k=1){
  let c=pick([0x256453,0x469b77,0xc55a19,0x91b982,0x246889,0xd58b38,0x772836]),r=.065*k
  Y(x,y,z,.235*k,r,c,15)
  Y(x,y+.235*k,z,.064*k,r,c,15,.024*k)
  Y(x,y+.298*k,z,.112*k,.024*k,c,15)
  Y(x,y+.395*k,z,.032*k,.032*k,brass)
  Y(x,y+.068*k,z,.109*k,r+.0015,pick([trim,tile,0xd8b86c]),3)
 }
 function store(cafe){
  let w=cafe?8.8:11,h=cafe?4.45:3.62
  wall(cafe?1:-1,cafe?-1:0)
  B(0,h*.5,-2.14,w,h,.17,0x743b28,2)
  for(let a of sides){
   B(a*(w/2-.43),h*.5,-.9,.86,h,2.1,tile,2)
   B(0,h/2+a*h/2,-1,w,.15,2.35,oak)
  }
  for(let z of [.19,.28])B(0,h-.39,z,w,.57,.17,cafe?0x6f1926:olive,3)
  for(let a of sides)B(0,h-.39+a*.25,.392,w,.032,.074,brass,5)
  let door=cafe?-2.9:3.47
  B(door,1.53,.04,1.62,3.06,.19,oak,3)
  B(door,1.97,.143,1.24,1.85,.08,glass,4)
  for(let a of sides)B(door+a*.31,.64,.168,.54,.62,.055,tile,3)
  Y(door+.55,1.14,.26,.52,.029,brass)
  B(door,.145,.35,1.92,.29,.71,stoneC,14)
  for(let j=-2;j<=2;j++){
   let x=j*(cafe?1.89:2.25)
   B(x,h*.5,.079,.15,h,.26,cafe?oak:olive,3)
   for(let i of [.26,.74,h-.81])B(x,i,.133,.24,.127,.32,brass,5)
  }
  B(0,.426,.04,w,.76,.24,cafe?oak:olive,3);B(0,.8,.11,w,.108,.4,trim,14)
  B(0,h-1,.06,w,.065,.15,brass)
  if(cafe){
   B(0,1,-.94,7.7,.74,.76,oak,3);B(0,1.33,-.94,7.9,.113,.92,0xa35528,5)
   for(let j=-3;j<=3;j++)B(j,1.045,-.54,.91,.48,.036,tile,3)
   for(let a of sides){
    B(.24,2.67+a*1.12,-1.655,6.69,.125,.11,brass,5)
    B(.24+3.28*a,2.67,-1.655,.136,2.25,.11,brass,5)
   }
   for(let i=0;i<17;i++)bottle(-2.98+R()*6.37,1.392,-.84,.85+.61*R())
   for(let j=-1;j<=1;j++){
    Y(j*2,3.01,-.63,1.4,.014,iron)
    Y(j*2,2.91,-.63,.256,.305,brass,5,.055,18)
   }
  }else for(let j=0;j<4;j++){
   let y=.866+j*.59
   B(-.82,y-.039,-.19,6.96,.078,.65,oak,3)
   for(let i=0;i<29;i++)if(R()>.17)bottle(-4.04+i*.231,y,-.102,R()*.54+.68)
  }
  for(let i=0;i<24;i++){
   let u=(i-12)*w/24,v=u+w/24,c=i%2?0xe4bf91:cafe?0xb32c30:0x297572
   face([u,h-.16,.23],[v,h-.16,.23],[v,h-.91,1.09],[u,h-.91,1.09],c,3)
   B((u+v)/2,h-.97,1.09,v-u,.124,.038,c,3)
   e((u+v)/2,h-1.03,1.09,(v-u)*.5,.126,.025,c,3)
  }
  flush()
 }
 store(false);store(true)
 face([-3,1.58,-1.65],[3.48,1.58,-1.65],[3.48,3.76,-1.65],[-3,3.76,-1.65],trim,12)
 let mirror=flush()
 function cafeSet(z){
  world()
  let x=2.95
  Y(x,.86,z,.065,.552,oak,3,.552,26)
  Y(x,.23,z,.63,.048,iron)
  for(let a of sides)for(let b of sides)rod([x,.28,z],[x+a*.28,.146,z+b*.28],.024,iron)
  Y(x,.928,z,.161,.067,trim,0,.048)
  for(let j=0;j<5;j++){
   let p=[x+R()*.2-.1,1.22+R()*.09,z+R()*.12-.06]
   rod([x,1.07,z],p,.006,olive);e(...p,.046,.053,.048,0xe33742)
  }
  for(let a of sides){
   let v=z+a*.723
   Y(x,.544,v,.05,.26,0x974924,3,.26,18)
   for(let b of sides){
    let u=x+b*.19
    for(let j of sides)rod([u,.14,v+j*.203],[u,.564,v-j*.194],.017,iron)
    rod([u,.557,v+a*.19],[u,1.113,v+a*.28],.021,iron)
   }
   B(x,1.039,v+a*.271,.46,.123,.044,oak,3)
   path(arc(x,.825,v+a*.23,.129,.121),.014,brass)
  }
 }
 for(let z of [-2.08,.18,2.4])cafeSet(z)
 function lantern(){
  const x=-2.92,z=-6
  for(let [y,h,r,b] of [[.14,.17,.315,.31],[.31,.26,.27,.16],[.57,.52,.149,.111],[1.09,.14,.156,.136],[1.23,1.57,.088,.067],[2.8,.22,.134,.084],[3.02,.18,.083,.255],[3.2,.081,.285,.288],[4.04,.061,.413,.418],[4.1,.244,.395,.094],[4.34,.16,.072,.046]])Y(x,y,z,h,r,iron,5,b,10)
  for(let y of [.37,1.05,1.238,2.81,3.18,4.09])Y(x,y,z,.042,y>4?.417:y>3?.25:.15,brass)
  E(x,4.48,z,.083,.135,.083,brass,5)
  Y(x,3.28,z,.76,.216,0xffdf98,9,.322,6)
  for(let j=0;j<6;j++){
   let a=cos(j*tau/6),b=sin(j*tau/6)
   rod([x+.235*a,3.25,z+.235*b],[x+.342*a,4.08,z+.342*b],.023,iron)
  }
  for(let a of sides)path(arc(x+.225*a,2.86,z,.18,.24),.025,iron)
 }
 lantern()
 const cx=3.01,cy=3.68,cz=-3.7
 B(3.81,4.62,cz,1.9,.103,.105,iron)
 rod([4.47,5.12,cz],[3.44,4.62,cz],.046,iron)
 for(let a of sides)Y(cx+.396*a,4.18,cz,.44,.022,brass)
 rod([cx,cy,cz-.079],[cx,cy,cz+.024],.721,0x330f20,5,.721,48)
 path(arc(cx,cy,cz+.049,.642,.642,0,tau,48),.02,0xff2756,10)
 for(let ps of [arc(0,-.034,0,.321,.279,PI,tau),[[-.32,-.034],[.32,-.034]],[[.3,-.088],[.449,-.072],[.465,-.163],[.366,-.24],[.242,-.234]],[[-.38,-.343],[.357,-.343]],...[-1,0,1].map(a=>arc(a*.145,.246,0,.04,.14,-PI*.5,PI*.5,9))])path(ps.map(([x,y])=>[cx+x,cy+y,cz+.081]),.022,0xff683e,10)
 flush()
 wall(-1,2.2)
 for(let x of [-.69,.69]){
  path(arc(x,.61,.54,.465,.465,0,tau,40),.035,black)
  path(arc(x,.61,.54,.423,.423,0,tau,40),.015,trim)
  for(let j=0;j<9;j++)path(arc(x,.61,.54,.42,.42,j*PI/9,j*PI/9+PI,1),.006,stoneC,5,.006,4)
 }
 const bike=(...ps)=>path(ps.map(([x,y])=>[x,y,.56]),.029,0xbd4022)
 bike([-.69,.61],[-.236,1.13],[.479,1.13],[-.11,.573],[-.69,.61])
 bike([-.29,1.31],[-.11,.573]);bike([.69,.61],[.39,1.42])
 E(-.293,1.27,.56,.198,.06,.082,0x331511)
 path([ [.49,1.43,.25],[.395,1.4,.56],[.49,1.43,.91] ],.031,trim)
 path(arc(-.11,.573,.614,.126,.126),.016,brass)
 for(let a of sides)B(-.11+.16*a,.57,.68,.128,.043,.15,iron)
 wall(1,5.48)
 B(0,.59,1.31,4.09,1.18,.55,0x86503e,2);B(0,1.18,1.31,4.19,.14,.73,stoneC,14)
 for(let i=0;i<28;i++)vine(2*R()-1.7,1.22,1.59,R()*16)
 for(let j=0;j<155;j++){
  let x=4*R()-2
  e(x,1.23+R()*.94,.51+.2*R(),.22,.28,.31,pick([0x132915,0x243617,0x10262a]),6)
  if(j<21)vine(x,1.49+R()*.7,1,11)
 }
 const fur=0x19171d
 wall(1,4.45)
 E(0,1.515,1.52,.194,.298,.183,fur)
 E(.017,1.673,1.639,.137,.26,.138,fur)
 E(.023,1.938,1.68,.161,.149,.152,fur)
 for(let a of sides){
  Y(.023+a*.106,2.008,1.687,.161,.081,fur,0,.005)
  E(.023+a*.064,1.948,1.817,.033,.022,.014,0xffcf63,11);E(.023+a*.064,1.948,1.828,.009,.022,.009,black)
  E(.02+a*.068,1.404,1.68,.041,.163,.053,fur)
  for(let i=-1;i<2;i++)rod([.023,1.882,1.831],[.023+.216*a,1.875+i*.037,1.93],.002,trim)
 }
 flush()
 for(let i=0;i<15;i++)e(-.116-i*.009,1.377-i*.04,1.57+.19*Math.min(i/5,1),.038,.054,.04,fur)
 const tail=flush()
 world()
 for(let a of sides){
  B(a*3.636,.056,-12,1.93,.117,53,stoneC,14)
  for(let j=-37;j<13;j++)B(a*2.67,.071,j,.222,.142,.988,0x776a64,14)
 }
 for(let i=0;i<8;i++){
  let z=-3.09-i*3.3,y=9.18-R()*2.86
  const line=x=>[x,y+.038*x*x,z+x*.39]
  path(Array.from({length:21},(_,j)=>line(j*.46-4.6)),.015,iron)
  if(i%3==1||i==0)for(let x=-4;x<3;x+=1.31){
   if(R()<.3||i==0&&x<.5)continue
   let c=pick([0xe2cbac,0x673c47,0xabbbaa,0x285159,0xc69468]),h=.77+R()*.81
   for(let j=0;j<13;j++){
    const p=(k,r)=>{let [X,Y,Z]=line(x+k*.073);return [X,Y-r*h,Z+.051*cos(2.38*k)+.113*r]}
    face(p(j,0),p(j+1,0),p(j+1,1),p(j,1),c,7)
   }
  }
 }
 flush()
 for(let j=0;j<124;j++){
  let x=(2.1+R()*.57)*pick(sides),z=9-R()*30
  e(x,.012,z,.025+R()*.044,.007,.045,pick([0x7d3921,0xab5125,0xd69741]),6)
 }
 for(let j=0;j<14;j++){
  let x=pick(sides)*(3.23+R()),z=-8.3-R()*11
  Y(x,.11,z,.72,.246,0x9f4328,0,.413)
  Y(x,.74,z,.12,.452,0xb35637,0)
  for(let k=0;k<15;k++)e(x+R()*.63-.32,.91+R()*.9,z+R()*.58-.29,.191,.323,.2,pick([0x324726,0x527537,0x214f42]),6)
 }
 const z=-22
 for(let a of sides){
  for(let j=0;j<10;j++)B(2.53*a,.117+j*.208,z+1.19,.369,.201,.12,trim,14)
  B(3.69*a,2,z,2.5,4,2.36,0x956857,2)
  B(3.69*a,2.11,z,2.72,.23,2.55,trim,14)
 }
 B(0,5.33,z,10,1.5,2.36,0x976d51,2)
 B(0,6.09,z,10,.22,2.6,trim,14)
 for(let j=0;j<26;j++){
  let a=j*PI/26,b=a+PI/26
  const pt=(v,r,d)=>[cos(v)*r,2.17+sin(v)*r,z+d]
  for(let k of sides)face(pt(a,2.44,1.18*k),pt(b,2.44,1.18*k),[cos(b)*2.44,4.61,z+1.18*k],[cos(a)*2.44,4.61,z+1.18*k],stoneC,1)
  face(pt(a,2.44,1.18),pt(b,2.44,1.18),pt(b,2.44,-1.18),pt(a,2.44,-1.18),trim,14)
  face(pt(a,2.41,1.21),pt(b-.005,2.41,1.21),pt(b-.005,2.81,1.21),pt(a,2.81,1.21),trim,14)
 }
 ironwork(0,6.18,z+1,9)
 for(let j=-1;j<=1;j++){
  planter(2.69*j,6.79,z+1.1,2.24)
  for(let i=0;i<5;i++)vine(2.69*j+R()*1.78-.89,6.84,z+1.44,R()*18)
 }
 for(let a of sides)for(let j=0;j<3;j++){
  let x=a*(1.45+j*.31)
  B(x,1.27,-27,.11,2.54,.1,iron)
  E(x,2.67,-27,.103,.231,.103,brass,5)
 }
 B(0,2.63,-27,4.47,.121,.14,iron)
 for(let j=-9;j<=9;j++)Y(j*.22,0,-27,2.61,.024,iron)
 B(0,2.96,-35,4.83,5.92,.34,0x426788,16)
 for(let j=-2;j<=2;j++)B(j*.76,2.96,-34.74,.13,5.92,.24,iron)
 for(let i=-3;i<=3;i++){
  let x=i*4.1
  B(x,3.7,-39,4.09,7.4,6,stoneC,1)
  Y(x,7.41,-39,3.28,3.46,tile,2,.01,4)
 }
 const bell=1.58
 B(bell,7,-33,4.41,14,4.41,0xc4ae91,2)
 for(let h of [8.14,11.65,13.94,14.24])B(bell,h,-33,4.87,.23,4.87,trim)
 for(let a of sides){
  B(bell+a*2,9.79,-30.78,.39,8,.34,trim,14)
  Y(bell+a*2,14.17,-31,2.56,.32,iron,5,0)
 }
 for(let j=-1;j<=1;j++){
  B(bell+j*.97,12.68,-30.762,.67,1.4,.14,iron)
  E(bell+j*.97,13.36,-30.762,.336,.36,.075,iron)
 }
 Y(bell,14.29,-33,5.79,3.04,0x283744,5,.021,8)
 Y(bell,19.94,-33,1.48,.061,brass);B(bell,20.88,-33,1,.103,.1,brass)
 E(bell,9.89,-30.723,1.37,1.37,.124,0xd9c48a,11)
 path(arc(bell,9.89,-30.73,1.43,1.43,0,tau,36),.109,brass)
 for(let i=0;i<12;i++){
  let a=tau*i/12
  B(bell+1.157*cos(a),9.89+1.157*sin(a),-30.606,.253,.068,.065,iron,0,a)
 }
 for(let [x,y] of [[.23,.91],[-.72,.21]])rod([bell,9.89,-30.52],[bell+x,9.89+y,-30.53],.062,iron)
 flush()
 for(let i=0;i<21;i++)for(let a of sides)face([0,0,0],[0,.039,.018*a],[.027,.045,.01*a],[.012,.01,0],[i/21,1,1],17)
 for(let a of sides)for(let i=0;i<5;i++){
  let z=6-i*4.66
  rod([a*4.55,4.06,z],[a*2.58,3.92,z],.036,iron)
  e(a*2.58,3.91,z,.012,.044,.012,[i*.79+(a+1)*.24,.7,.9],18)
 }
 flush()
 face([-5,0,15],[5,0,15],[5,0,-45],[-5,0,-45],0x635964,13)
 const floorMesh=flush()
 const targets=(w,h,depth=true)=>new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,depthBuffer:depth})
 const main=targets(W,H),wet=targets(W>>1,H>>1),bar=targets(W>>1,H>>1),twice=targets(W>>2,H>>2)
 main.depthTexture=new T.DepthTexture(W,H)
 uniform('lake',wet.texture);uniform('bar',bar.texture)
 mirror.visible=floorMesh.visible=hand.visible=false
 const cube=mat(vs,`varying vec3 P; varying vec4 ink;
 void main(){
 float d=distance(P,cameraPosition);
 if(d<.235||ink.w>7.5&&ink.w<10.5||ink.w>16.5)discard;
 gl_FragColor=vec4(1./d,0.,0.,1.);
 }`)
 scene.overrideMaterial=cube
 let code='',lit='',mist=''
 for(let [j,[x,y,z,on,off]] of lamps.entries()){
  let rt=new T.WebGLCubeRenderTarget(512,{type:T.HalfFloatType}),lightCam=new T.CubeCamera(.02,65,rt)
  lightCam.position.set(x,y,z);lightCam.update(renderer,scene);uniform('sh'+j,rt.texture)
  let l='L'+j,c='C'+j,r='R'+j,s='sh'+j
  code+=`uniform samplerCube ${s};
  const vec3 ${l}=vec3(${x},${y},${z}),${c}=vec3(${['1.,.461,.147','1.,.64,.236','1.,.044,.112'][j]});
  vec2 range${j}(){return (vec2(time)-vec2(${on},${off}))*5.;}
  `
  lit+=`{
   vec2 ${r}=range${j}();
   vec3 a=${l}-P;float d=length(a);a/=d;
   float pulse=gate(${r},D+d);
   if(mat==${j+8}.)color=vec3(.028,.046,.077)*(.5+abs(dot(n,V)))+mix(${c},albedo,.32)*gate(${r},distance(eye,${l}))*6.3;
   else if(pulse>0.){
    float sh=shadow(${s},-a,d,n);
    float diff=max(0.,dot(n,a));
    float spec=max(0.,dot(reflect(-V,n),a));
    vec3 brdf=albedo*(diff+.142*max(0.,a.y)+.089)+gloss*pow(spec,power)*2.4;
    color+=pulse*${c}*brdf*sh*${[96,44,35][j]}./(16.+d*d);
   }
  }`
  mist+=`color+=scatter(${l}-eye,${c},range${j}(),ray,D,${[1,.86,.77][j].toFixed(2)},${s});`
 }
 scene.overrideMaterial=null
 hand.visible=true
 const shared=`uniform float time,pass;
 uniform vec3 eye;
 uniform vec2 size;
 uniform sampler2D cloud;
 ${code}
 float sat(float x){return clamp(x,0.,1.);}
 float gate(vec2 r,float d){return smoothstep(0.,.068,r.x-d)-smoothstep(0.,.068,r.y-d);}
 vec3 air(vec3 ray){return mix(vec3(.069,.164,.265),vec3(.009,.025,.074),smoothstep(.0,.55,ray.y));}
 `
 S.vertexShader=vs
 S.uniforms=U;S.side=T.DoubleSide
 S.fragmentShader=shared+`
 varying vec3 N,P;
 varying vec4 ink;
 uniform sampler2D stone,lake,bar;
 float shadow(samplerCube s,vec3 a,float d,vec3 n){
  vec3 h=a+.034*n/d;
  vec3 u=normalize(cross(h,abs(h.y)>.98?vec3(1,0,0):vec3(0,1,0)))*.0042,v=cross(u,h);
  vec4 ds=vec4(textureCube(s,h+u).x,textureCube(s,h-u).x,textureCube(s,h+v).x,textureCube(s,h-v).x);
  return dot(smoothstep(d-.05-d*.008,d-.016,1./max(vec4(.001),ds)),vec4(.25));
 }
 void main(){
  if(pass>1.5&&P.x>=6.25)discard;
  vec2 uv=gl_FragCoord.xy/size;
  vec3 V=eye-P;float D=length(V);V/=D;
  vec3 n=normalize(N);if(dot(n,V)<0.)n=-n;
  float mat=floor(ink.w+.5);
  vec3 albedo=ink.rgb,color;
  if(mat==12.){
   gl_FragColor=vec4(texture2D(bar,uv*(pass==1.?2.:1.)).rgb*vec3(.79,.82,.77)+vec3(.012,.02,.025),1);return;
  }
  vec3 A=abs(n);
  vec2 tc=A.y>.64?P.xz:vec2(A.x>.57?P.z:P.x,P.y);
  vec4 q=texture2D(cloud,tc*.32);
  float gloss=.123,power=39.,water=0.;
  vec2 shift=vec2(0.);
  if(mat==1.||mat==3.||mat==14.){
   vec4 wash=texture2D(cloud,tc*vec2(.72,.109));
   albedo*=.27+q.r*.85+wash.g*.46+(wash.b-.5)*.21;
   if(mat==3.)albedo*=.55+.56*wash.a;
   if(mat==1.)albedo*=1.-.49*smoothstep(.41,.74,wash.r);
   if(mat==14.)gloss=.38;
   n=normalize(n+(q.rab-.5)*.143);
  }
  if(mat==13.||mat==2.){
   bool road=mat==13.;
   vec4 tile=texture2D(stone,tc/(road?vec2(5.45,5.27):vec2(4.55,3.54)));
   vec2 slope=(tile.xy-.502)*.81;
   albedo*=tile.b*(road?.84:1.4);
   if(road){
    float depth=tile.a+.133*(q.g-.5)+.106*(.65-tile.b);
    water=smoothstep(.47,.56,depth);
    vec2 f=fract(P.xz*.63)-.5;
    float r=length(f),age=fract(time*.6+floor(P.x*.63)*.17+floor(P.z*.63)*.37);
    vec2 ripple=f*sin(r*144.-age*70.)*.049*(1.-age)*(1.-smoothstep(.0,.093,abs(r-age*.48)));
    slope=mix(slope,ripple+(q.ra-.5)*.014,water);
    shift=vec2(slope.x,-slope.y)*vec2(.139,.26);
    gloss=.7+water;power=62.+96.*water;
    albedo*=1.-.75*water;
   }else albedo+=vec3(.148)*(1.-smoothstep(.17,.36,tile.b));
   n=normalize(n+(A.y>.6?vec3(slope.x,0,slope.y):A.x>.6?vec3(0,slope.y,slope.x):vec3(slope,0)));
  }
  if(mat==4.||mat==15.||mat==5.||mat==18.){gloss=1.28;power=124.;albedo*=.59;}
  vec3 R=reflect(-V,n);
  float open=sat(1.-abs(P.x)*.15+P.y*.054);
  vec3 moon=normalize(vec3(-.22,.64,-.94));
  float rim=pow(1.-sat(abs(dot(n,V))),3.);
  vec3 fill=vec3(.026,.062,.128)*(.52+.59*open+.44*n.y);
  color=albedo*(fill+vec3(.112,.197,.295)*max(0.,dot(n,moon))*open);
  color+=gloss*vec3(.32,.62,.88)*(pow(max(0.,dot(R,moon)),power*.43)+(.06+.165*rim)*smoothstep(.26,.94,R.y))*open;
  if(mat==15.||mat==4.)color+=albedo*rim*.39+vec3(.018,.056,.083)*(.34+q.r);
  if(P.y>5.9&&P.y<8.1&&abs(P.z)<1.19&&P.x< -4.41)color+=vec3(.015,.062,.097)*(.22+rim);
  if(mat==16.||mat==11.||mat==20.)color+=albedo*(mat==11.?.44:.32);
  if(mat==18.)color+=vec3(.21,.36,.47);
  if(mat==17.)color+=vec3(.329,.283,.18);
  ${lit}
  if(mat==13.){
   vec2 t=clamp(uv+shift,.001,.999);
   vec3 img=texture2D(lake,t).rgb;
   color+=img*(.16+.46*water+.28*rim);
  }
  if(pass>.5)color=mix(color,air(-V),1.-exp(-.021*D));
  gl_FragColor=vec4(color,1.);
 }`
 const quad=new T.Mesh(new T.PlaneGeometry(2,2));quad.frustumCulled=false
 const quadVS='varying vec2 uv0;void main(){uv0=uv;gl_Position=vec4(position.xy,0.,1.);}'
 const screen=(fs)=>mat(quadVS,'varying vec2 uv0;'+fs)
 const view=new T.Matrix4()
 uniform('inv',view);uniform('depth',main.depthTexture);uniform('base',main.texture)
 const fog=screen(shared+`
 uniform sampler2D depth,base;
 uniform mat4 inv;
 float dist(vec2 uv){return .06/(1.-texture2D(depth,uv).x*(1.-.06/105.));}
 vec3 scatter(vec3 l,vec3 c,vec2 r,vec3 v,float d,float power,samplerCube shadowTex){
  float f=length(l);
  if(r.x<f-.04||r.y>2.*d+f)return vec3(0.);
  float q=dot(l,v),s=max(.0,f*f-q*q),halo=sqrt(s),h=min(d,max(0.,q));
  vec2 t=max(vec2(0.),(r*r-f*f)/max(2.*(r-q),vec2(.001)))*step(vec2(f),r);
  vec2 reach=clamp(t,0.,d);
  float width=max(0.,reach.x-reach.y);
  float lit=gate(r,f)*smoothstep(q-.54,q-.02,d)*step(.001,q);
  float b=sqrt(s+3.);
  vec2 limits=atan((reach-q)/b);
  float haze=0.;
  if(width>.01){
   for(int k=0;k<5;k++){
    float z=q+b*tan(mix(limits.y,limits.x,(float(k)+.5)*.2));
    vec3 X=v*z-l;
    float den=texture2D(cloud,(eye+v*z).xz*.134+v.y*z*.043+time*.011).r;
    float vis=1.-smoothstep(.98,1.06,(length(X)-.085)*textureCube(shadowTex,X).x);
    haze+=vis*den*den;
   }
  }
  haze*=(limits.x-limits.y)/b*.079;
  float glow=(1.4*exp(-halo*6.8)+.154*exp(-halo*1.73))*lit;
  float edge=0.;
  for(int i=0;i<2;i++){
   float m=t[i];
   if(m>.001&&m<d+1.){
    vec3 p=v*m-l;
    vec3 w=v*m+eye;
    float den=texture2D(cloud,w.xz*.217+w.y*.063+time*.021).r;
    float sh=1.-smoothstep(.97,1.07,(length(p)-.11)*textureCube(shadowTex,p).r);
    float strip=1.-smoothstep(.0,.124,abs(r[i]-d-length(v*d-l)));
    edge+=sh*(.044+strip*1.05+den*den*.57)*exp(-abs(w.y-2.)*.156)*34./(16.+dot(p,p))*(1.-smoothstep(d,d+.08,m))*smoothstep(.01,1.9,m);
   }
  }
  return power*(c*(glow+haze)+mix(c,vec3(1.,.79,.51),.24)*edge);
 }
 void main(){
  vec4 w=inv*vec4(uv0*2.-1.,1.,1.);
  vec3 r=w.xyz/w.w-eye,ray=normalize(r);
  float z=dist(uv0),D=z*length(r)/105.;
  vec3 p=eye+D*ray;
  vec3 color=texture2D(base,uv0).rgb;
  if(z>100.){
   vec2 u=ray.xy/(.17+abs(ray.z))*.36;
   float f=texture2D(cloud,u*vec2(.84,1.48)+vec2(time*.0012,0)).r;
   float moon=distance(ray,normalize(vec3(-.098,.415,-1.)));
   color=air(ray)*(.72+f)+vec3(.66,.88,1.)*((1.-smoothstep(.028,.03,moon))*2.43+exp(-moon*11.)*.59)*(.43+f);
   color+=vec3(.075,.136,.196)*smoothstep(.34,.68,f);
  }else{
   float occ=0.;
   vec2 o=vec2(1.,.0);
   for(int i=0;i<8;i++){
    float k=float(i)+1.;
    float dif=z-dist(uv0+o*(1.6+k*17./max(2.,z))/size);
    occ+=smoothstep(.023,.17,dif)*(1.-smoothstep(.24,1.63,dif));
    o=mat2(-.737,.676,-.676,-.737)*o;
   }
   color*=1.-occ*.106;
   vec3 a=eye+ray*min(D,13.);
   vec4 g=texture2D(cloud,a.xz*.107+a.y*.08-vec2(.013,.023)*time);
   float haze=(.006+.00047*D)*(g.r+.55)+.032*g.g*g.g*exp(-abs(p.y-1.)*.6);
   color=mix(color,air(ray),1.-exp(-D*haze));
  }
  ${mist}
  gl_FragColor=vec4(color,1.);
 }`)
 const frameRT=targets(W,H,false),bloom=targets(W>>2,H>>2,false)
 uniform('beauty',frameRT.texture);uniform('bloom',bloom.texture)
 const blur=screen(`
 uniform sampler2D beauty;
 uniform vec2 size;
 void main(){
  vec3 c=vec3(0.);
  for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)c+=max(vec3(0.),texture2D(beauty,uv0+vec2(i,j)*3./size).rgb-.45);
  gl_FragColor=vec4(c/25.,1.);
 }`)
 const grade=screen(`
 uniform sampler2D beauty,bloom,grain;
 uniform float time;
 uniform vec2 size;
 void main(){
  vec2 q=uv0-.5,p=1./size;
  vec3 c=texture2D(beauty,uv0).rgb;
  vec3 b=texture2D(bloom,uv0).rgb;
  vec3 sum=vec3(0.);
  for(int i=0;i<4;i++){
   vec2 k=vec2(i==0?1:i==1?-1:0,i==2?1:i==3?-1:0);
   b+=.43*texture2D(bloom,uv0+k*p*11.).rgb;
   sum+=texture2D(beauty,uv0+k*p*.67).rgb;
  }
  c=mix(c,sum*.25,.36)+.062*b;
  c*=1.06-1.21*dot(q,q);
  c=max(c-.002,vec3(0.));
  c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
  c=pow(c,vec3(.48));
  float noise=texture2D(grain,(gl_FragCoord.xy+floor(time*24.)*vec2(67.,23.))/128.).r-.5;
  gl_FragColor=vec4((c+.027*noise)*(1.-smoothstep(44.4,45.,time)),1.);
 }`)
 function draw(t){
  U.time.value=t
  let [x,y,z,yaw,pitch,fov]=pose(t)
  cam.position.set(x,y,z);cam.fov=fov;cam.rotation.set(pitch*rad,yaw*-rad,0,'YXZ')
  cam.updateProjectionMatrix();cam.updateMatrixWorld()
  view.multiplyMatrices(cam.matrixWorld,cam.projectionMatrixInverse)
  let lag=cam.position.distanceTo(V(...lamps[0].slice(0,3)))/5
  let a=t-lag
  hand.rotation.x=.94*(1-exp(-((Math.min(Math.abs(a),Math.abs(a-lamps[0][4]))/.568)**2)))
  hand.position.copy(pivot).sub(pivot.clone().applyEuler(hand.rotation))
  tail.rotation.z=.255*sin(t*1.92)
  tail.position.set(1.384*sin(tail.rotation.z),1.38*(1-cos(tail.rotation.z))-3.05*sin(tail.rotation.z),0)
  function render(rt,obj=scene){
   renderer.setRenderTarget(rt);renderer.render(obj,cam)
  }
  cam.matrixAutoUpdate=cam.matrixWorldAutoUpdate=false
  for(let j of [3,2,1,0]){
   U.pass.value=j
   U.lake.value=j?null:wet.texture;U.bar.value=j>1?null:j?twice.texture:bar.texture
   floorMesh.visible=j==0;mirror.visible=j<2
   let refl=new T.Matrix4()
   if(j>1)refl.makeScale(-1,j==3?-1:1,1).setPosition(12.5,0,0)
   if(j==1)refl.makeScale(1,-1,1)
   cam.matrixWorld.multiplyMatrices(refl,view).multiply(cam.projectionMatrix)
   cam.matrixWorldInverse.copy(cam.matrixWorld).invert()
   U.eye.value.setFromMatrixPosition(cam.matrixWorld)
   renderer.setClearColor(j?0x49637a:0)
   render([main,wet,bar,twice][j])
  }
  cam.matrixAutoUpdate=cam.matrixWorldAutoUpdate=true
  for(let [rt,m] of [[frameRT,fog],[bloom,blur],[null,grade]]){quad.material=m;render(rt,quad)}
 }
 window.renderAt=draw
 return {draw,gl}
}
