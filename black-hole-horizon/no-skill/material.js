import * as T from './three.module.min.js';

export function clouds(r,map,shader,rng){
  let sc=new T.Scene();
  const cube=new T.WebGLCubeRenderTarget(2560,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,depthBuffer:false});
  const lens=new T.CubeCamera(.1,20,cube);
  const sky=new T.Mesh(new T.BoxGeometry(10,10,10),new T.ShaderMaterial({
    uniforms:{nebula:{value:map}},side:T.BackSide,depthTest:false,depthWrite:false,
    vertexShader:`varying vec3 sphere;void main(){sphere=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
    fragmentShader:shader
  }));
  sc.add(sky);
  const N=520000, field=new T.BufferGeometry(),points=new Float32Array(3*N),values=new Float32Array(4*N);
  const n=new T.Vector3(.22,.97,-.105).normalize();
  const u=new T.Vector3(1,0,0).cross(n).normalize(),v=new T.Vector3().crossVectors(n,u);
  let b=new T.Vector3();
  for(let i=0;i<N;i++){
    const a=rng()*Math.PI*2;
    const h=i<N*.51?rng()*2-1:(rng()+rng()+rng()-1.5)*(.075+.24*rng());
    const l=Math.sqrt(1-h*h);
    b.copy(n).multiplyScalar(h).addScaledVector(u,Math.cos(a)*l).addScaledVector(v,Math.sin(a)*l);
    b.toArray(points,3*i);
    let br=rng(),m=Math.min(19,.018/Math.pow(.0003+br,1.06));
    let hue=rng();
    values.set([m*(hue<.23?1.13:hue<.57?.61:.92),m*(hue<.23?.70:.83),m*(hue<.23?.38:hue<.57?1.27:1.),3+Math.min(16,m*1.3)],4*i);
  }
  field.setAttribute('position',new T.BufferAttribute(points,3));
  field.setAttribute('magnitude',new T.BufferAttribute(values,4));
  let specks=new T.Points(field,new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,blending:T.AdditiveBlending,
    vertexShader:`attribute vec4 magnitude;varying vec4 lum;
    void main(){
      vec4 v=viewMatrix*vec4(position,1.);
      gl_Position=projectionMatrix*v;
      gl_PointSize=magnitude.w/max(.6,-v.z);
      lum=vec4(magnitude.rgb,gl_PointSize);
    }`,
    fragmentShader:`varying vec4 lum; void main(){
      vec2 q=(gl_PointCoord-.5)*lum.w;
      float s=dot(q,q);
      gl_FragColor=vec4(lum.rgb*(exp(-s*2.25)+.044*exp(-s*.18)+.0035*exp(-s*.035)),1.);
    }`
  }));
  sc.add(specks); lens.update(r,sc);
  for(let o of [specks,sky]){o.geometry.dispose();o.material.dispose();}
  return cube.texture;
}

// Infalling fragments. Integrating angular speed for r^(3/2)=r0^(3/2)-k*t
// allows every position and its motion-blur sample to be evaluated analytically.
const orbits=`
uniform float clock;
uniform vec3 eye;
attribute vec4 start,dynamics;
vec3 orbit(float t){
  float rr=pow(start.y,1.5);
  float rad=max(.3,rr-dynamics.x*(t-start.x));
  float a=start.z+dynamics.y/dynamics.x*log(rr/rad);
  float r=pow(rad,.6666667);
  float lat=start.w*cos((a-start.z)*.74)+dynamics.w*sin((a-start.z)*.74);
  return vec3(sin(a),lat,cos(a))*r;
}
float vis(vec3 p){
   float r=length(p.xz);
   float side=dot(p.xz,normalize(eye.xz));
   float v=smoothstep(.22,.82,side)*smoothstep(.86,1.10,r)*(1.-smoothstep(4.1,5.3,r));
   float near=distance(p,eye);
   v*=smoothstep(.36,.84,near)*(1.-smoothstep(3.6,6.1,near));
   v*=.16+.84*smoothstep(-.09,.15,p.y*clamp(eye.y*6.,-1.,1.));
   return v*smoothstep(4.55,6.25,clock)*(1.-smoothstep(11.95,13.42,clock));
}`;
const basalt=`
  varying vec3 nWorld,vPosition,vLocal,c;
  varying float opacity;
  uniform highp sampler3D volume;
  uniform vec3 eye;
  float stone(vec3 x){return texture(volume,x/96.).b;}
  void main(){
    vec3 p=vLocal*2.35;
    float f=stone(p)*.46+stone(p*3.)*.31+stone(p*7.)*.16+stone(p*16.)*.07;
    vec3 N=normalize(cross(dFdx(vPosition),dFdy(vPosition)));
    N=normalize(mix(N,nWorld,.35)+(texture(volume,p*3./96.).rgb-.5)*.85);
    vec3 V=normalize(eye-vPosition);
    float d=length(vPosition.xz);
    vec3 key=normalize(-vPosition*vec3(1.,0.,1.)+vec3(0.,-.55,0.));
    float hot=max(dot(key,N)+.15,0.);
    float bounce=max(-sign(vPosition.y)*N.y,0.);
    float spec=pow(max(dot(normalize(key+V),N),0.),13.);
    float rim=pow(1.-abs(dot(N,V)),3.);
    float lava=1.-smoothstep(.01,.12,abs(f-.47)*3.3);
    vec3 base=vec3(.003,.004,.006)*f+vec3(.008,.012,.02)*max(N.y,0.);
    vec3 tint=vec3(1.,.425,.12);
    float intensity=3.1/(d*d);
    base+=tint*intensity*(hot*.74*(.04+f)+bounce*.12+spec*.65+rim*(.12+1.1*hot));
    base+=vec3(1.,.19,.018)*lava*(.053+c.x*.56)*intensity;
    base+=vec3(1.,.54,.12)*rim*rim*hot*.91;
    gl_FragColor=vec4(base,opacity);
  }`;
function clusterData(n,rng,track,stones){
  const init=new Float32Array(4*n),dyn=new Float32Array(4*n);
  const TAU=Math.PI*2, gaussian=()=>rng()+rng()+rng()-1.5;
  // Dust torn off three larger families of rubble at the crossing.
  const groups=[[6.65,2.94,.27,.12],[7.55,2.8,.53,.075],
    [8.45,2.72,.25,.215],[9.66,2.1,.49,.23],[10.67,2.41,.18,.32],[11.49,2.03,.42,.212]];
  for(let i=0;i<n;i++){
    let t=5.+rng()*7.6,r=1.28+3.3*rng(),a=rng()*TAU,y=(rng()-.44)*.39;
    let k=.46+rng()*.71,omega=2.08+rng()*.87;
    let rr=stones?.002+rng()**5*.021:.00029+.00149*rng()**3;
    if(i<n*.37){
      const j=i%groups.length,[ct,cr,ca,cy]=groups[j];
      t=ct;r=cr+gaussian()*.40;a=track(t)[3]*TAU/360+ca+gaussian()*.31;y=cy+gaussian()*.112;
      k=.86+gaussian()*.17;omega=2.50+gaussian()*.25;
      if(stones && i<groups.length){
        r=cr;a=track(t)[3]*TAU/360+ca;y=cy;rr=.037+rng()*.039;
      }else rr*=.68;
    }
    init.set([t,r,a,y],4*i);
    dyn.set([k,omega,rr,gaussian()*.21],4*i);
  }
  return {init,dyn};
}
function addData(geo,data){
  geo.setAttribute('start',new T.InstancedBufferAttribute(data.init,4));
  geo.setAttribute('dynamics',new T.InstancedBufferAttribute(data.dyn,4));
  geo.instanceCount=data.init.length/4;
}
export function stones(scene,rng,params,track,move){
  const rock=new T.InstancedBufferGeometry().copy(new T.IcosahedronGeometry(1,3));
  addData(rock,clusterData(1450,rng,track,true));
  const rockShader=new T.ShaderMaterial({uniforms:params,transparent:true,depthWrite:true,
    vertexShader:orbits+`
    varying vec3 nWorld,vPosition,vLocal,c;
    varying float opacity;
    mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
    void main(){
      vec3 p=orbit(clock);float w=vis(p);
      if(w<=.001){gl_Position=vec4(2.,2.,2.,1.);return;}
      c=fract(start.xyz*vec3(41.,123.,98.));
      vLocal=position+c*11.;
      vec3 local=position*(.64+.66*c);
      float m=sin(7.*local.x+20.*c.y)*cos(local.y*4.+c.x*18.)*.24+sin(dot(local,vec3(3.,2.,7.))*2.+c.z*3.)*.085;
      local*=1.+m;
      local.xy=rot(clock*(.3+c.z*2.6)+c.x*18.)*local.xy;
      local.yz=rot(clock*(.86+c.y)+c.z*30.)*local.yz;
      nWorld=normalize(local);
      vPosition=p+local*dynamics.z;
      gl_Position=projectionMatrix*viewMatrix*vec4(vPosition,1.);
      opacity=w;
    }`,fragmentShader:basalt});
  let rubble=new T.Mesh(rock,rockShader);rubble.frustumCulled=false;
  scene.add(rubble);
  const dust=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(2,2));
  addData(dust,clusterData(13200,rng,track,false));
  const lastCam=new T.PerspectiveCamera(45,16/9,.018,180);
  const prior={value:new T.Matrix4()};
  const glitter=new T.Mesh(dust,new T.ShaderMaterial({uniforms:{...params,prior},
    blending:T.AdditiveBlending,transparent:true,depthWrite:false,depthTest:true,
    vertexShader:orbits+`
      uniform vec2 pixel;
      uniform mat4 prior;
      varying vec3 heat;
      varying vec2 q;
      void main(){
         vec3 p=orbit(clock);
         float f=vis(p);
         vec4 u=projectionMatrix*viewMatrix*vec4(p,1.);
         if(f<.001 || u.w<.18){gl_Position=vec4(2.,2.,2.,1.);return;}
         vec4 other=prior*vec4(orbit(clock-.006),1.);
         vec2 disp=(u.xy/u.w-other.xy/other.w)/pixel*.5;
         float len=length(disp);
         vec2 dir=normalize(disp+.0001);
         float size=max(.72,dynamics.z*1210./u.w);
         vec2 base=u.xy/u.w;
         float trail=min(72.,len)*.68;
         vec2 off=dir*(position.x*(trail+size)-trail*.47)+vec2(-dir.y,dir.x)*position.y*size*1.75;
         gl_Position=vec4((base+off*pixel*2.)*u.w,u.zw);
         float temp=fract(start.z*725.);
         heat=mix(vec3(1.,.14,.014),vec3(1.,.64,.29),temp)*f*(.06+temp*temp*1.92)*size/(size+.085*trail);
         q=position.xy;
      }`,
    fragmentShader:`
      varying vec3 heat;varying vec2 q;
      void main(){float a=exp(-dot(q*q,vec2(3.85,5.6)));gl_FragColor=vec4(heat*a,1.);}
    `}));
  glitter.renderOrder=1;glitter.frustumCulled=false;scene.add(glitter);
  return (t,cam)=>{
    rubble.visible=glitter.visible=t>4.55 && t<13.42;
    move(lastCam,t-.006);prior.value.multiplyMatrices(lastCam.projectionMatrix,lastCam.matrixWorldInverse);
  };
}
