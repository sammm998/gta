/* Ovation Hollywood (Los Angeles): gå från gatan upp för trappan till gården, ut på terrassen, genom teaterns pelarhall ner till gatan igen, och in genom varje butiksdörr.
   Körs med oppen.cjs eller play.cjs: node tools/test/play.cjs "city=la&q=low&still" tools/test/ovation.cjs   DEL=gang,dorr  BUTIK=ovbio */
const T = [.9063, .4226], Y = [-.4226, .9063], ax = (t, s) => [-68.5 + T[0] * t + Y[0] * s, -82 + T[1] * t + Y[1] * s];
module.exports = async ({ ev, step, key, log }) => { const DEL = (process.env.DEL || 'gang,dorr').split(',');
  await ev('game.menu.hide?.(), game.play?.(), game.eye = null, game.o.clock = false, game.eng.hour = 15, game.blind = true'); let fel = 0; const Y0 = 117.5;
  const mot = async (x, z, max = 80) => { await key('KeyW'); let n = 0, d = 9; while (n++ < max * 6 && d > .7) { d = await ev(`(() => { const p = game.player.pos, dx = ${x} - p.x, dz = ${z} - p.z; game.player.yaw = game.cam.yaw = Math.atan2(dx, dz); return Math.hypot(dx, dz); })()`); await step(4, 1 / 30); } await key('KeyW', false); return ev('[game.player.pos.x, game.player.pos.y, game.player.pos.z].map(v => +v.toFixed(2))'); };
  if (DEL.includes('gang')) {
    await ev('game.goto(-99, -6, Math.PI - .44)'); const V = [['trappans fot', ...ax(-1, 71.5), -.5], ['halva trappan', ...ax(-1, 64), 2.42], ['trappans topp', ...ax(-1, 55), 5.4], ['gården', ...ax(0, 2), 5.4], ['genom bågen', ...ax(0, -30), 5.4], ['terrassen', ...ax(0, -63), 5.4], ['tillbaka', ...ax(0, -5), 5.4], ['till teatern', -99, -72.5, 5.4], ['vilplanet', -134, -71, 5.4], ['röda trappan', -134, -60, 3], ['pelarhallen', -134, -40, .09], ['ut på gatan', -134, -8, -.1]];
    for (const [n, x, z, y] of V) { const p = await mot(x, z), d = Math.hypot(p[0] - x, p[2] - z), dy = p[1] - Y0 - y, ok = d < 1.2 && Math.abs(dy) < .9; if (!ok) fel++; log(`${ok ? 'ok ' : 'FEL'} ${n}: ${p} höjd över gatan ${(p[1] - Y0).toFixed(2)}`); }
    /* räcket på terrassen håller */ { const [x, z] = ax(0, -62); await ev(`game.player.teleport(${x}, ${z}, 0, ${Y0 + 6})`); await step(4); const [tx, tz] = ax(0, -75), p = await mot(tx, tz, 4); const ok = p[1] > Y0 + 5; if (!ok) fel++; log(`${ok ? 'ok ' : 'FEL'} räcket: ${p}`); }
    /* en resa på kartan till gården hamnar på golvet, inte under */ for (const [t, s] of [[3, 3], [-9, -9], [0, 40], [0, -45]]) { const [x, z] = ax(t, s); await ev(`game.goto(${x}, ${z}, 0)`); await step(6); const y = await ev('game.player.pos.y'), ok = Math.abs(y - Y0 - 5.4) < .2; if (!ok) fel++; log(`${ok ? 'ok ' : 'FEL'} resa till gården ${t},${s}: höjd ${(y - Y0).toFixed(2)}`); }
  }
  if (DEL.includes('dorr')) { const spar = process.env.DEL; process.env.DEL = 'dorr'; fel += await require('./landmarke.cjs')({ ev, step, key, log, tyst: true }); if (spar === undefined) delete process.env.DEL; else process.env.DEL = spar; }
  await ev('game.blind = false'); log(fel ? `${fel} FEL` : 'ALLT OK');
};
