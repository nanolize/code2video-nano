const fs=require('node:fs'), http=require('node:http'), path=require('node:path')
const {spawn}=require('node:child_process')
const {chromium}=require('playwright-core')
const base=process.env.STAGE, now=()=> (performance.now()/1e3).toFixed(2)
const frames=process.env.STILLS?process.env.STILLS.split(',').map(Number):Array.from({length:288},(_,i)=>i)
const N=Math.min(frames.length, +(process.env.JOBS||4)), W=+(process.env.WIDTH||1920), H=W*9/16
const assets={'/':'<!doctype html><meta charset="utf-8"><script type=module src="/hall.js"></script>'}
for(const file of ['three.module.js','three.core.js','hall.js']) assets['/'+file]=fs.readFileSync(file==='hall.js'?file:path.resolve(process.env.THREE_DIR,'build',file))
const wait=ms=>new Promise(res=>setTimeout(res,ms))
async function waitFor(filename){
  while(!fs.existsSync(base+'/'+filename)){
    if(fs.existsSync(base+'/failed'))throw Error('Soundtrack or title generation failed')
    await wait(20)
  }
}
let index=0, done=0, workers=[], browsers=[], encoder
const complete=new Set()
const server=http.createServer((req,res)=>{
  if(req.method==='GET'){
    const value=assets[req.url]
    res.writeHead(value?200:404,{'Content-Type':req.url.endsWith('.js')?'text/javascript':'text/html'})
    res.end(value);return
  }
  const [id]=req.url.slice(1).split('/').map(Number)
  const w=workers[id]
  req.pipe(w.stdin,{end:false})
  req.on('end',()=>{
    const next=frames[index++]??-1
    res.end(String(next))
    if(++done%32===0||done===1||done===frames.length) console.log(now(),done,'frames rendered')
  })
})
async function finalize(){
  if(process.env.STILLS)return
  await waitFor('music.wav')
  encoder=spawn('ffmpeg',['-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-i',base+'/music.wav','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:in_range=full:out_range=tv','-c:a','aac','-b:a','224k','-movflags','+faststart','out/rendering.mp4'],{stdio:['pipe','inherit','inherit']})
  const result=new Promise((resolve,reject)=>encoder.on('close',c=>c?reject(Error('encoder '+c)):resolve()))
  for(let f=0; f<288; f++){
    while(!complete.has(f))await wait(10)
    const name=base+'/'+f+'.rgb'
    if(!encoder.stdin.write(fs.readFileSync(name)))await new Promise(r=>encoder.stdin.once('drain',r))
    fs.unlinkSync(name)
  }
  encoder.stdin.end()
  await result
  fs.renameSync('out/rendering.mp4','out/final.mp4')
}
async function shoot(id){
  const first=frames[index++]
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_EXEC, args:['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-gpu-watchdog']})
  browsers[id]=browser
  const page=await browser.newPage()
  page.on('console',m=>{if(m.type()==='error')console.log(m.text())})
  page.on('pageerror',e=>{console.error(e);process.exit(1)})
  await page.goto('http://127.0.0.1:'+server.address().port)
  await waitFor('ready')
  const w=workers[id]=spawn(base+'/finish',[base,W,H,process.env.STILLS?'1':'0'],{stdio:['pipe','pipe','inherit']})
  require('node:readline').createInterface({input:w.stdout}).on('line',s=>complete.add(+s))
  const exit=new Promise((resolve,reject)=>w.on('close',c=>c?reject(Error('processor '+c)):resolve()))
  await page.evaluate(args=>window.film(...args),[id,first,W,H])
  w.stdin.end()
  await browser.close();await exit
}
server.listen(0,'127.0.0.1',async()=>{
  try{
    const jobs=Array.from({length:N},(_,id)=>shoot(id))
    await Promise.all([...jobs,finalize()])
    console.log(now(),'finished')
  }catch(e){console.error(e);process.exitCode=1;for(const b of browsers)if(b)await b.close()}
  finally{server.close()}
})
