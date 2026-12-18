import * as T from './three.module.js'
// All radiance and scatter passes operate in linear half-float buffers.
export function optics(r,w,h,msaa){
 const rt=(width,height)=>new T.WebGLRenderTarget(width,height,{type:T.HalfFloatType,depthBuffer:false})
 const base=rt(w,h)
 base.depthBuffer=true
 base.samples=msaa
 const quad=new T.Mesh(new T.PlaneGeometry(2,2)), lens=new T.OrthographicCamera(-1,1,1,-1,0,2)
 quad.frustumCulled=false
 function pass(body,uni){
    let uniforms={}
    for(let key in uni)uniforms[key]={value:uni[key]}
    return new T.ShaderMaterial({uniforms,vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 v;uniform sampler2D src; uniform vec2 dx;\n'+body,depthTest:false,depthWrite:false})
 }
 function draw(material,buffer){
    quad.material=material;r.setRenderTarget(buffer);r.render(quad,lens)
 }
 let buffers=[]
 for(let i=0;i<6;i++)buffers.push([rt(w>>(i+1),h>>(i+1)),rt(w>>(i+1),h>>(i+1))])
 let down=pass(`uniform float knee;
 void main(){
   vec2 p=dx*.58;
   vec3 c=texture2D(src,v+p).rgb+texture2D(src,v-p).rgb+texture2D(src,v+p*vec2(-1,1)).rgb+texture2D(src,v-p*vec2(-1,1)).rgb;
   c*=.25;
   float m=max(c.x,max(c.y,c.z));
   gl_FragColor=vec4(min(c,vec3(26.))*smoothstep(0.,knee+.0001,m),1.);
 }`,{dx:null,src:null,knee:0})
 let blur=pass(`void main(){
   vec3 c=.227027*texture2D(src,v).rgb;
   c+=.316216*(texture2D(src,v+dx*1.384615).rgb+texture2D(src,v-dx*1.384615).rgb);
   c+=.07027*(texture2D(src,v+dx*3.230769).rgb+texture2D(src,v-dx*3.230769).rgb);
   gl_FragColor=vec4(c,1.);
 }`,{dx:null,src:null})
 let streak=rt(w>>2,h>>2), streak2=rt(w>>2,h>>2)
 let flare=pass(`
 uniform float k;
 void main(){
    vec3 a=vec3(0);
    for(int i=-6;i<=6;i++){
      vec3 q=texture2D(src,v+dx*float(i)).rgb;
      a+=max(vec3(0),q-vec3(k))*(7.-abs(float(i)))/49.;
    }
    gl_FragColor=vec4(a,1.);
 }`,{dx:null,k:0,src:null})
 // Integrate the shutter in scene-linear light before lens effects or tone mapping.
 const shutter=rt(w,h)
 const accumulate=pass(`uniform float weight;
 void main(){gl_FragColor=vec4(texture2D(src,v).rgb*weight,1.);}`,{dx:null,src:base.texture,weight:1})
 accumulate.blending=T.AdditiveBlending;accumulate.transparent=true
 let uni={src:shutter.texture,dx:new T.Vector2(1/w,1/h),line:streak2.texture,time:0,expGain:1}
 buffers.forEach(([b],i)=>uni['b'+i]=b.texture)
 let finish=pass(`
 uniform sampler2D b0,b1,b2,b3,b4,b5,line;
 uniform float time, expGain;
 float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
 void main(){
   vec2 d=v-.5;
   float rad=dot(d,d);
   vec2 shift=d*rad*.0022;
   vec3 raw=vec3(texture2D(src,v+shift).r,texture2D(src,v).g,texture2D(src,v-shift).b);
   vec3 haze=texture2D(b0,v).rgb*.091+texture2D(b1,v).rgb*.115+texture2D(b2,v).rgb*.12+texture2D(b3,v).rgb*.16+texture2D(b4,v).rgb*.148+texture2D(b5,v).rgb*.139;
   vec3 ghost=texture2D(b3,.5-d*.79).bgr*.017*smoothstep(.08,.4,rad);
   vec3 c=(raw+haze*(.354+.313*smoothstep(.02,.94,max(raw.r,max(raw.g,raw.b))))+texture2D(line,v).rgb*.23+ghost)*expGain*(1.02-.89*rad);
   c=max(vec3(0.),c-.0028);
   c=(c*(1.68*c+.20))/(c*(1.68*c+.77)+.21);
   c=pow(c,vec3(.53));
   c+=vec3(.005,.009,.017)*(1.-c);
   c+=(hash(gl_FragCoord.xy+fract(time*.73)*100.)-.5)*.015;
   gl_FragColor=vec4(c,1.);
 }`,uni)
 const step=(material,b,target,x=0,y=0)=>{
    material.uniforms.src.value=b.texture
    material.uniforms.dx.value=new T.Vector2(x/b.width,y/b.height)
    draw(material,target)
 }
 return (scene,cam,time,exposure,index,count)=>{
   r.setRenderTarget(base);r.render(scene,cam)
   accumulate.uniforms.weight.value=1/count
   r.autoClear=index===0
   draw(accumulate,shutter)
   r.autoClear=true
   if(index!==count-1)return
   let source=shutter
   for(let i=0;i<buffers.length;i++){
     const [b,tmp]=buffers[i]
     down.uniforms.knee.value=i===0?1.55:0
     step(down,source,b,1,1)
     step(blur,b,tmp,1,0);step(blur,tmp,b,0,1)
     source=b
   }
   flare.uniforms.k.value=1.48;step(flare,buffers[0][0],streak,2)
   flare.uniforms.k.value=0;step(flare,streak,streak2,10)
   finish.uniforms.expGain.value=exposure;finish.uniforms.time.value=time
   draw(finish,null)
 }
}
