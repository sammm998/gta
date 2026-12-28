import type { Engine } from './engine'; import { setModelRenderer } from './gfx/models'; import { Scatter } from './world/scatter'; import { City } from './world/city'; import { G, lfData, lfTex } from './gfx/globals';
/** Extra innehåll i kontrollvyn (figurer, fordon, hotell). Fylls på vartefter delarna byggs. */
export async function extra(e: Engine): Promise<void> {
  setModelRenderer(e.r); const s = new Scatter(e.world, e.q); e.scene.add(s.field.group); await s.init(); const c = new City(e.scene, e.world), t0 = performance.now(); await c.init(); console.info('hotell', c.all.length, 'på', Math.round(performance.now() - t0), 'ms'); let last = 0;
  const w = window as never as { onView: () => void; scat: Scatter; city: City }; w.onView = () => { const t = G.time.value; s.field.update(e.camera); c.update(t, Math.max(0, t - last), e.camera); last = t; }; w.scat = s; w.city = c; (window as never as { dbg: unknown }).dbg = { G, lfData, lfTex };
}
