import * as T from './three.module.js'
import {U,rnd,V,PI,TAU,shader} from './star.js'
export const X=new V(1,0,0),Y=new V(0,1,0),Z=new V(0,0,1)
export const rot=(axis,a)=>new T.Quaternion().setFromAxisAngle(axis,a)
export const Qx=a=>rot(X,a),Qy=a=>rot(Y,a),Qz=a=>rot(Z,a)
export const vec=(x,y,z)=>new V(x,y,z), point=(pos,q,x,y,z)=>vec(x,y,z).applyQuaternion(q).add(pos)
const IQ=new T.Quaternion()
const metalV=`
 varying vec3 P,N,info,L;
 varying vec2 ST;
 void main(){
   mat4 A=modelMatrix*instanceMatrix;
   P=(A*vec4(position,1.)).xyz;
   N=normalize(mat3(A)*normal);
   ST=uv;
   info=instanceColor;
   L=position;
   gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`
const metalF=`
 varying vec3 P,N,info,L;
 varying vec2 ST;
 uniform float clock,transit,farMix;
 float hash(vec2 p){vec3 r=fract(vec3(p.xyx)*.1031);r+=dot(r,r.yzx+33.33);return fract((r.x+r.y)*r.z);}
 float edge(float a,float b){return 1.-smoothstep(a,a+max(.0001,fwidth(b)),b);}
 void main(){
   float id=info.x,seed=info.y;
   if(id>=9.5){
     float flash=.86+.14*sin(clock*4.+seed*32.);
     vec3 c=id<10.5?vec3(6.5,2.18,.21):id<11.5?vec3(.144,2.13,7.6):id<12.5?vec3(3.81,.135,.004):id<13.5?vec3(6.,5.38,3.3):id<14.5?vec3(.037,.66,1.6):vec3(1.44,.36,.02);
     if(id>11.5&&id<12.5)flash*=.22+.78*smoothstep(.79,.98,sin(clock*8.+seed));
     gl_FragColor=vec4(c*flash,1.);return;
   }
   vec3 n=normalize(N),v=normalize(cameraPosition-P),s=-normalize(P);
   float depth=distance(cameraPosition,P);
   float fres=pow(max(0.,1.-abs(dot(v,n))),3.);
   vec3 ref=reflect(-v,n);
   float light=dot(n,s);
   float spec=dot(ref,s);
   float rad=100./length(P);
   float horizon=sqrt(max(0.,1.-rad*rad));
   float reflection=smoothstep(horizon-.12,horizon+.08,spec);
   float shine=pow(max(0.,spec),34.);
   float side=smoothstep(-rad,rad,light);
   vec2 grid=ST*vec2(4.,7.);
   float deco=hash(floor(grid)+seed);
   vec2 g=abs(fract(grid)-.5);
   float mask=edge(.018,min(.5-g.x,.5-g.y))*(1.-smoothstep(.015,.26,fwidth(grid.x)+fwidth(grid.y)));
   float border=min(min(ST.x,1.-ST.x),min(ST.y,1.-ST.y));
   float rim=edge(.036,border)*(1.-smoothstep(.04,.22,fwidth(ST.x)+fwidth(ST.y)));
   float albedo=id<.5?.27:id<1.5?1.:id<2.5?.82:id<3.5?.22:id<4.5?.59:id<5.5?.42:.63;
   vec3 tint=id>1.5&&id<2.5?vec3(1.56,.63,.22):vec3(.74,.89,1.15);
   float detail=(.71+.45*seed)*(.82+.31*deco-.42*mask);
   float rib=0.;
   if(id>3.5&&id<4.5){
      float u=ST.x*16.;
      rib=smoothstep(.24,.27,abs(fract(u)-.5))*(1.-smoothstep(.1,.64,fwidth(u)));
      detail*=.5+rib;
   }
   vec3 window=vec3(0.);
   if(id>4.5&&id<5.5){
     vec2 c=ST*vec2(19,3);
     vec2 l=abs(fract(c)-.5);
     float k=hash(floor(c)+seed);
     if(k>.72&&max(l.x,l.y)<.27)window=(k>.89?vec3(.09,.71,1.6):vec3(1.8,.96,.4));
   }
   if(id>2.5&&id<3.5){
     vec2 f=L.xz;
     vec2 ab=abs(f);
     float h=max(ab.x,dot(ab,vec2(.5,.866025)));
     float r=length(f);
     float theta=atan(f.x,f.y);
     float channel=edge(.006,abs(sin(theta*3.)*r));
     float groove=edge(.004,abs(h-.382))+edge(.003,abs(h-.14));
     vec2 cell=vec2(f.x*.866-f.y*.5,f.y)*46.;
     vec2 d=abs(fract(cell)-.5);
     float lines=edge(.026,min(.5-d.x,.5-d.y))*(1.-smoothstep(.18,1.,length(fwidth(cell))));
     float sector=floor(theta*3./3.14159);
     float zone=hash(vec2(sector,floor(h*12.)) + seed);
     detail=(.67+zone*.51+.25*hash(floor(cell)))*(1.-.54*lines);
     tint=vec3(.46,.61,1.)*(.68+.33*zone);
     if(h>.407||h<.092){tint=vec3(.96,.74,.41);albedo=.72;}
     if(h<.375)detail*=.67;
     window+=vec3(.78,.205,.016)*groove*(.32+zone);
     window+=vec3(.115,.58,1.27)*channel*step(h,.38)*step(.12,h)*.48;
     rim=0.;
   }
   vec3 lit=vec3(1.,.396,.096)*(.19*side*(.53+max(light,0.))+.68*reflection+2.*shine);
   lit+=vec3(.031,.071,.132)*(.58+.45*ref.y+.48*abs(n.z));
   lit+=vec3(.16,.34,.59)*pow(max(0.,dot(ref,normalize(vec3(.36,.92,-.26)))),18.);
   lit+=vec3(.024,.084,.21)*transit*pow(abs(n.x*.6+n.z*.8),4.);
   vec3 c=lit*tint*albedo*detail*(.52+fres*.75);
   c+=lit*(.18+.65*albedo)*(rim*.32+fres*.24);
   c+=window;
   float close=clamp((length(cameraPosition)-110.)*.012,0.,1.);
   float haze=(1.-exp(-depth*(.006-.0057*close)))*(.26+max(0.,dot(v,normalize(P))));
   c+=vec3(.075,.016,.003)*haze+vec3(.002,.005,.013)*min(1.,depth*.012);
   gl_FragColor=vec4(c,1.);
 }`
