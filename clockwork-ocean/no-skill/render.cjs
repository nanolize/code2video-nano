// A local-only WebGL2 stage. Transfer a lossless stream of pixels to the encoder.
const {chromium} = require('playwright-core')
const fs = require('fs'), path=require('path'), http=require('http')
const {spawn,execSync}=require('child_process')
const build=path.dirname(require.resolve('three'))
const files={'/three.module.js':build+'/three.module.js','/three.core.js':build+'/three.core.js','/film.js':'film.js','/light.js':'light.js'}
const target=process.argv[2], test=process.argv.length>3
const frames=test?process.argv.slice(3).map(n=>Math.round(+n*60)):Array.from({length:1440},(_,i)=>i)
const width=Number(test&&process.env.W)||1920,height=width*9/16
let enc,done,browser,server
function encode(file,still){
 let ff=spawn('ffmpeg',['-y','-v','error','-f','rawvideo','-pixel_format','rgba','-video_size',width+'x'+height,'-framerate','60','-i','pipe:0','-vf',still?'vflip':'vflip,scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p','-an',...(still?['-frames:v','1','-threads','2']:['-c:v','libx264','-crf','15','-preset','fast','-threads','10','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','180','-movflags','+faststart']),file],{stdio:['pipe','ignore','inherit']})
 done=new Promise((resolve,reject)=>ff.on('exit',s=>s?reject(new Error('ffmpeg '+s)):resolve()))
 return ff.stdin
}
async function run(){
 if(!test)enc=encode(target,false)
 let received=0,start=0
 server=http.createServer(async(req,res)=>{
   if(req.url.startsWith('/frame/')){
     let frame=Number(req.url.slice(7))
     if(frame!==frames[received])throw Error('frame order')
     let chunks=[]
     for await(const block of req)chunks.push(block)
     let data=Buffer.concat(chunks)
     if(data.length!==width*height*4)throw Error('truncated frame')
     if(test)enc=encode(path.join(target,frame+'.png'),true)
     await new Promise(r=>enc.write(data,r))
     if(test){enc.end();await done}
     if(!start)start=Date.now()
     if(++received%60===0||test||received===2)console.log('frame',frame,((Date.now()-start)/1000).toFixed(2),'s')
     res.end('ok')
   }else if(files[req.url]){
     res.setHeader('Content-Type','text/javascript');fs.createReadStream(files[req.url]).pipe(res)
   }else{res.setHeader('Content-Type','text/html');res.end('<!doctype html><body></body>')}
 })
 await new Promise(r=>server.listen(0,'127.0.0.1',r))
 browser=await chromium.launch({executablePath:execSync('which msedge').toString().trim(),headless:true,args:['--headless=new','--no-sandbox','--disable-gpu-sandbox','--disable-dev-shm-usage','--ignore-gpu-blocklist','--disable-gpu-watchdog','--use-angle=vulkan','--enable-features=Vulkan','--disable-background-timer-throttling']})
 let page=await browser.newPage()
 page.on('console',m=>console.log(m.text()))
 page.on('pageerror',m=>console.error(m))
 await page.goto('http://127.0.0.1:'+server.address().port)
 await page.evaluate(async({width,height,frames})=>{
   const {makeFilm}=await import('/film.js')
   const draw=makeFilm(width,height)
   let last
   for(const frame of frames){
     const pixels=draw(frame/60)
     if(last)await last
     last=fetch('/frame/'+frame,{method:'POST',body:pixels}).then(r=>{if(!r.ok)throw Error(r.status)})
   }
   await last
 },{width,height,frames})
 if(received!==frames.length)throw Error('frame count')
 if(!test){enc.end();await done}
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{if(enc)enc.end();if(browser)await browser.close();if(server)server.close()})
