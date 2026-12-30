// Försvinner någons överkropp? Kontrollerar benen hos alla människor i bild, varje bildruta. OUT=mapp, DEL=resa,vild,bil. FEL=1 = provar att provet självt märker en trasig figur.
module.exports = async ({ ev, step, key, shot, log }) => {
  let fel = 0; const D = (process.env.DEL || 'resa,vild,bil').split(','), ok = (n, v, x = '') => { log(v ? 'OK  ' : 'FEL ', n, x); if (!v) fel++; };
  await ev(`(() => { const g = game; g.play(); g.o.clock = false; g.input.locked = true; g.eng.hour = 15; window.K = { rutor: 0, folk: 0, fel: {}, larm: [], lagen: {} };
    const M = new (g.eng.camera.matrixWorld.constructor)(), V = g.player.pos.constructor, a = new V(), b = new V(), t = g.guard.tell.bind(g.guard); g.guard.tell = m => { K.larm.push(m.slice(0, 120)); t(m); };
    window.titta = () => { K.rutor++; const p = g.player; K.lagen[p.mode] = (K.lagen[p.mode] || 0) + 1; for (const f of g.figs.list) if (f.seen) { K.folk++; let bad = 0; for (const n of f.rig.names) for (const v of g.figs.matrix(f, n, M).elements) if (!Number.isFinite(v)) { bad++; break; } const h = bad ? 0 : g.figs.bone(f, 'head', a).distanceTo(g.figs.bone(f, 'pelvis', b)); if (bad || h < .3 || h > .9) { const k = (f === p.fig ? 'Cole ' + p.mode : f.kind) + (bad ? ' trasiga ben ' + bad : ' huvud ' + h.toFixed(2)); K.fel[k] = (K.fel[k] || 0) + 1; } } };
    window.kor = async (n, dt) => { g.blind = true; for (let i = 0; i < n; i++) { g.loop(typeof dt === 'function' ? dt(i) : dt); titta(); if (i % 20 === 19) await new Promise(r => setTimeout(r)); } g.blind = false; }; })()`);
  const kor = (n, dt = '1/60') => ev(`kor(${n}, ${dt})`), vild = 'i => { const u = Math.random(); return u < .12 ? 0 : u < .16 ? 1e-6 : u < .24 ? .1 : 1 / 60; }';
  const slut = async n => { const r = JSON.parse(await ev('JSON.stringify(K)')); ok(n + ': alla kroppar hela', !Object.keys(r.fel).length, JSON.stringify(r.fel)); ok(n + ': skydden behövde inte rycka in', !r.larm.length, r.larm.join(' | ')); log('    ', r.rutor, 'bildrutor,', r.folk, 'kroppar kontrollerade, lägen', JSON.stringify(r.lagen)); };
  if (process.env.FEL) { await kor(10); await ev('game.player.fig.pose.E.fill(NaN, 6, 9); game.figs.update = (u => function (c) { u.call(this, c); this.matrix(game.player.fig, "head", game.eng.camera.matrixWorld.clone()); })(game.figs.update); 0'); await kor(2); await slut('avsiktligt fel'); return; }
  if (D.includes('resa')) { await kor(5); await key('KeyW', true); await kor(20); await ev('game.goto(20, 330, 0)'); await kor(30); ok('resa: Cole går', await ev('game.player.speed > 1')); await slut('resa med W nere'); await shot('resa', false, 1); await key('KeyW', false); }
  if (D.includes('vild')) {
    await ev(`(() => { const g = game, q = g.store; for (const id of ['pistol', 'gevar', 'slagtra', 'kniv', 'hagel']) try { g.arms.give?.(id); } catch { /* finns inte */ } })()`);
    const K = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ShiftLeft', 'Space', 'KeyC', 'Digit1', 'Digit2', 'Digit3']; for (let i = 0; i < 26; i++) { const on = K.filter(() => Math.random() < .35); for (const k of on) await key(k, true); await ev(`(() => { const I = game.input; I.dx = Math.random() * 900 - 450; I.dy = Math.random() * 400 - 200; if (Math.random() < .3) game.player.swing = 0; if (Math.random() < .08) game.player.fall(.6); game.player.health = 1; })()`); await kor(30, vild); for (const k of on) await key(k, false); }
    for (const o of ['cole', ...(await ev('Object.keys(game.wear.constructor && window.OUTFIT || {})').catch(() => []))].slice(0, 3)) { await key('KeyW', true); await ev(`game.wear.dress('${o}', false)`); await kor(15, vild); await key('KeyW', false); }
    await kor(60); await shot('vild', false, 3); await slut('vilda tangenter');
  }
  if (D.includes('bil')) {
    for (const kind of ['sedan', 'mc']) { const h = await ev(`(() => { const p = game.player.pos, c = game.garage.spawn('${kind}', p.x + 3, p.z, 0, {}); if (!c) return 0; c.owned = true; c.wake(game.ph); window.T = c; game.board(c); return 1; })()`).catch(e => String(e).slice(0, 200)); if (h !== 1) { log('    ', kind, h); continue; }
      for (let i = 0; i < 12 && await ev('game.player.mode') !== 'car'; i++) await kor(25); ok(kind + ': sitter i', await ev('game.player.mode') === 'car'); await key('KeyW', true); await key('KeyA', true); await kor(80, vild); await shot(kind, false, 3); await key('KeyW', false); await key('KeyA', false); await key('Space', true); await kor(80); await key('Space', false); await ev('T.vel && T.speed && 0'); await key('KeyF', true); await kor(1); await key('KeyF', false); await kor(120, vild); }
    await slut('i och ur fordon');
  }
  if (fel) throw new Error(fel + ' fel');
};
