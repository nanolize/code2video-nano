#!/usr/bin/env node
// Orchestrator: serves the film page + Three.js (straight from THREE_DIR, nothing is
// copied into the repo), drives N headless Chromium (SwiftShader WebGL) workers that
// render interleaved frames, and streams the raw RGBA frames in order into ffmpeg.
//
//   node src/render.cjs <out.mp4>                 full render (video only)
//   node src/render.cjs --stills 0,48,120 <dir>   debug: write PNG stills
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const { chromium } = require('playwright-core');

const W = 1280, H = 720, FPS = 24, TOTAL = 288;
const FRAME_BYTES = W * H * 4;
const ROOT = path.resolve(__dirname, '..');
const WEB = path.join(ROOT, 'web');
const THREE_DIR = process.env.THREE_DIR;
const CHROMIUM_EXEC = process.env.CHROMIUM_EXEC;
const WORKERS = Math.max(1, parseInt(process.env.WORKERS || '6', 10));
if (!THREE_DIR || !fs.existsSync(path.join(THREE_DIR, 'build/three.module.js'))) { console.error('THREE_DIR is not set / invalid'); process.exit(2); }
if (!CHROMIUM_EXEC || !fs.existsSync(CHROMIUM_EXEC)) { console.error('CHROMIUM_EXEC is not set / invalid'); process.exit(2); }

const args = process.argv.slice(2);
const stillsMode = args[0] === '--stills';
const T0 = Date.now();
const log = (...a) => console.log(`[render ${((Date.now() - T0) / 1000).toFixed(1)}s]`, ...a);

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };
function serveFile(res, file) {
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); res.end('not found'); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    res.end(data);
  });
}

async function main() {
  let onFrame = () => {}, onDone = () => {}, onError = () => {};
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, 'http://localhost');
    if (req.method === 'GET') {
      if (url.pathname === '/' || url.pathname === '/index.html') return serveFile(res, path.join(WEB, 'index.html'));
      if (url.pathname.startsWith('/three/')) {
        const f = path.normalize(path.join(THREE_DIR, url.pathname.slice('/three/'.length)));
        if (!f.startsWith(THREE_DIR)) { res.writeHead(403); return res.end(); }
        return serveFile(res, f);
      }
      const f = path.normalize(path.join(WEB, url.pathname));
      if (!f.startsWith(WEB)) { res.writeHead(403); return res.end(); }
      return serveFile(res, f);
    }
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      res.writeHead(200, { 'Content-Type': 'text/plain' }); res.end('ok');
      if (url.pathname === '/frame') onFrame(parseInt(url.searchParams.get('i'), 10), Buffer.concat(chunks));
      else if (url.pathname === '/done') onDone(parseInt(url.searchParams.get('w'), 10));
      else if (url.pathname === '/error') onError(Buffer.concat(chunks).toString());
    });
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const base = `http://127.0.0.1:${server.address().port}`;

  const launch = () => chromium.launch({
    executablePath: CHROMIUM_EXEC, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows'],
  });
  const openPage = async (browser, query) => {
    const page = await browser.newPage({ viewport: { width: W, height: H } });
    page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.error('[page]', m.text()); });
    page.on('pageerror', (e) => onError(String(e && e.stack || e)));
    await page.goto(`${base}/?${query}`);
    return page;
  };

  if (stillsMode) {
    const frames = args[1].split(',').map(Number), outDir = args[2] || 'out/stills';
    fs.mkdirSync(outDir, { recursive: true });
    const browser = await launch();
    const page = await openPage(browser, 'mode=still');
    onError = (e) => { console.error('PAGE ERROR:', e); };
    await page.waitForFunction('window.__ready === true', null, { timeout: 60000 });
    for (const f of frames) {
      const t = Date.now();
      const url = await page.evaluate((fr) => { window.renderFrame(fr); return document.getElementById('c').toDataURL('image/png'); }, f);
      fs.writeFileSync(path.join(outDir, `f${String(f).padStart(3, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
      log(`still ${f} (${Date.now() - t} ms)`);
    }
    await browser.close(); server.close();
    return;
  }

  const outFile = args[0] || path.join(ROOT, 'out', 'video.mp4');
  fs.mkdirSync(path.dirname(outFile), { recursive: true });
  const ff = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y',
    '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-r', String(FPS), '-i', 'pipe:0',
    '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
    '-g', '48', '-fflags', '+bitexact', '-flags:v', '+bitexact', '-map_metadata', '-1', outFile], { stdio: ['pipe', 'inherit', 'inherit'] });
  const ffExit = new Promise((resolve, reject) => { ff.on('exit', (c) => (c === 0 ? resolve() : reject(new Error('ffmpeg exited with ' + c)))); ff.on('error', reject); });
  ff.stdin.on('error', (e) => console.error('ffmpeg stdin error', e.message));

  // frames arrive roughly in order (interleaved workers); buffer the stragglers.
  const pendingFrames = new Map();
  let next = 0, received = 0;
  const allFrames = new Promise((resolve, reject) => {
    onError = (e) => reject(new Error('page error: ' + e));
    onFrame = (i, buf) => {
      if (buf.length !== FRAME_BYTES) return reject(new Error(`frame ${i}: bad size ${buf.length}`));
      pendingFrames.set(i, buf); received++;
      while (pendingFrames.has(next)) { ff.stdin.write(pendingFrames.get(next)); pendingFrames.delete(next); next++; }
      if (received % 48 === 0) log(`${received}/${TOTAL} frames`);
      if (next === TOTAL) resolve();
    };
  });

  log(`launching ${WORKERS} chromium workers`);
  const browsers = await Promise.all(Array.from({ length: WORKERS }, () => launch()));
  log('browsers up');
  await Promise.all(browsers.map((b, k) => openPage(b, `w=${k}&n=${WORKERS}`)));
  const timeout = new Promise((_, rej) => setTimeout(() => rej(new Error('render timed out')), 170000).unref());
  try {
    await Promise.race([allFrames, timeout]);
    ff.stdin.end();
    await ffExit;
    log(`video written: ${outFile}`);
  } finally {
    await Promise.all(browsers.map((b) => b.close().catch(() => {})));
    server.close();
  }
}

main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
