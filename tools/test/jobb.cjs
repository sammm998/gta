// Jobben: taxi och matleverans. Kör ett helt pass på riktigt: bilen flyttas till målet (körningen provas i gata.cjs), resten sker som i spelet.
// DEL=taxi,mat   OUT=mapp URL=… node tools/test/play.cjs "q=low&still" tools/test/jobb.cjs 640 360
module.exports = async ({ ev, step, key, shot, log }) => {
  const DEL = (process.env.DEL || 'taxi,mat').split(','); let bad = 0; const ok = (c, ...a) => { if (!c) bad++; log(c ? 'OK ' : 'FEL', ...a); };
  const st = () => ev('JSON.stringify({ t: game.missions.run?.text ?? "", s: game.missions.run?.sub ?? "", m: game.store.money, n: game.jobs.n, on: game.jobs.on, pts: game.missions.run?.points ?? [], mode: game.player.mode, ask: game.ask, st: game.player.stam })').then(JSON.parse);
  const till = async (f, n = 80) => { for (let i = 0; i < n; i++) { const s = await st(); if (f(s)) return s; await step(12); await new Promise(r => setTimeout(r, 30)); } return null; };
  // flytta bilen med spelaren till en punkt, som om man kört dit
  const kor = async () => { const s = await st(), q = s.pts[0]; if (!q) return false; await ev(`(async () => { const p = game.player, c = p.car, r = game.missions.curb(${q.x}, ${q.z}); const back = c; await game.goto(${q.x}, ${q.z}, r.yaw); if (p.mode !== 'car') { back.set(${q.x}, game.col.ground(${q.x}, ${q.z}, 1e4, 1).y + .3, ${q.z}, r.yaw); back.wake(game.ph); p.sit(back); } else { c.set(${q.x}, game.col.ground(${q.x}, ${q.z}, 1e4, 1).y + .3, ${q.z}, r.yaw); } game.cam.snap(); })()`); await step(20); return true; };
  await ev('game.menu.hide?.(), game.play?.(), game.cutscene = false; game.eng.hour = 15'); await step(30);
  if (DEL.includes('taxi')) {
    await ev('game.jobs.menu()'); await step(4); if (process.env.BILD) await shot('meny'); const L = await ev('document.querySelectorAll(".panel .rad2").length'); ok(L >= 3, 'menyn har', L, 'rader'); await ev('game.panel.close(); void game.jobs.start("taxi"); 0');
    let s = await till(s => s.t.startsWith('Get in')); ok(!!s, 'taxin står vid kanten', s?.t); await ev('(() => { const c = game.missions.run.cars.get("taxi"); c.wake(game.ph); game.player.sit(c); })()');
    for (let i = 0; i < +(process.env.N || 2); i++) {
      s = await till(s => s.t.startsWith('Pick up')); ok(!!s, 'kund', i + 1, s?.t, '|', s?.s); if (!s) break; const m0 = s.m; await kor(); if (process.env.BILD) await shot('kund' + i, true, 5);
      s = await till(s => s.t.startsWith('Drive'), 160); ok(!!s, 'kunden sitter i bilen', s?.t, '|', s?.s); if (!s) break; if (process.env.BILD) { await ev('game.eye = (() => { const c = game.player.car, a = c.world(-2.6, 1.5, 2.6, c.veh.pos.clone()), b = c.world(0, .9, -.4, c.veh.pos.clone()); return [a.x, a.y, a.z, b.x, b.y, b.z]; })()'); await shot('resa' + i, true, 5); await ev('game.eye = null'); }
      await step(120); await kor(); s = await till(s => s.n > i, 120); ok(!!s && s.m > m0, 'betalt', s && s.m - m0, 'dollar'); if (!s) break;
    }
    await ev('game.missions.quit()'); await step(30); s = await st(); ok(!s.on && !s.t, 'passet är slut'); ok(await ev('game.jobs.rating("taxi") >= 1'), 'betyg', await ev('game.jobs.rating("taxi").toFixed(1)'));
    await ev('(() => { const p = game.player; if (p.mode === "car") p.out(); })()'); await step(20);
  }
  if (DEL.includes('mat')) {
    await ev('void game.jobs.start("mat"); 0'); let s = await till(s => s.t.startsWith('Pick up order')); ok(!!s, 'beställning', s?.t, '|', s?.s);
    for (let i = 0; i < +(process.env.N || 2) && s; i++) {
      s = await till(s => s.t.startsWith('Pick up order')); const m0 = s?.m, id = await ev('game.jobs.order.id'); await ev(`(async () => { const h = game.city.auto.find('${id}'), [x, z, nx, nz] = h.door; if (game.player.mode === 'car') game.player.out(); await game.goto(x + nx * 4, z + nz * 4, Math.atan2(-nx, -nz)); game.cam.yaw = Math.atan2(-nx, -nz); })()`);
      for (let k = 0; k < 60 && !await ev('!!game.inside.cur?.ready'); k++) { await step(4); await new Promise(r => setTimeout(r, 200)); } await key('KeyW'); await step(75); await key('KeyW', false); ok(await ev('game.inside.inside'), 'inne i', await ev('game.inside.hotel?.name'));
      const d = JSON.parse(await ev(`JSON.stringify((() => { const s = game.inside.cur, it = s.items?.find(i => i.key === 'disk') ?? s.plan.ib.items.find(i => i.key === 'disk'); return it ? { x: it.x, y: it.y, z: it.z } : { fel: Object.keys(s.plan.ib).join(' ') + ' | ' + Object.keys(s).join(' ') }; })())`)); if (d.fel) { ok(false, 'hittar inte disken', d.fel); break; }
      await ev(`(() => { const s = game.inside.cur, v = s.world(${d.x}, 0, ${d.z} - .0), p = game.player; const to = s.world(0, 0, 3), dx = to.x - v.x, dz = to.z - v.z, l = Math.hypot(dx, dz); p.pos.set(v.x + dx / l * 1.2, p.pos.y, v.z + dz / l * 1.2); p.yaw = Math.atan2(-dx, -dz); game.cam.yaw = p.yaw; })()`); await step(10); s = await st(); log('   vid disken', JSON.stringify(s.ask)); await key('KeyE'); await step(3); await key('KeyE', false); s = await till(s => s.t.startsWith('Deliver'), 20); ok(!!s, 'maten hämtad', s?.t, '|', s?.s); if (!s) break; if (process.env.BILD) await shot('kasse' + i, true, 5);
      const q = s.pts[0]; await ev(`(async () => { game.inside.reset(); const r = game.missions.curb(${q.x}, ${q.z}); const l = Math.hypot(${q.x} - r.x, ${q.z} - r.z) || 1, k = Math.max(0, l - 1.3) / l; await game.goto(r.x + (${q.x} - r.x) * k, r.z + (${q.z} - r.z) * k, Math.atan2(${q.x} - r.x, ${q.z} - r.z)); game.cam.yaw = Math.atan2(${q.x} - r.x, ${q.z} - r.z); })()`); s = await till(s => s.ask?.[1]?.startsWith('Hand over')); ok(!!s, 'hos kunden', s?.s ?? JSON.stringify(await st())); if (process.env.BILD) await shot('kunden' + i, true, 5); await key('KeyE'); await step(3); await key('KeyE', false); s = await till(s => s.n > i, 20); ok(!!s && s.m > m0, 'betalt', s && s.m - m0, 'dollar'); if (!s) break;
    }
    await ev('game.missions.quit()'); await step(20); s = await st(); ok(!s.on, 'passet är slut');
  }
  log(bad ? `${bad} FEL` : 'ALLT GRÖNT', 'SLUT');
};
