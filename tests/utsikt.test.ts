import { existsSync, readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { describe, expect, it } from 'vitest'; import { parsePacked } from '../src/world/format';
/* Utsikten: alla hus och träd långt bort (tools/map/fjarrhus.py) och bergen utanför kartan (tools/map/horisont.py). */
const las = (f: string) => { const b = gunzipSync(readFileSync(f)); return parsePacked(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); };
for (const [stad, dir, antal] of [['Las Vegas', 'public/world', 600000], ['New York', 'public/nyc', 350000], ['Los Angeles', 'public/la', 550000]] as const) describe(stad, () => {
  const J = JSON.parse(readFileSync(`${dir}/h.json`, 'utf8')) as { n: number; r: [number, number, number, number][] }, T = las(`${dir}/terrain.bin`), m = T.meta as Record<string, number>, h = T.a.h as Uint16Array, mark = (x: number, z: number) => m.lo! + h[Math.max(0, Math.min(m.nz! - 1, Math.round((z - m.z0!) / 40))) * m.nx! + Math.max(0, Math.min(m.nx! - 1, Math.round((x - m.x0!) / 40)))]! * m.scale!;
  it('alla rutor finns och husen står på marken', () => {
    expect(J.r.reduce((a, r) => a + r[2], 0)).toBeGreaterThan(antal); const L = J.n * 500; let n = 0, fel = 0;
    for (const [i, [X, Z, nh, nt]] of J.r.entries()) { const f = `${dir}/h/${X}_${Z}.bin`; expect(existsSync(f), f).toBe(true); if (i % 7) continue; const d = las(f).a as Record<string, Uint16Array | Uint8Array>; for (const k of ['a', 'b', 'c', 'd']) expect(d[k]!.length).toBe(nh * 4); for (const k of ['t', 'u']) expect(d[k]!.length).toBe(nt * 4); for (const k of ['a', 't']) for (let j = 0; j < d[k]!.length; j += 44) { const v = d[k]!, x = (X + v[j]! / 65535) * L, z = (Z + v[j + 1]! / 65535) * L, y = v[j + 2]! / 10 - 500; n++; if (Math.abs(y - mark(x, z)) > 12) fel++; } }
    expect(n).toBeGreaterThan(2000); expect(fel / n).toBeLessThan(.02);
  });
  it('horisonten täcker mer än kartan', () => {
    const d = las(`${dir}/horisont.bin`), q = d.meta as Record<string, number>, p = d.a.p as Int16Array, I = d.a.i as Uint32Array; expect(q.x0!).toBeLessThan(m.x0! - 15000); expect(q.z0!).toBeLessThan(m.z0! - 15000); expect(q.x0! + q.w!).toBeGreaterThan(m.x0! + (m.nx! - 1) * 40 + 15000); expect(I.length / 3).toBeLessThan(250000); let ner = 0;
    for (let i = 0; i < I.length; i += 3) { const [a, b, c] = [I[i]! * 3, I[i + 1]! * 3, I[i + 2]! * 3]; expect(Math.max(a, b, c)).toBeLessThan(p.length); const ny = (p[b + 2]! - p[a + 2]!) * (p[c]! - p[a]!) - (p[b]! - p[a]!) * (p[c + 2]! - p[a + 2]!); if (ny <= 0) ner++; } expect(ner).toBe(0);
    /* höjden stämmer med kartans egen mark */ let n = 0, s = 0; for (let i = 0; i < p.length; i += 3) { const x = p[i]! * 4, z = p[i + 2]! * 4, y = p[i + 1]! / 4; if (x < m.x0! + 50 || z < m.z0! + 50 || x > m.x0! + m.nx! * 40 - 90 || z > m.z0! + m.nz! * 40 - 90 || y < 1 && stad !== 'Las Vegas') continue; n++; s += Math.abs(y - mark(x, z)); } expect(n).toBeGreaterThan(20); expect(s / n).toBeLessThan(25);
  }, 30000);
});
