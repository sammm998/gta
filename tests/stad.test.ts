/** New York och Los Angeles: varje kvarter går att bygga utan fel, och Times Square har sina skärmar. */
import { beforeAll, describe, expect, it, vi } from 'vitest'; import { existsSync, readFileSync, readdirSync } from 'node:fs'; import { gunzipSync } from 'node:zlib';
process.env.STAD = process.env.STAD ?? 'nyc'; const DIR = `public/${process.env.STAD}/c`;
describe.skipIf(!existsSync(DIR))('stad ' + process.env.STAD, () => {
  let build: typeof import('../src/world/chunkBuild').buildChunk, unpack: typeof import('../src/world/format').parsePacked; const load = (k: string) => { const b = gunzipSync(readFileSync(`${DIR}/${k}.bin`)); return unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); };
  beforeAll(async () => { vi.resetModules(); ({ buildChunk: build } = await import('../src/world/chunkBuild')); ({ parsePacked: unpack } = await import('../src/world/format')); });
  it('kvarteren byggs utan fel', () => {
    const all = process.env.STAD === 'nyc' ? ['0_0', '0_-1', '-1_0', '-1_1'] : []; const L = readdirSync(DIR).map(f => f.slice(0, -4)), n = +(process.env.ANTAL ?? 24); for (let i = 0; i < n; i++) all.push(L[Math.floor(i * L.length / n)]!); const warn = vi.spyOn(console, 'warn'); let led = 0, tri = 0, worst = 0, ms = 0;
    for (const k of all) { const t = performance.now(), o = build(k, load(k)); const d = performance.now() - t; ms = Math.max(ms, d); for (const g of [o.ground, o.build, o.iron, o.led, o.kit]) if (g) { let bad = 0; for (const v of g.pos) if (!Number.isFinite(v)) bad++; expect(bad, k).toBe(0); } led += o.led?.idx.length ?? 0; const q = [o.ground, o.build, o.iron, o.kit].reduce((a, g) => a + (g?.idx.length ?? 0) / 3, 0); tri += q; worst = Math.max(worst, q); }
    expect(warn.mock.calls.map(c => String(c[0]) + String((c[1] as Error)?.stack ?? c[1] ?? '').slice(0, 400))).toEqual([]); console.info('block', all.length, 'skärmtrianglar', led / 3, 'medel', Math.round(tri / all.length), 'flest', worst, 'längst', Math.round(ms), 'ms'); if (process.env.STAD === 'nyc') expect(led).toBeGreaterThan(100);
  }, 120000);
  /* mackar och entréer: kartan har bara taket. Utan stolpar svävade de (husdetaljer.ts, takstolpar) */
  it('tak utan väggar står på stolpar', () => {
    let tak = 0, med = 0; for (const k of readdirSync(DIR).map(f => f.slice(0, -4))) { if (tak > 60) break; const c = load(k), hb = c.a.hb as Int32Array | undefined, hv = c.a.hv as Int16Array | undefined; if (!hb || !hv) continue; const T: [number, number][][] = []; let o = 0;
      for (let i = 0; i < hb.length; i += 15) { const r: [number, number][] = []; for (let q = 0; q < hb[i + 9]!; q++) for (let j = 0; j < hb[i + 10 + q]!; j++, o++) if (!q) r.push([hv[o * 2]! / 50, hv[o * 2 + 1]! / 50]); const h = hb[i + 3]!, mh = hb[i + 4]!; let a = 0; r.forEach((p, j) => { const e = r[(j + 1) % r.length]!; a += p[0] * e[1] - e[0] * p[1]; }); if (mh > 10 && h - mh < 7 && !(hb[i + 8]! & 9) && Math.abs(a) > 80) T.push(r); }
      if (!T.length) continue; const s = build(k, load(k)).solids; for (const r of T) { const x0 = Math.min(...r.map(p => p[0])), x1 = Math.max(...r.map(p => p[0])), z0 = Math.min(...r.map(p => p[1])), z1 = Math.max(...r.map(p => p[1])); tak++; for (let i = 0; i < s.length; i += 6) if (s[i]! > x0 && s[i]! < x1 && s[i + 1]! > z0 && s[i + 1]! < z1 && Math.hypot(s[i + 2]! - s[i]!, s[i + 3]! - s[i + 1]!) < 1.1) { med++; break; } } }
    console.info('tak', tak, 'med stolpar', med); expect(tak).toBeGreaterThan(20); expect(med / tak).toBeGreaterThan(.85);
  }, 120000);
});
