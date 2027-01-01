/** Nya saker får aldrig stoppa spelet. Två regler:
 *  1. Grafikprogram byggs vid sidan av. Föremålet syns när programmet är klart, i stället för att hela bilden står still.
 *  2. Former skickas till grafikkortet i små portioner per bildruta. Det som inte hinns med ritas någon ruta senare, närmast först.
 *  Allt som finns i staden från början skickas bakom laddningsbilden. */
import { type BufferGeometry, type Mesh, type Object3D, type WebGPURenderer } from 'three/webgpu'; import { errText, HEAL } from './heal'; import { SLIM } from './slim';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
export const LIVE = { /** av under laddningen: då finns ingen gräns */ limit: false, /** > 0: allt ska vara färdigt direkt (engångsbilder) */ sync: 0, /** ms per ruta för nya föremål och för deras skuggor */ ms: 4, shade: 1.6, /** byte per ruta */ bytes: 2.5e6, /** ritade bildrutor */ frames: 0, waiting: 0, made: 0, skipped: 0, /** senaste programmet: namn och tid */ last: '', lastMs: 0, lastAt: -1e9, sent: 0 };
let R: N = null, jobs: Promise<unknown>[] = [], spent = 0, shade = 0, sent = 0; const met = new WeakMap<object, Set<number>>();
interface Load { m: Mesh[]; i: number; done: () => void; stop: (() => boolean) | undefined } const queue: Load[] = [];
const sizeOf = (g: BufferGeometry): number => { let n = g.index?.array.byteLength ?? 0; for (const k in g.attributes) { const a = g.attributes[k] as N; n += (a.array ?? a.data?.array)?.byteLength ?? 0; } return n; };
export function live(r: WebGPURenderer): void {
  R = r; const P = R._pipelines, get = P.getForRender.bind(P), real = R._renderObjectDirect; if (!real || !get) return;
  /* Ett föremål som inte går att rita hoppas över. Felet får aldrig avbryta hela bilden (då blir skärmen svart). */
  const bad = new WeakMap<object, number>(), direct = { call(_r: N, o: N, m: N, s: N, c: N, l: N, g: N, cl: N, p: N): void {
    const n = bad.get(o) ?? 0; if (n > 30) return; const d = R._callDepth; try { real.call(R, o, m, s, c, l, g, cl, p); } catch (e) { /* fel längre in än här: hela rutan görs om (gfx/heal.ts) */ if (R._callDepth !== d) throw e; bad.set(o, n + 1); HEAL.objects++; SLIM.forget(); if (!n) HEAL.tell(`object ${o.name || o.type} ${m.name || m.type}: ${errText(e)}`); } } };
  P.updateForRender = (ro: N): void => { if (LIVE.sync || ro.object.isQuadMesh) { get(ro); return; } get(ro, { push(p: Promise<unknown>) { const t = performance.now(), n = ro.material.name || ro.material.type; LIVE.waiting++; LIVE.made++; const q = p.then(() => { LIVE.waiting--; LIVE.last = n; LIVE.lastAt = performance.now(); LIVE.lastMs = LIVE.lastAt - t; }); jobs.push(q); if (jobs.length > 400) jobs = jobs.slice(-200); } }); };
  const draw = function (this: N, o: N, m: N, s: N, c: N, l: N, g: N, cl: N, p: N): void {
    if (LIVE.sync || o.isQuadMesh) { direct.call(R, o, m, s, c, l, g, cl, p); return; } const sh = !!m.isShadowPassMaterial, k = m.id * 2 + (sh ? 1 : 0); let q = met.get(o);
    /* userData.must: true = vänta aldrig, 1 = vänta bara med skuggan. */ /* Det som ritats utan gräns (bakom svart skärm) är redan känt när gränsen slås på. */ if (!LIVE.limit) { if (!q) met.set(o, q = new Set()); q.add(k); direct.call(R, o, m, s, c, l, g, cl, p); return; } if (q?.has(k)) { direct.call(R, o, m, s, c, l, g, cl, p); return; }
    if (((sh ? shade > LIVE.shade : spent > LIVE.ms) || sent > LIVE.bytes) && !(o.userData.must === true || o.userData.must === 1 && !sh)) { LIVE.skipped++; return; } if (!q) met.set(o, q = new Set()); q.add(k);
    const t = performance.now(); if (!R._geometries.has(o.geometry)) sent += sizeOf(o.geometry); direct.call(R, o, m, s, c, l, g, cl, p); const d = performance.now() - t; if (sh) shade += d; else spent += d; };
  if (R._handleObjectFunction === real) R._handleObjectFunction = draw; R._renderObjectDirect = draw;
}
const send = (m: Mesh): number => { const g = m.geometry, G = R._geometries; if (!g || G.has(g)) return 0; G.initGeometry(g); for (const k in g.attributes) { const a = g.attributes[k] as N; G.updateAttribute(a, a.isStorageBufferAttribute || a.isStorageInstancedBufferAttribute ? 3 : 1); } if (g.index) G.updateAttribute(g.index, 2); return sizeOf(g); };
const meshes = (o: Object3D): Mesh[] => { const L: Mesh[] = []; o.traverse(q => { const m = q as Mesh; if (m.isMesh && m.geometry && !R._geometries.has(m.geometry)) L.push(m); }); return L; };
/** Skickar allt i o till grafikkortet i bakgrunden och ropar sedan done. Under laddningen sker det direkt. */
export function stage(o: Object3D, done: () => void, stop?: () => boolean): void { if (!R || !LIVE.limit) { done(); return; } queue.push({ m: meshes(o), i: 0, done, stop }); }
/** En gång per bildruta: nollställer gränserna och skickar nästa portion. */
export function feed(): void {
  LIVE.frames++; LIVE.sent = sent; spent = shade = sent = 0; if (!queue.length) return; const t = performance.now(); while (queue.length) { const q = queue[0]!; if (q.stop?.()) { queue.shift(); continue; } while (q.i < q.m.length) { sent += send(q.m[q.i++]!); if (sent > LIVE.bytes * .7 || performance.now() - t > 2.5) return; } queue.shift(); q.done(); return; }
}
/** Bakom svart skärm behövs inga portioner: allt som väntar läggs in direkt. */
export function drain(): void { while (queue.length) { const q = queue.shift()!; if (!q.stop?.()) q.done(); } }
/** Bakom laddningsbilden: skickar allt som redan finns. */
export async function sendAll(o: Object3D): Promise<number> { if (!R) return 0; let n = 0, k = 0; for (const m of meshes(o)) { const b = send(m); n += b; k += b; if (k > 1.2e7) { k = 0; await new Promise(r => setTimeout(r)); } } return n; }
/** Väntar tills alla påbörjade grafikprogram är klara. */
export async function settled(step?: (left: number) => void): Promise<void> { while (jobs.length) { const L = jobs; jobs = []; let left = L.length; await Promise.all(L.map(p => p.then(() => step?.(--left)))); } }
/** Kör f (en engångsbild) tills alla dess grafikprogram finns. f körs om när de är klara. */
export async function whole<T>(f: () => T, drop?: (t: T) => void): Promise<T> { const n = LIVE.made, l = LIVE.limit; LIVE.limit = false; let o: T; try { o = f(); } finally { LIVE.limit = l; } if (LIVE.made === n && !LIVE.waiting) return o; await settled(); drop?.(o); LIVE.limit = false; try { return f(); } finally { LIVE.limit = l; } }
export const now = <T>(f: () => T): T => { LIVE.sync++; try { return f(); } finally { LIVE.sync--; } };
