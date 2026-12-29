// Superbilarna: stiga in, köra, toppfart, bild utifrån, och hur ofta de syns i trafiken. DEL=kor,trafik BIL=kil,hyper BILD=1
module.exports = async ({ ev, step, key, shot, log }) => {
  const J = async s => JSON.parse(await ev(`JSON.stringify(${s})`)), D = (process.env.DEL ?? 'kor,trafik').split(','), paus = ms => new Promise(r => setTimeout(r, ms));
  let fel = 0; const ok = (v, t) => { if (!v) fel++; log((v ? 'OK   ' : 'FEL  ') + t); return !!v; }, tap = async k => { await key(k); await step(1); await key(k, false); await step(2); };
  await ev('game.play()'); await step(6); const alla = ['kil', 'fiamma', 'hyper', 'gt', 'monark', 'koloss'], bilar = process.env.BIL ? process.env.BIL.split(',') : alla;
  for (let t = 0; t < 120 && !(await ev(`${JSON.stringify(alla)}.every(k => game.vehs.has(k))`)); t++) { await step(2); await paus(150); } ok(await ev(`${JSON.stringify(alla)}.every(k => game.vehs.has(k))`), 'alla sex modellerna laddade');
  const [X, Z, Y] = process.env.PLATS ? JSON.parse(process.env.PLATS) : [4, 150, Math.PI]; await ev('game.traffic.density = 0');
  if (D.includes('kor')) for (const k of bilar) {
    await ev(`(() => { const p = game.player; if (p.car) { const c = p.car; p.release(c); p.car = null; p.mode = 'foot'; game.garage.remove(c); } p.teleport(${X} + 2.2, ${Z}); const c = game.garage.spawn('${k}', ${X}, ${Z}, ${Y}, {}); c.owned = true; window.T = c; c.wake(game.ph); })()`); await step(20);
    const m = await J(`(({ label, power, mass }) => ({ label, power, mass }))(game.vehs.meta('${k}'))`), fraga = await ev('game.ask && game.ask[1]'); await tap('KeyF'); for (let i = 0; i < 40 && await ev("game.player.mode !== 'car'"); i++) await step(6); if (!ok(await ev("game.player.mode === 'car' && game.player.car === window.T"), `${k} (${m.label}): stiger in (${fraga})`)) continue;
    await key('KeyW'); let t100 = 0, topp = 0; for (let i = 0; i < 90; i++) { await step(4); const v = await ev('window.T.speed * 3.6'); topp = Math.max(topp, v); if (!t100 && v >= 100) t100 = (i + 1) * 4 / 30; if (t100 && i > 45) break; } await key('KeyW', false); ok(t100 > 2.2 && t100 < 6.5, `${k}: 0–100 km/h på ${t100.toFixed(1)} s, nådde ${Math.round(topp)} km/h`);
    if (process.env.BILD) await shot('super_' + k);
  }
  if (D.includes('trafik')) { await ev(`(() => { const p = game.player; if (p.car) { const c = p.car; p.release(c); p.car = null; p.mode = 'foot'; game.garage.remove(c); } p.teleport(${X} + 12, ${Z}); game.traffic.density = 1; })()`); const sett = {}; for (let i = 0; i < 40; i++) { await step(20); for (const k of await J("[...game.garage.cars].map(c => c.veh.kind)")) sett[k] = 1; } const L = await J("[...game.garage.cars].map(c => c.veh.kind)"); log('  bilar runt spelaren: ' + L.length + ', sorter sedda: ' + Object.keys(sett).join(' ')); ok(alla.some(k => sett[k]), 'superbil i trafiken eller parkerad'); }
  log(fel ? fel + ' FEL' : 'ALLT OK');
};
