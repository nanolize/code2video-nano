import * as T from './three.module.js'
export const V=T.Vector3, PI=Math.PI, TAU=2*PI
let seed=370713
export const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
export const U={clock:{value:0},farMix:{value:0},transit:{value:0}}
export const shader=(vertexShader,fragmentShader,params={})=>new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:U,...params})
const vol=`
 precision highp sampler3D;
 uniform sampler3D field;
 uniform float clock,farMix,transit;
 varying vec3 P;
 vec3 nt(vec3 p){return texture(field,p/128.).rgb;}
 float n(vec3 p){return nt(p).x;}
 mat3 M=mat3(0.,.8,.6,-.8,.36,-.48,-.6,-.48,.64);
 float fb(vec3 p){
    float f=0.,a=.5;
    for(int i=0;i<6;i++){
      f+=a*n(p);p=M*p*2.08+9.73;a*=.53;
    }
    return f;
 }
`
const worldV=`varying vec3 P;void main(){
 P=(modelMatrix*vec4(position,1.)).xyz;
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}`
const sunF=vol+`
 void main(){
   vec3 s=normalize(P), e=normalize(cameraPosition-P);
   float mu=clamp(dot(s,e),0.,1.);
   float t=clock*.25;
   vec3 p=s*7.5;
   // Differential rotation and motion at three convection scales
   p.xz+=vec2(s.z,-s.x)*(1.-s.y*s.y*.38)*t*.2;
   vec3 f=p+1.65*(nt(p*.94+t*.11)-.5);
   vec3 q=p*3.+3.3*nt(f*.93-t*.15)+1.17*nt(f*3.4+t*.23);
   vec3 b=nt(q*.88+t*.26);
   vec3 w=q+1.7*b+.48*nt(q*4.3-t*.72);
   float fac=fb(w*.38+2.9);
   float activity=fb(f*1.35+vec3(0,t*.23,0));
   float lines=1.-abs(2.*fb(w*2.+t*.6)-1.08);
   float ridge=exp(-16.*abs(.56-fac+.052*(lines-.7)));
   float grain=fb(q*8.+b*3.-vec3(t,.5*t,t));
   float fine=fb(q*33.+nt(q*9.+t*.5)*1.4+t*1.7)-.55;
   float gas=(activity-.55)*2.65+(fac-.55)*1.42+(grain-.55)*1.6+fine*.89+(lines-.8)*.74;
   float flareArea=smoothstep(.52,.76,activity+.11*(grain-.55));
   gas+=ridge*(.22+.82*flareArea);
   float d=clamp(.50+gas*.74,0.,1.65);
   vec3 c=mix(vec3(.23,.006,.001),vec3(1.33,.137,.003),smoothstep(.02,.52,d));
   c+=vec3(1.53,.66,.033)*pow(d,2.)+vec3(1.35,1.72,.73)*pow(d,5.);
   c*=.81+.24*mu;
   c+=vec3(1.42,.49,.11)*pow(1.-mu,7.)*(.4+grain*1.8);
   c*=.96+farMix*.57;
   gl_FragColor=vec4(min(vec3(14),c),1.);
 }
`
const skyF=vol+`
 float layer(vec2 uv,float scale){
   vec2 id=floor(uv*scale);
   vec3 h=fract(vec3(id.xyx)*vec3(.1031,.103,.0973));
   h+=dot(h,h.yzx+33.33);
   h=fract((h.xxy+h.yzz)*h.zyx);
   vec2 g=fract(uv*scale)-.1-h.xy*.8;
   return pow(h.z,8.)*exp(-dot(g,g)*630.);
 }
 void main(){
   vec3 ray=normalize(P-cameraPosition);
   vec3 g=ray.zyx;
   vec3 w=ray*3.8+4.;
   vec3 q=w+.87*nt(w*1.2)+.21*nt(w*4.8)+.051*nt(w*19.2);
   float broad=fb(q*.87);
   float small=fb(q*5.1+vec3(7,3,12));
   float dust=fb(q*2.3+13.65);
   float smoke=fb(q*14.2);
   float z=dot(ray,normalize(vec3(-.081,.736,.823)))+.145*(broad-.51);
   float path=exp(-abs(z)*9.82);
   float lane=exp(-abs(z+.077-.16*(dust-.5))*35.);
   float a=pow(max(.01,broad*.62+small*.38),3.);
   float dustlane=smoothstep(.42,.69,dust+.14*(smoke-.5));
   vec3 blue=vec3(.023,.143,.38);
   vec3 cloud=blue*mix(.2,1.,path)*a;
   cloud+=(blue+vec3(.25,.22,.18))*a*small*path;
   cloud+=vec3(.76,.32,.135)*(path*path+.05)*pow(1.-dust,3.)*(.47+smoke);
   cloud*=1.-.95*dustlane*clamp(path+.38,0.,1.);
   cloud*=1.-.93*lane;
   float gal=pow(max(0.,small*.6+smoke*.4),3.)*path;
   vec3 mist=mix(vec3(.074,.32,.91),vec3(1.06,.72,.52),smoothstep(.24,.81,broad+.26*(smoke-.5)));
   float rift=fb(q*8.+71.)*.2+fb(q*1.65+11.)*.8;
   cloud+=mist*gal*4.9*(1.-smoothstep(.369,.681,rift+.35*lane+.16*(smoke-.5)));
   cloud+=vec3(.018,.203,.64)*path*small*pow(clamp((.69-dust)*2.,0.,1.),2.);
   cloud*=.57+farMix*.322;
   vec2 uv=vec2(atan(ray.z,ray.x),asin(ray.y));
   float speck=layer(uv,192.)+.64*layer(uv,368.)+.38*layer(uv,591.);
   vec3 space=cloud+vec3(.001,.002,.007)+vec3(.67,.78,1.)*speck*(.31+2.8*path)*(1.-dustlane*.74);
   // Angular distance to the photosphere and magnetically swept-out coronal streamers.
   float D=length(cameraPosition);
   vec3 axis=-cameraPosition/D;
   float co=dot(axis,ray);
   vec3 side=normalize(ray-axis*co);
   float theta=acos(clamp(co,-1.,1.));
   float radius=asin(min(100./D,1.));
   float x=max(0.,theta-radius);
   float h=x/(radius*.61+.042);
   vec3 pp=side*4.+vec3(clock*.043)+ray*.34;
   vec3 stream=pp+nt(pp*.74)+.16*nt(pp*4.);
   float wind=fb(stream*4.2+h*.6);
   float fine=fb(stream*23.+h*.5);
   float power=pow(wind+.28*fine,3.);
   float plume=fb(side*21.+ray*3.+clock*.071);
   vec3 corona=vec3(1.,.177,.016)*exp(-3.9*h)*(.13+1.25*power);
   corona+=vec3(.79,.23,.06)*exp(-1.56*h)*(.08+.31*power)*(.5+plume);
   corona+=vec3(1.87,.63,.082)*exp(-16.*h)*(.44+power);
   corona+=vec3(2.7,1.62,.54)*exp(-102.*h)*(.53+fine);
   corona+=vec3(1.,.06,.005)*exp(-h*6.5)*max(0.,plume+fine*.4-.78)*5.;
   gl_FragColor=vec4(space*(.37+1.64*farMix+.26*transit)+corona,1.);
 }`
