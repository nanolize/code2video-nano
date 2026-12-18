import * as T from './three.module.js'

// Periodic height field, refracted rays accumulated on a receiving plane, and metal grain.
function oceanTexture(){
 const N=512, L=N*N, pix=new Uint8Array(4*L),f=new Float32Array(L),h=new Float32Array(L)
 let seed=5571,rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 const ix=(x,z)=>(z&511)*N+(x&511), mix=(a,b,t)=>a+(b-a)*t,sm=t=>t*t*(3-2*t)
 for(let k=4;k<=512;k*=2){
   let g=Float32Array.from({length:k*k},rand), stride=N/k
   const at=(x,y)=>g[(x%k)+(y%k)*k]
   for(let y=0,p=0;y<N;y++)for(let x=0;x<N;x++,p++){
     let i=x/stride|0,j=y/stride|0,u=sm(x/stride-i),v=sm(y/stride-j)
     let a=mix(mix(at(i,j),at(i+1,j),u),mix(at(i,j+1),at(i+1,j+1),u),v)
     f[p]+=(a-.5)*Math.pow(4/k,.66)
   }
 }
 for(let i=0;i<24;i++){
   let a=rand()*6.283, r=3+rand()*8,dx=Math.round(Math.cos(a)*r)*Math.PI*2/N,dz=Math.round(Math.sin(a)*r)*Math.PI*2/N,phase=rand()*6.28
   for(let y=0,p=0;y<N;y++)for(let x=0;x<N;x++) h[p++]+=Math.sin(x*dx+y*dz+phase)*(58/r)
 }
 const c=new Float32Array(L),sx=new Float32Array(L),sz=new Float32Array(L)
 for(let z=0,p=0;z<N;z++)for(let x=0;x<N;x++,p++){
   sx[p]=(h[ix(x+1,z)]-h[ix(x-1,z)])*3.3
   sz[p]=(h[ix(x,z+1)]-h[ix(x,z-1)])*3.3
 }
 for(let z=0;z<N;z++)for(let x=0;x<N;x++){
   let a=ix(x,z),b=ix(x+1,z),d=ix(x,z+1),e=ix(x+1,z+1)
   for(let j=0;j<4;j++)for(let i=0;i<4;i++){
     let u=i*.25,v=j*.25
     let X=x+u+mix(mix(sx[a],sx[b],u),mix(sx[d],sx[e],u),v),Z=z+v+mix(mix(sz[a],sz[b],u),mix(sz[d],sz[e],u),v)
     let r=Math.floor(X),s=Math.floor(Z),m=X-r,n=Z-s
     c[ix(r,s)]+=(1-m)*(1-n);c[ix(r+1,s)]+=m*(1-n);c[ix(r,s+1)]+=(1-m)*n;c[ix(r+1,s+1)]+=m*n
   }
 }
 for(let p=0;p<L;p++){
   pix[4*p]=Math.min(255,Math.max(0,128+155*f[p]))
   pix[4*p+1]=Math.min(255,c[p]*2.4)
   pix[4*p+2]=rand()*255
   pix[4*p+3]=Math.max(0,Math.min(255,128+h[p]*2.1))
 }
 let tex=new T.DataTexture(pix,N,N)
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.minFilter=T.LinearMipMapLinearFilter;tex.magFilter=T.LinearFilter
 tex.generateMipmaps=true;tex.needsUpdate=true
 return tex
}

