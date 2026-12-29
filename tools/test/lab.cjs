// node tools/test/lab.cjs "<query>" ut.png [w] [h] [frames]   (PAGE=view|lab|index, WAIT=ms, JS="kod som körs innan bilden tas")
const { chromium } = require('playwright'); const fs = require('fs');
const args = gl => gl ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] : ['--enable-unsafe-webgpu', '--enable-features=Vulkan', '--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--disable-gpu-sandbox', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'];
(async () => {
  const [q = '', out = '/tmp/lab.png', w = 960, h = 540, fr = 6] = process.argv.slice(2);
  const gl = q.includes('gl'); const b = await chromium.launch({ args: args(gl) });
  const p = await b.newPage({ viewport: { width: +w, height: +h } }); if (!gl) await p.addInitScript({ path: __dirname + '/gpu-canvas.js' }); await p.addInitScript("addEventListener('unhandledrejection', e => console.log('REJ', String(e.reason), e.reason && e.reason.type, e.reason && e.reason.stack));"); const seen = new Set(); let dead = null;
  p.on('console', m => { const t = m.text().slice(0, 1200); if (m.type() !== 'debug' && !seen.has(t) && !t.includes('[vite]')) { seen.add(t); console.log(m.type() + ':', t); } }); p.on('pageerror', e => { console.log('PAGEERROR', e.name, e.message, String(e.stack).slice(0, 900), JSON.stringify(e)); dead = 1; });
  p.on('response', r => { if (r.status() >= 400) console.log('HTTP', r.status(), r.url()); if (r.status() === 500) dead = 1; });
  const t = Date.now(); await p.goto(`${process.env.URL || 'http://localhost:5173'}/${process.env.PAGE || 'view'}.html?` + q);
  while (Date.now() - t < +(process.env.WAIT || 75000) && !dead) { if (await p.evaluate(n => window.lab && window.lab.n >= n, +fr).catch(() => 0)) break; await new Promise(r => setTimeout(r, 250)); }
  if (process.env.JS) { console.log('js:', await p.evaluate(process.env.JS).catch(e => 'FEL ' + String(e).slice(0, 300))); for (let i = 0, a = await p.evaluate(() => window.lab.n); i < 400 && await p.evaluate(() => window.lab.n) < a + +fr; i++) await new Promise(r => setTimeout(r, 250)); }
  console.log('ms', Date.now() - t, JSON.stringify(await p.evaluate(() => window.lab).catch(() => 0)));
  await p.evaluate(async () => { window.eng?.r.setAnimationLoop(null); window.eng?.r.backend?.device && await window.eng.r.backend.device.queue.onSubmittedWorkDone(); }).catch(() => 0);
  try { if (gl) await p.screenshot({ path: out, timeout: 20000 }); else fs.writeFileSync(out, Buffer.from((await p.evaluate(() => window.__gpuCanvas.grab())).split(',')[1], 'base64')); } catch (e) { console.log('ingen bild', String(e).slice(0, 200)); }
  await b.close();
})();
