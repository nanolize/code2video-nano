const http=require('http'),fs=require('fs'),path=require('path'),{spawn,execSync}=require('child_process');
const {chromium}=require('playwright-core');
const root = path.dirname(require.resolve("three"));
const dir=process.argv[2], previews=process.argv.slice(3).map(Number);
const server=http.createServer(async (req,res)=>{
  try{
    if(req.url==='/favicon.ico'){res.writeHead(204);return res.end()}
    if(req.url==='/'){
      res.setHeader('Content-Type','text/html');
      return res.end('<body style="margin:0"><script type="module" src="film.js"></script>');
    }
    if(req.method==='POST'){
      const n=Number(req.url.slice(1)),data=[];
      for await(const part of req)data.push(part);
      const bytes=Buffer.concat(data);
      if(previews.length) fs.writeFileSync(path.join(dir,n+'.jpg'),bytes);
      else {
        if(bytes.length!==1920*1080*4||n!==count)throw Error('frame '+n+' mismatch '+bytes.length+' '+count);
        count++;
        if(!enc.stdin.write(bytes))await new Promise(r=>enc.stdin.once('drain',r));
        if(count%60===0||count===1||count===10) console.log(count,'frames',((Date.now()-start)/1000).toFixed(1)+'s');
      }
      return res.end('ok');
    }
    const f=path.basename(req.url);
    if(!['film.js','three.module.js','three.core.js'].includes(f)){res.writeHead(404);return res.end()}
    res.setHeader('Content-Type','text/javascript');
    fs.createReadStream(path.join(f==='film.js'?__dirname:root,f)).pipe(res)
  }catch(e){console.error(e);res.writeHead(500);res.end('failed')}
});
let enc,count=0,start;
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const browser=await chromium.launch({executablePath:execSync('which msedge').toString().trim(),headless:true,args:
 '--no-sandbox --disable-gpu-sandbox --disable-dev-shm-usage --ignore-gpu-blocklist --disable-gpu-watchdog --use-angle=vulkan --enable-features=Vulkan --disable-background-timer-throttling --disable-renderer-backgrounding --disable-backgrounding-occluded-windows'.split(' ')});
 try{
 const page=await browser.newPage({viewport:{width:1920,height:1080}});
 page.on('console',m=>{if(!m.text().includes('favicon'))console.log(m.text())});
 page.on('pageerror',e=>console.error(e));
 await page.goto('http://127.0.0.1:'+server.address().port+'/');
 await page.waitForFunction(()=>window.makeFilm,null,{timeout:120000});
 let done;
 if(!previews.length){
 enc=spawn('ffmpeg',('-hide_banner -loglevel warning -y -f rawvideo -pix_fmt rgba -video_size 1920x1080 -framerate 60 -i - -vf vflip,scale=in_range=full:out_range=limited:out_color_matrix=bt709 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -c:v libx264 -preset fast -threads 12 -crf 15 -pix_fmt yuv420p -g 120 -sc_threshold 35 -movflags +faststart '+path.join(dir,'silent.mp4')).split(' '),{stdio:['pipe','inherit','inherit']});
 done=new Promise(r=>enc.on('close',r));
 }
 start=Date.now();
 await page.evaluate(list=>window.makeFilm(list),previews);
 if(enc){enc.stdin.end();if(await done!==0||count!==1440)throw Error('encode failed');}
 }finally{if(enc&&!enc.stdin.writableEnded)enc.stdin.end();await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exit(1)});
