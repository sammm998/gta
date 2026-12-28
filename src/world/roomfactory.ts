/** Beställer rum från bakgrundstråden. Går den inte att använda byggs rummet på plats i stället. */
import { Object3D } from 'three/webgpu'; import { bakePlan, type Baked } from './roombake'; import { makePlan, type Ask } from './roomplan'; import { DRY } from './dry'; import type { Plan } from './lobby';
let w: Worker | null | undefined, id = 0; const wait = new Map<number, { ok: (b: Baked) => void; no: (e: Error) => void }>();
function worker(): Worker | null { if (w !== undefined) return w; try { w = new Worker(new URL('./roomWorker.ts', import.meta.url), { type: 'module' }); w.onmessage = (e: MessageEvent<{ id: number; o?: Baked; error?: string }>) => { const q = wait.get(e.data.id); wait.delete(e.data.id); if (e.data.o) q?.ok(e.data.o); else q?.no(new Error(e.data.error)); }; w.onerror = e => { console.warn('rumsbyggaren', e.message); w = null; for (const q of wait.values()) q.no(new Error(e.message)); wait.clear(); }; } catch (e) { console.warn('rumsbyggaren', e); w = null; } return w; }
/** Bara det som går att skicka till en annan tråd. */
const plain = <T extends object>(h: T): T => Object.fromEntries(Object.entries(h).filter(([, v]) => typeof v !== 'function' && !(v instanceof Object3D))) as T;
/** Ger planen direkt och formerna så snart de är klara. */
export function order(q: Ask): { plan: Plan; baked: Promise<Baked> } {
  const W = worker(), here = (): Baked => bakePlan(makePlan(q)); if (!W) { const plan = makePlan(q); return { plan, baked: Promise.resolve(bakePlan(plan)) }; }
  let plan: Plan; DRY.on = true; try { plan = makePlan(q); } finally { DRY.on = false; } const n = ++id;
  const baked = new Promise<Baked>((ok, no) => { wait.set(n, { ok, no }); try { W.postMessage({ id: n, q: { ...q, h: plain(q.h) } }); } catch (e) { wait.delete(n); no(e as Error); } }).catch(e => { console.warn('rummet byggs på plats', e); return here(); }); return { plan, baked };
}
