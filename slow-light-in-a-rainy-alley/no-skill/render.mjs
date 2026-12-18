import {createRequire} from 'node:module'
import {createServer} from 'node:http'
import {createReadStream,existsSync,writeFileSync} from 'node:fs'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {fps,duration} from './timing.mjs'
const {chromium}=createRequire(import.meta.url)('playwright')
let [mode='test',tex='640',...list]=process.argv.slice(2),width=+tex,height=width*9/16
const full=mode==='render'
const times=full?Array.from({length:duration*fps},(_,i)=>i/fps):list.map(Number)
let ready=new Map()
const server=createServer((req,res)=>{
 let p=req.url.split('?')[0]
 if(p.startsWith('/pixels/')){
 let chunks=[];req.on('data',s=>chunks.push(s));req.on('end',()=>{ready.set(+p.slice(8),Buffer.concat(chunks));res.end('ok')});return
 }
 if(p==='/')p='/index.html'
 let file=p.startsWith('/three.')?process.env.THREE_DIR+'/build'+p:'.'+p
 if(!existsSync(file)||p.includes('..')){res.writeHead(404);res.end();return}
 res.setHeader('Content-Type',p.endsWith('.js')||p.endsWith('.mjs')?'text/javascript':p.endsWith('html')?'text/html':'application/octet-stream')
 createReadStream(file).pipe(res)
})
server.listen(0,'127.0.0.1');await once(server,'listening')
let base='http://127.0.0.1:'+server.address().port+'/?driver&w='+width+'&h='+height,begin=Date.now(),log=(...args)=>console.log(((Date.now()-begin)/1000).toFixed(1),...args)
let nw=Math.min(times.length,+(process.env.WORKERS||(full?4:2)))
const flags=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-watchdog','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']
let opts=['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',width+'x'+height,'-r','24','-i','pipe:0']
let encoder=full&&spawn('ffmpeg',[...opts,'-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-profile:v','high','-crf','16','-preset','medium','-threads','7','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','work/picture.mp4'],{stdio:['pipe','inherit','inherit']})
let next=0,queued=0,writing=false,total=0,failed=false;
async function drain(){
 if(writing||!full)return
 writing=true
 while(ready.has(next)){
 let data=ready.get(next);ready.delete(next);next++
 if(!encoder.stdin.write(data))await once(encoder.stdin,'drain')
 if(next%24===0)log('encoded',next)
 }
 writing=false
}
async function run(worker){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_EXEC,args:flags,headless:true})
 try{
 const page=await browser.newPage()
 page.on('console',msg=>{if(!worker||msg.type()==='error')log(msg.text());if(msg.type()==='error')failed=true})
 page.on('pageerror',e=>{console.error(e);failed=true})
 await page.goto(base,{timeout:120000});await page.waitForFunction(()=>!!window.draw,null,{timeout:120000})
 while(queued<times.length){
 if(failed)throw Error('page error')
 if(full&&queued>next+nw*2){await new Promise(r=>setTimeout(r,40));continue}
 let i=queued++,t=times[i];
 let cost=await page.evaluate(([t,i])=>window.draw(t,i),[t,i])
 if(ready.get(i)?.length!==width*height*4&&(!full||next<=i))throw Error('missing pixels '+i)
 if(!full){
 if(mode==="check"){
 const {createHash}=await import('node:crypto')
 log(worker,i,t,createHash('sha256').update(ready.get(i)).digest('hex'));ready.delete(i);continue
 }
 if(mode==="bench"){log(worker,t,cost);ready.delete(i);continue}
 log(worker,t,Math.round(cost)+' ms')
 let proc=spawn('ffmpeg',[...opts,'-vf','vflip','-frames:v','1','work/f'+t+'.png'],{stdio:['pipe','ignore','inherit']})
 proc.stdin.end(ready.get(i));ready.delete(i);if((await once(proc,'exit'))[0])throw Error('ffmpeg')
 }else await drain()
 total++
 }
 }finally{await browser.close()}
}
try{
 await Promise.all(Array.from({length:nw},(_,i)=>run(i)))
 if(full){if(next!==times.length)throw Error('short render');encoder.stdin.end();if((await once(encoder,'exit'))[0])throw Error('encode failure')}
 if(failed)throw Error('page error')
 log('done',total)
}finally{server.close();if(failed)process.exit(1)}
