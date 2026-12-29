// Dåligt nät: var tredje kartfil misslyckas, servern är borta en stund och en arbetartråd dör. Kartan ska laga sig själv.
// node tools/test/play.cjs "q=low&still" tools/test/natfel.cjs 480 270   (felen HTTP/console räknas inte, bara slutraden)
module.exports = async ({ page, ev, step, key, shot, log }) => {
  let fel = 0, n = 0, bort = 0, lage = 'var3'; const ok = (c, t) => { log((c ? 'OK   ' : 'FEL  ') + t); if (!c) fel++; };
  await page.context().route(/\/world\/(c|walk)\/.*\.bin/, r => { n++; if (lage === 'borta' || lage === 'var3' && n % 3 === 0) { bort++; return r.abort(); } return r.continue(); });
  await ev('game.play(); game.o.clock = false; game.eng.hour = 15'); await step(20);
  /* kvarteren runt spelaren som borde finnas men saknas */ const hal = () => ev(`(() => { const w = game.eng.world, p = game.player.pos, L = []; for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const k = (Math.floor(p.x / 500) + i) + '_' + (Math.floor(p.z / 500) + j); if (w.have.has(k) && !w.chunks.has(k)) L.push(k); } return L.length; })()`);
  const vanta = async (sek) => { for (let t = 0; t < sek && await hal(); t++) { await step(6); await new Promise(r => setTimeout(r, 1000)); } return hal(); };
  await ev('game.goto(1104, -2700, 0)'); await step(10); ok(!(await hal()), `var tredje fil misslyckas: inga hål efter resan (${bort} av ${n} filer stoppade)`);
  await ev('game.goto(2609, -6190, 0)'); await step(10); ok(!(await hal()), `en resa till: inga hål (${bort} av ${n} stoppade)`);
  lage = 'borta'; const t0 = Date.now(); setTimeout(() => { lage = 'bra'; }, 9000); await ev('game.goto(-420, 2400, 0)'); await step(10); ok(!(await vanta(40)), `servern borta i 9 s: kartan hel efter ${((Date.now() - t0) / 1000).toFixed(0)} s (${bort} av ${n} stoppade)`);
  await ev('(() => { const w = game.eng.world; w.workers.forEach(k => k.onerror({ message: "prov", preventDefault() {} })); })()'); await ev('game.goto(-3300, 1200, 0)'); await step(10); ok(!(await vanta(40)), 'alla arbetartrådar dör: nya tar över');
  await shot('natfel'); log(fel ? `fel totalt ${fel}` : 'ALLT OK'); if (fel) throw new Error(fel + ' fel');
};