const common=`
uniform float time, farShot, skyY, density, ignition;
uniform vec3 sun, heart;
uniform sampler2D sea;
float sat(float v){return clamp(v,0.,1.);}
float sq(float v){return v*v;}
float cloud(vec2 p){return texture2D(sea,p).r;}
vec3 water(vec3 rd){
 float h=sat(.43+rd.y*.92);
 float a=max(0.,dot(rd,sun));
 vec3 deep=vec3(.0016,.008,.024);
 vec3 body=mix(deep,vec3(.005,.085,.148),h*h);
 body+=mix(vec3(.004,.118,.151),vec3(.008,.214,.232),farShot)*(pow(a,6.)*.69+pow(a,26.)*1.03);
 return body;
}
vec3 fog(vec3 c,vec3 rd,float d, float height){
 float x=d*density;
 vec3 absorb=exp(-vec3(1.25,.94,.87)*x);
 return c*absorb+water(rd)*(1.-exp(-x))*mix(.35,.99,sat(height*.033+.44));
}
`
const shadow=`
uniform sampler2D shadowTex;
uniform mat4 lightVP;
float shade(vec3 w){
 vec3 s=(lightVP*vec4(w,1.)).xyz*.5+.5;
 vec2 r=abs(s.xy-.5);
 float edge=smoothstep(.46,.498,max(r.x,r.y));
 if(edge>=1.||s.z<0.||s.z>1.)return 1.;
 float lit=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
  lit+=step(s.z-.00032,texture2D(shadowTex,s.xy+vec2(float(i),float(j))/2048.).x);
 }
 return mix(lit/9.,1.,edge);
}
`
// Material codes 0 bronze, 1 stone, 2 emissive, 3 glass, 4 bubble, 5 gem,
// 6 foliage, 7-9 flexible ray armor, 10 fish, 11 beacon cone, 12 sea, 13 etched dial.
const vertexShader=`
uniform float time;
varying vec3 W,N,tint,P,local;
flat varying int kind;
void main(){
 vec3 p=position;
 kind=int(floor(instanceColor.r/16.));
 tint=vec3(mod(instanceColor.r,16.),instanceColor.gb);
 mat4 m=modelMatrix * instanceMatrix;
 local=(instanceMatrix*vec4(position,1.)).xyz;
 vec3 nn=normal;
 if(kind>=7 && kind<=9){
   p=local;
   m=modelMatrix;
   nn=mat3(instanceMatrix)*(normal/vec3(dot(instanceMatrix[0].xyz,instanceMatrix[0].xyz),dot(instanceMatrix[1].xyz,instanceMatrix[1].xyz),dot(instanceMatrix[2].xyz,instanceMatrix[2].xyz)));
   float x=abs(p.x);
   float ph=time*3.48-x*1.85+p.z*.78+m[3].z*.135;
   p.y+=.29*x*sin(ph);
   nn.x-=nn.y*.29*sign(p.x)*(sin(ph)-x*1.85*cos(ph));
   nn.z-=nn.y*.226*x*cos(ph);
   if(p.z>1.1)p.x+=.22*(p.z-1.1)*sin(time*4.-p.z*2.);
 }
 if(kind==10){p.x+=.21*sin(p.z*3.2-time*7.2+m[3].x)*max(0.,p.z);}
 if(kind==6){
    p.x+=.06*p.y*p.y*sin(time*1.2+m[3].x+p.y);
    p.z+=.04*p.y*sin(time+m[3].z);
 }
 if(kind==4){
    float t=time*(.83+fract(m[3].x*713.)*.55);
    m[3].y=-1.+mod(m[3].y+t*1.63+1.,22.);
    m[3].x+=.28*sin(t*1.83+m[3].y*.35);
    m[3].z+=.22*sin(t*1.75+m[3].x);
    p*=.84+.26*sin(m[3].y*.1);
 }
 if(kind==12){
   float u=p.x*.43+time*.96,v=p.z*.59+time*1.34;
   p.y+=.48*sin(u)+.61*sin(v-u*.35)+.16*sin(v*2.83+u*1.5);
   nn=normalize(vec3(-.2*cos(u)+.09*cos(v-u*.35),1.,-.36*cos(v-u*.35)));
 }
 P=p; W=(m*vec4(p,1.)).xyz;
 N=mat3(m)*(nn/vec3(dot(m[0].xyz,m[0].xyz),dot(m[1].xyz,m[1].xyz),dot(m[2].xyz,m[2].xyz)));
 gl_Position=projectionMatrix*viewMatrix*vec4(W,1.);
}
`
const fragmentShader=common+shadow+`
varying vec3 W,N,tint,P,local;
flat varying int kind;
float caustic(vec2 p){
 p+=.085*vec2(cloud(p*.92+time*.027),cloud(p*.9-time*.028));
 float a=texture2D(sea,p+vec2(time*.027,.012*time)).g;
 float b=texture2D(sea,mat2(.84,.54,-.54,.84)*p*1.32+vec2(-.019,.02)*time).g;
 return (a*a+b*b)*.97;
}
vec3 wave(vec3 rd,vec3 n,float dist){
 vec2 p=W.xz;
 vec2 r=p*.023;
 vec2 f=vec2(texture2D(sea,r+time*.009).a,texture2D(sea,r.yx*.89-time*.013).a)-.5;
 vec2 warp=f*.071;
 float a=texture2D(sea,p*.079+warp+time*.017).a;
 float b=texture2D(sea,p.yx*.126+warp-time*.026).a;
 float v=a+b-1.;
 vec3 nn=normalize(n+vec3(f.x*.96+v,.0,f.y*.93-v));
 float alignment=sat(dot(rd,normalize(vec3(4.,78.,-43.)-cameraPosition)));
 float bnc=sat(dot(reflect(rd,nn),normalize(sun*vec3(1.,-1.,1.))));
 float rays=pow(alignment,8.);
 float glitter=smoothstep(.34,.97,bnc);
 float crest=smoothstep(.32,.84,a*b+.24*a);
 vec3 result=vec3(.003,.052,.112)*(.76+v*.66)+vec3(.032,.325,.39)*(glitter*.51+crest);
 result+=vec3(.29,.616,.603)*pow(rays,2.)*(.27+glitter+crest*1.52);
 result+=vec3(1.44,1.22,.72)*(pow(alignment,90.)*(.2+glitter*1.8+crest*2.)+pow(alignment,460.)*4.);
 return mix(water(rd),result,smoothstep(.001,.074,rd.y)*(1.-smoothstep(195.,342.,dist)));
}
void main(){
 vec3 V=cameraPosition-W;
 float d=length(V);V/=d;
 vec3 n=normalize(N);
 if(dot(n,V)<0.)n=-n;
 float fres=1.-sat(dot(n,V));
 vec3 rd=-V;
 if(kind==12){gl_FragColor=vec4(wave(rd,n,d),1.);return;}
 vec3 R=reflect(rd,n);
 vec2 pat=vec2(local.x+local.z*.54,local.y+local.z*.78);
 vec2 beamUV=(W.xz-W.y*vec2(.48,-.38))*.052;
 vec3 c;
 float alpha=1.;
 if(kind==4){
   float hi=pow(sat(dot(R,sun)),17.);
   float lower=pow(sat(dot(R,normalize(vec3(-.5,-.83,.3)))),14.);
   c=vec3(.09,.6,.78)*pow(fres,2.)+vec3(.73,1.,1.)*(hi*3.+lower*.87)+vec3(.01,.056,.076);
   alpha=sat(.19+1.25*pow(fres,1.3)+hi+lower)*smoothstep(.13,1.,d);
 }else if(kind==3){
   float film=cloud(pat*.073+.013*time);
   float shine=pow(sat(dot(R,sun)),66.);
   float stripe=caustic(beamUV);
   float rim=pow(fres,2.);
   c=tint*(.073+.33*rim+.137*film+stripe*.41)+vec3(.48,1.,1.)*(shine*2.+stripe*.24);
   alpha=sat(.087+.49*rim+.48*shine+.16*stripe)*smoothstep(.3,2.3,d);
 }else if(kind==11){
   float v=sat(1.-abs(P.y+.5));
   gl_FragColor=vec4(tint, .104*sq(sat(P.y+.5))*exp(-density*d)*smoothstep(.0,.38,abs(dot(n,V))));return;
 }else if(kind==2||kind==9){
   c=tint*(.84+.16*sin(time*2.+W.y*.65))*(.78+.58*pow(fres,2.));
   c*=1.+.35*ignition;
 }else if(kind==5){
   vec3 a=normalize(refract(-V,n,.65));
   vec2 st=vec2(W.x+.43*W.z,W.y)*.24;
   vec3 inside=vec3(0.);
   for(int i=0;i<7;i++){
     vec3 samplePos=W-heart+a*float(i)*.62;
     float u=length(samplePos.xz);
     float angle=atan(samplePos.z,samplePos.x)+samplePos.y*1.7-time*3.6;
     float spiral=exp(-abs(u-1.56)*4.)*pow(.5+.5*cos(angle*2.),9.);
     inside+=vec3(.31,1.42,1.08)*spiral;
     float line=texture2D(sea,samplePos.xy*.16+samplePos.z*.064+vec2(time*.018,-time*.19)).g;
     inside+=vec3(.022,.64,.86)*(line*line*1.62+.094)/(u*u*.97+.16);
   }
   float f=texture2D(sea,st*vec2(.37,.74)+vec2(.016,-.15)*time).r;
   float glint=pow(sat(dot(R,sun)),4.);
   float shard=pow(sat(.5+.5*sin(dot(n,vec3(17.,33.,3.))+f*2.6)),4.);
   c=vec3(.005,.095,.242)+inside*(.27+shard+ignition*1.5)+vec3(.04,.6,.58)*(shard+sq(fres)*1.8+sq(f)*.49);
   c+=vec3(.49,1.,.89)*(glint*4.+pow(f,6.)*1.32);
   c*=tint;
 }else{
   bool rock=kind==1||kind==6;
   float flake=texture2D(sea,pat*.83).r;
   float tarnish=texture2D(sea,pat*.17).r;
   float streak=texture2D(sea,pat*vec2(.12,1.3)).r;
   vec3 grit=texture2D(sea,pat*.48).bra-.5;
   n=normalize(n+grit*(rock?.32:.118));
   R=reflect(rd,n);
   vec3 albedo=tint;
   float polish=.86;
   if(kind==0||kind==7||kind==8||kind==13){
     float rust=smoothstep(.54,.83,tarnish*.65+flake*.35)*.86;
     albedo=mix(tint,vec3(.029,.145,.123)*(.7+flake),rust);
     polish=1.-rust*.64;
     albedo*=.65+.35*flake+.28*streak;
   }
   if(rock)albedo*=.33+tarnish*.8+flake*.51;
   if(kind==13){
     float r=length(P.xz),ang=atan(P.z,P.x);
     float seams=step(.045,fract(r*27.))*step(.017,fract(ang*14.005));
     albedo*=.52+.48*seams;
   }
   vec3 L=normalize(vec3(.46,.79,-.41));
   float occ=shade(W+n*.028);
   float nl=dot(n,L);
   float ca=caustic(beamUV)*(.12+.88*occ);
   vec3 gl=heart-W;float g2=dot(gl,gl);
   vec3 bounce=vec3(.09,.81,.85)*(25.+ignition*60.)/(g2+8.);
   vec3 fill=normalize(vec3(-.48,.38,.78));
   vec3 ambient=mix(vec3(.018,.021,.034),vec3(.117,.235,.292),sat(.5+n.y*.5));
   ambient+=vec3(.164,.109,.075)*max(0.,dot(n,fill));
   vec3 lit=vec3(1.4,1.56,1.3)*(max(0.,nl)*occ*(.34+ca*4.6)+ca*.34);
   vec3 shine=vec3(0.);
   if(!rock){
     shine+=vec3(1.2,1.52,1.68)*(pow(sat(R.y),18.)*.77+.13*pow(sat(R.y),3.));
     shine+=vec3(1.,.69,.35)*pow(sat(dot(R,fill)),36.)*1.08;
     shine+=vec3(1.,.63,.26)*pow(sat(1.-abs(R.y-.16)),32.)*(.18+.84*sq(sin(6.*R.x+R.z*4.)));
     shine+=vec3(1.65,1.67,1.4)*pow(sat(dot(R,L)),67.)*6.*occ;
     shine+=vec3(.34,1.25,1.36)*pow(sat(dot(R,sun)),14.);
     shine*=polish;
   }
   vec3 spot=vec3(4.,78.,-43.)-W;
   float sunlight=farShot*(.4+1.2*exp(-dot(W.xz,W.xz)*.00049));
   lit+=vec3(1.,.86,.51)*sunlight*(.12+occ*max(0.,dot(normalize(spot),n))*(.71+2.6*ca));
   c=albedo*(ambient+lit+bounce*max(0.,dot(n,normalize(gl)))+(rock?vec3(0.):shine*.92));
   c+=shine*vec3(.072,.051,.029)+bounce*pow(sat(dot(R,normalize(gl))),16.);
   c+=vec3(.026,.222,.303)*pow(fres,3.)*(rock?.26:.7);
   if(kind==10)c+=vec3(.025,.24,.28)*sq(fres);
 }
 vec3 air=fog(c,rd,d,W.y);
 if(farShot>.5)air=mix(air,water(rd),smoothstep(176.,316.,d));
 gl_FragColor=vec4(air,alpha);
}
`
const quad=`varying vec2 uvv;
void main(){uvv=uv;gl_Position=vec4(position.xy,0.,1.);}`
const rays=`
varying vec2 uvv;
uniform mat4 viewProjInv;
vec3 unproject(float z){
 vec4 w=viewProjInv*vec4(uvv*2.-1.,z*2.-1.,1.);
 return w.xyz/w.w;
}`
const shafts=common+rays+shadow+`
uniform sampler2D zTex;
void main(){
 float z=texture2D(zTex,uvv).r;
 vec3 dir=unproject(z)-cameraPosition;
 float len=length(dir);
 vec3 rd=dir/len;
 float jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
 float limit=min(len,mix(65.,185.,farShot)),sum=0., glow=0.;
 float sunAmount=pow(sat(dot(rd,sun)),4.);
 for(int i=0;i<22;i++){
   float dst=(float(i)+jitter)*limit/22.;
   vec3 p=cameraPosition+rd*dst;
   vec2 uv=p.xz-p.y*vec2(.46,-.56);
   float k=texture2D(sea,uv*.013+vec2(time*.006,.004*time)).r;
   float w=texture2D(sea,uv*.038-time*.009).a;
   float scatter=pow(sat(k*.76+w*.52),5.);
   vec3 skyPort=mix(vec3(9.,37.,-29.),vec3(4.,78.,-43.),farShot);
   vec3 link=skyPort-p;
   float beam=link.x/max(link.y,7.);
   vec2 ray=vec2(beam,link.z/max(link.y,7.));
   float high=textureLod(sea,vec2(beam*1.5+time*.009,ray.y*.066-time*.007),2.).r;
   float low=textureLod(sea,vec2(beam*.48+time*.003,ray.y*.106),2.).a;
   float striation=pow(sat(.94*high+.54*low-.22),4.);
   scatter=scatter*.41+striation*(1.04+farShot*.6)*exp(-beam*beam*.72)*smoothstep(-7.,34.,p.y);
   vec3 u=(lightVP*vec4(p,1.)).xyz*.5+.5;
   if(max(abs(u.x-.5),abs(u.y-.5))<.5)
     scatter*=.16+.84*step(u.z-.0001,texture2D(shadowTex,u.xy).r);
   sum+=scatter*exp(-dst*density*1.29);
   vec3 toCore=p-heart;
   glow+=exp(-dst*density*1.42)/(dot(toCore,toCore)+3.);
 }
 vec3 beams=mix(vec3(.08,.47,.61),vec3(.29,.77,.72),farShot)*sum*limit*density/22.*(.41+1.87*sunAmount+farShot*.37);
 beams+=vec3(.018,.82,.86)*glow*limit/22.*(.34+ignition*.91);
 vec3 fromV=normalize(mix(vec3(9.,37.,-29.),vec3(4.,78.,-43.),farShot)-cameraPosition);
 float rot=atan(rd.x-fromV.x,fromV.y-rd.y);
 float h=cloud(vec2(rot*1.11+.004*time,.52+time*.008));
 float thin=texture2D(sea,vec2(rot*4.05-.003*time,time*.013)).a;
 float beamsH=pow(sat(h*.98+thin*.36-.055),5.);
 float k=pow(sat(dot(rd,fromV)),5.)*(1.-exp(-len*density*1.36))*smoothstep(-.03,.14,fromV.y-rd.y);
 beams+=mix(vec3(.048,.29,.35),vec3(.31,.58,.49),farShot)*k*beamsH*(.8+.41*farShot);
 gl_FragColor=vec4(beams,1.);
}`
const blur=`varying vec2 uvv;
uniform sampler2D src, volume;
uniform vec2 px;
uniform float first;
vec3 pointAt(vec2 u){
 vec3 s=texture2D(src,u).rgb;
 if(first>0.){s+=texture2D(volume,u).rgb;s=max(vec3(0.),s-.52)*.91;}
 return min(s,vec3(8.));
}
void main(){
 vec3 col=pointAt(uvv)*4.;
 col+=pointAt(uvv+px)+pointAt(uvv-px);
 col+=pointAt(uvv+vec2(px.x,-px.y))+pointAt(uvv+vec2(-px.x,px.y));
 col+=2.*(pointAt(uvv+vec2(px.x,0.))+pointAt(uvv-vec2(px.x,0.))+pointAt(uvv+vec2(0.,px.y))+pointAt(uvv-vec2(0.,px.y)));
 gl_FragColor=vec4(col/16.,1.);
}`
const finish=`varying vec2 uvv;
uniform sampler2D src,volume,b0,b1,b2,b3,b4,zTex;
float cameraDepth(vec2 uv){return .095/(1.-texture2D(zTex,uv).r*.99981372549);}
float ao(vec2 uv, float z){
 vec2 stepPx=1./vec2(textureSize(zTex,0));
 float oc=0.;
 vec2 axis=vec2(.74,.67);
 for(int i=0;i<6;i++){
   axis=mat2(.60876,.79335,-.79335,.60876)*axis;
   vec2 d=axis*stepPx*(2.15+float(i)*2.21)*clamp(24./z,.45,1.64);
   float q=(z-cameraDepth(uv+d))/z;
   float r=(z-cameraDepth(uv-d))/z;
   oc+=max(0.,(clamp(q*103.,-1.,1.)*(1.-smoothstep(.055,.21,abs(q)))+clamp(r*103.,-1.,1.)*(1.-smoothstep(.055,.21,abs(r))))-.1);
 }
 return 1.-.048*oc;
}
uniform float flash, time, gain;
vec3 film(vec3 a){
 a*=gain;
 return clamp((a*(2.51*a+.03))/(a*(2.43*a+.59)+.14),0.,1.);
}
void main(){
 vec2 uv=uvv;
 vec2 p=uv-.5;
 float r2=dot(p,p);
 vec3 glow=texture2D(b0,uv).rgb*.14+texture2D(b1,uv).rgb*.15+texture2D(b2,uv).rgb*.172+texture2D(b3,uv).rgb*.25+texture2D(b4,uv).rgb*.24;
 vec2 shift=p*r2*.0024;
 vec3 res=vec3(texture2D(src,uv+shift).r,texture2D(src,uv).g,texture2D(src,uv-shift).b);
 float z=cameraDepth(uv);
 res*=ao(uv,z);
 float dof=1.-smoothstep(.55,3.67,z);
 if(dof>0.){
   vec2 ax=vec2(.87,.49);
   vec3 accum=res;float weight=1.;
   for(int i=0;i<16;i++){
     ax=mat2(-.73737,.67549,-.67549,-.73737)*ax;
     vec2 u=uv+ax*(dof*sqrt(float(i)+1.)*2.8)/vec2(textureSize(src,0));
     float w=1.-smoothstep(1.,4.,cameraDepth(u));
     accum+=texture2D(src,u).rgb*w;weight+=w;
   }
   res=accum/weight;
 }
 vec2 delta=1.26/vec2(textureSize(volume,0));
 vec3 mist=texture2D(volume,uv).rgb*.25;
 mist+=.125*(texture2D(volume,uv+delta).rgb+texture2D(volume,uv-delta).rgb);
 mist+=.125*(texture2D(volume,uv+vec2(-delta.x,delta.y)).rgb+texture2D(volume,uv+vec2(delta.x,-delta.y)).rgb);
 mist+=.0625*(texture2D(volume,uv+vec2(delta.x,0.)).rgb+texture2D(volume,uv-vec2(delta.x,0.)).rgb+texture2D(volume,uv+vec2(0.,delta.y)).rgb+texture2D(volume,uv-vec2(0.,delta.y)).rgb);
 res+=mist+glow*.78;
 res*=1.-1.31*r2;
 res=res*vec3(1.06,.94,1.)-vec3(.004,.010,.009);
 res=max(vec3(.0),res)+vec3(.0016,.003,.006)+flash*vec3(.7,1.,.94);
 res=pow(film(res),vec3(.487,.507,.494));
 float grain=fract(52.982*fract(dot(gl_FragCoord.xy+fract(time)*237.51,vec2(.06711056,.00583715))));
 gl_FragColor=vec4(res+.011*(grain-.5),1.);
}`

