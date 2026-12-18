const http = require('node:http'), fs = require('node:fs'), {spawn} = require('node:child_process');
const {chromium}=require('playwright-core');
const {TEMP_FILM:tmp,THREE_DIR:three,CHROMIUM_EXEC:executablePath}=process.env;
const frames=process.argv.length>2?process.argv.slice(2).map(Number):null;
const started=performance.now();
async function main(){
 const proc=spawn(tmp+'/optics',[],{stdio:['pipe','pipe','inherit']});
 const ff=spawn('ffmpeg',['-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate','24','-i','-',...frames&&!process.env.SPEED?['-threads','3',tmp+'/frame%02d.png']:['-an','-c:v','libx264','-threads','5','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',tmp+'/picture.mp4']],{stdio:['pipe','ignore','inherit']});
 const finished=Promise.all([proc,ff].map(p=>new Promise((ok,fail)=>p.on('close',c=>c?fail(Error('exit '+c)):ok()))));
 proc.stdout.pipe(ff.stdin);
 let count=0,title=false;
 const queue=new Map(), list=frames||Array.from({length:288},(_,i)=>i);
 const threads=+(process.env.WORKERS||2);
 function pump(){
  while(queue.has(list[count])){
    const key=list[count], [data,done]=queue.get(key);queue.delete(key);
    const ok=proc.stdin.write(data);
    done();
    if(++count%24===0)console.log('frame',count,((performance.now()-started)/1000).toFixed(2)+'s');
    if(!ok){proc.stdin.once('drain',pump);return;}
  }
 }
 const server=http.createServer((req,res)=>{
   if(req.method==='POST'){
     const chunks=[];req.on('data',c=>chunks.push(c));req.on('end',()=>{
       const data=Buffer.concat(chunks);
       const done=()=>res.end('ok');
       if(req.url==='/title'){if(!title){title=true;proc.stdin.write(data)} done();return}
       queue.set(data.readFloatLE(0),[data,done]);pump();
     });
   }else if(req.url==='/')res.end('<!doctype html><body style="margin:0"><script type=module src="/scene.js"></script>');
   else if(['/three.core.js','/three.module.js','/scene.js'].includes(req.url)){
     res.setHeader('Content-Type','application/javascript');fs.createReadStream(req.url==='/scene.js'?'scene.js':three+'/build'+req.url).pipe(res);
   }else{res.statusCode=404;res.end();}
 });
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok));
 async function worker(id){
 const browser=await chromium.launch({executablePath,args:['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-timer-throttling']});
 try{
   const page=await browser.newPage({viewport:{width:1280,height:720}});
   page.on('console',m=>{if(!m.text().includes('GPU stall')) console.log(m.text())});page.on('pageerror',e=>console.error(e));
   await page.goto('http://127.0.0.1:'+server.address().port+'/');
   await page.evaluate(list=>window.film(list),list.filter((_,i)=>i%threads===id));
 }finally{await browser.close()}
 }
 await Promise.all(Array.from({length:threads},(_,i)=>worker(i)));
 proc.stdin.end();server.close();
 await finished;
 console.log('Picture',(performance.now()-started)/1000);
}
main().catch(e=>{console.error(e);process.exit(1)});
