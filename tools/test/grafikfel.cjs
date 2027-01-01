/* Klagar grafikkortet? Går in i hotell efter hotell, ut igen och vidare, ritar på riktigt och räknar felen från grafikkortet (WebGPU). Ska vara noll: ett fel per bild ger trasig eller svart skärm.
   Körs med oppen.cjs eller play.cjs: node tools/test/play.cjs "q=low&still" tools/test/grafikfel.cjs   HOTELL=bellagio,luxor,bellagio */
module.exports = async ({ ev, step, log }) => {
  await ev(`(() => { game.menu.hide?.(); game.play?.(); game.eye = null; if (!window.GFEL) { const o = game.eng.r.onError; game.eng.r.onError = i => { GFEL.push(String(i.message).replace(/\\s+/g, ' ').slice(0, 140)); o.call(game.eng.r, i); }; } window.GFEL = []; })()`);
  /* väntar in grafikkortet: i testmiljön tar en bild flera sekunder, annars växer kön */ const rita = async n => { for (let i = 0; i < n; i++) await ev('(async () => { game.blind = false; game.loop(1 / 30); await game.eng.r.backend.device?.queue.onSubmittedWorkDone(); await new Promise(r => setTimeout(r, 20)); })()'); }; let fel = 0, forra = 0;
  const kolla = async n => { const g = await ev('GFEL.length'), d = g - forra; forra = g; if (d) fel++; log(d ? 'FEL ' : 'OK  ', n, d ? `${d} grafikfel: ${await ev('GFEL[GFEL.length - 1]')}` : ''); };
  for (const h of (process.env.HOTELL || 'bellagio,luxor,bellagio').split(',')) {
    const D = JSON.parse(await ev(`JSON.stringify(game.city.defs.filter(d => d.id === '${h}').map(d => [...d.door.slice(0, 4), d.y])[0])`)), [x, z, nx, nz] = D, a = Math.atan2(-nx, -nz);
    await ev(`game.goto(${x + nx * 6}, ${z + nz * 6}, ${a})`); await rita(3); await kolla(`${h}: utanför`);
    for (let i = 0; i < 90 && !(await ev(`(game.inside.lob?.h?.id === '${h}' && game.inside.lob.ready && !!game.inside.lob.gl) || (game.inside.cur?.h?.id === '${h}' && !!game.inside.cur.gl)`)); i++) { await step(4); await new Promise(r => setTimeout(r, 60)); }
    const D0 = `game.city.defs.find(d => d.id === '${h}')`, gl = async n => { for (let i = 0; i < 60 && !(await ev('!!game.inside.cur?.gl')); i++) { await step(2); await new Promise(r => setTimeout(r, 60)); } await rita(3); log('    ', `inne: ${await ev('game.inside.inside')}, studsljus: ${await ev('!!game.inside.cur?.gl')}`); await kolla(`${h}: ${n}`); };
    await ev(`game.inside.goLobby(${D0}, 0, 14, Math.PI)`); await rita(1); await gl('lobbyn'); await ev(`game.inside.goRoom(${D0}, 7)`); await rita(1); await gl('våningen'); await ev(`game.inside.goLobby(${D0}, 0, 14, Math.PI)`); await rita(1); await gl('lobbyn igen');
    await ev('game.goto(-33, -900, 0)'); await rita(3); await kolla(`${h}: har åkt därifrån`);
  }
  await ev('game.blind = false'); log(fel ? `${fel} FEL` : 'ALLT OK');
};