export function optics(w,h){
 const renderer=new T.WebGLRenderer({powerPreference:'high-performance',antialias:false,alpha:false,preserveDrawingBuffer:false})
 renderer.setSize(w,h);renderer.autoClear=false
 const gl=renderer.getContext()
 renderer.debug.onShaderError=(gl,p,v,f)=>{throw Error(gl.getShaderInfoLog(v)+gl.getShaderInfoLog(f)+gl.getProgramInfoLog(p))}
 const U=value=>({value}), tex=o=>U(o.texture)
 const camera=new T.PerspectiveCamera(57,w/h,.095,510)
 const light=new T.OrthographicCamera(-40,40,40,-40,.1,310)
 const rt=(a,b,depth=false,samples=0)=>{
   const fb=new T.WebGLRenderTarget(a,b,{type:T.HalfFloatType,depthBuffer:depth,samples})
   if(depth)fb.depthTexture=new T.DepthTexture(a,b,T.UnsignedIntType)
   return fb
 }
 const depth=rt(2048,2048,true), raw=rt(w,h,true,4), vol=rt(w/2,h/2), levels=[2,4,8,16,32].map(a=>rt(Math.ceil(w/a),Math.ceil(h/a)))
 const un={time:U(0),farShot:U(0),skyY:U(75),density:U(.034),ignition:U(0),gain:U(1),sun:U(new T.Vector3()),heart:U(new T.Vector3()),sea:U(oceanTexture()),shadowTex:U(depth.depthTexture),lightVP:U(new T.Matrix4()),viewProjInv:U(new T.Matrix4()),flash:U(0)}
 let basic=new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:un,side:T.DoubleSide})
 let trans=new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:un,side:T.DoubleSide,transparent:true,depthWrite:false,forceSinglePass:true})
 let lightBeam=new T.ShaderMaterial({vertexShader,fragmentShader,uniforms:un,side:T.DoubleSide,transparent:true,depthWrite:false,blending:T.AdditiveBlending,forceSinglePass:true})
 let shadowMat=new T.ShaderMaterial({vertexShader,fragmentShader:'void main(){gl_FragColor=vec4(0.);}',uniforms:un,side:T.DoubleSide,colorWrite:false})
 let sky=new T.ShaderMaterial({vertexShader:quad,fragmentShader:common+rays+`void main(){vec3 dir=normalize(unproject(.95)-cameraPosition);gl_FragColor=vec4(water(dir),1.);}`,uniforms:un,depthWrite:false,depthTest:false})
 let scatter=new T.ShaderMaterial({vertexShader:quad,fragmentShader:shafts,uniforms:{...un,zTex:U(raw.depthTexture)}})
 let bloom=new T.ShaderMaterial({vertexShader:quad,fragmentShader:blur,uniforms:{src:U(null),volume:tex(vol),first:U(0),px:U(new T.Vector2())}})
 const mux=new T.ShaderMaterial({vertexShader:quad,fragmentShader:finish,uniforms:{...un,src:tex(raw),volume:tex(vol),zTex:U(raw.depthTexture),...Object.fromEntries(levels.map((v,i)=>['b'+i,tex(v)]))}})
 let screen=new T.Mesh(new T.PlaneGeometry(2,2),sky);screen.frustumCulled=false
 const draw=(dest,mat)=>{
   renderer.setRenderTarget(dest);screen.material=mat;renderer.render(screen,camera)
 }
 const buf=new Uint8Array(w*h*4)
 camera.layers.enable(1)
 function render(scene,t,last,source,heart,density,flash,ignition,gain){
   un.time.value=t;un.farShot.value=last;un.sun.value.copy(source).normalize()
   un.heart.value.copy(heart);un.density.value=density;un.flash.value=flash;un.ignition.value=ignition;un.gain.value=gain
   camera.updateProjectionMatrix();camera.updateMatrixWorld()
   un.viewProjInv.value.multiplyMatrices(camera.matrixWorld,camera.projectionMatrixInverse)
   const size=last?84:t<6?41:34
   Object.assign(light,{left:-size,right:size,top:size,bottom:-size})
   let center=t<6?new T.Vector3(0,7,-6):new T.Vector3(0,9,0)
   light.position.set(69,118.5,-61.5).add(center);light.lookAt(center)
   light.updateProjectionMatrix();light.updateMatrixWorld()
   un.lightVP.value.multiplyMatrices(light.projectionMatrix,light.matrixWorldInverse)
   scene.overrideMaterial=shadowMat
   renderer.setRenderTarget(depth);renderer.clear();renderer.render(scene,light)
   scene.overrideMaterial=null
   renderer.setRenderTarget(raw);renderer.clear();draw(raw,sky)
   renderer.render(scene,camera)
   draw(vol,scatter)
   let input=raw
   for(let i=0;i<levels.length;i++){
     bloom.uniforms.src.value=input.texture;bloom.uniforms.first.value=+(i===0)
     bloom.uniforms.px.value.set(1.1/input.width,1.1/input.height)
     draw(levels[i],bloom);input=levels[i]
   }
   draw(null,mux)
   gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,buf)
   if(gl.isContextLost())throw Error('WebGL context lost')
   return buf
 }
 function dust(count,bounds){
   const g=new T.BufferGeometry()
   let seed=1413;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
   let pos=[],color=[]
   for(let j=0;j<count;j++){
     pos.push((rand()-.5)*bounds,rand()*bounds*.43-6,(rand()-.5)*bounds)
     color.push(rand(),rand(),rand())
   }
   g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('attr',new T.Float32BufferAttribute(color,3))
   let m=new T.ShaderMaterial({uniforms:{...un,width:U(w)},vertexShader:`
    uniform float time,width,density;
    attribute vec3 attr;
    varying vec3 cc;
    void main(){
     vec3 p=position;
     p.y+=time*(.12+attr.x*.24);
     p.x+=sin(time*.73+p.z)*.44;
     p.z+=cos(time*.45+p.x)*.35;
     vec4 v=modelViewMatrix*vec4(p,1.);
     gl_Position=projectionMatrix*v;
     float d=max(.1,-v.z);
     float a=width*.012*(.36+attr.z)/d;
     gl_PointSize=clamp(a,1.,46.);
     cc=mix(vec3(.29,.83,1.),vec3(1.,.68,.23),step(.86,attr.y))*(.17+.86*attr.y)*min(a,1.)*exp(-density*d)*smoothstep(.48,2.,d)*(.8+.2*sin(time*2.+attr.x*80.));
    }`,fragmentShader:`varying vec3 cc;
    void main(){float p=length(gl_PointCoord-.5);gl_FragColor=vec4(cc,(1.-smoothstep(.02,.5,p))*.84);}`,
     transparent:true,depthWrite:false,blending:T.AdditiveBlending})
   let obj=new T.Points(g,m);obj.layers.set(1);obj.renderOrder=5;return obj
 }
 return {camera,basic,trans,lightBeam,render,dust}
}
