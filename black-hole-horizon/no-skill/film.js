import * as T from './three.module.min.js';
import {clouds,stones} from './material.js';
import {lens,quad,target,blit} from './optics.js';

let seed=6767532;
function random(){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  return seed/4294967296;
}
function noiseTexture(volume){
  const n=volume?96:1024, data=new Uint8Array(n*n*(volume?n:1)*4);
  for(let i=0;i<data.length;i++) data[i]=random()*256;
  const tex=volume?new T.Data3DTexture(data,n,n,n):new T.DataTexture(data,32,n);
  tex.wrapS=tex.wrapT=tex.wrapR=T.RepeatWrapping;
  tex.magFilter=T.LinearFilter;
  tex.minFilter=volume?T.LinearFilter:T.LinearMipmapLinearFilter;
  tex.generateMipmaps=!volume;tex.needsUpdate=true;return tex;
}
const rad=Math.PI/180;
// Time, orbit radius, latitude, longitude, bank, horizontal and vertical aim, vertical field of view
const rail=[
 [0, 10.8,  10, -7,-17, -.40, .07, 35],
 [2.2,9.65, 10.7, 0,-15, -.35, .04, 34],
 [4.6,7.65, 9.8, 16,-11, -.06, 0, 33],
 [6, 5.55, 7, 39,-7, .46,-.045, 37],
 [7.4,4.15,5.2, 86, 5, 1.18,-.09, 43],
 [8.8,3.50,12,153, 16,1.37,-.18, 48],
 [10.1,3.13,21,224, 22,1.14,-.22, 52],
 [11.2,3.24,13,281, 8, .76,-.10, 50],
 [12.15,4.0, 0,319,-13,.36,.0,45],
 [13.3,4.73,-8.2,346,-21,.0,.01,39],
 [14.6,5.43,-10.8,363,-16,-.15,.05,38],
 [16.4,5.77,-8.0,383,-7,-.05,.0,40],
 [18, 6.13,-6.1,396, 1.3, .0,0,39],
 [21, 8.25,-3.5,411, 0, .0,0,35],
 [23.14,9.15,-2.8,414,0,0,0,34],
 [24,9.15,-2.8,414,0,0,0,34]
];
function track(t){
  let i=0;while(i+2<rail.length && rail[i+1][0]<t)i++;
  let slope=(i,k)=>(rail[i+1][k]-rail[i][k])/(rail[i+1][0]-rail[i][0]);
  function vel(i,k){
    if(i==0)return slope(i,k)*.67;
    if(i>=rail.length-1)return 0;
    let a=slope(i-1,k),b=slope(i,k);
    return a*b<=0?0:2*a*b/(a+b);
  }
  let l=rail[i],r=rail[i+1],h=r[0]-l[0],u=(t-l[0])/h;
  return l.map((v,k)=>v+(r[k]-v)*u*u*(3-2*u)+h*u*(1-u)*((1-u)*vel(i,k)-u*vel(i+1,k)));
}
function move(cam,t){
  const [_,d,lat,lon,roll,x,y,fov]=track(Math.max(0,t));
  const c=Math.cos(lon*rad),s=Math.sin(lon*rad),j=Math.cos(lat*rad);
  cam.position.set(d*j*s,d*Math.sin(lat*rad),d*j*c);
  cam.lookAt(c*x,y,-s*x);
  cam.rotateZ(roll*rad);cam.fov=fov;
  cam.updateProjectionMatrix();cam.updateMatrixWorld();
}

export async function shoot({size:w,height:h,frames,preview}){
  const [light,sky]=await Promise.all(['light','sky'].map(n=>fetch(n+'.glsl').then(r=>r.text())));
  const r=new T.WebGLRenderer({antialias:false,alpha:false,powerPreference:'high-performance'});
  r.setSize(w,h);r.autoClear=false;
  const gl=r.getContext();
  r.debug.onShaderError=(_,prog,vert,frag)=>{throw Error(gl.getProgramInfoLog(prog)+'\n'+gl.getShaderInfoLog(vert)+'\n'+gl.getShaderInfoLog(frag));};
  const cam=new T.PerspectiveCamera(40,w/h,.018,180);
  const map=noiseTexture(true),grain=noiseTexture(false);
  const stars=clouds(r,map,sky,random);
  const scene=new T.Scene();
  const params={gas:{value:grain},volume:{value:map},universe:{value:stars},
     spinRate:{value:0},clock:{value:0},eye:{value:cam.position},rotationCam:{value:cam.matrixWorld},
     frustum:{value:new T.Vector2()},pixel:{value:new T.Vector2(1/w,1/h)},jitter:{value:new T.Vector2()}};
  const universe=quad(light,params);
  const rockUpdate=stones(scene,random,params,track,move);
  const negative=target(w,h,true);
  const develop=lens(r,w,h,negative);
  const buffer=new Uint8Array(w*h*4);
  let posted=Promise.resolve();
  for(let f of frames){
    let t=f/60;
    // Ease into an optical hold on the final beat.
    let end=Math.min(1,Math.max(0,(t-22.7)/.95));
    if(t>22.7)t=22.7+.95*(end-end**3+.5*end**4);
    params.spinRate.value=(track(t+.005)[3]-track(t-.005)[3])*rad*100;
    move(cam,t);params.clock.value=t;
    const k=Math.tan(cam.fov*rad*.5);
    params.frustum.value.set(k*w/h,k);
    rockUpdate(t,cam);
    r.setRenderTarget(negative);r.clear();
    blit(r,universe,negative);
    r.render(scene,cam);
    const output=develop(t);
    if(gl.isContextLost())throw Error('context lost');
    r.readRenderTargetPixels(output,0,0,w,h,buffer);
    await posted;
    posted=fetch('/take/'+f,{method:'POST',body:buffer}).then(res=>{if(!res.ok) throw Error('frame transfer failed')});
  }
  await posted;
}
