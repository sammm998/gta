import { readFileSync, readdirSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { describe, expect, it } from 'vitest';
import { buildChunk } from '../src/world/chunkBuild'; import { parsePacked } from '../src/world/format'; import type { GeoData } from '../src/world/meshbuild';
const load = (k: string) => { const b = gunzipSync(readFileSync(`public/world/c/${k}.bin`)); return parsePacked(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); };
/** Andel trianglar vars framsida pekar åt samma håll som sina normaler. */
const wrong = (g: GeoData): [number, number] => { let w = 0, n = 0; const ex: Record<string, number> = {}; for (let i = 0; i < g.idx.length; i += 3) { const [a, b, c] = [g.idx[i]! * 3, g.idx[i + 1]! * 3, g.idx[i + 2]! * 3], P = g.pos, ux = P[b]! - P[a]!, uy = P[b + 1]! - P[a + 1]!, uz = P[b + 2]! - P[a + 2]!, vx = P[c]! - P[a]!, vy = P[c + 1]! - P[a + 1]!, vz = P[c + 2]! - P[a + 2]!; const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz); if (l < 2e-3) continue; n++; let d = 0; for (const k of [a, b, c]) d += nx * g.nor[k / 3 * 4]! + ny * g.nor[k / 3 * 4 + 1]! + nz * g.nor[k / 3 * 4 + 2]!; if (d < 0) { w++; const k = `${g.at[a / 3 * 4]}/${g.at[a / 3 * 4 + 3]}`; ex[k] = (ex[k] ?? 0) + 1; } } if (w) console.info('fel', ex); return [w, n]; };
describe('blockbygge', () => {
  it('the Strip-blocken får giltig geometri utan hål', () => {
    for (const k of ['-1_0', '0_0', '-1_-1', '0_-1', '1_-1']) {
      const t = performance.now(), o = buildChunk(k, load(k)), ms = performance.now() - t; const g = o.ground; let bad = 0, up = 0; for (const v of g.pos) if (!Number.isFinite(v)) bad++; expect(bad).toBe(0);
      let area = 0; for (let i = 0; i < g.idx.length; i += 3) { const [a, b, c] = [g.idx[i]!, g.idx[i + 1]!, g.idx[i + 2]!]; if (g.at[a * 4]! > 16 || g.nor[a * 4 + 1]! < 60) continue; const P = g.pos, ar = ((P[b * 3 + 2]! - P[a * 3 + 2]!) * (P[c * 3]! - P[a * 3]!) - (P[b * 3]! - P[a * 3]!) * (P[c * 3 + 2]! - P[a * 3 + 2]!)) / 2; area += ar; if (ar < -1e-3) up++; }
      console.info(k, Math.round(ms), 'ms', 'mark', g.idx.length / 3, 'dekal', (o.decal?.idx.length ?? 0) / 3, 'hus', (o.build?.idx.length ?? 0) / 3, 'rekvisita', o.props.length / 6, 'träd', o.trees.length / 5, 'yta', Math.round(area), 'fel riktning', up);
      expect(area).toBeGreaterThan(249000); expect(area).toBeLessThan(262000); expect(up).toBeLessThan(5);
      for (const q of [g, o.decal, o.build, o.water]) if (q) { const [w, n] = wrong(q); expect(w / n).toBeLessThan(.01); }
    }
  });
  it('alla provblock går att bygga', () => { const all = readdirSync('public/world/c').map(f => f.slice(0, -4)); for (let i = 0; i < 12; i++) { const k = all[Math.floor(i * all.length / 12)]!; const o = buildChunk(k, load(k)); expect(o.ground.idx.length).toBeGreaterThan(100); } });
});
