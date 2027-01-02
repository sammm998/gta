import { describe, expect, it } from 'vitest'; import { SLAG, SLAGDATA, SLAGRAD, skyltnamn, slagAv, slagruta } from '../src/world/butiksslag';
/** Skylten och skyltfönstret hör ihop: samma slag av butik, aldrig två likadana bredvid varandra. */
describe('butiksslag', () => {
  it.skipIf(!process.env.STAD)('varje slag har flera namn, och namnet är av rätt slag', () => { const sedda = new Map<string, Set<string>>(); for (let f = 0; f < 256; f += 3) for (let s = 0; s < 9; s++) for (const k of [0, 1, 2, 3, 4, 5, 6, 7, 1234, 99991]) { const n = skyltnamn(f, s, k), t = SLAGRAD[slagruta(f, s)]!; expect(slagAv(n), n).toBe(t); (sedda.get(t) ?? sedda.set(t, new Set()).get(t)!).add(n); } for (const t of SLAG) expect(sedda.get(t)?.size ?? 0, t).toBeGreaterThanOrEqual(3); });
  it('två fönster bredvid varandra är olika', () => { for (let f = 0; f < 256; f++) for (let s = 0; s < 12; s++) expect(SLAGRAD[slagruta(f, s)]).not.toBe(SLAGRAD[slagruta(f, s + 1)]); for (const t of SLAG) expect(SLAGDATA[t][3]![3]).toBe(SLAG.indexOf(t)); });
});
