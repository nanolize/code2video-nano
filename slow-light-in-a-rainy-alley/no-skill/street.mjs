import * as T from '/three.module.js'
import {lights,drops,dist,dripping,c} from './timing.mjs'
const V=T.Vector3, Q=T.Quaternion, M=T.Matrix4, X=new V(1,0,0),Y=new V(0,1,0),Z=new V(0,0,1),pi=Math.PI;
let seed=1628;
const R=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296),pick=a=>a[Math.floor(R()*a.length)], range=(a,b)=>a+(b-a)*R();
const boxGeo=new T.BoxGeometry(),ballGeo=new T.SphereGeometry(1,10,7),leafGeo=new T.OctahedronGeometry(),cyls=new Map(),colors=new Map();
let frame=new M(),scene,material,movable=[],state;
function batch(){state={p:[],n:[],k:[],f:[]}}
function flush(name=''){
 let a=state;if(a.f.length){
 let g=new T.BufferGeometry();
 for(let [id,buf,n] of [['position',a.p,3],['normal',a.n,3],['tint',a.k,4]])g.setAttribute(id,new T.Float32BufferAttribute(buf,n))
 g.setIndex(a.f);g.computeBoundingSphere()
 let m=new T.Mesh(g,material);scene.add(m);m.name=name;batch();return m}
}
const v=new V(),w=new V(),tmp=new M(),nm=new T.Matrix3(),q=new Q();
function geo(g,p,s,col,k,rot){
 tmp.compose(v.fromArray(p),rot instanceof Q?rot:rot?q.setFromEuler(new T.Euler(...rot)):q.identity(),w.fromArray(s)).premultiply(frame)
 nm.getNormalMatrix(tmp)
 let {position,normal}=g.attributes,a=state,base=a.p.length/3
 if(!colors.has(col))colors.set(col,new T.Color(col))
 let {r,g:gg,b}=colors.get(col)
 for(let i=0;i<position.count;i++){
 v.fromBufferAttribute(position,i).applyMatrix4(tmp);w.fromBufferAttribute(normal,i).applyMatrix3(nm).normalize()
 a.p.push(v.x,v.y,v.z);a.n.push(w.x,w.y,w.z);a.k.push(r,gg,b,k)
 }
 if(g.index)for(let j of g.index.array)a.f.push(base+j)
 else for(let i=0;i<position.count;i++)a.f.push(base+i)
}
function box(x,y,z,a,b,d,col,k=4,rot){geo(boxGeo,[x,y,z],[a,b,d],col,k,rot)}
function ball(x,y,z,a,b,d,col,k=6,rot){geo(ballGeo,[x,y,z],[a,b,d],col,k,rot)}
function tube(a,b,r,col,k=6,to=r,n=7){
 let key=n+'_'+(to/r).toFixed(3);
 if(!cyls.has(key))cyls.set(key,new T.CylinderGeometry(to/r,1,1,n))
 let d=new V().fromArray(b).sub(v.fromArray(a)),len=d.length()
 geo(cyls.get(key),v.addScaledVector(d,.5).toArray(),[r,len,r],col,k,new Q().setFromUnitVectors(Y,d.normalize()))
}
function line(a,r,col,k=6,n=5){for(let i=1;i<a.length;i++)tube(a[i-1],a[i],r,col,k,r,n)}
function arc(x,y,z,a,b,r,col,k=6,t=0,u=2*pi,n=20){
 line(Array.from({length:n+1},(_,i)=>[x+a*Math.cos(t+(u-t)*i/n),y+b*Math.sin(t+(u-t)*i/n),z]),r,col,k)
}
function local(x,y,z,angle,fn){let old=frame;frame=old.clone().multiply(new M().makeRotationY(angle).setPosition(x,y,z));fn();frame=old}
function live(fn,pos,anim){
 flush();let old=frame;frame=new M();fn();let obj=flush('alive');frame=old;obj.position.fromArray(pos);movable.push((t,eye)=>anim(obj,t-dist(eye,pos)/c,t))
}
const iron=0x302e2d, brass=0xbc8542, stone=0xc1ab8a, coal=0x1c1b20,cream=0xffe3b3, pine=0x31534e,red=0x8d382b,slate=0x514749;
function arch(x,y,z,width,height,col,k,trim){
 let r=width/2;
 box(x,y+(height-r)/2,z,width,height-r,.08,col,k)
 for(let i=0;i<24;i++){
 let a=-1+(i+.5)/12,h=r*Math.sqrt(1-a*a)
 box(x+r*a,y+height-r+h/2,z,width/24+.0001,h,.08,col,k)
 }
 if(trim){arc(x,y+height-r,z+.07,r,r,.095,trim,4,0,pi)
 for(let s of [-1,1])box(x+s*r,y+(height-r)/2,z+.07,.17,height-r,.19,trim)}
}
function plants(x,y,z,len,num,flowers=true){
 for(let i=0;i<num;i++){
 let a=x+len*(R()-.5),b=y+R()*.25,l=z+R()*.16
 geo(leafGeo,[a,b,l],[.086,.17,.061],pick([0x466834,0x80953c,0x29442b,0x426347]),16,[R(),R()*3,R()*3])
 if(flowers&&R()<.34)geo(leafGeo,[a,b+.094,l+.051],[.076,.067,.073],pick([0xf65b41,0xf7a192,0xffc7ad,0xc73439]),16)
 }
}
function ivy(x,y,z,h){
 for(let j=0;j<9;j++){
 let a=x+range(-.6,.6),b=y,len=h*range(.25,1)
 for(let i=0;i<len*10;i++){
 let d=a+range(-.10,.10);tube([a,b,z],[d,b-.11,z],.013,0x43392b,16,.013,4)
 geo(leafGeo,[d+range(-.09,.09),b,z+R()*.087],[range(.072,.16),.15,.049],pick([0x324b22,0x547636,0x273f22,0x799334]),16,[R()*.65,R()*.5,R()*2-1])
 a=d;b-=.108
 }
 }
}
function balcony(x,y,len,depth){
 box(x,y-.08,depth/2,len+.13,.16,depth+.13,stone)
 box(x,y-.175,depth/2,len,.07,depth,0x938470)
 for(let d of [-1,1]){
 let a=x+d*(len/2-.18)
 tube([a,y-.86,.02],[a,y-.19,depth-.07],.054,iron)
 for(let h of [.14,.86,.92])tube([x+d*len/2,y+h,.05],[x+d*len/2,y+h,depth],.027,iron)
 for(let z=.19;z<depth;z+=.17)tube([x+d*len/2,y,z],[x+d*len/2,y+.91,z],.015,iron)
 }
 for(let h of [.09,.22,.78,.932])box(x,y+h,depth,len,.032,h>.9?.076:.028,iron,6)
 let cells=Math.ceil(len/.28)
 for(let i=0;i<=cells;i++){
 let a=x+len*(i/cells-.5)
 tube([a,y,depth],[a,y+.94,depth],.016,iron,6,.016,5)
 if(i<cells)arc(a+len/cells*.5,y+.50,depth,.11,.263,.013,iron,6,0,pi,7),arc(a+len/cells*.5,y+.50,depth,.11,.263,.013,iron,6,pi,2*pi,7)
 if(i%3===0)ball(a,y+.97,depth,.041,.061,.041,brass)
 }
}
function windowBay(x,y,width,h,pal,hero=false,near=true){
 let w=width/2,lit=R()<.16, pane=lit?pick([0xd58550,0xefad71,0xb56f45]):pick([0x304358,0x24364a,0x172837])
 if(!hero)box(x,y+h/2,.048,width,h,.046,pane,lit?8:7)
 for(let d of [-1,1]){
 box(x+d*(w+.06),y+h/2,.072,.145,h+.22,.17,stone)
 box(x+d*(w-.016),y+h/2,.137,.081,h,.11,pal,3)
 if(near){
 let a=x+d*(w+.427)
 box(a,y+h/2,.094,.54,h,.112,pal,3)
 for(let j of [-1,1])box(a+.234*j,y+h/2,.171,.061,h,.076,pal,3)
 for(let j=0;j<h*8;j++)box(a,y+.057+j*.123,.165,.425,.083,.074,pal,3,[-.42,0,0])
 for(let j of [.09,h-.09,h/2])box(a,y+j,.18,.534,.105,.05,pal,3)
 }
 }
 for(let a of [y,y+h])box(x,a,.118,width,.091,.12,pal,3)
 if(!hero){
 box(x,y+h/2,.117,.053,h,.105,pal,3)
 for(let j of [.34,.69])box(x,y+h*j,.118,width,.046,.077,pal,3)
 }else{
 // Deep, open casements and blue light filtering through linen
 box(0,y+h/2,-1.98,width+1.1,h+1,.12,0x759cca,8)
 for(let d of [-1,1]){
 box(d*(w+.06),y+h/2,-.95,.13,h+1,2,0x8c6551,2)
 box(0,y+(d<0?-.08:h+.08),-.97,width,.16,2,stone)
 for(let j=0;j<13;j++)tube([d*(w-j*.044),y+h,-.83+.05*Math.cos(j*2)],[d*(w-j*.026),y,-.82+.05*Math.cos(j*2)],.055,0xb3ad9d,2,.045)
 local(d*w,y,.18,-d*.38,()=>{
 box(d*.31,h/2,.041,.62,h,.039,0x354953,7)
 for(let u of [0,.62])box(d*u,h/2,.057,.056,h,.094,cream,3)
 for(let j=0;j<4;j++)box(d*.31,h*j/3,.046,.62,.052,.1,cream,3)
 })
 }
 }
 box(x,y-.079,hero?.085:.18,width+.47,.155,hero?.198:.41,0xd4c4a6)
 box(x,y+h+.14,.12,width+.49,.167,.278,stone)
 box(x,y+h+.245,.17,width+.59,.067,.37,cream)
 if(!hero&&near&&R()<.46){
 box(x,y+.084,.32,width*.91,.21,.23,0xa14c33,4)
 box(x,y+.18,.32,width*.95,.06,.267,0xc26844,4)
 plants(x,y+.19,.295,width*.97,50)
 }
}
function building(s,z,len,levels,style,kind){
 local(s*4.32,0,z,-s*pi/2,()=>{
 let W=len/2, hero=kind==='hero',wall=[0xe1b27f,0xb4674d,0xcbc2a3,0xa87966,0xc39b83,0x99a4a1][style],pal=pick([pine,0x5a3931,0x4d5553,0x224946,0x733930]),mat=style===1||style===3?1:2
 let top=3.85+3*levels+range(.06,.66),near=z>-15
 if(hero)pal=pine
 function fill(a,b,y,h){box((a+b)*.5,y+h*.5,-.25,b-a,h,.50,wall,mat)}
 if(hero){
 fill(-W,W,3.56,3.40);fill(-W,W,9.45,top-9.45)
 fill(-W,-1.18,6.96,2.49);fill(1.18,W,6.96,2.49)
 }else fill(-W,W,3.56,top-3.56)
 if(kind!=='cafe'&&kind!=='shop'){
 fill(-W,W,-.19,3.75)
 box(0,.427,.073,len,.56,.176,0x8b7a67)
 for(let d of [-1,1]){
 let a=d*W*.50
 if(near){
 arch(a,.17,.135,1.93,3.08,d<0?pal:0x273644,d<0?3:7,stone)
 for(let i of [-1,0,1])box(a+i*.43,1.29,.216,.053,2.19,.07,iron,6)
 box(a,2.31,.236,1.96,.077,.078,stone)
 if(d<0){
 for(let u of [-1,1])for(let h of [.74,1.72])box(a+u*.453,h,.212,.707,.797,.11,pal,3)
 ball(a+.288,1.19,.313,.064,.065,.06,brass)
 box(a,.21,.21,2.18,.23,.55,stone)
 }
 }else box(a,1.49,.055,1.58,2.61,.13,pal,3)
 }
 }else if(kind==='cafe')cafe(len);else shop(len)
 for(let j=0;j<levels;j++){
 let y=3.99+j*3
 if(hero&&j===1)windowBay(0,6.96,2.36,2.49,pal,true)
 else{
 let n=Math.max(2,Math.round(len/3.35))
 for(let i=0;i<n;i++)windowBay(len*((i+.5)/n-.5),y,1.29,2.05,pal,false,near)
 if(near&&((j===0&&(kind==='cafe'||kind==='shop'))||(!hero&&R()<.29)))balcony(0,y-.16,len-.61,.73)
 }
 box(0,y-.31,.056,len,.127,.163,wall)
 }
 for(let i=0;i<4;i++)box(0,3.38+.108*i,.081+i*.043,len,.105,.18+i*.083,i===2?stone:pal,3)
 for(let i=0;i<3;i++)box(0,top+i*.16,.06,len,.17,.23+.185*i,stone)
 box(0,top+.62,-1.25,len,.19,3.78,slate,5,[.4,0,0])
 for(let i=0;i<3;i++){
 let a=range(-W+.32,W-.32),y=top+range(1.5,2.3)
 box(a,y-.61,-1.81,.49,1.45,.66,0x9b654f,1)
 box(a,y+.12,-1.81,.605,.133,.78,stone)
 }
 if(near){
 for(let j=0;j<top/.396;j++)box(-W+.23,.24+j*.396,.07,j%2?.44:.62,.379,.17,stone)
 if(kind!=='hero'&&R()<.78)ivy(-W+.84,range(5,10),.302,4.45)
 }
 let a=W-.14
 tube([a,.26,.253],[a,top,.253],.078,0x60564b)
 tube([-W,top+.1,.377],[W,top+.1,.377],.105,iron)
 for(let i=1;i<top;i+=2)tube([a,i,.253],[a,i+.09,.253],.099,iron)
 })
 flush()
}
function bottle(x,y,z,h,col){
 let r=h*.14
 tube([x,y,z],[x,y+h*.64,z],r,col,13,r,9)
 tube([x,y+h*.64,z],[x,y+h*.748,z],r,col,13,r*.44,9)
 tube([x,y+h*.74,z],[x,y+h,z],r*.44,col,13,r*.44)
 tube([x,y+h*.965,z],[x,y+h*1.019,z],r*.51,pick([brass,red,coal]),6)
 if(R()<.83)tube([x,y+h*.19,z],[x,y+h*.49,z],r*1.02,pick([cream,stone,0xe6b361,red]),2,r*1.02,9)
}
function row(x,y,z,n,gap){
 for(let j=0;j<n;j++)if(R()>.12)bottle(x+gap*j,y,z+.028*R(),range(.236,.419),pick([0x247c61,0x632810,0xcd7827,0x2b6164,0x31531e,0x9f4512]))
}
function premises(len,color){
 box(0,.32,0,len,.66,.287,color,3)
 box(0,3.107,.054,len,.601,.303,color,3)
 for(let a of [-1,1]){
 box(a*(len/2-.24),1.69,.04,.48,3.49,.396,color,3)
 box(a*len/2,1.63,-1,.2,3.42,2.5,stone,2)
 }
 for(let y of [.65,2.83,3.326])box(0,y,.143,len,.096,.322,brass,6)
 box(0,3.32,-1,len,.2,2.61,0x684333,3)
}
function shop(len){
 premises(len,pine)
 box(0,1.73,-.71,len,2.64,.1,0x48352b,3)
 for(let i=0;i<4;i++){
 let y=.736+i*.531
 box(0,y-.05,-.176,len-.76,.067,.57,0x884733,3)
 row(-len*.5+.691,y,-.11,30,.158)
 box(0,y+.414,-.607,len-.84,.026,.031,0xffbf77,8)
 }
 for(let j=-2;j<=2;j++)box(j*1.04,1.72,.122,.057,2.09,.083,pine,3)
 box(0,2.595,.136,len,.058,.143,pine,3)
 ivy(len*.5-.63,3.53,.363,2.14)
}
function cafe(len){
 premises(len,0x652b21)
 box(0,1.819,-1.45,len,3.15,.09,0x743e2b,3)
 box(.26,2.081,-1.33,len-1.38,1.886,.111,brass)
 box(.26,2.081,-1.25,len-1.6,1.736,.047,0xe0ad72,9)
 for(let a of [-1,1]){
 box(a*1.886,2.069,-1.21,.042,1.788,.08,brass,6)
 tube([a*1.82,3.21,-.58],[a*1.82,2.39,-.58],.017,iron)
 ball(a*1.82,2.36,-.58,.107,.135,.107,0xffd89e,8)
 tube([a*1.82,2.397,-.58],[a*1.82,2.56,-.58],.244,0xa96c33,6,.069,16)
 }
 box(0,.611,-.572,len-.83,.99,.58,0x42271b,3)
 box(0,1.096,-.51,len-.82,.109,.82,0xb56430,3)
 row(-3,1.15,-.536,10,.153);row(1.03,1.15,-.482,12,.177)
 for(let x of [-2.89,0,2.91])box(x,1.755,.13,.095,2.35,.106,0x743126,3)
 box(0,2.652,.13,len,.097,.127,brass,6)
 // striped scalloped canvas blinds
 for(let j=0;j<24;j++){
 let a=(j-11.5)*len/24,w=len/24,C=j%2?0x972e26:0xe7bd86
 box(a,3.12,.414,w,.051,.913,C,17,[.44,0,0])
 box(a,2.835,.823,w,.168,.045,C,17)
 ball(a,2.751,.826,w*.499,.081,.025,C,17)
 }
}
function terrace(){
 for(let z of [-3.04,-5.55,-8.41]){
 let x=3.045
 tube([x,.112,z],[x,.173,z],.289,iron,6,.15,14)
 tube([x,.164,z],[x,.85,z],.051,iron)
 tube([x,.84,z],[x,.92,z],.448,0xddb882,4,.446,24)
 bottle(x+.042,.925,z-.041,.298,0x166b55)
 for(let d of [-1,1]){
 tube([x-.13,.927,z+.172*d],[x-.13,1.02,z+.172*d],.054,cream,2,.072)
 local(x+range(-.23,.16),.12,z+.699*d,(d<0?pi:0)+range(-.49,.52),()=>{
 tube([0,.395,0],[0,.46,0],.255,0x8a4a28,3,.247,15)
 for(let i of [-1,1])for(let j of [-1,1])tube([i*.205,0,j*.203],[i*.136,.41,j*.136],.026,iron)
 arc(0,.754,.187,.236,.293,.03,0x973723,3,-.8,pi+.8,18)
 for(let a of [-1,1])tube([a*.185,.41,.166],[a*.213,.86,.19],.022,iron)
 arc(0,.76,.19,.163,.151,.015,iron,6,0,pi,10)
 })
 }
 }
}
function streetLamp(){
 let [x,y,z]=lights[1].p
 function lathe(a,b,r,R,col=iron,n=12){tube([x,a,z],[x,b,z],r,col,6,R,n)}
 let last=.123
 for(let [to,r,rr,mat] of [[.25,.28,.28],[.38,.23,.17],[.92,.145,.118],[.995,.168,.155,brass],[1.09,.145,.088],[2.59,.083,.062],[2.65,.12,.12,brass],[2.86,.099,.11],[2.98,.105,.248],[3.046,.237,.243,brass],[3.105,.269,.269]]){
 lathe(last,to,r,rr,mat);last=to
 }
 for(let j=0;j<6;j++){
 let a=j*pi/3,cs=Math.cos(a),sn=Math.sin(a)
 tube([x+.217*cs,3.09,z+.217*sn],[x+.355*cs,3.815,z+.355*sn],.025,iron)
 }
 ball(x,y,z,.128,.236,.128,cream,11)
 lathe(3.787,3.86,.425,.425,iron,6);lathe(3.86,4.11,.425,.117,iron,6)
 lathe(4.116,4.256,.139,.034,brass)
 ball(x,4.268,z,.059,.093,.059,iron)
}
function sign(){
 let [x,y,z]=lights[2].p
 local(x,y,z,-.24,()=>{
 arc(0,0,.01,.702,.702,.055,iron,6,0,2*pi,44)
 arc(0,0,.062,.603,.603,.019,0xfe5443,12,0,2*pi,48)
 arc(-.052,.014,.063,.315,.302,.026,cream,12,pi,2*pi,20)
 arc(.278,-.085,.064,.113,.113,.02,cream,12,-pi*.61,pi*.5,14)
 line([[-.371,.024,.064],[.276,.024,.064]],.023,cream,12)
 line([[-.381,-.338,.064],[.337,-.338,.064]],.023,0xff6b36,12)
 for(let j of [-1,0,1])line(Array.from({length:11},(_,i)=>[j*.137-.035+.032*Math.sin(i*.59),.118+i*.027,.064]),.017,0xffab56,12)
 })
 for(let j of [0,.51])tube([x+.565,y+j,z+.125],[4.33,y+j,z+.1],.044,iron)
}
function bike(){
 local(-3.747,.137,-1.63,pi/2-.09,()=>{
 for(let a of [-.56,.56]){
 arc(a,.36,0,.355,.355,.032,coal,6,0,2*pi,36)
 arc(a,.36,0,.312,.312,.014,stone,6,0,2*pi,30)
 arc(a,.36,0,.41,.41,.016,iron,6,0,pi,25)
 for(let j=0;j<16;j++)tube([a,.36,0],[a+.31*Math.cos(j*pi/8),.36+.31*Math.sin(j*pi/8),0],.0045,stone,6)
 }
 let color=0x4d8572
 line([[-.56,.36,0],[-.25,.826,0],[-.071,.355,0],[-.56,.36,0]],.028,color)
 line([[-.071,.355,0],[.418,.828,0],[-.25,.826,0]],.028,color)
 line([[.56,.36,0],[.342,1.047,0],[.269,1.06,0]],.026,color)
 line([[.22,1.07,-.174],[.38,1.07,0],[.195,1.07,.225]],.027,iron)
 box(-.258,.881,0,.27,.083,.173,0x693b20,3)
 arc(-.071,.355,.063,.112,.112,.016,brass)
 box(.579,.895,0,.31,.241,.339,0x926433,3)
 plants(.57,1.002,-.07,.31,27)
 })
}
function cat(){
 let x=2.88,y=1.167,z=-.503,F=0x30242a
 box(3.626,.591,-.384,1.401,1.044,2.32,0x974536,1)
 box(3.626,1.093,-.384,1.58,.157,2.41,stone)
 plants(3.86,y,-.81,.82,57);ivy(3.526,1.246,.867,.97)
 ball(x+.171,y+.184,z-.123,.216,.199,.233,F)
 ball(x+.106,y+.276,z,.162,.286,.159,F,6,[.31,0,.244])
 ball(x+.003,y+.357,z+.064,.089,.162,.095,0xc8a77e)
 for(let d of [-1,1]){
 tube([x+.03,y+.316,z+.067+d*.066],[x-.012,y+.024,z+.08+d*.066],.046,F,6,.031)
 ball(x-.044,y+.029,z+.08+d*.066,.071,.032,.042,0xcab188)
 }
 live(()=>{
 ball(0,0,0,.155,.137,.14,F)
 for(let d of [-1,1]){
 tube([d*.091,.06,0],[d*.131,.216,-.014],.067,F,6,.008)
 ball(d*.061,.009,.127,.025,.011,.009,0xb2cf87,14)
 ball(d*.058,.009,.135,.006,.015,.003,coal)
 ball(d*.03,-.041,.129,.038,.026,.022,0xbe9c80)
 for(let i=0;i<3;i++)tube([d*.046,-.043,.144],[d*.194,-.037-i*.027,.212],.00165,cream,6,.0006)
 ball(0,-.026,.148,.017,.013,.012,0x5d3430)
 }
 },[x+.006,y+.562,z+.077],(m,t)=>{m.rotation.y=-1+.43*Math.sin(t*1.01)+.26*Math.cos(.46*t);m.rotation.x=-.23+.16*Math.sin(t*1.5)})
 live(()=>{
 line(Array.from({length:15},(_,i)=>[-.16*Math.sin(i*.253),-.049*i,.013*i]),.039,F)
 },[x+.029,y+.038,z-.219],(m,t)=>{m.rotation.z=.28*Math.sin(2*t);m.rotation.y=.26*Math.cos(1.5*t)})
}
function figure(){
 let dark=0x28202a,skin=0xb26a49;
 // hand reaches the pull at the same emission time as the filament
 ball(-4.479,7.431,.522,.204,.462,.259,dark)
 tube([-4.471,7.55,.53],[-4.397,7.915,.48],.092,skin)
 ball(-4.378,7.962,.489,.151,.206,.148,skin)
 ball(-4.418,8.034,.527,.173,.18,.168,dark)
 ball(-4.526,8.058,.645,.115,.12,.093,dark)
 ball(-4.241,7.946,.445,.048,.041,.04,skin)
 tube([-4.38,7.668,.451],[-4.241,7.497,.222],.112,dark)
 let [x,y,z]=lights[0].p
 tube([-4.362,9.30,0],[x,9.30,0],.033,iron)
 tube([x,y+.177,0],[x,9.30,0],.012,coal)
 tube([x,y+.095,0],[x,y+.227,0],.068,brass)
 ball(x,y,0,.097,.126,.097,cream,10)
 tube([x-.069,y+.179,0],[x-.069,y-.045,.048],.005,stone)
 live(()=>{
 tube([0,0,0],[.523,.402,-.184],.079,dark,6,.048)
 ball(.523,.402,-.184,.066,.089,.058,skin)
 },[-4.24,7.497,.222],(m,t,clock)=>{
 let a=clock-dist(lights[0].p,camEye)/c
 let f=Math.min(Math.abs(a),Math.abs(a-lights[0].off))
 m.rotation.z=-1.43*Math.min(1,Math.max(0,(f-.025)/.72))**1.32
 })
}
function tower(){
 local(-.31,0,-31.78,0,()=>{
 frame.scale(new V(.807,.803,.798))
 box(0,6,0,5.6,12,5,0xa58b6e,1)
 for(let h of [3,9.75,11.4,16.11,16.54]){
 box(0,h,0,6.035,.29,5.44,stone)
 box(0,h+.246,0,5.751,.19,5.14,cream)
 }
 for(let d of [-1,1]){
 box(d*2.62,8,2.46,.56,16.1,.47,stone)
 for(let s of [-1,1])box(d*2.62,14,s*2.15,.76,4,.71,stone)
 }
 box(0,13.91,0,5.4,4.64,4.61,0xaa8b68,2)
 for(let x of [-1.38,0,1.38]){
 arch(x,12.162,2.348,1.023,3.28,coal,6,cream)
 for(let j=0;j<10;j++)box(x,12.32+j*.222,2.444,.991,.046,.087,0x71574a)
 }
 for(let d of [-1,1])box(d*1.89,14,2.413,.15,4.07,.134,stone)
 tube([0,7.51,2.42],[0,7.51,2.72],1.415,0xf4b377,8,1.415,48)
 arc(0,7.51,2.751,1.48,1.48,.128,iron,6,0,2*pi,48)
 box(0,-.54,1,11,1.1,5,iron)
 box(0,8,-5.5,23,17,.29,0x56483f,1)
 for(let a of [-1,1]){
 box(a*2.225,4.394,2.631,.24,8.73,.29,stone)
 for(let j=0;j<19;j++)box(a*2.62,.251+j*.52,2.737,.653,.477,.192,0xae957d,4)
 for(let h of [4.88,5.14,9.56])box(0,h,2.716,5.84,.146,.413,stone)
 for(let i=0;i<6;i++)box(a*1.5,.091*i,3.65-.171*i,2.98,.121,1.96,stone)
 ball(a*1.856,2.472,3.059,.131,.239,.145,0xffb368,8)
 box(a*1.856,2.77,3.059,.388,.139,.368,iron)
 tube([a*1.856,2.27,3.059],[a*1.856,2.118,2.46],.052,iron)
 }
 arch(0,.381,2.651,2.84,3.87,0x402c20,3,stone)
 arc(0,2.832,2.8,1.614,1.614,.079,stone,4,0,pi,27)
 for(let j=-6;j<=6;j++)box(j*.204,1.615,2.707,.048,2.57,.062,iron,6)
 for(let j of [1.04,2.48,2.85])box(0,j,2.724,2.8,.073,.063,iron,6)
 for(let r of [.89,1.328,1.67])arc(0,7.51,2.781,r,r,.028,brass)
 for(let j=0;j<60;j++){
 let sn=Math.sin(j*pi/30),cs=Math.cos(j*pi/30)
 tube([sn*1.25,7.51+cs*1.25,2.788],[sn*1.31,7.51+cs*1.31,2.788],.014,iron)
 }
 for(let j=0;j<12;j++){
 let sn=Math.sin(j*pi/6),cs=Math.cos(j*pi/6)
 tube([sn*.99,7.51+cs*.99,2.773],[sn*1.26,7.51+cs*1.26,2.773],.056,iron)
 }
 line([[-.694,8.046,2.78],[0,7.51,2.78],[.609,8.47,2.78]],.074,iron)
 tube([0,16.68,0],[0,18.491,0],3.526,0x42625b,5,1.829,8)
 tube([0,18.49,0],[0,23.65,0],1.829,0x4b6861,5,.102,8)
 ball(0,23.65,0,.227,.239,.223,brass)
 tube([0,23.71,0],[0,25.06,0],.071,brass)
 tube([-.453,24.57,0],[.453,24.57,0],.059,brass)
 })
 for(let s of [-1,1])for(let i=0;i<6;i++){
 let h=range(6,13),x=s*(4.01+i*3.75)
 box(x,h/2,-32.4,3.77,h,4,0xcfaa83,2)
 for(let j=0;j<4;j++)for(let k of [-1,1]){
 let a=x+.86*k,b=j*2.58+1.261
 box(a,b,-30.97,.932,1.59,.122,0xda8845,R()<.32?8:7)
 box(a,b,-30.88,.055,1.59,.064,iron)
 box(a,b+.16,-30.88,.932,.067,.069,iron)
 box(a,b-.87,-30.83,1.24,.155,.26,stone)
 for(let d of [-1,1])box(a+d*.681,b,-30.94,.313,1.63,.183,pine,3)
 }
 }
}
let camEye
function extras(){
 for(let [x,y,z] of drops){
 let s=Math.sign(x)
 tube([s*4.32,y+.22,z],[x,y,z],.056,iron)
 tube([x,y,z],[x,y-.12,z],.061,iron)
 }
 drops.forEach(([x,y,z],i)=>{
 live(()=>ball(0,0,0,.014,.048,.014,0x9aaeb9,15),[x,0,z],(m,t,clock)=>{
 let f=-1,yy=.13
 for(let j=-1;j<31;j++){
 let end=dripping(i,j),t0=end-Math.sqrt((y-.25)/4.905)
 if(t>=t0-.17&&t<=end+.05){
 let u=0;for(let k=0;k<6;k++){u=clock-dist([x,yy,z],camEye)/c-t0;yy=y-.12-4.905*u*u}
 if(u>=0&&yy>.139)f=yy
 }
 }
 m.position.y=f
 })
 })
 for(let [z,y,linen] of [[3.67,7.08,0],[-3.75,8.415,1],[-11.81,6.86,1],[-17.3,9.142,0],[-22.04,9.85,1],[-25.81,8.57,0]]){
 let f=u=>y+u*.102+.057*u*u
 line(Array.from({length:33},(_,i)=>[-4.32+.27*i,f(-4.32+.27*i),z]),.015,iron)
 if(linen)for(let j=0;j<6;j++){
 let x=-3.4+j*1.126,h=range(.602,1.24),col=pick([0xf6ead7,0x7e9ba2,0xb05a45,0xe5c497,0xeeeeec])
 live(()=>{
 if(j==2&&z< -7)return box(0,0,0,.01,.01,.01,iron);
 let blouse=(j+Math.round(y))%3==0
 for(let i=0;i<9;i++){
 let x=(i-4)*.086,H=h*(blouse?(i<2||i>6?.403:.92):1.)+.032*Math.sin(i*1.72)
 box(x,-H*.5,.023*Math.sin(i*1.63),.099,H,.019,col,17,[.009*Math.sin(i),.366*Math.cos(i*1.63),.014*Math.cos(i)])
 if(!blouse)box(x,-H+.059,.023*Math.sin(i*1.63),.099,.034,.025,0xac7657,17,[0,.366*Math.cos(i*1.63),0])
 }
 for(let a of [-.319,.319])box(a,0,0,.04,.146,.046,stone,3)
 },[x,f(x),z],(m,t)=>{m.rotation.z=.1+.114*x;m.rotation.x=.113*Math.sin(t*1.34+x)+.042*Math.sin(t*2.4+x*3)})
 }
 }
 for(let j=0;j<28;j++){
 let p=lights[j%3].p,r=range(.29,1.109)
 live(()=>{for(let s of [-1,1])geo(leafGeo,[s*.019,0,0],[.024,.005,.016],0xffe2b2,16,[0,0,s*.54])},p,(m,t)=>{
 let a=j+t*(1.2+(j%7)*.24)
 m.position.set(p[0]+r*Math.cos(a),p[1]+r*.653*Math.sin(1.48*a+j)+.092*Math.sin(t*7+j),p[2]+r*.728*Math.sin(a))
 m.rotation.set(a,2*a,Math.sin(t*38+j)*.66);m.scale.x=.95+.488*Math.cos(t*47+j)
 })
 }
}
export function build(sc,mat,roadMat){
 scene=sc;material=mat;batch()
 for(let s of [-1,1]){
 let entries=s<0?[[0,5.8,2,0,'hero'],[-6.05,6.30,3,1,'shop'],[-12.68,6.96,2,2],[-19.61,6.9,3,3],[-27.06,8,2,4]]:[[-5.65,8.30,2,4,'cafe'],[1.85,6.70,3,1],[-13,6.4,3,5],[-19.63,6.86,2,3],[-26.61,7.1,3,0]]
 for(let e of entries)building(s,...e)
 building(s,s<0?6.3:8.6,6.8,3,4)
 box(s*3.55,.011,-12,1.57,.222,48,0x977f6a)
 for(let j=-34;j<10;j++){
 box(s*2.79,.055,j,.232,.223,.979,0xa89982)
 for(let k=0;k<2;k++)box(s*3.604,.114,j+k*.5,1.381,.048,.486,pick([0x9d8a78,0x948974,0x978173]))
 }
 }
 flush();
 for(let s of [-1,1])for(let z of [-17.7,-23.8,-29.16]){
  let x=3.344*s
  tube([x,.14,z],[x,.728,z],.261,0x804836,4,.377,14)
  tube([x,.656,z],[x,.765,z],.406,0x995038,4,.415,14)
  tube([x,.75,z],[x,2.88,z],.092,0x573c1d,3,.046)
  for(let j=0;j<62;j++){
   let a=range(-.81,.81),b=range(-.82,.82)
   geo(leafGeo,[x+a,2.69+.67*Math.cos(a*3)*Math.cos(b*2.2)+R(),z+b],[.579,.521,.594],pick([0x27472c,0x54672a,0x6b7e42]),16,[R(),R(),R()])
  }
 }
 terrace();streetLamp();sign();bike();cat();figure();tower();flush();extras();flush()
 for(let j=0;j<690;j++){
 let y=range(.25,9.22),x=range(-4.11,4.11),z=range(-15.1,4.3),r=range(.003,.014)
 if(Math.abs(x)<1.5&&z> -2.63&&y<4.8)continue
 geo(leafGeo,[x,y,z],[r,r*1.2,r],0x878787,19)
 }
 flush()
 material=roadMat;box(0,-.042,-11,14,.084,52,0x807670,0)
 const road=flush('road')
 return {road,move(t,eye){camEye=eye;for(let f of movable)f(t,eye)}}
}
