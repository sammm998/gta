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
});
