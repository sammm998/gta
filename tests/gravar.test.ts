import { describe, expect, it } from 'vitest'; import { existsSync, readdirSync, readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib';
import { GN, gravar, SORT } from '../src/world/gravar';
type A = Record<string, [string, number, number]>; const las = (p: string): { a: A; d: Buffer } => { const b = gunzipSync(readFileSync(p)), n = b.readUInt32LE(0); return { a: JSON.parse(b.subarray(4, 4 + n).toString()).a, d: b.subarray(4 + n) }; };
const tal = (f: { a: A; d: Buffer }, k: string): number[] => { const q = f.a[k]; if (!q) return []; const [t, o, n] = q, w = +t[1]!, r: number[] = []; for (let i = 0; i < n; i++) r.push(t[0] === 'i' ? f.d.readIntLE(o + i * w, w) : f.d.readUIntLE(o + i * w, w)); return r; };
describe('begravningsplatser', () => {
  const rader = Array.from({ length: 40 }, (_, j) => [500, 500 + j * 145, 20000, 500 + j * 145, j % 5]).flat(), h = (x: number, z: number): number => x * .02 + z * .01;
  it('samma frö ger samma stenar, och varje sten ligger i sin ruta', () => {
    const a = gravar(rader, h, 7)!, b = gravar(rader, h, 7)!; expect([...a.a]).toEqual([...b.a]); expect(a.s.length).toBe(GN * GN * 6 + 1); expect(a.s[a.s.length - 1]).toBe(a.a.length / 4); expect(a.a.length / 4).toBeGreaterThan(3000);
    for (let t = 0; t < GN * GN; t++) for (let i = a.s[t * 6]!; i < a.s[t * 6 + 6]!; i++) { const x = a.a[i * 4]!, z = a.a[i * 4 + 2]!; expect(Math.floor(x / (500 / GN)) + Math.floor(z / (500 / GN)) * GN).toBe(t); expect(Math.abs(a.a[i * 4 + 1]! - h(x, z) - .15)).toBeLessThan(.01); expect(Number.isFinite(a.a[i * 4 + 3]!)).toBe(true); }
  });
  it('varje slag har sina egna stenar', () => {
    const av = (slag: number): number[] => { const g = gravar(rader.map((v, i) => i % 5 === 4 ? slag : v), h, 3)!, n = new Array<number>(6).fill(0); for (let k = 0; k < g.s.length - 1; k++) n[k % 6]! += g.s[k + 1]! - g.s[k]!; return n; };
    const mil = av(2), park = av(1), gam = av(0); expect(mil[SORT.KORS]! + mil[SORT.OBELISK]! + mil[SORT.PLATTA]!).toBe(0); expect(park[SORT.STEN]).toBe(0); expect(park[SORT.PLATTA]!).toBeGreaterThan(1000); for (let s = 0; s < 4; s++) expect(gam[s]!).toBeGreaterThan(30);
  });
  it('inga stenar i trädstammar', () => { const trad = [100, 30.5, 150, 42]; const g = gravar(rader, h, 9, trad)!; for (let i = 0; i < g.a.length; i += 4) for (let k = 0; k < trad.length; k += 2) expect(Math.hypot(g.a[i]! - trad[k]!, g.a[i + 2]! - trad[k + 1]!)).toBeGreaterThan(.35); });
  for (const stad of ['nyc', 'la']) it(`${stad}: raderna ligger på gräs, aldrig på en väg`, () => {
    const D = `public/${stad}/c`; if (!existsSync(D)) return; let n = 0, fel = 0, filer = 0; for (const f of readdirSync(D)) { const b = las(`${D}/${f}`); if (!b.a.kg) continue; filer++; const kg = tal(b, 'kg'), pm = tal(b, 'pm'), pr = tal(b, 'pr'), pc = tal(b, 'pc'), pv = tal(b, 'pv'); const P: { m: number; r: number[][][]; b: number[] }[] = []; let c = 0, o = 0; pm.forEach((m, i) => { const r: number[][][] = []; for (let k = 0; k < pr[i]!; k++) { const q: number[][] = []; for (let j = 0; j < pc[c]!; j++) { q.push([pv[o]!, pv[o + 1]!]); o += 2; } c++; r.push(q); } const x = r[0]!.map(p => p[0]!), z = r[0]!.map(p => p[1]!); P.push({ m, r, b: [Math.min(...x), Math.min(...z), Math.max(...x), Math.max(...z)] }); });
      const inne = (x: number, z: number, r: number[][]): boolean => { let k = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const a = r[i]!, e = r[j]!; if ((a[1]! > z) !== (e[1]! > z) && x < (e[0]! - a[0]!) * (z - a[1]!) / (e[1]! - a[1]!) + a[0]!) k = !k; } return k; };
      for (let i = 0; i < kg.length; i += 5 * 23) { const x = (kg[i]! + kg[i + 2]!) / 2, z = (kg[i + 1]! + kg[i + 3]!) / 2, p = P.find(q => x >= q.b[0]! && x <= q.b[2]! && z >= q.b[1]! && z <= q.b[3]! && inne(x, z, q.r[0]!) && !q.r.slice(1).some(h => inne(x, z, h))); n++; if (p && p.m !== 4) fel++; } }
    console.log(stad, filer, 'kvarter', n, 'rader provade', fel, 'fel'); expect(fel).toBe(0); }, 60000);
});
