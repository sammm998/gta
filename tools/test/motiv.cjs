// Tre motiv som i ägarens referensbilder (docs/ref/RIKTMARKEN.md): gata, trappa vid torg, motorväg. DEL=gata,torg,motorvag TID=14
module.exports = async ({ ev, step, shot, log }) => {
  const D = (process.env.DEL || 'gata,torg,motorvag').split(','), H = +(process.env.TID || 14); await ev(`game.play(); game.o.clock = false; game.eng.hour = ${H}`); await step(20);
  const at = async (x, z, yaw, cam = {}) => { await ev(`(() => { if (game.player.mode === 'car') game.player.out(); return game.goto(${x}, ${z}, ${yaw}); })()`); await ev(`game.eng.hour = ${H}; game.cam.yaw = ${yaw + (cam.dy ?? 0)}; game.cam.pitch = ${cam.pitch ?? -.06}; game.cam.snap(); game.eng.expo = 0`); };
  const P = JSON.parse(process.env.PLATS || '{}');
  if (D.includes('gata')) { const [x, z, a] = P.gata ?? [3107, -5763, -117 / 57.3]; await at(x, z, a, { dy: .12 }); await ev(`(() => { const s = Math.sin(${a}), c = Math.cos(${a}), q = game.garage.spawn('suv', ${x} + s * 11 + c * 2.6, ${z} + c * 11 - s * 2.6, ${a} + Math.PI, { color: [.75, .75, .73] }); q.wake?.(game.ph); window.M1 = q; })()`); await step(40); await shot('gata', true, 24); await ev('game.garage.remove(window.M1)'); }
  if (D.includes('torg')) { const [x, z, a] = P.torg ?? [-300, 560, 2.2]; await at(x, z, a, { dy: -.15, pitch: -.12 }); await step(60); await shot('torg', true, 24); }
  if (D.includes('motorvag')) { const [x, z, a] = P.vag ?? [-702, 5110, -179 / 57.3]; await at(x, z, a); await ev(`(() => { const c = game.garage.spawn('muskel', ${x}, ${z}, ${a}, { color: [.7, .68, .6] }); c.wake(game.ph); game.player.sit(c); game.cam.yaw = ${a}; game.cam.snap(); })()`); await step(150); await ev('game.eng.expo = 0'); await shot('motorvag', true, 24); }
  log('klart');
};
