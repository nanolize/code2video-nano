// profile per-stage frame cost inside one page
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright-core');
const ROOT = path.resolve(__dirname, '..'), WEB = path.join(ROOT, 'web'), THREE_DIR = process.env.THREE_DIR;
(async () => {
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, 'http://x');
    if (req.method === 'POST') { let n = 0; req.on('data', (c) => (n += c.length)); req.on('end', () => { res.writeHead(200); res.end('ok'); }); return; }
    let f = url.pathname === '/' ? path.join(WEB, 'index.html') : url.pathname.startsWith('/three/') ? path.join(THREE_DIR, url.pathname.slice(7)) : path.join(WEB, url.pathname);
    fs.readFile(f, (e, d) => { if (e) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html' : 'text/javascript' }); res.end(d); });
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC, headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'].concat(process.argv.slice(2)) });
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  p.on('console', (m) => { if (m.type() === 'error') console.log('[page]', m.text()); });
  await p.goto(`http://127.0.0.1:${server.address().port}/?mode=still`);
  await p.waitForFunction('window.__ready === true');
  const r = await p.evaluate(async () => {
    const c = document.getElementById('c'); const gl = c.getContext('webgl2');
    const buf = new Uint8Array(1280 * 720 * 4); const out = [];
    for (const f of [10, 11, 60, 61, 120, 121, 150, 151, 230, 231, 260, 261]) {
      const t0 = performance.now(); window.renderFrame(f);
      const t1 = performance.now(); gl.readPixels(0, 0, 1280, 720, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      const t2 = performance.now(); const rr = await fetch('/frame?i=' + f, { method: 'POST', body: buf }); await rr.text();
      const t3 = performance.now(); out.push([f, Math.round(t1 - t0), Math.round(t2 - t1), Math.round(t3 - t2)]);
    }
    return out;
  });
  const pr = await p.evaluate(() => { window.__profile = true; window.__prof = {}; const fr = [20, 70, 110, 150, 200, 240, 270]; for (const f of fr) window.renderFrame(f); const o = {}; for (const k in window.__prof) o[k] = Math.round(window.__prof[k] / fr.length); window.__profile = false; return o; });
  console.log('avg stage ms:', JSON.stringify(pr));
  console.log('frame, js-submit ms, readPixels(=GPU work) ms, fetch ms'); r.forEach((x) => console.log(x.join('\t')));
  await b.close(); server.close();
})();
