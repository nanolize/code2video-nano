const http=require("http"), fs=require("fs"), path=require("path"), {spawn,execSync}=require("child_process"), {chromium}=require("playwright-core");
const [temp, output, preview, scale='1']=process.argv.slice(2);
const frames=preview ? preview.split(',').map(t=>Math.round(+t*60)) : Array.from({length:1440},(_,i)=>i);
const w=1920*scale|0,h=1080*scale|0;
const root=path.dirname(require.resolve("three"));
let encoder, finish, received=0;
if(!preview) {
  encoder=spawn("ffmpeg",['-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',w+'x'+h,'-framerate','60','-i','-','-vf','scale=out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-preset','fast','-threads','12','-crf','15','-g','120','-an',output],{stdio:['pipe','inherit','inherit']});
  finish=new Promise((res,rej)=>encoder.on('close',c=>c?rej(new Error("ffmpeg "+c)):res()));
}
const pending=new Map();
const server=http.createServer((req,res)=>{
 const file=req.url.slice(1);
 if(file.startsWith('frame/') && req.method==='POST'){
    const arr=[];req.on('data',d=>arr.push(d));req.on('end',()=>{
       const b=Buffer.concat(arr);
       if(b.length!==w*h*4){res.writeHead(400);res.end();return}
       pending.set(+file.slice(6),[b,res]);
       while(pending.has(frames[received])){
         const i=frames[received++];
         submit(i,...pending.get(i));pending.delete(i)
       }
       function submit(i,b,res){
       if(preview){
         const snap=spawn('ffmpeg',['-v','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',w+'x'+h,'-i','-','-frames:v','1',path.join(output,'f'+i+'.png')],{stdio:['pipe','inherit','inherit']});
         snap.stdin.end(b);snap.on('exit',()=>res.end("ok"));
       }else if(encoder.stdin.write(b)) res.end("ok"); else encoder.stdin.once('drain',()=>res.end("ok"));
       if(preview || received%60===0||received===1) console.log('frame',i,'elapsed',((Date.now()-start)/1000).toFixed(1)+'s');
       }
    });return;
 }
 if(file==="favicon.ico"){res.writeHead(204);return res.end()}
 if(!file){res.setHeader('Content-Type','text/html');return res.end('<body style="margin:0"><script type=module src="/movie.js"></script>')}
 if(!['movie.js','build.js','shader.js','three.module.js','three.core.js','fields.bin'].includes(file)){res.writeHead(404);res.end();return}
 res.setHeader('Content-Type',file.endsWith('bin')?'application/octet-stream':'application/javascript');
 fs.createReadStream(path.join(file.startsWith("three.")?root:file.endsWith('bin')?temp:'.',file)).pipe(res);
});
const start=Date.now();
server.listen(0,'127.0.0.1',async()=>{
 let browser;
 try{
 browser=await chromium.launch({executablePath:execSync('which msedge').toString().trim(),args:'--headless=new --no-sandbox --disable-gpu-sandbox --disable-dev-shm-usage --ignore-gpu-blocklist --disable-gpu-watchdog --use-angle=vulkan --enable-features=Vulkan --disable-background-timer-throttling --disable-renderer-backgrounding --disable-background-networking'.split(' ')});
 const p=await browser.newPage({viewport:{width:w,height:h}});
 p.on("console",m=>console.log(m.text()));p.on('pageerror',e=>console.error(e));
 await p.goto('http://127.0.0.1:'+server.address().port+'/');
 await p.waitForFunction(()=>!!window.run,null,{timeout:15000});
 await p.evaluate(async frames=>await window.run(frames),frames);
 if(received!==frames.length)throw Error('missing frames');
 if(encoder){encoder.stdin.end();await finish}
 }catch(e){console.error(e);process.exitCode=1;encoder?.kill()}finally{await browser?.close();server.close()}
});
