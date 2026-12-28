/* Många bilder inne i ett rum: node tools/test/rum.cjs "h=16&q=medium&inn=casa&stil=ljus" utmapp '[["namn",{ix,iz,iy,iyaw,ipitch,h,ute,pa:["tv"],fr}]]'
   ix, iz, iy = läge i rummets egna mått, iyaw = grader (0 = inåt), pa = delar som slås på eller av. */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const [q, out, list] = process.argv.slice(2), V = JSON.parse(list); fs.mkdirSync(out, { recursive: true }); const W = +(process.env.W || 1280), H = +(process.env.H || 720), id = new URLSearchParams(q).get('inn');
  const D = [...JSON.parse(fs.readFileSync('public/world/hotels.json')).hotels, ...JSON.parse(fs.readFileSync('public/world/shops.json')).shops, ...JSON.parse(fs.readFileSync('public/world/homes.json')).homes].find(h => h.id === id).door;
  const b = await chromium.launch({ args: ['--enable-unsafe-webgpu', '--enable-features=Vulkan', '--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--disable-gpu-sandbox', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'] }), p = await b.newPage({ viewport: { width: W, height: H } }); p.setDefaultTimeout(240000);
  await p.addInitScript({ path: path.join(__dirname, 'gpu-canvas.js') }); p.on('pageerror', e => console.log('PAGEERROR', e.message)); p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning' || m.text().startsWith('rum')) console.log(m.type() + ':', m.text().slice(0, 400)); });
  await p.addInitScript(v => { window.iv = v; }, V[0][1]); await p.goto(`${process.env.URL || 'http://localhost:5173'}/view.html?${q}&x=${D[0]}&z=${D[1]}`, { timeout: 120000 }); await p.waitForFunction(() => window.lab && window.lab.n > 2, null, { timeout: 240000, polling: 500 });
  await p.evaluate(async () => { window.eng.r.setAnimationLoop(null); await window.eng.r.backend.device.queue.onSubmittedWorkDone(); });
  for (const [n, v] of V) {
    const r = await p.evaluate(async v => { const e = window.eng; window.iv = v; if (v.h !== undefined) e.hour = v.h; const on = v.pa ?? []; for (const k of on) window.sp.part(k, !window.sp.shown(k)); e.expo = 0; let i = {}; for (let k = 0; k < (v.fr ?? 6); k++) { e.r.info.autoReset = false; e.r.info.reset(); window.onView(); e.render(1 / 60); i = { ...e.r.info.render }; await e.r.backend.device.queue.onSubmittedWorkDone(); await new Promise(r => setTimeout(r, 20)); } for (const k of on) window.sp.part(k, !window.sp.shown(k)); return `${i.drawCalls} anrop ${(i.triangles / 1e6).toFixed(1)} Mtri expo ${(+e.expo).toFixed(3)}`; }, v);
    const d = await p.evaluate(() => window.__gpuCanvas.grab()).catch(() => null); if (d) fs.writeFileSync(`${out}/${n}.png`, Buffer.from(d.split(',')[1], 'base64')); console.log(n, r);
  }
  await b.close(); console.log('SLUT');
})().catch(e => { console.log('FEL', e.message); process.exit(1); });
