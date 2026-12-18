// Geometric tests independent of raster coverage or any particular frame sequence.
import assert from 'node:assert/strict'
import {c,sound,lights,fps,duration,dist,camera,arrival} from './timing.mjs'
const sub=(a,b)=>a.map((x,k)=>x-b[k])
const dot=(a,b)=>a.reduce((n,x,k)=>n+x*b[k],0)
const mix=(a,b,k)=>a.map((x,j)=>x+(b[j]-x)*k)
const mirror=(p,j,h)=>p.map((v,k)=>k===j?2*h-v:v)
let err=0,checks=0
function close(x,y){
 let delta=Math.abs(x-y)
 assert(delta<1e-6,'path mismatch '+delta)
 err=Math.max(err,delta);checks++
}
assert.equal(c,5);assert.equal(sound,343)
const metrics=[]
for(let [i,l] of lights.entries()){
 let p=l.p
 for(let event of ['on','off']){
  const start=l[event],t=arrival(p,start),audio=arrival(p,start,sound),eye=camera(t).eye
  close(dist(eye,p),c*(t-start))
  close(dist(camera(audio).eye,p),sound*(audio-start))
  assert(audio<t)
  for(let j=0;j<11;j++){
   let point=mix(eye,p,j/10)
   close(dist(eye,point)+dist(p,point),c*(t-start))
  }
  metrics.push({source:i,event,start,audible:audio.toFixed(5),visible:t.toFixed(5),firstFrame:Math.ceil(t*fps)})
 }
 for(let f=0;f<fps*duration;f++){
  const t=f/fps,o=camera(t).eye,q=sub(p,o),D=dist(o,p)
  for(let trigger of [l.on,l.off]){
   let s=c*(t-trigger)
   if(s<=D)continue
   for(let v of [[.4,.2,-1],[-1,.7,0],[0,-.25,-1]]){
    let dir=v.map(x=>x/Math.sqrt(dot(v,v)))
    let r=(s*s-D*D)/(2*(s-dot(dir,q)))
    let hit=o.map((x,j)=>x+dir[j]*r)
    close(dist(o,hit)+dist(p,hit),s)
   }
  }
  for(let [j,h,point] of [[1,0,[1,2,-7]],[0,5.5465,[-4,2,-10]]]){
   let virt=mirror(o,j,h)
   for(let surface of [p,point]){
    let bounce=mix(virt,surface,(h-virt[j])/(surface[j]-virt[j]))
    close(dist(p,surface)+dist(surface,bounce)+dist(o,bounce),
          dist(p,surface)+dist(surface,virt))
    assert(dist(surface,virt)>=dist(surface,o))
   }
  }
 }
}
let [,lantern,neon]=lights
assert(c*(neon.on-lantern.on)<dist(lantern.p,neon.p),'second front cannot catch first')
console.table(metrics)
console.log(checks,'geometric checks. Max residual in metres',err)
