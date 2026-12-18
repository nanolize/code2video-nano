// World space is in metres. +Y up, the street recedes along -Z.
export const c=5, sound=343, fps=24, duration=45;
export const lights=[
 {p:[-3.64,7.94,0],on:0,off:32.26},
 {p:[-2.64,3.43,-9.7],on:16.8,off:33.34},
 {p:[2.82,3.50,-6.5],on:17.92,off:32.56}
];
export const drops=[[-3.46,4.65,-2.23],[3.47,5.1,-7.85],[-3.36,4.36,2.7],[3.3,3.8,-.6]];
export const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
// time, eye, view direction (yaw, elevation), vertical field of view
const path=[
 [-3, 2.28,2.42,6.98,-32,21,55],
 [0, 2.20,2.39,6.38,-29,19,56],
 [2.3, 2.04,2.32,5.88,-26,14,59],
 [4.8, 1.51,1.91,5.16,-19,-19,67],
 [5.92,1.13,1.52,4.77,-22,-26,69],
 [8.21, .03,1.13,3.88,-10,-7,62],
 [10, -.94,1.05,3.18,-9,-1,61],
 [12.6,-2.12,1.23,2.36,17,3,56],
 [15.4,-2.45,1.47,1.64,39,4,48],
 [17.7,-2.22,1.53,.83,27,4,54],
 [20,-1.45,1.71,-.16,5,1.5,65],
 [22.5,-.38,2.25,-1.47,1,4,65],
 [25, .64,3.38,-1.91,0,9,67],
 [28,1.32,4.65,-.62,-4,6,62],
 [31,1.23,5.23,2.04,-12,4,57],
 [33.6,.61,4.91,4.71,-17,8,59],
 [35,.18,4.36,5.53,-15,5,60],
 [37.5,-.58,3.11,5.22,-6,-9,59],
 [40,-.93,1.95,3.72,0,-5,48],
 [42,-.59,1.33,2.05,2,-2,40],
 [45,.23,.82,-.81,1,1,28],
 [48,.92,.72,-3.06,0,2,28]
];
export function camera(t){
 let i=1;while(t>path[i+1][0]&&i<path.length-3)i++;
 let [a,b,d,e]=path.slice(i-1,i+3),len=d[0]-b[0],u=(t-b[0])/len;
 let v=b.map((x,j)=>x+(d[j]-x)*u*u*(3-2*u)+len*u*(1-u)*((1-u)*(d[j]-a[j])/(d[0]-a[0])-u*(e[j]-x)/(e[0]-b[0])));
 return {eye:v.slice(1,4), yaw:v[4], tilt:v[5],fov:v[6]};
}
export function arrival(p,start,speed=c,via=[]){
 let a=p,l=0;for(let b of via){l+=dist(a,b);a=b}
 let t=start;for(let k=0;k<18;k++)t=start+(l+dist(a,camera(t).eye))/speed;
 return t;
}
export function dripping(i,n){return n*[1.69,2.27,2.74,1.96][i]+[.78,.13,.31,1.35][i]+.17*Math.sin(n*3.31+i)}
if(typeof window==='undefined'&&process.argv[1]?.endsWith('/timing.mjs')){
 let hits=[];drops.forEach((p,i)=>{for(let n=-1;n<31;n++){let t=dripping(i,n);if(t>=duration)continue;hits.push({p,t:arrival([p[0],.13,p[2]],t,sound),visual:arrival([p[0],.13,p[2]],t),i})}});
 let cues=lights.map(({p,on,off})=>({p,on:arrival(p,on),off:arrival(p,off),click:arrival(p,on,sound),stop:arrival(p,off,sound),front:[0,-3,-8,-14,-21,-29,-34].map(z=>[on,off].map(t=>arrival(p,t,c,[[0,0,z]])))}));
 console.log(JSON.stringify({fps,cues,hits,duration}));
}
