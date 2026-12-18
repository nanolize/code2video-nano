import {passage} from './passage.js'
import {orbits} from './orbits.js'
import * as T from './three.module.js'
import {optics} from './optics.js'
import {U,heavens,V,PI} from './star.js'
import {vec,Qx,Qz,Qy,sails} from './alloy.js'
import {prominences} from './flux.js'
const smooth=(a,b,x)=>{let z=Math.max(0,Math.min(1,(x-a)/(b-a)));return z*z*(3-2*z)}
export function init(w,msaa){
 const h=w*9/16
 const r=new T.WebGLRenderer({antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:false})
 r.setSize(w,h);document.body.appendChild(r.domElement)
 const scene=new T.Scene(), camera=new T.PerspectiveCamera(62,16/9,.075,4100)
 const gl=r.getContext();
 U.cam=camera
 const sky=heavens(scene), draw=optics(r,w,h,msaa)
 const wing=sails(scene)
 prominences(scene); const rings=orbits(scene), tunnel=passage(scene)
 function frame(time){
   const count=3
   for(let index=0;index<count;index++){
     // Three temporal samples, 155 degree shutter, a sub-pixel shift at each exposure.
     let t=time+(index+.5)/count*.43/60
     camera.setViewOffset(w,h,[.22,-.28,.06][index],[.18,.075,-.255][index],w,h)
     expose(t,index,count)
   }
 }
 function expose(t,index,count){
   U.clock.value=t
   let roll=.135*Math.cos(t*1.63)-.16*Math.sin(t*1.13)
   let a=0, phi=.942-t*.162, D=115.4+.87*Math.sin(2.73*t), down=.456+.105*Math.sin(t*2.)
   let fov=64
   let slide=1.86*Math.sin(phi*13)+1.58*Math.sin(t*2.03)
   let turn=.116*Math.sin(t*1.81)
   if(t>4.4){
      const lift=smooth(4.4,8.81,t),late=smooth(6.91,12.73,t)
      D+=174*lift+105*late
      phi+=.165*smooth(4.4,6,t)+.28*smooth(6,12,t)
      a=-.46*lift+.98*late
      down=down*(1-lift)+1.51*lift+.32*smooth(4.4,6.5,t)*(1-smooth(6.5,8.95,t))
      fov-=15*late
      roll=roll*(1-lift)+.24*lift-.65*late
      turn=turn*(1-lift)-.251*smooth(5.4,7,t)*(1-smooth(7,9.4,t))
      slide*=1-lift
   }
   if(t>=12){
     a=.32+(t-18)*.128;phi=-.33-.11*Math.sin((t-18)*.41)
     D=210+520*(1.-Math.exp(-.53*(t-18)));down=PI*.5;fov=43
     slide=0;turn=0;roll=-.33+.16*Math.sin((t-18)*.45)
     if(t<18)D=287
   }
   const q=Qz(-a).multiply(Qx(phi))
   camera.position.set(slide,D,0).applyQuaternion(q)
   camera.quaternion.copy(q).multiply(Qx(-down)).multiply(Qy(turn)).multiply(Qz(roll))
   camera.fov=fov;camera.near=D>260?.8:.064
   camera.updateProjectionMatrix()
   U.farMix.value=smooth(150,600,D)
   U.transit.value=t>=12&&t<18?1:0;wing.visible=!U.transit.value;wing.rotation.x=.009*t;rings(t,wing.visible);tunnel(camera,t);sky()
   draw(scene,camera,t,.79-.17*U.transit.value-.048*U.farMix.value,index,count)
   if(gl.isContextLost())throw Error('Lost GPU')
 }
 return {still(s){frame(s);return r.domElement.toDataURL()},async render(i,n){
    let last=Promise.resolve()
    for(;i<n;i++){
       frame(i/60)
       const bytes=new Uint8Array(w*h*4)
       gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,bytes)
       await last
       last=fetch('/pixels',{method:'POST',body:bytes}).then(res=>{if(!res.ok)throw Error('Frame transfer failed')})
    }
    await last
 }}
}
