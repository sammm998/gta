/** Konstmuseerna: varje tavla hänger på en vägg, går inte in i en annan, täcker ingen dörr, och finns som bild. */
import { existsSync } from 'node:fs'; import { describe, expect, it } from 'vitest'; import { MUSEER, museumPlan } from '../src/world/museum'; import { TAVLOR, tavla } from '../src/data/tavlor'; import type { HotelDef } from '../src/world/hotelkit';
const h = (like: string): HotelDef => ({ id: `museet_${like}`, like, kind: 'museum', name: like, sub: '', door: [0, 0, 0, -1, 25], y: 0, col: ['d9d2c2', '2a2d2f', 'ffecc8'], hp: 9, tow: [], pod: [] }) as unknown as HotelDef;
describe('målningarna', () => {
  it('finns som bild och har uppgifter', () => { const K = Object.keys(TAVLOR); expect(K.length).toBeGreaterThan(65); for (const id of K) { const t = tavla(id); expect(existsSync(`public/tex/museum/${id}.webp`), id).toBe(true); expect(t.w, id).toBeGreaterThan(.1); expect(t.w, id).toBeLessThan(7); expect(t.h, id).toBeGreaterThan(.1); expect(t.h, id).toBeLessThan(5); expect(t.text.length, id).toBeGreaterThan(20); expect(t.artist && t.title && t.year, id).toBeTruthy(); } });
  it('hänger alla någonstans', () => { const H = new Set(Object.keys(MUSEER).flatMap(k => (museumPlan(h(k)).tavlor ?? []).map(q => q.id))); expect(Object.keys(TAVLOR).filter(id => !H.has(id))).toEqual([]); });
});
describe.each(Object.keys(MUSEER))('museet %s', k => {
  const p = museumPlan(h(k)), T = p.tavlor!, I = p.ib, S = I.solids;
  it('tavlorna krockar inte och hänger fritt', () => {
    const fel: string[] = []; for (const [i, a] of T.entries()) { const n = [Math.sin(a.ry), Math.cos(a.ry)], t = [Math.cos(a.ry), -Math.sin(a.ry)]; if (a.y - a.h / 2 < .35) fel.push(`${a.id} går ner till ${(a.y - a.h / 2).toFixed(2)}`);
      for (const b of T.slice(i + 1)) { if (Math.cos(a.ry - b.ry) < .99) continue; const dx = b.x - a.x, dz = b.z - a.z; if (Math.abs(dx * n[0]! + dz * n[1]!) > .4) continue; if (Math.abs(dx * t[0]! + dz * t[1]!) < (a.w + b.w) / 2 + .1 && Math.abs(a.y - b.y) < (a.h + b.h) / 2) fel.push(`${a.id} och ${b.id} går ihop`); }
      /* bakom hela tavlan ska det finnas vägg: pröva båda kanterna och mitten */ for (const e of [-1, 0, 1]) { const u = (a.w / 2 + .14) * e, x = a.x + t[0]! * u - n[0]! * .15, z = a.z + t[1]! * u - n[1]! * .15; let d = 9; for (let j = 0; j < S.length; j += 6) { const X = S[j]!, Z = S[j + 1]!, ux = S[j + 2]! - X, uz = S[j + 3]! - Z; if (S[j + 5]! < a.y - .2 || S[j + 4]! > a.y) continue; const q = Math.max(0, Math.min(1, ((x - X) * ux + (z - Z) * uz) / (ux * ux + uz * uz || 1))); d = Math.min(d, Math.hypot(x - X - ux * q, z - Z - uz * q)); } if (d > .3) fel.push(`${a.id}: ingen vägg bakom kanten ${e} (${d.toFixed(2)} m)`); } }
    expect(fel).toEqual([]);
  });
});
