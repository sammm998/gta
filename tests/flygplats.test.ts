/** Trafikflyget i de tre städerna (tools/map/airport.py): planen får plats vid gaterna, och de som rör sig hinner med sitt varv. */
import { describe, expect, it } from 'vitest'; import { existsSync, readFileSync } from 'node:fs';
interface R { gate: number[]; inn: number[]; ut: number[]; land?: number[]; start?: number[] } interface A { bridges: number[][]; jets: number[][]; routes: R[]; land: number[]; start: number[] }
const lang = (p: number[]): number => { let s = 0; for (let i = 2; i < p.length; i += 2) s += Math.hypot(p[i]! - p[i - 2]!, p[i + 1]! - p[i - 1]!); return s; };
const inne = (x: number, z: number, p: number[][]): boolean => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) { const [a, b] = p[i]! as [number, number], [d, e] = p[j]! as [number, number]; if ((b > z) !== (e > z) && x < (d - a) * (z - b) / (e - b) + a) c = !c; } return c; };
describe.each([['world', 100], ['nyc', 60], ['la', 110]] as const)('flygplatsen i %s', (stad, minst) => {
  const f = `public/${stad}/airport.json`, d = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as A : null;
  it.skipIf(!d)('planen står fritt vid gaterna', () => {
    expect(d!.jets.length).toBeGreaterThan(minst); expect(d!.bridges.length).toBeGreaterThan(minst * .6); const J = [...d!.jets, ...d!.routes.map(r => r.gate)]; let nara = 1e9; for (let i = 0; i < J.length; i++) for (let j = 0; j < i; j++) nara = Math.min(nara, Math.hypot(J[i]![0]! - J[j]![0]!, J[i]![1]! - J[j]![1]!)); expect(nara).toBeGreaterThan(18);
    /* inget plan med kroppen inne i en terminal som vi byggt själva */ const L = (JSON.parse(readFileSync(`public/${stad}/hotels.json`, 'utf8')) as { landmarks?: { id: string; p?: number[][] }[] }).landmarks ?? []; for (const l of L) if (l.p && l.p.length > 2) for (const j of J) for (const t of [17, 8, 0, -8, -17]) { const k = j[4] ? 1.6 : 1; expect(inne(j[0]! + Math.sin(j[2]!) * t * k, j[1]! + Math.cos(j[2]!) * t * k, l.p), `${l.id} ${j[0]},${j[1]}`).toBe(false); }
  });
  it.skipIf(!d)('landning, taxning och start ryms i ett varv', () => {
    expect(d!.routes.length).toBeGreaterThanOrEqual(5); for (const r of d!.routes) { const land = r.land ?? d!.land, start = r.start ?? d!.start, L = lang(land), S = L * .62 - 400, dec = (71 * 71 - 81) / (2 * S), tr = 62 / dec; expect(L).toBeGreaterThan(2000); expect(lang(start)).toBeGreaterThan(1900); expect(1500 - 130 - tr - lang(r.inn) / 9 - 18 - lang(r.ut) / 9 - 8 - 36 - 110).toBeGreaterThan(60);
      expect(Math.hypot(r.inn.at(-2)! - r.gate[0]!, r.inn.at(-1)! - r.gate[1]!)).toBeLessThan(2); /* taxar av landningsbanan där planet saktat in, och ut till startbanans början */ expect(Math.hypot(r.inn[0]! - (land[0]! + (land[2]! - land[0]!) * .62), r.inn[1]! - (land[1]! + (land[3]! - land[1]!) * .62))).toBeLessThan(5); expect(Math.hypot(r.ut.at(-2)! - start[0]!, r.ut.at(-1)! - start[1]!)).toBeLessThan(L * .12); }
  });
});