let alloy
const boxGeo=new T.BoxGeometry(),hexGeo=new T.CylinderGeometry(.5,.5,1,6,1), cylinder=new T.CylinderGeometry(.5,.5,1,24,1)
export function workshop(parent){
 if(!alloy)alloy=shader(metalV,metalF)
 let bins=[[],[],[]]
 function put(p,q,size,type=0,shape=0,seed=rnd()){
   bins[shape].push([new T.Matrix4().compose(p,q||IQ,size),new T.Color(type,seed,0)])
 }
 const rod=(a,b,w,type=1,h=w)=>{
   const d=b.clone().sub(a),l=d.length()
   put(a.clone().lerp(b,.5),new T.Quaternion().setFromUnitVectors(Y,d.normalize()),vec(w,l,h),type)
 }
 function station(pos,q){
   const at=(x,y,z)=>point(pos,q,x,y,z)
   const add=(x,y,z,w,h,d,m=0,rot=null,shape=0)=>put(at(x,y,z),rot?q.clone().multiply(rot):q,vec(w,h,d),m,shape)
   return {add,at}
 }
 function build(){
   bins.forEach((list,index)=>{
     if(!list.length)return
     const mesh=new T.InstancedMesh([boxGeo,hexGeo,cylinder][index],alloy,list.length)
     list.forEach(([m,c],i)=>{mesh.setMatrixAt(i,m);mesh.setColorAt(i,c)})
     mesh.computeBoundingSphere()
     parent.add(mesh)
   })
   bins=[[],[],[]]
 }
 return {put,rod,station,build}
}

export function sails(scene){
 const wing=new T.Group()
 scene.add(wing)
 const {station,build,rod}=workshop(wing)
 // Paired banks rise away from a sinuous passage above the photosphere.
 for(let j=-6;j<=13;j++){
   let a=.9-j*.094
   for(let side of [-1,1])for(let k=0;k<4;k++){
     const rad=110.3+1.5*Math.sin(j*1.27)+rnd()*1.4-1.75*k
     let x=side*(9.06+k*10.8)+Math.sin(a*13)*1.65
     let q=Qx(a+.044*(k%2))
     let p=vec(x,Math.sqrt(rad*rad-x*x),0).applyQuaternion(q)
     q.multiply(Qz(side*(.73+.33*Math.sin(j*.97+k*6.4)-k*.276))).multiply(Qy(.524)).multiply(Qx(.11*Math.sin(j*2)))
     let R=5.66+.29*rnd()
     const {add,at}=station(p,q)
     const disk=(y,r,h,m)=>add(0,y,0,r*2,h,r*2,m,null,1)
     disk(0,R,.63,0);disk(.32,R*.97,.13,2);disk(.413,R*.95,.15,3)
     disk(-.33,R*.946,.08,15);disk(-.52,R*.936,.33,3)
     if(k<2){
       disk(.56,.92,.26,1);disk(.74,.635,.15,0);disk(.844,.452,.12,4);disk(.929,.27,.063,11)
       disk(-.87,1.76,.74,4);disk(-1.28,.98,.19,1)
     }
     for(let i=0;i<6;i++){
       const b=i*PI/3+PI/6, orient=Qy(b), r=R*.866
       const rail=(u,v,w,l,h,d,m)=>{let o=vec(u,v,w).applyQuaternion(orient);add(o.x,o.y,o.z,l,h,d,m,orient)}
       rail(0,.16,r,R*.94,.27,.14,1)
       rail(0,.183,r+.074,R*.72,.047,.043,(j+i)%4?10:11)
       rail(0,.41,r-.063,R*.9,.11,.103,1)
       if(k>1)continue
       rail(0,-.18,r+.01,R*.94,.24,.098,5)
       rail(-R*.418,.19,r,R*.136,.82,.46,4)
       rail(-R*.418,.54,r,.46,.16,.32,1)
       rail(-R*.418,.624,r,.25,.047,.11,i%2?11:10)
       rail(.4,.56,r-.65,R*.39,.12,.34,4)
       rail(-.92,.59,r-.65,.41,.093,.16,2)
       rail(0,-.811,r-.45,R*.67,.31,.27,4)
       let b0=i*PI/3
       const m=at(Math.sin(b0)*R*.9,.552,Math.cos(b0)*R*.9)
       rod(at(0,.55,0),m,.115,1)
       rod(at(0,-1.28,0),at(Math.sin(b0)*R*.97,-.19,Math.cos(b0)*R*.97),.21,1)
     }
   }
   if(j%4===1)build()
 }
 build()
 return wing
}
