const fs=require('node:fs'),path=require('node:path'),http=require('node:http')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const {chromium}=require('playwright-core')
const rw=1280,rh=720,FPS=24,DUR=12,N=Math.round(FPS*DUR)
const out=process.argv[2]
const td=path.join(process.env.THREE_DIR,'build')
const map={'/three.js':path.join(td,'three.module.js'),'/three.core.js':path.join(td,'three.core.js'),'/scene.js':path.join(__dirname,'scene.js')}
const html='<!doctype html><script type="importmap">{"imports":{"three":"/three.js"}}</script><script type=module src=/scene.js></script>'
const ff=spawn('ffmpeg',['-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',`${rw}x${rh}`,'-r',String(FPS),'-i','pipe:0',
 '-vf','vflip,scale=out_color_matrix=bt709:out_range=tv','-an','-threads','3',
 '-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','15','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']})
ff.stdin.on('error',e=>{console.error(e);bad=true;browser?.close()})
const ffDone=once(ff,'close').then(([c])=>{if(c){process.exitCode=1;bad=true;browser?.close();console.error('ffmpeg '+c)}})
let got=0,bad=false,browser,t0=Date.now(),total=N/3
const srv=http.createServer((req,res)=>{
 if(req.url==='/f'&&req.method==='POST'){
  let n=0;req.on('data',c=>{n+=c.length});req.pipe(ff.stdin,{end:false})
  req.on('end',()=>{if(n!==rw*rh*4){bad=true;res.statusCode=400}else if(++got===total)console.error(`${out} frame ${got}/${total} (${((Date.now()-t0)/1e3).toFixed(1)}s)`);res.end()})
 }else if(map[req.url]){
  res.setHeader('Content-Type','text/javascript');fs.createReadStream(map[req.url]).pipe(res)
 }else if(req.url==='/'){res.setHeader('Content-Type','text/html');res.end(html)}else res.writeHead(204).end()
})
;(async()=>{
 srv.listen(0,'127.0.0.1');await once(srv,'listening')
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_EXEC,headless:true,args:[
  '--headless=new','--js-flags=--expose-gc','--no-sandbox','--disable-gpu-sandbox','--disable-dev-shm-usage','--ignore-gpu-blocklist','--disable-gpu-watchdog','--enable-webgl','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-timer-throttling','--disable-renderer-backgrounding']})
 const page=await browser.newPage({viewport:{width:rw,height:rh}})
 page.on('pageerror',e=>{console.error(e);bad=true;browser.close()})
 page.on('console',m=>{if(m.type()==='error'){console.error(m.text());bad=true;browser.close()}})
 await page.goto('http://127.0.0.1:'+srv.address().port)
 await page.waitForFunction(()=>typeof window.initFilm==='function',null,{timeout:60000})
 const list=Array.from({length:total},(_,i)=>(Number(path.parse(out).name)*total+i)/FPS)
 await page.evaluate(async([w,h,frames])=>{
  const {draw,gl}=await window.initFilm(w,h),bufs=[new Uint8Array(w*h*4),new Uint8Array(w*h*4)]
  let req=Promise.resolve()
  for(let i=0;i<frames.length;i++){
   draw(frames[i]);const b=bufs[i&1];gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,b)
   if(gl.isContextLost()||gl.getError())throw Error('WebGL err '+i)
   await req;req=fetch('/f',{method:'POST',body:new Blob([b])}).then(r=>{if(!r.ok)throw Error('pipe '+r.status)})
   if((i&15)===15)gc()
  }
  await req
 },[rw,rh,list])
 if(bad||got!==list.length)throw Error(`failed: ${got}/${list.length} frames, error above`)
})().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{ff.stdin.end();await Promise.allSettled([ffDone,browser?.close()]);srv.close()})
