/* Bakgårdarna i Las Vegas: poolerna ligger innanför tomtmuren, aldrig i ett hus eller på gatan, och smådelarna blir inte för många. */
import { readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { expect, it } from 'vitest';
import { buildChunk, SN } from '../src/world/chunkBuild'; import { M, parsePacked } from '../src/world/format'; import { inRing, type Pt } from '../src/world/meshbuild';
const load = (f: string) => { const b = gunzipSync(readFileSync(f)); return parsePacked(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); };
it('bakgårdar i Las Vegas', () => {
  for (const [k, minst] of [['-19_-17', 20], ['-7_15', 15], ['26_5', 2]] as const) {
    const x = load(`public/world/x/${k}.bin`), o = buildChunk(k, load(`public/world/c/${k}.bin`), 0, [], x), P = o.waters.filter(w => Math.abs(w.y - w.b - 1.5) < 1e-3); expect(P.length).toBeGreaterThan(minst); expect(o.kit!.idx.length / 3).toBeLessThan(290000);
    const a = x.a as unknown as { wb: Uint16Array; wv: Int32Array; hf: Int32Array }, S = .02; let kors = 0, fel = 0; const V: [Pt, Pt][] = []; let n = 0; for (const c of a.wb) { for (let i = 0; i + 1 < c; i++) V.push([[a.wv[(n + i) * 2]! * S, a.wv[(n + i) * 2 + 1]! * S], [a.wv[(n + i + 1) * 2]! * S, a.wv[(n + i + 1) * 2 + 1]! * S]]); n += c; }
    for (const w of P) { const m: Pt = [w.r.reduce((s, p) => s + p[0], 0) / w.r.length, w.r.reduce((s, p) => s + p[1], 0) / w.r.length]; if (o.surf![Math.floor(m[1] * 2) * SN + Math.floor(m[0] * 2)] !== M.POOL) fel++; for (const [p, q] of V) for (let t = 0; t <= 1; t += .05) if (inRing(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, w.r)) kors++; }
    /* ytan i vattnet är vänd uppåt */ expect(kors).toBe(0); expect(fel).toBe(0); console.info(k, 'pooler', P.length, 'smådelar', o.kit!.idx.length / 3);
  }
});
