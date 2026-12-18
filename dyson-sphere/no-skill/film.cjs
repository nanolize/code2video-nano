// A loopback server supplies ES modules to Edge and pipes uncompressed RGBA into x264.
const fs = require('node:fs'), path = require('node:path'), http = require('node:http')
const {spawn,execFileSync} = require('node:child_process')
const {chromium} = require('playwright-core')
const build = path.dirname(require.resolve('three')), preview=process.argv.slice(2).map(Number)
const destination = process.env.WORK
if(!destination) throw Error('Render in a scratch directory with WORK set')
const samples=+(process.env.MSAA||4), size=+(process.env.WIDTH||1920)
const output=path.join(destination,'silent.mp4')
let encoder, complete, frames=0
if(!preview.length){
 encoder=spawn('ffmpeg',['-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-video_size','1920x1080','-framerate','60','-i','pipe:0','-vf','vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','12','-preset','fast','-crf','15','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-an','-movflags','+faststart',output],{stdio:['pipe','inherit','inherit']})
 complete=new Promise(resolve=>encoder.on('exit',resolve))
}
const start=Date.now()
const server=http.createServer((req,res)=>{
 const file=req.url.slice(1)
 if(req.method==='POST' && file==='pixels'){
    let data=Buffer.allocUnsafe(1920*1080*4), off=0
    req.on('data',b=>{b.copy(data,off);off+=b.length})
    req.on('end',()=>{
      if(off!==data.length)throw Error('Truncated frame')
      encoder.stdin.write(data,()=>res.end('ok'))
      if(++frames%60===0) console.log(frames+'/1440',((Date.now()-start)/1000).toFixed(1)+'s')
    })
 } else if(!file){
    res.setHeader('Content-Type','text/html')
    res.end('<!doctype html><body style="margin:0"><script type="module">import {init} from "./world.js";window.ready=init('+size+','+samples+');</script>')
 } else if(/^[a-zA-Z.]+\.js$/.test(file)){
   res.setHeader('Content-Type','text/javascript')
   res.end(fs.readFileSync(path.join(file.startsWith('three.')?build:__dirname,file)))
 } else {res.statusCode=404;res.end()}
})
;(async()=>{
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
 let browser
 try {
   browser=await chromium.launch({executablePath:execFileSync('which',['msedge']).toString().trim(),args:['--headless=new','--no-sandbox','--disable-gpu-sandbox','--disable-dev-shm-usage','--ignore-gpu-blocklist','--disable-gpu-watchdog','--use-angle=vulkan','--enable-features=Vulkan','--disable-background-timer-throttling','--disable-renderer-backgrounding']})
   const p=await browser.newPage()
   let failure
   p.on('console',msg=>{if(!msg.text().includes('404'))console.log(msg.text());if(msg.type()==='error'&&msg.text().includes('THREE.'))failure=msg.text()})
   p.on('pageerror',e=>{failure=e;console.error(e)})
   await p.goto('http://127.0.0.1:'+server.address().port+'/')
   await p.waitForFunction(()=>window.ready)
   if(preview.length){
     for(let s of preview){
       const png=await p.evaluate(t=>window.ready.still(t),s)
       fs.writeFileSync(path.join(destination,s+'.png'),Buffer.from(png.split(',')[1],'base64'))
       console.log('frame',s,(Date.now()-start)/1000)
       if(failure)throw Error(failure)
     }
   } else{
     await p.evaluate(()=>window.ready.render(0,1))
     if(failure)throw Error(failure)
     await p.evaluate(()=>window.ready.render(1,1440))
     encoder.stdin.end()
     if(await complete!==0||frames!==1440||failure)throw Error('Render failed')
   }
 }finally{server.close();if(browser)await browser.close();if(encoder && !encoder.stdin.writableEnded)encoder.stdin.end()}
})().catch(e=>{console.error(e);process.exitCode=1})
