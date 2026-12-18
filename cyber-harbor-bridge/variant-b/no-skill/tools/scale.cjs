// measure GPU-only throughput (no readback upload) with K parallel browsers
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright-core');
const ROOT = path.resolve(__dirname, '..'), WEB = path.join(ROOT, 'web'), THREE_DIR = process.env.THREE_DIR;
const K = +process.argv[2] || 1, NF = +process.argv[3] || 24, extra = process.argv.slice(4);
(async () => {
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, 'http://x');
    if (req.method === 'POST') { req.on('data', () => {}); req.on('end', () => { res.writeHead(200); res.end('ok'); }); return; }
    let f = url.pathname === '/' ? path.join(WEB, 'index.html') : url.pathname.startsWith('/three/') ? path.join(THREE_DIR, url.pathname.slice(7)) : path.join(WEB, url.pathname);
    fs.readFile(f, (e, d) => { if (e) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html' : 'text/javascript' }); res.end(d); });
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const bs = await Promise.all(Array.from({ length: K }, () => chromium.launch({ executablePath: process.env.CHROMIUM_EXEC, headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', ...extra] })));
  const ps = await Promise.all(bs.map(async (b) => { const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); await p.goto(`http://127.0.0.1:${server.address().port}/?mode=still${process.env.QS || ""}`); await p.waitForFunction('window.__ready === true'); await p.evaluate(() => { window.renderFrame(5); const gl = document.getElementById('c').getContext('webgl2'); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); }); return p; }));
  const t0 = Date.now();
  await Promise.all(ps.map((p, k) => p.evaluate(async ([k, K, NF, FULL, UP]) => { window.__sz = +(new URLSearchParams(location.search).get('sz') || 0); const gl = document.getElementById('c').getContext('webgl2'); const px = new Uint8Array(FULL ? 1280 * 720 * 4 : 4); let prev = null; for (let i = 0; i < NF; i++) { window.renderFrame((k + i * K) * 3 % 288); if (FULL) gl.readPixels(0, 0, 1280, 720, gl.RGBA, gl.UNSIGNED_BYTE, px); else gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); if (UP) { const u = fetch('/frame', { method: 'POST', body: (window.__sz ? px.subarray(0, window.__sz) : px) }).then((r) => r.text()); if (prev) await prev; prev = u; } } if (prev) await prev; }, [k, K, NF, !!process.env.FULL, !!process.env.UP])));
  const dt = (Date.now() - t0) / 1000;
  console.log(`workers=${K} frames=${K * NF} wall=${dt.toFixed(1)}s  fps=${(K * NF / dt).toFixed(1)}`);
  await Promise.all(bs.map((b) => b.close())); server.close();
})();
