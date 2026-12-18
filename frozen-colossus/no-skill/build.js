import * as T from './three.module.js'
const {sin,cos,PI,sqrt,abs,max,min,pow,floor,exp}=Math,tau=2*PI;
let seed=811;
const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296), R=(a,b)=>a+rand()*(b-a);
function hash(x,y){
 let a=Math.imul(x,1597334677)^Math.imul(y,3812015801);a=Math.imul(a^(a>>>16),0x7feb352d);a=Math.imul(a^(a>>>15),0x846ca68b);return ((a^(a>>>16))>>>0)/2147483648-1;
}
const mix=(a,b,t)=>a+(b-a)*t, smooth=t=>t*t*(3-2*t);
function noise(x,y){
 let i=floor(x),j=floor(y),a=smooth(x-i),b=smooth(y-j);
 return mix(mix(hash(i,j),hash(i+1,j),a),mix(hash(i,j+1),hash(i+1,j+1),a),b)
}
function fb(x,y,k=6,p=.55){
 let v=0,f=1;
 for(let i=0;i<k;i++){v+=noise(x,y)*f;let z=x;x=1.64*x-1.22*y+71;y=1.22*z+1.64*y;f*=p}
 return v;
}
const V=(x,y,z)=>new T.Vector3(x,y,z), A=(a,b)=>a.map((x,i)=>x+b[i]), S=(a,k)=>a.map(x=>x*k), B=(a,b,t)=>a.map((x,i)=>mix(x,b[i],t))
let M=new T.Matrix4(),batch,world,makeMat;
function open(){batch={v:[],a:[],f:[]}}
function close(kind='solid'){
 let g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(batch.v,3));g.setAttribute('info',new T.Float32BufferAttribute(batch.a,3));g.setIndex(batch.f);g.computeVertexNormals();
 const mesh=new T.Mesh(g,makeMat(kind));world.add(mesh);return mesh
}
function local(pos,rot,fn,scale=[1,1,1]){
 let old=M;M=M.clone().multiply(new T.Matrix4().compose(V(...pos),new T.Quaternion().setFromEuler(new T.Euler(...rot,'YXZ')),V(...scale)));fn();M=old
}
function point(p){return V(...p).applyMatrix4(M).toArray()}
function vert(p,m){
 batch.v.push(...point(p)); typeof m==='number'?batch.a.push(m,1,0):batch.a.push(m[0],m[1],m[2]||0);return batch.v.length/3-1
}
function face(a,b,c){batch.f.push(a,b,c)}
function quad(a,b,c,d){face(a,b,d);face(b,c,d)}
function grid(n,k,fn,m){
 let o=batch.v.length/3;
 for(let j=0;j<=k;j++)for(let i=0;i<=n;i++){
   const p=fn(i/n,j/k,i,j);
   let idx=vert(p,typeof m==='function'?m(p,i,j):m)
   if(i*j)quad(idx-n-2,idx-n-1,idx,idx-1)
 }
}
// Carved profiles, circular bands and inlaid wire
function loft(rows,m,n=48,p=1,fn=null){
 const sc=x=>Math.sign(x)*pow(abs(x),p)
 grid(n,rows.length-1,(u,v,i,j)=>{
 let [y,w,d,z=0,x=0]=rows[j],t=u*tau;
 let q=[x+w*sc(sin(t)),y,z+d*sc(cos(t))];return fn?fn(q,t,j):q
 },m)
}
function ball(center,r,m,n=24,k=14){
 grid(n,k,(u,v)=>A(center,[r[0]*sin(u*tau)*sin(v*PI),-r[1]*cos(v*PI),r[2]*cos(u*tau)*sin(v*PI)]),m)
}
function tube(points,r,m,n=8){
 let up=V(0,0,1);
 const rows=points.map((q,i)=>{
  let dv=V(...points[min(i+1,points.length-1)]).sub(V(...points[max(i-1,0)])).normalize()
  if(abs(up.dot(dv))>.999) up=V(1,0,0);
  let ax=up.clone().cross(dv).normalize();up=dv.clone().cross(ax);
  return [V(...q),ax,up,typeof r==='number'?r:r[i]];
 });
 grid(n,rows.length-1,(u,v,i,j)=>{
 let [p,x,y,s]=rows[j];return p.clone().addScaledVector(x,s*cos(tau*u)).addScaledVector(y,s*sin(tau*u)).toArray()
 },m)
}
function ring(x,y,z,r,w,d,m,start=0,arc=tau,n=96){
 const section=[[-1,-1],[1,-1],[1,.44],[.65,1],[-.72,1],[-1,.45],[-1,-1]];
 for(let j=1;j<section.length;j++)grid(n,1,(u,v)=>{
 let t=u*arc+start,[du,dz]=section[j-1+v];return [x+(r+du*w)*sin(t),y+(r+du*w)*cos(t),z+dz*d]
 },m)
}
function plate(poly,depth,bevel,m,edge=m){
 const c=S(poly.reduce(A),1/poly.length),n=poly.length;
 let rows=[poly.map(p=>A(p,[0,0,-depth])),poly,poly.map(p=>A(B(p,c,bevel),[0,0,min(.6,depth*.35)]))];
 for(let j=0;j<2;j++)for(let i=0;i<n;i++){
  let k=(i+1)%n;quad(...[rows[j][i],rows[j][k],rows[j+1][k],rows[j+1][i]].map(q=>vert(q,edge)))
 }
 const ids=rows[2].map(q=>vert(q,m));
 const mid=vert(A(c,[0,0,min(.6,depth*.35)+.075]),m);
 for(let i=0;i<n;i++)face(mid,ids[i],ids[(i+1)%n])
}
function diamond(x,y,z,w,h,m,e=m){plate([[x,y+h,z],[x+w,y,z],[x,y-h,z],[x-w,y,z]],.32,.21,m,e)}
function pin(p,r,m=2){ball(p,[r,r,.66*r],m,10,6)}
function mirror(fn){for(let i of [-1,1])local([0,0,0],[0,0,0],fn,[i,1,1])}
function icicle(p,h,r){
 let [x,y,z]=p;
 loft([[y-h,0,0,z,x+.09*r],[y-.36*h,r*.64,r*.72,z,x],[y,r,r,z,x],[y+.45*r,0,0,z,x]], [4,R(.75,1.5)],6)
}
function pendant(p,h,n){
 for(let i=0;i<n;i++){let f=R(.16,1)*h;icicle(A(p,[R(-h*.45,h*.45),R(-.1,.2),R(-.22,.22)]),f,R(.024,.075)*h)}
}
function sigil(x,y,z,k,m=2){
 const line=pts=>tube(pts.map(([a,b])=>[x+a*k,y+b*k,z]),.068*k,m,6)
 line([[0,1.35],[0,-1.35]]);line([[0,1.12],[.58,.35],[0,-.4],[-.58,.35],[0,1.12]]);
 line([[-.42,-.36],[0,-.91],[.42,-.36]]);
}
function head(){
 // Hand modelled face. Each horizontal section runs from the philtrum to the far jaw.
 const rows=[
 [-11.45,2.65,8.1,8,7.8,7.3,6.3,5.4],[-10.8,4.25,10,9.96,9.65,9.25,8.3,5.3],
 [-9.55,5.55,10.82,10.76,10.36,9.36,8.1,4.1],[-8.52,6.5,10.64,10.61,10.24,9.14,7.55,3.3],
 [-7.64,7.05,10.3,10.28,10.08,9.14,7.26,2.94],[-7.16,7.21,10.8,10.7,10.11,9.04,7.24,2.7],
 [-6.68,7.36,11.04,10.98,10.26,9.08,7.33,2.6],[-6.41,7.43,10.66,10.61,10.27,9.26,7.55,2.6],
 [-6.05,7.6,11.05,10.96,10.29,9.5,7.66,2.52],[-5.39,7.69,11.12,11.1,10.32,9.6,7.85,2.51],
 [-4.37,8,11.5,11.28,10.45,9.84,8.11,2.33],[-3,8.51,11.46,11.05,10.32,9.99,8.45,2.31],
 [-1.66,8.7,11.6,10.54,10.14,10.05,8.21,2.21],[-.4,8.85,11.56,10,9.63,9.61,7.88,2.28],
 [.58,8.91,11.72,9.98,9.55,9.58,7.5,2.19],[1.8,9,11.92,11.46,10.96,10,7.51,2.18],
 [3.8,9,11.5,11.3,10.84,9.33,7.3,2.15],[6.3,9.5,10.72,10.51,10.25,9.24,7.16,2.2],[10,9.3,9,8.92,8.36,7.85,6.65,2.2]];
 const xs=[0,.2,.39,.63,.83,1];
 grid(40,rows.length-1,(u,v,i,j)=>{
   let [y,w,...zs]=rows[j],a=abs(2*u-1)*5,l=min(4,floor(a)),f=a-l;
   let x=mix(xs[l],xs[l+1],f),z=mix(zs[l],zs[l+1],f);
   let bend=-.54*x*x*exp(-((y+6.4)**2)/2.1)+.33*x*exp(-y*y/3);
   return [Math.sign(u-.5)*x*w,y+bend,z-.14*f*(f-1)]
 },[0,1.27])
 loft([[-11.47,.1,.13,6],[-10.4,4.28,5,4],[-7,6.9,6.8,2.55],[-4,8.1,8.2,1.3],[0,8.8,9,0],[8,10,9,0],[12,6,6,0],[13,0,0]],0)
 // Nose planes
 loft([[-4.94,.23,.14,11.28],[-4.55,1.32,1.23,11.63],[-3.98,1.49,1.72,11.77],[-3.57,1.2,1.78,11.87],[.1,.84,1.15,11.13],[2.1,1.26,.74,11.13]], [0,1.25],14,.66)
 tube([[-3.5,-6.91,9.93],[-2.19,-6.49,10.46],[-1,-6.39,10.82],[0,-6.46,10.86],[1,-6.39,10.82],[2.19,-6.49,10.46],[3.5,-6.91,9.93]],[.03,.088,.09,.094,.09,.088,.03],3)
 mirror(()=>{
  ball([1.25,-4.04,11.33],[.83,.59,.94],0)
  ball([1.28,-4.422,11.84],[.45,.145,.37],3)
  // Sculpted eye sockets with a recessed lamp
  plate([[.92,.5,11.47],[5.6,2.02,10.44],[7.33,1,8.36],[5.82,-1,10.28],[3.19,-1.39,10.6],[1.25,-.76,11.1]],.95,.07,3,1);
  plate([[1.46,-.24,11.48],[2.7,.39,11.39],[5.43,.75,10.96],[6.28,.65,10.58],[5.33,-.15,11.05],[3.48,-.53,11.37],[2.28,-.45,11.49]],.34,.12,7,2)
  let brow=[[.27,2.63,12.1],[4.3,4.01,11.5],[8.17,4.05,8.7],[8.14,1.75,9.12],[5.4,1.04,10.97],[1.25,.29,11.91]];
  plate(brow,2,.15,0,1);
  tube([[.93,.42,12.14],[5.37,1.17,11.24],[8.43,1.86,9.28]],[.12,.16,.08],2)
  plate([[1.32,-.91,11.22],[4.34,-.72,10.98],[7.83,.86,9.26],[7.94,-1.38,9.2],[4.54,-2.45,10.13],[2.15,-2.72,10.29]],.8,.12,0,0)
  tube([[2.36,-.98,11.46],[4.43,-.82,11.24],[7.76,.72,9.67]],[.02,.1,.19],2)
  tube([[6.05,-.33,10.69],[5.03,-2.29,10.48],[4.13,-4.62,9.99],[4.14,-7.3,9.38],[3.71,-9.33,9.05]],[.17,.14,.1,.07,.04],1)
  // Slotted cheek guards
  plate([[7.81,3.1,9.4],[11,2.86,5.2],[11,-5.4,4.3],[7.56,-11.1,6.16],[4.24,-13.28,8.3],[4.98,-7.2,8.88],[6.68,-3,9.58]],3,.13,1,2);
  for(let i=0;i<4;i++){
    let x=7.54+.76*i,z=9.73-1.29*i;
    tube([[x,1.8,z],[x-.44,-3.8,z-.28],[5.16+.84*i,-11.91+.67*i,z-.54]],[.12,.21,.06],i===0?2:11)
  }
  plate([[0,-11.82,9.5],[4.58,-9.19,9.18],[6.74,-7.69,8.1],[6,-11.97,7.3],[0,-15.74,7.85]],2,.18,1,2)
  for(let i=0;i<4;i++)tube([[.56+i,-11.58+i*.54,9.98-i*.15],[.56+i,-14.61+i*.67,8.7-i*.14]],.14,2);
 });
 diamond(0,-12.66,9.7,1.27,2,2,3);diamond(0,-12.66,10, .57,1.35,9)
 // Helmet cap, swept wings and stepped diadem
 loft([[2,10.83,10.9],[5,11.4,11.4],[9,10.61,10],[11.5,8.94,8.79],[14,5,6],[15,.2,.2]],1,64,.83)
 mirror(()=>{
  for(let i=0;i<4;i++){
    let y=2+i*1.77,z=12.07-.48*i;
    plate([[0,y,z],[4.32,y+1.09,z-.58],[9.06,y+2.85,z-3.26],[10.35-i*.55,y+5.7,z-5.74],[5,y+3.32,z-1.16],[0,y+2.15,z-.03]],1.5,.15,i%2?1:0,2)
    tube([[.2,y,z+.32],[4.31,y+1.08,z-.27],[9.08,y+2.89,z-2.98],[10.27-i*.55,y+5.77,z-5.44]],[.27,.22,.14,.035],2)
  }
  for(let i=0;i<3;i++){
   let x=7+i*2.42,z=7.83-i*3.71,y=5.5-i*2.23;
   plate([[x-2,y,z],[x+2,y+6,z-2],[x+5,y+13-i*1.7,z-4],[x+5.2,y+6,z-3],[x+3.6,y-3,z-1],[x,y-5,z]],2,.19,1,2)
   tube([[x,y-4,z+.42],[x+1.76,y+3,z-.7],[x+4.91,y+12.7-i*1.7,z-3.74]],[.45,.52,.02],2,6)
  }
  local([10.57,.3,1],[0,1.31,0],()=>{
    ball([0,0,-.1],[5.1,5.29,1.5],1)
    for(let [r,w,z,m] of [[5.1,.39,0,2],[4.12,.65,.6,1],[3.46,.14,1.3,2],[2.85,.24,1.2,3],[2.04,.44,1.4,2],[1.53,.12,1.65,9]])ring(0,0,z,r,w,.54,m,0,tau,52)
    for(let j=0;j<18;j++)pin([4.18*cos(j*tau/18),4.18*sin(j*tau/18),1.29],.28)
    diamond(0,0,2.1,1.06,1.8,2)
  });
  for(let j=0;j<5;j++){
    let x=10.89+j*.31,z=3.9-2.14*j;
    plate([[x-1,0,z],[x+1.81,.1,z-2.1],[x+2,-13-j*.37,z-3],[x+.26,-18+j*.61,z-.88],[x-1,-12,z]],2,.13,1,2)
    tube([[x+.31,-3.81,z+.29],[x+.36,-16.7+j*.68,z-.42]],[.23,.062],2);
  }
  pendant([10,-10,5],3.2,9)
 });
 plate([[0,1.03,12.61],[3.25,5.21,12.26],[2.4,11.5,10.9],[0,19,6.2],[-2.4,11.5,10.9],[-3.25,5.21,12.26]],2.8,.16,1,2)
 diamond(0,6.92,12.73,2.14,5.48,2,11);diamond(0,6.92,13.09,1.61,4.32,3,1);diamond(0,6.92,13.45,.93,3.28,9,2);
 // Broken sun disc
 local([0,0,-6.5],[.13,0,0],()=>{
  for(let s of [-1,1])local([0,0,0],[0,0,0],()=>{
   for(let [r,w,d,m] of [[20.52,.41,.53,2],[18.94,1.07,.64,1],[17.74,.25,.83,2],[17,.16,.3,11],[21.45,.125,.28,2]])
     ring(0,0,0,r,w,d,m,.022,2.12,100)
   for(let i=0;i<29;i++){
     const a=.063+i*.073
     local([18.97*sin(a),18.97*cos(a),.68],[0,0,-a],()=>{
       if(i%4===0){
         plate([[-1.06,-2,0],[0,-3.5,.36],[1.06,-2,0],[.72,2,.3],[0,7.7-i*.112,-1.2],[-.72,2,.3]],1,.22,1,2)
         diamond(0,.04,.81,.52,2,2)
       }else{tube([[0,-.68,0],[0,.66,0]],.128,2);pin([0,.01,0],.19,11)}
     })
   }
  },[s,1,1])
 })
}
function torso(){
 loft([[-30,20,15],[-4,19,14],[15,17,13],[37,23,14],[51,30,15],[61,32,13],[67,20,12],[69,14,10]],3,64,.79)
 for(let i=0;i<8;i++){
   const y=61+i*2.11,r=14.5-i*.67;
   loft([[y,r-.7,r-1],[y+.6,r,r],[y+1.76,r,r],[y+2,r-.55,r-.5]],i%2?1:11,48)
 }
 for(let i=0;i<6;i++){
   const y=4+i*6.32
   loft([[y,19,14],[y+3,20.5+i*.73,16],[y+6,20+i*.75,15.9],[y+7,19,13.8]],i%2?1:0,48,.66,(p,t)=>A(p,[0,5*abs(sin(t)),0]))
   diamond(0,y,16.6,4,4,1,2)
 }
 mirror(()=>{
  for(let i=0;i<4;i++){
   let k=i*5.6;
   plate([[4,38+k,16.29],[18,41+k,14.6],[30,48+k,9],[31,37+k,6],[20,33+k,13],[9,31.6+k,15.4]],6,.11,1,2)
   tube([[8,32+k,16.19],[20,33.2+k,13.45],[29.8,37.4+k,7.28]],[.38,.35,.15],11)
   for(let j=0;j<6;j++)pin([11+1.46*j,34.1+k+j*.29,16.13-.29*j],.29)
  }
  plate([[1.7,61,16.4],[14,68.3,12.3],[25,71,9],[33,69,7],[23,62.7,13.4],[10,55.5,16.74]],4,.16,0,2)
  for(let i=0;i<3;i++){
   const y=i*1.91;
   tube([[5.3,58+y,17.32],[15,63+y,15.13],[23,66+y*.8,12.02],[29,68+y*.5,9.56]],[.29,.45,.44,.13],2)
  }
  local([37,54,0],[.06,0,.31],()=>{
   loft([[-44,12,13],[-39,10.8,11],[-16,9,10],[-4,12,13],[3,11,12],[8,2,4]],0)
   for(let j=0;j<5;j++){
     let y=-33+5*j,w=13.7-.64*j;
     loft([[y,w-1,w-1],[y+1,w,w],[y+3.8,w,w],[y+5,w-.96,w-.96]],1)
     loft([[y+1,w,w],[y+1.5,w+.18,w+.18],[y+2,w,w]],2)
   }
   for(let j=0;j<3;j++){
     let y=-10+j*6,r=13.5+j*1.25
     const curve=(p,t)=>A(p,[0,-4.7*abs(cos(t))**4,0])
     loft([[y,r-1,r],[y+1.1,r+1,r+2],[y+6,r+.1,r+1.1],[y+8,r-2,r]],1,48,.86,curve)
     loft([[y+1,r+1,r+2],[y+1.9,r+1.3,r+2.3],[y+2.57,r+.8,r+1.97]],2,48,.86,curve)
     for(let k=0;k<24;k++){
       let t=tau*k/24;
       pin([(r+1.4)*sin(t),y+3.24-4.77*cos(t)**4,(r+2.3)*cos(t)],.4)
     }
   }
   loft([[6,16.4,17.6],[7,16.9,18.4],[11,15.8,17],[15,11.5,13],[18,5,7],[19,0,0]],0,48,.86)
   for(let j=0;j<20;j++)local([0,0,0],[0,tau*j/20,0],()=>{
     tube([[0,7,18.5],[0,11,17.2],[0,15.31,13.27],[0,17.9,7]],[.37,.53,.41,.18],2)
   },[1,1,.99])
   for(let [r,w,z,m] of [[7,.68,17.59,2],[5.8,1,18,1],[4.91,.19,18.9,2],[3.64,1.18,18.66,0]])ring(0,1,z,r,w,.77,m,0,tau,56)
   ball([0,1,18],[3,3,1.94],3);
   sigil(0,1,20,3.35,2);
   pendant([4,-5,17.61],6,20);pendant([-5,-3,17],4,16)
  })
 })
 // Deep socket of the engine
 ball([0,50,14],[14.28,14.28,4.89],3);
 for(let [r,w,d,z,m] of [[14,.53,1.36,15.6,2],[12.7,.65,1.72,16,1],[11.8,.15,1.84,16.57,2],[11.47,.15,1.19,16.98,9],[10.82,.47,1.08,17.32,11],[9.44,1.03,1.3,17.8,1],[8.31,.22,1.36,18.21,2],[7.07,.19,.5,18.92,8],[6.42,.46,.65,19.18,2]])
 ring(0,50,z,r,w,d,m,0,tau,112)
 for(let j=0;j<36;j++){
   let a=j*tau/36;
   local([12.68*sin(a),50+12.68*cos(a),17.87],[0,0,-a],()=>{
    if(j%3===0){diamond(0,0,.06,1.5,3.1,1,2);diamond(0,0,.42,.61,1.9,9)}
    else pin([0,0,0],.43)
   })
 }
 ball([0,50,18.31],[6.18,6.18,4.72],8,64,40)
}
function gear(){
 for(let j=0;j<12;j++){
   let a=j*tau/12;
   ring(0,0,0,9.47,.73,.55,2,a+.035,.456,14)
   local([8.01*sin(a),8.01*cos(a),.36],[0,0,-a],()=>{
     plate([[-.42,2,0],[.48,2,0],[.76,-.45,0],[0,-2.75,.64],[-.76,-.45,0]],1,.19,1,2)
     diamond(0,-.34,.58,.36,1.04,8)
   })
 }
}
function hand(){
 // The half-buried wrist and open palm
 loft([[-12,7,5],[-4,7,5],[0,6.6,4.6],[5,8,4.75],[11,9,4.13],[13.5,8,3],[14,0,0]],1,40,.61)
 for(let j=0;j<3;j++){
   let y=-4+2.15*j;
   loft([[y,7.3,5.34],[y+.54,7.91,5.67],[y+1.65,7.88,5.65],[y+2,7.3,5.34]],j===2?2:11)
 }
 for(let i=-2;i<2;i++){
   let x=(i+.5)*4.12,y=12.14-abs(x)*.14,len=[10,13.11,14.3,12.86][i+2],w=[1.75,2,2.05,1.96][i+2];
   local([x,y,0],[.11+.03*i,0,-.039*x],()=>{
     ball([0,1,0],[w*1.19,2.7,w*1.32],1)
     function joint(j){
       let h=len*[.47,.311,.28][j],r=w*(1-.065*j),d=r*1.02;
       loft([[0,r*.66,d*.66],[.68,r,d],[h-1,r*.97,d*.96],[h,r*.75,d*.68]],3,20,.72)
       loft([[.5,r*.91,d*.98],[1,r*1.13,d*1.12],[h-.98,r*1.11,d*1.11],[h-.48,r*.8,d*.9]],1,24,.76)
       loft([[.85,r*1.12,d*1.11],[1.14,r*1.17,d*1.17],[1.36,r*1.11,d*1.12]],2,20,.75)
       tube([[-r*.83,h-.98,d*.72],[0,h-1.22,d*1.13],[r*.83,h-.98,d*.72]],.093,2);
       if(j<2){
        ball([0,h,0],[r*.95,1.43,r*.86],11);
        local([0,h,0],[j===0?.32+i*.069:.39,0,.017*x],()=>joint(j+1))
       }else ball([0,h-.33,0],[r,1.59,r],1)
     }
     joint(0)
   })
 }
 local([7.53,6.34,1.68],[.45,.2,-.95],()=>{
   ball([0,0,0],[3,4,3.2],1)
   loft([[0,2.67,2.41],[2,2.7,2.83],[5,2.3,2.34],[6,1.6,1.87]],1,24,.73)
   loft([[3,2.56,2.6],[3.35,2.75,2.78],[3.92,2.54,2.62]],2)
   ball([0,6,0],[2.1,2.21,2.2],3);
   local([0,6,0],[.33,0,.84],()=>{
    loft([[0,2.13,2.09],[.86,2.41,2.27],[4.7,1.99,2.03],[5.92,0,0]],1,24,.77)
    loft([[.72,2.48,2.32],[1.27,2.48,2.32]],2)
   })
 })
 for(let [r,w,z,m] of [[6.27,.31,4.04,2],[5.46,.4,4.49,1],[4.86,.1,4.68,9],[4.42,.22,4.64,2]])ring(0,7.47,z,r,w,.56,m)
 ball([0,7.47,4.23],[4.29,4.29,.8],3,48,20)
 sigil(0,7.47,5.09,2.89,2);sigil(0,7.47,5.273,2.68,9)
 for(let j=0;j<26;j++)pin([5.47*sin(j*tau/26),7.47+5.47*cos(j*tau/26),5.06],.236,2)
 for(let i=0;i<9;i++)pendant([R(-7,7),R(1,4),4.3],R(1,3),4)
}
function crystal(p,r,h,tilt=[0,0,0],m=4,aspect=.77,n=6){
 local(p,tilt,()=>{
   let corners=[],dx=R(-.76,.76),dz=R(-.68,.68),lean=R(-.29,.29);
   for(let j=0;j<n;j++){
    let t=(j+R(-.24,.24))*tau/n,x=r*sin(t),z=r*aspect*cos(t),f=R(.45,.95),ht=h*(1+lean*cos(t)-R(.015,.12)),a=R(.49,.95);
    corners.push([[.86*x,-h*.22,z*.86],[x,f*h*.54,z],[x*a,ht,z*a]])
   }
   for(let j=0;j<n;j++){
     let a=corners[j],b=corners[(j+1)%n],col=[m,R(.78,1.25)];
     for(let k=0;k<2;k++)quad(...[a[k],b[k],b[k+1],a[k+1]].map(p=>vert(p,col)))
     face(...[a[2],b[2],[r*dx,h,r*dz]].map(p=>vert(p,col)))
     face(...[b[0],a[0],[r*dx,-.34*h,r*dz]].map(p=>vert(p,col)))
   }
 })
}
function glacier(){
 // The rift has independently weathered walls
 for(let s of [-1,1]){
  grid(188,480,(u,v)=>{
    let z=224-v*311,x0=-31+sin(z*.106)*1.99+sin(z*.21)*.76
    let dist=max(u-.18,0)/.82,fall=max(.18-u,0)/.18
    let w=5.13+fb(z*.081,3.5,5)*1.94
    let x=x0+s*(w+dist**1.65*225+fb(z*.147,fall*3+s,5)*1.16+fall*1.25)
    let l=min(1,abs(x+31)*.016),y=3.79+fb(x*.046,z*.038,6)*(.98+3*l)+l*4.1+noise(x*.017,z*.023)*l*7
    return [x,y-40*fall**1.31,z+fb(u*27,z*.13,3)*.36]
  },(p,i)=>i<35?[4,1]:[5,1])
  for(let i=0;i<116;i++){
    let z=R(47,116),x=-31+sin(z*.106)*1.99+sin(z*.21)*.76+s*R(7.83,17)
    if(z<67&&s===1)continue
    crystal([x,1,z],R(.41,2.42),R(2,9),[R(-.45,.36),R(0,6),R(-.34,.34)],rand()<.92?4:5)
  }
 }
 // Ice falls inside the gorge
 for(let i=0;i<366;i++){
   let s=rand()>.5?1:-1,x=R(19,66)*s,z=R(-18,26),h=(1.15-abs(x)/100)*R(34,82);
   if(z>12)h*=.55;
   if(s===-1)h*=.75
   if(abs(x)>51)h*=1.48
   crystal([x,0,z],R(1.5,8.5),h,[R(-.13,.16),R(0,6),-s*R(-.035,.22)],4,R(.5,1.2))
 }
 for(let i=0;i<112;i++){
   let a=R(-1.45,1.45),r=R(16,39),x=r*sin(a),z=r*cos(a)
   crystal([x,0,z],R(1,5),R(7,32)+abs(x)*.25,[R(-.27,.26),R(0,6),R(-.32,.32)])
 }
 for(let i=0;i<70;i++){
   let x=R(-51,-17),z=R(39,54);
   crystal([x,1,z],R(.45,2.61),R(2.6,7.71)+max(0,abs(x+34)-11)*.27,[R(-.31,.36),R(0,6),R(-.43,.43)])
 }
 for(let s of [-1,1]){
  for(let i=0;i<63;i++){
   let a=R(-.93,1.98),x=(37+sin(a)*14)*s,y=R(57,65),z=cos(a)*13;
   if(s===-1&&z>10)continue;
   crystal([x,y,z],R(.72,3.31),R(5,16)+max(0,x-41)*.75,[R(-.24,.17),R(0,6),-s*R(.11,.58)],4)
  }
 }
}
function pack(){
 // Ice plug below the wrist, plus a snow bridge to the elbow
 for(let j=0;j<65;j++){
   let x=R(-39,-24),z=R(48,58);
   crystal([x,-29,z],R(1.9,5.1),R(22,31),[R(-.13,.11),j,R(-.13,.16)],4)
 }
 for(let j=0;j<380;j++){
   let s=rand()>.5?1:-1,x=s*R(45,94),z=R(-17,94)
   if(s===-1&&x>-55&&z>28)continue;
   let k=1.-smooth(min(1,max(0,(z-15)/86)));
   crystal([x,1,z],R(1,5.3),R(4,23)*k+R(1,6),[R(-.39,.56),j,R(-.54,.61)])
 }
 for(let j=0;j<155;j++){
   let x=R(-59,50),z=R(24,50)
   if(abs(x+33)<16)continue
   crystal([x,3,z],R(.7,4.6),R(4,16),[R(-.46,.43),j,R(-.47,.34)])
 }
 for(let s of [-1,1]){
   grid(165,109,(u,v)=>{
     const x=s<0?46+u*39:u*85, z=23+v*130, f=fb(.044*x+749,.044*z,6);
     let ridge=6.5+(1.51*f+12*exp(-abs(z-37)*.037)+10*exp(-abs(z-88)*.054-.018*(85-x)))*smooth(min(1,x/22));
     if(s<0)ridge*=smooth(min(1,max(0,(x-46)/26)));
     return [s*x,ridge-2.5+sin(.18*z+f*.96)*2.1,z]
   },5)
 }
 for(let s of [-1,1])for(let i=0;i<85;i++){
    let z=R(63,116),x=-31+sin(z*.106)*1.99+sin(z*.21)*.76+s*R(4.5,7.3);
    icicle([x,R(3.1,4.95),z],R(1.3,6.3),R(.16,.53))
 }
}
function mountains(){
 // Folded rock strata and glacial moraine. Eight octaves on the near ridges.
 function range(cx,cz,r,h,theta,k){
   const n=k*2,seed=R(0,100)
   grid(n,k,(u,v)=>{
     let a=u*tau,t=1-v,x=cos(a)*t,z=sin(a)*t
     let l=fb(x*3+seed,z*3,k>64?7:5,.58);
     let f=fb(x*9-seed,z*9,5,.51);
     let e=fb(x*4-.7*seed,z*4,5,.55)
     let folds=noise(11*cos(a)+t*2,11*sin(a)+seed)+.48*noise(24*cos(a),24*sin(a)+t*4)
     let rho=r*t*(1+.147*l+.09*folds+.069*f)
     let lateral=mix(.38,.64,sin(a+theta)**2);
     let dx=cos(a)*rho+v*r*.25*lateral*sin(seed),dz=sin(a)*rho*lateral+v*r*.2*cos(seed);
     let ridge=1-abs(fb(x*3.6+seed,z*3.6,7,.56));
     let y=-18+h*(pow(v,1.31)+(.23*e+.13*l-.18*abs(f)+.08*folds+.23*ridge)*pow(t,.27)*smooth(min(1,v*3)))
     const wx=cx+dx*cos(theta)+dz*sin(theta),wz=cz-dx*sin(theta)+dz*cos(theta)
     const basin=smooth(min(1,max(0,(max(abs(wx),-wz*.86)-56)*.019)))
     y=mix(-54,y,basin)
     return [wx,y,wz]
   },[6,R(.7,1.27)])
 }
 for(let s of [-1,1]){
   for(let i=0;i<14;i++){
    let z=-371+40*i;
    range(s*R(204,329),z,R(133,265),R(95,181),R(-.72,.72),54)
   }
   for(let i=0;i<8;i++){
    let z=-157+i*43;
    range(s*R(121,161),z,R(82,143),R(64,146)*(i>5?.69:1),1.14,78)
   }
   for(let i=0;i<5;i++)range(s*R(93,128),76+i*33,R(54,101),R(29,89),1.27,62)
 }
 for(let i=0;i<13;i++)range(-322+i*53,R(-392,-253),R(110,229),R(102,173),0,55)
 for(let i=0;i<6;i++)range(-148+i*58,R(-184,-124),R(79,155),R(56,96),R(-.38,.42),60)
 grid(230,240,(u,v)=>{
   let x=(u-.5)*773,z=v*790-478
   return [x,-6+fb(x*.013,z*.01,5)*4-38*max(0,1-abs(x+31)/13)*smooth(min(1,max(0,(232-z)*.125))),z]
 },5)
}
// Fracture the curved ice mask into unique, closed Voronoi cells.
// Cut edges carry a timed strip of emissive ice. The cell stays whole during flight.
function shell(){
 let parts=[], sites=[];
 for(let y=-14;y<16;y+=1.77)for(let x=-14;x<=14;x+=1.64)
   sites.push([x+R(-.93,.93),y+R(-.84,.84)]);
 function surface([x,y]){
   const z=13.41-.052*x*x-.011*y*y+.21*fb(x*.24,y*.24,4)+.51*exp(-abs(x)*.38);
   return [x,y,z];
 }
 for(const a of sites){
   const [x,y]=a;
   if(abs(x)>12+.52*noise(y*.78,x)||abs(y)>12+1.6*noise(x*.47,y))continue;
   if(y<2.1&&abs(x)<(x>0?3.54:5.07)+1.24*noise(.3*x,.27*y))continue;
   if(y>1.4&&abs(x)<2.3+noise(x*.5,y))continue;
   if(abs(y)<1.5&&abs(x)<6)continue;
   let poly=[[-18,-18],[18,-18],[18,18],[-18,18]]
   for(const b of sites){
    if(a===b||abs(x-b[0])+abs(y-b[1])>9)continue
    let c=B(a,b,.5),dist=p=>(p[0]-c[0])*(b[0]-x)+(p[1]-c[1])*(b[1]-y),next=[]
    poly.forEach((p,i)=>{
      let q=poly[(i+1)%poly.length],d=dist(p),f=dist(q);
      if(d<0)next.push(p)
      if((d<0)!==(f<0))next.push(B(p,q,d/(d-f)))
    })
    poly=next
   }
   let start=batch.v.length/3,o=surface(a),thick=R(.124,.468),center=A(o,[0,0,.08]),fl=[...point(o),R(13.26,14.93)+y*.018,R(0,1),R(0,1)];
   let col=[4,R(.78,1.24)],mid=vert(center,col),bottom=vert(A(o,[0,0,-thick]),col)
   let pts=[];
   for(let j=0;j<poly.length;j++){
     let p=poly[j],q=poly[(j+1)%poly.length],L=Math.hypot(p[0]-q[0],p[1]-q[1]),n=max(1,Math.round(4*L));
     for(let k=0;k<n;k++){
       let v=B(p,q,k/n),z=min(.14,L*.16)*sin(PI*k/n)
       pts.push(surface([v[0]+z*noise(v[0]*7,v[1]*7),v[1]+z*noise(v[0]*6+71,v[1]*6)]))
     }
   }
   let emit=12.03+Math.hypot(abs(x)-4,y)*.086+R(0,.25);
   let hot=abs(x)<8.6||rand()>.72;
   for(let i=0;i<pts.length;i++){
     let a=pts[i],b=pts[(i+1)%pts.length],c=A(a,[0,0,-thick]),d=A(b,[0,0,-thick]);
     face(mid,vert(a,col),vert(b,col));face(bottom,vert(d,col),vert(c,col));
     quad(...[a,b,d,c].map(p=>vert(p,[4,.79])));
     if(hot&&noise(a[0]*.73,a[1]*.73)<.12)tube([a,b],[R(.017,.058),R(.017,.058)],[10,1,emit],4)
   }
   while(start++<batch.v.length/3)parts.push(...fl)
 }
 return parts
}
function animateIce(mesh,data){
 mesh.frustumCulled=false;
 let arr=new T.InterleavedBuffer(new Float32Array(data),6);
 mesh.geometry.setAttribute('origin',new T.InterleavedBufferAttribute(arr,3,0));
 mesh.geometry.setAttribute('flight',new T.InterleavedBufferAttribute(arr,3,3));
}
export function build(scene,material){
 world=scene;makeMat=material;
 open();mountains();const hills=close('hills')
 open();glacier();let saved=seed;pack();seed=saved;close();
 open();torso();local([-34,2.4,44],[.032,.27,-.104],hand);close()
 const headPose=fn=>local([0,84,3],[.105,-.058,0],fn)
 open();headPose(head);let mask=close();mask.geometry.translate(0,-78,-3);mask.position.set(0,78,3);
 open();let panels;headPose(()=>panels=shell());animateIce(close('shell'),panels)
 open();gear();const disk=close();disk.position.set(0,50,19.41)
 open();
 let pieces=[]
 for(let i=0;i<543;i++){
   let s=rand()>.5?1:-1,h=R(.075,.78)*(i%13===0?2.46:1),start=batch.v.length/3;
   let r=R(7.3,14.37),p=[s*r,R(68,99),R(6,19)-r*.22];
   if(i%3===1)p=[R(-33,36),R(45,71),R(10,20)]
   if(i%7===1)p=[R(-11,11),R(88,101),R(9,14)]
   crystal(p,h*R(.23,.68),h,[R(-2,2),i,R(-1,1)],4,R(.4,1))
   let data=[...p,R(12.83,16.73),R(0,1),R(0,1)];
   while(start++<batch.v.length/3)pieces.push(...data)
 }
 let chips=close('chips');animateIce(chips,pieces);
 console.log('Triangles',world.children.reduce((a,c)=>a+c.geometry.index.count/3,0))
 return t=>{disk.rotation.z=-.124*max(0,t-9.32)**1.24;chips.visible=t>12.37
   const lift=smooth(min(1,max(0,(t-14.08)*.3))),turn=smooth(min(1,max(0,(t-14.48)*.284)))-smooth(min(1,max(0,(t-18.64)*.194)))
   mask.rotation.set(-.109*lift,.185*turn,.025*turn,'YXZ')
 }
}
