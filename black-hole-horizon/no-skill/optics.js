import * as T from './three.module.min.js';
const plane=new T.PlaneGeometry(2,2), cam=new T.OrthographicCamera();
export function target(w,h,z=false,byte=false){
  return new T.WebGLRenderTarget(Math.round(w),Math.round(h),{type:byte?T.UnsignedByteType:T.HalfFloatType,depthBuffer:z});
}
export function quad(fragmentShader,uniforms){
  const m=new T.Mesh(plane,new T.ShaderMaterial({
    uniforms,fragmentShader,
    vertexShader:`varying vec2 uvFilm;void main(){uvFilm=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    depthTest:false,depthWrite:false
  }));
  m.frustumCulled=false; return m;
}
export function blit(r,mesh,dest){r.setRenderTarget(dest);r.render(mesh,cam);}

const down=`
varying vec2 uvFilm;
uniform sampler2D source;
uniform vec2 texel;
vec3 tap(vec2 d){return texture2D(source,uvFilm+texel*d).rgb;}
void main(){
  vec3 lo=tap(vec2(0.))*4.;
  lo+=tap(vec2(1.25,1.25))+tap(vec2(-1.25,-1.25))+tap(vec2(-1.25,1.25))+tap(vec2(1.25,-1.25));
  lo+=2.*(tap(vec2(1.45,0.))+tap(vec2(-1.45,0.))+tap(vec2(0.,1.45))+tap(vec2(0.,-1.45)));
  gl_FragColor=vec4(lo/16.,1.);
}`;
const mixFilm=`
varying vec2 uvFilm;
uniform sampler2D image,b1,b2,b3,b4,b5,b6,b7;
uniform float time;
vec3 film(vec3 c){
 return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
}
vec3 bloom(vec2 uv){
   vec3 a=texture2D(b1,uv).rgb,b=texture2D(b2,uv).rgb;
   vec3 c=texture2D(b3,uv).rgb,d=texture2D(b4,uv).rgb;
   vec3 e=texture2D(b5,uv).rgb,f=texture2D(b6,uv).rgb;
   vec3 g=texture2D(b7,uv).rgb;
   return .06*a+.08*b+.10*c+.097*d+.087*e+.071*f+.048*g;
}
float rand(vec2 co){return fract(52.982*fract(dot(co+time*49.,vec2(.06711056,.00583715))));}
void main(){
   vec2 uv=uvFilm;
   vec2 p=uv*2.-1.;
   float v=dot(p,p);
   vec3 hdr=texture2D(image,uv).rgb;
   vec3 halos=bloom(uv);
   vec3 glare=vec3(0.);
   for(int i=0;i<10;++i){
      float x=exp2(float(i)*.55)*.006;
      glare+=(texture2D(b4,uv+vec2(x,0.)).rgb+texture2D(b4,uv-vec2(x,0.)).rgb)*(.0024-.00018*float(i));
   }
   vec3 c=(hdr+.29*halos+.65*glare)*(.88-.148*v);
   vec3 outc=pow(film(c),vec3(.49));
   outc+=.009*(rand(gl_FragCoord.xy)-.5);
   gl_FragColor=vec4(outc,1.);
}`;
export function lens(r,w,h,negative){
   let todo=[],src=negative,uniforms={image:{value:negative.texture},time:{value:0}};
   for(let n=1;n<=7;n++){
     let small=target(w/2**n,h/2**n);
     let process=quad(down,{source:{value:src.texture},texel:{value:new T.Vector2(1/src.width,1/src.height)}});
     todo.push([process,small]);uniforms['b'+n]={value:small.texture};src=small;
   }
   let fin=quad(mixFilm,uniforms),out=target(w,h,false,true);
   return t=>{uniforms.time.value=t;for(let pass of todo)blit(r,...pass);blit(r,fin,out);return out;};
}
