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
/* Marken i ett villakvarter var 124 000 trianglar för att gräset skars i smala skärvor. Nu slås skärvorna ihop ruta för ruta: lika stor yta, mycket färre trianglar. */
it('marken är lätt och utan hål', () => {
  for (const [f, max] of [['la/c/-16_16', 60000], ['la/c/-9_12', 60000], ['la/c/-7_-1', 90000], ['nyc/c/0_0', 60000], ['world/c/0_0', 60000], ['world/c/-3_2', 60000]] as const) {
    const g = buildChunk(f.split('/')[2]!, load(`public/${f}.bin`)).ground, P = g.pos; let yta = 0, upp = 0; for (let i = 0; i < g.idx.length; i += 3) { const [a, b, c] = [g.idx[i]! * 3, g.idx[i + 1]! * 3, g.idx[i + 2]! * 3] as const; if (g.nor[a / 3 * 4 + 1]! < 40 || g.at[a / 3 * 4] === M.CURB) continue; const s = ((P[b + 2]! - P[a + 2]!) * (P[c]! - P[a]!) - (P[b]! - P[a]!) * (P[c + 2]! - P[a + 2]!)) / 2; yta += s; if (s < -1e-3) upp++; }
    console.info(f, 'trianglar', g.idx.length / 3, 'yta', Math.round(yta), 'fel håll', upp); expect(g.idx.length / 3).toBeLessThan(max); expect(yta).toBeGreaterThan(248500); expect(upp).toBeLessThan(5);
  }
});
