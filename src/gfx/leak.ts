/** Minnesläcka i three: varje föremål som ritats sparas för alltid (en mängd i renderaren och en lyssnare på det delade materialet), även när det tagits bort ur världen.
 *  Med dem följer hela formen, flera MB per kvarter. Efter en stunds körning blev fliken full, och då kan skärmen bli svart.
 *  Här städas de bort: genast när formen kastats (`geometry.dispose()`), eller när föremålet varit borttaget ur scenen i två minuter.
 *  Grafikprogrammen behålls (de är få), annars skulle de byggas om med hack när samma sorts sak dyker upp igen. */
import type { Object3D, WebGPURenderer } from 'three/webgpu';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
export const LEAK = { /** städade hittills */ freed: 0, /** ritade föremål som three minns nu */ held: 0, sweep: (_now: number): void => { /* sätts av leak() */ } };
/** Hur länge något får vara borta innan det glöms (ms). Rum man nyss lämnat ska gå att gå in i igen utan omtag. */
const GONE = 120000, SCAN = 400, DROP = 120;
const top = (o: Object3D): Object3D => { let q = o; while (q.parent) q = q.parent; return q; };
export function leak(r: WebGPURenderer): void {
  const R = r as N, O = R._objects, P = R._pipelines, M = R._nodes; if (!O?.createRenderObject || !O._renderObjects || !P || !M) return; const make = O.createRenderObject.bind(O), all = O._renderObjects as Set<N>, old: [N, N][] = [], away = new WeakMap<object, number>(), inn = new WeakSet<object>(), pinned = new WeakSet<object>(); let walk: Iterator<N> | null = null;
  O.createRenderObject = (...a: N[]): N => {
    const o = make(...a), was = o.onGeometryDispose as () => void; if (o.scene?.isScene && top(o.object) === o.scene) inn.add(o);
    o.geometry.removeEventListener('dispose', was); o.onGeometryDispose = () => { was(); old.push([o, o.geometry]); }; o.geometry.addEventListener('dispose', o.onGeometryDispose); return o;
  };
  /** Behåll programmen: räknaren för hur många som använder dem får aldrig bli noll. */
  const pin = (x: N): void => { if (x && typeof x.usedTimes === 'number' && !pinned.has(x)) { x.usedTimes++; pinned.add(x); } };
  const drop = (o: N): void => { if (!all.has(o)) return; const s = M.has(o) ? M.get(o).nodeBuilderState : null, p = P.has(o) ? P.get(o).pipeline : null; pin(s); if (p) { pin(p); pin(p.vertexProgram); pin(p.fragmentProgram); } if (!s) o._bindings ??= []; o.dispose(); LEAK.freed++; };
  LEAK.sweep = now => {
    for (let n = Math.min(DROP, old.length); n > 0; n--) { const [o, g] = old.pop()!; /* bytt form på något som finns kvar: behåll */ if (o.geometry === g && (o.object.geometry === g || !inn.has(o) || top(o.object) !== o.scene)) drop(o); }
    LEAK.held = all.size; walk ??= all.values(); for (let i = 0, n = 0; i < SCAN && n < DROP; i++) { const q = walk.next(); if (q.done) { walk = null; break; } const o = q.value as N; if (!inn.has(o)) { if (o.scene?.isScene && top(o.object) === o.scene) inn.add(o); continue; } if (top(o.object) === o.scene) { away.delete(o); continue; } const t = away.get(o); if (t === undefined) away.set(o, now); else if (now - t > GONE) { away.delete(o); drop(o); n++; } }
  };
}