export function heavens(scene){
 const data=new Uint8Array(128**3*4)
 for(let i=0;i<data.length;i++)data[i]=rnd()*256
 let volume=new T.Data3DTexture(data,128,128,128)
 volume.wrapS=volume.wrapT=volume.wrapR=T.RepeatWrapping
 volume.magFilter=volume.minFilter=T.LinearFilter
 volume.needsUpdate=true;U.field={value:volume}
 let sun=new T.Mesh(new T.SphereGeometry(100,384,256),shader(worldV,sunF))
 sun.renderOrder=3;scene.add(sun)
 let sky=new T.Mesh(new T.SphereGeometry(2900,48,36),shader(worldV,skyF,{side:T.BackSide,depthWrite:false}))
 sky.renderOrder=9;scene.add(sky)
 const stars=new T.BufferGeometry(),p=[],col=[]
 for(let i=0;i<43000;i++){
   const dir=new V(rnd()-.5,rnd()-.5,rnd()-.5)
   if(dir.lengthSq()>.25)continue
   dir.setLength(2230)
   const c=rnd(),m=.014+3.75*rnd()**12
   p.push(...dir.toArray());col.push(m*(.51+c*.76),m*(.71+c*.24),m*(1.45-.87*c))
 }
 stars.setAttribute('position',new T.Float32BufferAttribute(p,3))
 stars.setAttribute('color',new T.Float32BufferAttribute(col,3))
 const dots=new T.Points(stars,shader(`
   attribute vec3 color;varying vec3 L;
   void main(){L=color;gl_PointSize=1.45+sqrt(color.x)*1.38;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}
 `,`varying vec3 L;uniform float farMix;void main(){vec2 g=gl_PointCoord-.5;gl_FragColor=vec4(L*exp(-16.*dot(g,g))*(.127+farMix),1.);}`,
 {transparent:true,blending:T.AdditiveBlending,depthWrite:false}))
 scene.add(dots)
 return ()=>{sky.position.copy(U.cam.position);dots.position.copy(sky.position)}
}
