// Läcker spelet minne? Hoppar runt mellan samma platser flera varv och skriver minnet: heap = JS, buff = stora tabeller, tex/geo = det som ligger på grafikkortet. VARV=3 BLIND=1 (utan ritning)
module.exports = async ({ page, ev, step, log }) => {
  await ev('game.play()'); await step(20); const c = await page.context().newCDPSession(page), P = [[-33, 156, 'strip'], [4600, -2600, 'öster'], [-1900, -6100, 'centrum'], [-11185, -4879, 'väster'], [210, 3700, 'flygplats']], n = +(process.env.VARV || 3), rad = []; let bas = 0;
  for (let v = 0; v < n; v++) for (const [x, z, namn] of P) {
    await ev(`game.jump({ x: ${x}, z: ${z}, name: 'x', cat: '' })`); for (let t = 0; t < 300 && await ev('!!game.cutscene'); t++) { await step(4); await new Promise(r => setTimeout(r, 80)); } if (!process.env.BLIND) await ev(`(async () => { for (let i = 0; i < 3; i++) { game.loop(1 / 60); await new Promise(r => setTimeout(r, 30)); } await game.eng.r.backend?.device?.queue.onSubmittedWorkDone(); })()`);
    await c.send('HeapProfiler.collectGarbage'); const h = await c.send('Runtime.getHeapUsage'), g = await ev(`(() => { const m = game.eng.r.info.memory; return [m.geometries, m.textures, game.col.cells.size, game.eng.scene.children.length]; })()`), M = q => Math.round(q / 1048576); rad.push([v, namn, M(h.usedSize), M(h.backingStorageSize ?? 0), ...g]); log(`varv ${v} ${namn.padEnd(10)} heap ${M(h.usedSize)} MB  buff ${M(h.backingStorageSize ?? 0)} MB  geo ${g[0]} tex ${g[1]} kvarter ${g[2]} scen ${g[3]}`); if (v === 1) bas = Math.max(bas, rad.at(-1)[2] + rad.at(-1)[3]);
  }
  const sist = Math.max(...rad.filter(r => r[0] === n - 1).map(r => r[2] + r[3])); log((n < 3 || sist < bas * 1.08 ? 'ALLT OK' : 'FEL läcker') + `: varv 2 högst ${bas} MB, sista varvet högst ${sist} MB`);
};
