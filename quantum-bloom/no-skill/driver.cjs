// The browser renders offline. Each POST carries exactly one uncompressed frame.
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {once} = require('node:events');
const {spawn,execFileSync} = require('node:child_process');
const {chromium} = require('playwright-core');
const [dir,select,width='1920',scale='1.5'] = process.argv.slice(2);
const preview = !!select;
const W=+width, H=W*9/16;
const frames=preview?select.split(',').map(x=>Math.round(+x*60)):Array.from({length:1440},(_,i)=>i);
const lib=path.dirname(require.resolve('three'));
const launchFlags = ['--headless=new','--no-sandbox','--disable-gpu-sandbox','--disable-dev-shm-usage','--ignore-gpu-blocklist','--disable-gpu-watchdog','--use-angle=vulkan','--enable-features=Vulkan','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows','--no-first-run','--disable-background-networking'];
let edge,encoder,encoded,received=0;
const start=Date.now();
async function route(req,res) {
  const file=req.url.slice(1);
  if(req.method==='POST'){
    if(file!=='frame/'+frames[received]) throw Error('Frame index mismatch '+file);
    const buffers=[];
    for await(const chunk of req) buffers.push(chunk);
    const data=Buffer.concat(buffers);
    if(data.length!==W*H*4)throw Error('Incomplete frame');
    if(preview)execFileSync('ffmpeg',['-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',W+'x'+H,'-i','-','-frames:v','1',path.join(dir,'test'+frames[received]+'.png')],{input:data});
    else if(!encoder.stdin.write(data))await once(encoder.stdin,'drain');
    received++;
    if(preview||received%60===0) console.log('Frame',received, 'of',frames.length,((Date.now()-start)/1000).toFixed(2)+'s');
    res.end('OK');
  } else if(!file) {
    res.setHeader('Content-Type','text/html');res.end('<!doctype html><meta charset=utf-8><canvas></canvas>');
  } else if(['three.module.js','three.core.js','movie.js'].includes(file)){
    res.setHeader('Content-Type','text/javascript');
    fs.createReadStream(file==='movie.js'?file:path.join(lib,file)).pipe(res);
  } else {res.statusCode=204;res.end();}
}
const server=http.createServer((req,res)=>route(req,res).catch(err=>{console.error(err);res.writeHead(500);res.end('Failure');}));
(async()=>{
  server.listen(0,'127.0.0.1');await once(server,'listening');
  edge=await chromium.launch({executablePath:execFileSync('which',['msedge'],{encoding:'utf8'}).trim(),headless:true,args:launchFlags});
  const page=await edge.newPage({viewport:{width:W,height:H}});
  let failure;
  page.on('console',msg=>{if(msg.type()==='error')failure=msg.text();console.log(msg.text())});
  page.on('pageerror',err=>{failure=err;console.error(err)});
  await page.goto('http://127.0.0.1:'+server.address().port);
  if(!preview) {
    encoder=spawn('ffmpeg',['-y','-nostdin','-hide_banner','-loglevel','warning','-f','rawvideo','-pix_fmt','rgba','-s',W+'x'+H,'-framerate','60','-i','pipe:0','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-an','-vcodec','libx264','-preset','fast','-threads','12','-crf','15','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-video_track_timescale','60000','-movflags','+faststart',path.join(dir,'silent.mp4')],{stdio:['pipe','inherit','inherit']});
    encoded=once(encoder,'exit');
    encoder.stdin.on('error',e=>{failure=e;console.error(e)});
  }
  await page.evaluate(async({W,H,scale,frames})=>{
    const {setup}=await import('/movie.js');
    const render=setup(W,H,Number(scale));
    let sent=Promise.resolve();
    for(const i of frames) {
      const raw=render(i/60);
      await sent;
      sent=fetch('/frame/'+i,{method:'POST',body:raw}).then(async r=>{if(!r.ok)throw Error(await r.text());await r.text()});
    }
    await sent;
  },{W,H,scale,frames});
  if(failure)throw failure;
  if(received!==frames.length)throw Error('Incorrect frame count');
  if(encoder){encoder.stdin.end();if((await encoded)[0]!==0)throw Error('Encoding failed')}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{if(encoder&&!encoder.stdin.writableEnded)encoder.stdin.end();if(edge)await edge.close();server.close()});
