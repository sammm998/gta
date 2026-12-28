/** Slankare ritning. three går igenom alla värden för varje föremål varje bild, även för hus som aldrig rör sig. Här hoppas det över när inget har ändrats:
 *  samma plats, samma geometri och samma texturer. De värden som är gemensamma för hela bilden (kamera, ljus, tid) uppdateras ändå, en gång per ritning och material. */
import type { WebGPURenderer } from 'three/webgpu'; import { Matrix4, Vector3 } from 'three/webgpu'; import { Fn, mat4, modelWorldMatrix, renderGroup, uniform, vec4 } from 'three/tsl';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
const NONE = 0, SHARED = 1, FULL = 2;
export const SLIM = { on: true, full: 0, shared: 0, none: 0, /** För felsökning: sätts till en funktion som får veta varför ett föremål uppdateras. */ why: null as null | ((ro: any, r: string) => void), age: 0, /** Efter ett fel: allt räknas om från början nästa gång. */ forget(): void { SLIM.age++; } };
// Gäller bara stadens egna ytor (MeshStandardNodeMaterial) och skuggor. Helskärmsbilder, speglingarnas suddning och liknande har egna värden som ändras hela tiden och går den vanliga vägen, liksom material märkta userData.live.
// Egna uniform-värden i stadens material måste ligga i renderGroup (setGroup) eller TABS, annars når ändringar inte fram.
interface Mem { /** bilder sedan något ändrades */ n: number; /** formen som gällde. Byts den måste den nya skickas till grafikkortet, annars finns inget att rita och hela bilden kraschar. */ geo: N; ix: N; age: number; m: Float64Array; tex: N[]; val: N[]; ver: Int32Array; at: N[]; av: Int32Array; frame: number }
const read = (a: N): number => a.isInterleavedBufferAttribute ? a.data.version : a.version;
export function slim(r: WebGPURenderer): void {
  /* three skickar varje ändrat värde för sig. Grupperna är små: ett enda anrop med hela gruppen är mycket billigare. */
  const be = r.backend as N, ub = be.updateBinding?.bind(be); if (ub) be.updateBinding = (b: N): void => { if (b.updateRanges?.length > 1 && b.buffer?.byteLength <= 8192) b.clearUpdateRanges(); ub(b); };
  const nodes = (r as N)._nodes, binds = (r as N)._bindings; if (!nodes?.needsRefresh || !binds?.getForRender) return; const old = nodes.needsRefresh.bind(nodes), mem = new WeakMap<object, Mem>(), seen = new WeakMap<object, number>();
  const learn = (ro: N, s: Mem): void => { // efter en full uppdatering: kom ihåg vad som gällde
    const tex: N[] = []; for (const g of ro.getBindings() ?? []) for (const b of g.bindings) if (b.textureNode) tex.push(b.textureNode); s.tex = tex; s.val = tex.map(t => t.value); s.ver = Int32Array.from(tex, t => t.value?.version ?? 0); const at: N[] = [...ro.getAttributes()], ix = ro.getIndex?.(), o = ro.object; if (ix) at.push(ix); if (o.instanceMatrix) at.push(o.instanceMatrix); if (o.instanceColor) at.push(o.instanceColor); s.at = at; s.av = Int32Array.from(at, read); };
  nodes.needsRefresh = (ro: N): number => {
    const M = ro.material; if (!SLIM.on || !(M.isMeshStandardNodeMaterial || M.isShadowPassMaterial) || M.userData.live) return old(ro); const f = nodes.getNodeFrameForRender(ro), e = ro.object.matrixWorld.elements as number[]; let s = mem.get(ro);
    if (!s) { s = { n: 0, geo: ro.geometry, ix: ro.geometry.index, age: SLIM.age, m: new Float64Array(16), tex: [], val: [], ver: new Int32Array(0), at: [], av: new Int32Array(0), frame: 0 }; mem.set(ro, s); s.m.set(e); SLIM.full++; old(ro); return FULL; }
    let same = true; if (s.geo !== ro.geometry || s.ix !== ro.geometry.index || ro.attributes === null || s.age !== SLIM.age) { same = false; s.geo = ro.geometry; s.ix = ro.geometry.index; s.age = SLIM.age; s.m.set(e); SLIM.why?.(ro, 'ny form'); }
    if (same) for (let i = 0; i < 16; i++) if (s.m[i] !== e[i]) { same = false; s.m.set(e); SLIM.why?.(ro, 'flyttad'); break; }
    if (same) for (let i = 0; i < s.tex.length; i++) { const v = s.tex[i].value; if (v !== s.val[i] || (v?.version ?? 0) !== s.ver[i]) { same = false; SLIM.why?.(ro, 'textur ' + (v?.name || v?.constructor?.name)); break; } }
    if (same) for (let i = 0; i < s.at.length; i++) if (read(s.at[i]) !== s.av[i]) { same = false; SLIM.why?.(ro, 'data'); break; }
    if (!same) s.n = 0; if (s.n < 4) { s.n++; learn(ro, s); SLIM.full++; old(ro); return FULL; }
    const k = ro.getMonitor(); if (seen.get(k) !== f.renderId) { seen.set(k, f.renderId); SLIM.shared++; return SHARED; } SLIM.none++; return NONE; };
}
/** Vymatris med full noggrannhet långt från kartans mitt, utan att räknas om per föremål: kamerans plats delas i hela meter och rest, som dras bort var för sig. */
export function farView(r: WebGPURenderer): void {
  const G = renderGroup as never, u = (v: N, f: (c: N, s: N) => void): N => (uniform(v) as N).setGroup(G).onRenderUpdate(({ camera }: N, self: N) => { f(camera, self.value); });
  const hi = u(new Vector3(), (c, v) => { const e = c.matrixWorld.elements; v.set(Math.round(e[12]), Math.round(e[13]), Math.round(e[14])); }), lo = u(new Vector3(), (c, v) => { const e = c.matrixWorld.elements; v.set(e[12] - Math.round(e[12]), e[13] - Math.round(e[13]), e[14] - Math.round(e[14])); }), rot = u(new Matrix4(), (c, v) => { v.copy(c.matrixWorldInverse).setPosition(0, 0, 0); });
  const M = modelWorldMatrix as N; (r as N).contextNode.value.modelViewMatrix = (Fn(() => rot.mul(mat4(M.element(0), M.element(1), M.element(2), vec4(M.element(3).xyz.sub(hi).sub(lo), 1)))) as N)().toVar('narVy');
}
