// Bilhandlarna: går det att gå in, står bilarna där, går varje bil att köpa på plats? HALL=bil37,bil89,bil90 BILD=1
module.exports = async ({ ev, step, key, shot, log }) => {
  const J = async s => JSON.parse(await ev(`JSON.stringify(${s})`)), paus = ms => new Promise(r => setTimeout(r, ms)), tap = async k => { await key(k); await step(1); await key(k, false); await step(2); };
  let fel = 0; const ok = (v, t) => { if (!v) fel++; log((v ? 'OK   ' : 'FEL  ') + t); return !!v; }; const vilja = async (s, n = 200) => { for (let t = 0; t < n; t++) { if (await ev(s)) return true; await step(2); await paus(90); } return false; };
  await ev('game.play()'); await ev('game.store.earn(90000000, "Prov")'); await step(4);
  const alla = await J("game.city.shops.filter(s => s.kind === 'bil').map(s => s.id)"), ids = process.env.HALL ? process.env.HALL.split(',') : alla;
  for (const id of ids) {
    const [x, z, nx, nz] = await J(`game.city.shops.find(s => s.id === '${id}').door`); await ev(`game.goto(${x + nx * 6}, ${z + nz * 6}, ${Math.atan2(-nx, -nz)})`);
    if (!ok(await vilja(`!!(game.inside.cur && game.inside.cur.h.id === '${id}')`, 260), id + ': rummet byggs')) continue; await ev(`(() => { const s = game.inside.cur; s.world(0, 0, 1.4, game.player.pos); game.player.yaw = s.yaw; game.cam.yaw = s.yaw; game.cam.snap(); })()`); ok(await vilja('game.inside.inside'), id + ': inne');
    const n = await ev("game.inside.cur.plan.ib.items.filter(i => i.key === 'bilkop').length"), syns = `[...Array(${n}).keys()].filter(i => game.owned.shown(i)).length`; ok(await vilja(`(${syns}) >= ${n}`, 100), `${id}: ${n} bilar till salu, visas: ` + await ev(syns)); if (process.env.BILD) await shot('hall_' + id);
    for (let i = 0; i < Math.min(n, +(process.env.ANTAL ?? 1)); i++) {
      const till = await ev(`(() => { const s = game.inside.cur, it = s.plan.ib.items.filter(i => i.key === 'bilkop')[${i}]; for (let a = 0; a < 24; a++) for (const d of [.9, .7, .5]) { const X = it.x + Math.cos(a / 24 * 6.283) * d * it.r, Z = it.z + Math.sin(a / 24 * 6.283) * d * it.r, v = s.world(X, 0, Z), p = { x: v.x, z: v.z }; game.col.push(p, v.y, .29); if (Math.hypot(p.x - v.x, p.z - v.z) < .02) { game.player.pos.copy(v); return true; } } return false; })()`);
      if (!ok(till, `${id}: bil ${i} går att gå fram till`)) continue; await step(3); const fraga = await ev('game.ask && game.ask[1]'), m0 = await ev('game.store.money'), g0 = await ev('game.owned.garage.length + game.owned.list?.length'); await tap('KeyE'); const L = await J("[...document.querySelectorAll('.panelruta button')].map(b => b.textContent)"); log(`  ${fraga}: ${L.join(' | ')}`);
      const k = await ev("(() => { const b = [...document.querySelectorAll('.panelruta button')].find(b => /^Buy/.test(b.textContent) && !b.disabled); if (!b) return ''; b.click(); return b.textContent; })()"); ok(k, `${id}: köper (${k})`); await step(10); const m1 = await ev('game.store.money'); ok(m1 < m0, `${id}: betalade ${m0 - m1}`); log('  ägda bilar: ' + await ev('JSON.stringify(game.store.d.cars?.map(c => c.type) ?? [])')); if (await ev('game.panel.open')) await ev('game.panel.close()'); await step(4);
    }
  }
  log(fel ? fel + ' FEL' : 'ALLT OK');
};
