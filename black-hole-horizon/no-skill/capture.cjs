'use strict';
const {chromium} = require('playwright-core');
const http = require('http');
const {readFileSync} = require('fs');
const {dirname, join} = require('path');
const {spawn,execSync} = require('child_process');
const {once} = require('events');
const build = dirname(require.resolve('three'));
const preview = process.argv[2] === 'preview';
const folder=process.argv[3];
const frames=preview ? process.argv.slice(4).map(t=>Math.round(+t*60)) : Array.from({length:1440},(_,i)=>i);
const size=preview ? +(process.env.WIDTH||1280):1920;
const height=size*9/16;
let received=0, encoder, completion, browser;
const start=Date.now();
let files = new Map();
for(let f of ['three.module.min.js','three.core.min.js']) files.set('/'+f,readFileSync(join(build,f)));
for(let f of ['film.js','light.glsl','sky.glsl','material.js','optics.js'])files.set('/'+f,readFileSync(f));
files.set('/',`<!doctype html><link rel="icon" href="data:,"><body><script type="module">import {shoot} from './film.js'; window.shoot=shoot;</script>`);
const server=http.createServer(async(req,res)=>{
  if (req.method==='GET' && files.has(req.url)){
    res.setHeader('Content-Type',req.url==='/'?'text/html':'text/javascript');
    return res.end(files.get(req.url));
  }
  if(req.method==='POST' && req.url==='/take/'+frames[received]){
    let n=0;
    for await(let data of req){
      if(!encoder.stdin.write(data)) await once(encoder.stdin,'drain');
      n+=data.length;
    }
    if(n!==size*height*4){res.writeHead(400);return res.end();}
    received++;
    if(received<=3||received%60===0||preview)console.log('frames',received,((Date.now()-start)/1000).toFixed(1)+'s');
    return res.end('ok');
  }
  res.writeHead(404);res.end();
});
async function main(){
  server.listen(0,'127.0.0.1'); await once(server,'listening');
  const args=['-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgba','-s',size+'x'+height,'-framerate','60','-i','pipe:0','-an'];
  if(preview)args.push('-vf','vflip','-start_number','0','-threads','4',join(folder,'p%02d.png'));
  else args.push('-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-preset','fast','-crf','15','-threads','12','-x264-params','aq-mode=3:aq-strength=0.88:keyint=180','-movflags','+faststart',join(folder,'silent.mp4'));
  encoder=spawn('ffmpeg',args,{stdio:['pipe','inherit','inherit']});completion=once(encoder,'exit');
  browser=await chromium.launch({executablePath:execSync('which msedge').toString().trim(),headless:true,args:['--headless=new','--no-sandbox','--disable-gpu-sandbox','--disable-dev-shm-usage','--ignore-gpu-blocklist','--disable-gpu-watchdog','--use-angle=vulkan','--enable-features=Vulkan','--disable-background-timer-throttling']});
  const page=await browser.newPage();
  page.on('console',msg=>console.log(msg.text()));
  page.on('pageerror',msg=>console.error(msg));
  await page.goto('http://127.0.0.1:'+server.address().port+'/');
  await page.evaluate(config=>window.shoot(config),{size,height,frames,preview});
  if(received!==frames.length)throw Error('Lost frames');
  encoder.stdin.end(); if((await completion)[0]) throw Error('Encoding failed');
  console.log('Finished in',((Date.now()-start)/1000).toFixed(1)+'s');
}
main().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{if(browser)await browser.close();if(encoder && encoder.exitCode===null)encoder.kill();server.close();});
