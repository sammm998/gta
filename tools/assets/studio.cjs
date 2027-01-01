/* Studiobilder av våra egna figurer och bilar mot svart (_s) och vit (_v) bakgrund, så att de kan friläggas, till reklamen på Times Square och Sunset Strip (storads.cjs): node tools/assets/studio.cjs utmapp [namn] */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
/** namn, figurer eller bil, bakgrund (hex), kamerans höjd, avstånd, synvinkel, bredd, höjd */
const S = [
  ['mode1', 'fig=w1:g1.2&fd=3.4&fy=14&ph=.1', 'e8c21c', 1.05, 34, 700, 980], ['mode2', 'fig=w3:idle1&fd=3.0&fy=-22', 'd9d4cb', 1.18, 30, 700, 980], ['mode3', 'fig=m2:g1.3&fd=3.4&fy=-18&ph=.55', '1f3fd0', 1.02, 34, 700, 980], ['kostym', 'fig=m5:idle2&fd=2.6&fy=20', '3a3d42', 1.3, 30, 700, 980],
  ['ansikte1', 'fig=w2:idle0&fd=1.25&fy=16', 'f0b7ae', 1.55, 26, 700, 980], ['ansikte2', 'fig=w5:idle0&fd=1.3&fy=-14', '0d0f16', 1.55, 26, 700, 980], ['lopare', 'fig=w4:run&fd=4&fy=50&ph=.2', 'f2551f', .95, 32, 980, 700], ['trio', 'fig=w1:idle1,m2:idle2,w4:idle0&fd=3.6&fs=.62&fy=6', 'efeae0', 1.12, 36, 980, 700], ['dans', 'fig=w3:g2.2&fd=3.4&fy=60&ph=.3', '7a1fb8', 1.05, 34, 980, 700],
  /* till ark 2 */ ['sang', 'fig=w7:g2.1&fd=3.0&fy=10&ph=.35', 'ff3a5a', 1.12, 32, 700, 980], ['par', 'fig=m3:idle2,w6:idle1&fd=3.1&fs=.6&fy=8', 'e8e2d6', 1.15, 36, 980, 700],
];
const CARS = [['bil1', 'fiamma', 2, '15171b'], ['bil2', 'hyper', 3, 'c9ced6'], ['bil3', 'gt', 6, 'b9a98c'], ['bil4', 'sedan', 1, '23415e']];
(async () => {
  const [out, one] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true }); const b = await chromium.launch({ args: ['--enable-unsafe-webgpu', '--enable-features=Vulkan', '--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--disable-gpu-sandbox', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'] });
  const shot = async (p, name, q, bg, cy, fov, w, h) => { for (const vit of [0, 1]) await take(p, name + (vit ? '_v' : '_s'), vit ? '' : q, vit, cy, fov, w, h); };
  const take = async (p, name, q, vit, cy, fov, w, h) => {
    await p.setViewportSize({ width: w, height: h }); await p.evaluate(async ([q, vit, cy, fov]) => {
      const e = window.eng, st = window.stage; if (q) await window.figur(Object.fromEntries(new URLSearchParams(q)));
      if (!window.duk) { const keep = new Set([st.figs.group, st.cars.group]); for (const o of e.scene.children) if (!keep.has(o) && !o.isLight && !o.isCamera && o.type !== 'Object3D') { o.visible = false; Object.defineProperty(o, 'visible', { get: () => false, set: () => {} }); } e.world.root.visible = false; window.scat.field.group.visible = false; for (const k of window.city.all) k.group.visible = false; window.city.update = () => {}; window.scat.field.update = () => {}; window.duk = 1; }
      const C = e.scene.children.find(o => o.isDirectionalLight).color.constructor; e.scene.background = vit ? new C(14, 14, 14) : null;
      const c = e.camera; for (let k = 0; k < 14; k++) { window.onView(); c.fov = fov; c.updateProjectionMatrix(); c.position.y = e.world.height(c.position.x, c.position.z) + .15 + cy; c.updateMatrixWorld(); e.render(1 / 60); await e.r.backend.device.queue.onSubmittedWorkDone(); await new Promise(r => setTimeout(r, 40)); }
    }, [q, vit, cy, fov]); const d = await p.evaluate(() => window.__gpuCanvas.grab()); fs.writeFileSync(`${out}/${name}.png`, Buffer.from(d.split(',')[1], 'base64')); console.log(name);
  };
  const open = async extra => { const p = await b.newPage({ viewport: { width: 700, height: 980 } }); p.setDefaultTimeout(280000); await p.addInitScript({ path: path.join(__dirname, '../test/gpu-canvas.js') }); p.on('pageerror', e => console.log('PAGEERROR', e.message)); await p.goto(`http://localhost:5173/view.html?tom&x=-33&z=156&yaw=322&h=${process.env.H || 14.4}&q=medium&y=1.3&pitch=0&fov=30&${extra}`); await p.waitForFunction(() => window.lab && window.lab.n > 1, null, { polling: 500 }); await p.evaluate(async () => { window.eng.r.setAnimationLoop(null); await window.eng.r.backend.device.queue.onSubmittedWorkDone(); }); return p; };
  const F = S.filter(s => !one || s[0] === one); if (F.length) { const p = await open('fig=w1'); if (one) console.log(await p.evaluate(() => window.eng.scene.children.map(o => [o.type, o.name, o.material?.name, o.visible].join(':')).join(' | '))); for (const s of F) await shot(p, ...s); await p.close(); }
  for (const [n, k, cc, bg] of CARS) { if (one && one !== n) continue; const p = await open(`car=${k}&cc=${cc}&cd=6.6&cy=-52&dirt=0&li=0&fig=`); await shot(p, n, '', bg, .95, 34, 980, 620); await p.close(); }
  await b.close(); console.log('SLUT');
})().catch(e => { console.log('FEL', e.message); process.exit(1); });
