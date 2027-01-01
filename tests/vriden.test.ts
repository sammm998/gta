/* Branta gator: vägytans trianglar ska följa marken, annars sjunker rännsten och vägmarkeringar ner i gatan (syntes i Hollywood Hills). */
import { readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { expect, it } from 'vitest';
import { buildChunk } from '../src/world/chunkBuild'; import { M, parsePacked } from '../src/world/format';
const load = (f: string) => { const b = gunzipSync(readFileSync(f)); return parsePacked(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); };
it('vägytan följer vriden mark', () => {
  for (const k of ['-6_0', '-6_-1', '-7_-1', '-4_-2']) {
    const o = buildChunk(k, load(`public/la/c/${k}.bin`)), g = o.ground, H = o.h, hAt = (x: number, z: number): number => { const fx = Math.min(49.9999, x / 10), fz = Math.min(49.9999, z / 10), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, q = j * 51 + i; return (H[q]! * (1 - u) + H[q + 1]! * u) * (1 - v) + (H[q + 51]! * (1 - u) + H[q + 52]! * u) * v; };
    let max = 0, n = 0, over = 0; for (let i = 0; i < g.idx.length; i += 3) { const t = [g.idx[i]!, g.idx[i + 1]!, g.idx[i + 2]!]; if (t.some(q => g.at[q * 4] !== M.ROAD || g.nor[q * 4 + 1]! < 40)) continue; const c = [0, 1, 2].map(a => t.reduce((s, q) => s + g.pos[q * 3 + a]!, 0) / 3), d = Math.abs(c[1]! - hAt(c[0]!, c[2]!)); n++; max = Math.max(max, d); if (d > .04) over++; }
    console.info(k, 'vägtrianglar', n, 'av', g.idx.length / 3, 'störst avvikelse', max.toFixed(3), 'över 4 cm', over); expect(n).toBeGreaterThan(100); expect(over / n).toBeLessThan(.01); expect(max).toBeLessThan(.15);
  }
});
