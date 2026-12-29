import { readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { describe, expect, it } from 'vitest';
import { parsePacked } from '../src/world/format'; import { Rig, scratch } from '../src/anim/rig'; import { gait, newPose, stride } from '../src/anim/pose';
const rig = (n: string): Rig => { const b = gunzipSync(readFileSync(`public/models/human/${n}.bin`)), k = parsePacked(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer), h = k.meta as unknown as { bones: string[]; parent: number[] }; return new Rig(h.bones, h.parent, k.a.B as Float32Array, k.a.T as Float32Array); };
const R = ['cole', 'm1', 'w1'].map(n => [n, rig(n)] as const), D = new Float32Array(64 * 12), S = scratch();
/** Går N bilder genom en cykel och ger fotens punkter i världen (kroppen flyttas framåt). */
function walk(r: Rig, v: number, n = 100): { l: number[][]; r: number[][]; hip: number[]; knee: number[]; thigh: number[]; clip: number; len: number } {
  const p = newPose(r), out = { l: [] as number[][], r: [] as number[][], hip: [] as number[], knee: [] as number[], thigh: [] as number[], clip: 0, len: stride(v, r.height) };
  for (let i = 0; i < n; i++) { gait(r, p, i / n, v, .5); r.solve(p.E, p.hip, 0, 0, i / n * out.len, 0, D, 0, S); out.hip.push(S.T[r.idx.pelvis! * 3 + 1]!); out.knee.push(p.E[r.idx.calf_l! * 3]!); out.thigh.push(-p.E[r.idx.thigh_l! * 3]!);
    for (const s of ['l', 'r'] as const) { const pt = (b: string, x: number, y: number, z: number): number[] => { const o = r.idx[b + '_' + s]! * 12; return [0, 4, 8].map(k => D[o + k]! * x + D[o + k + 1]! * y + D[o + k + 2]! * z + D[o + k + 3]!); }, f = r.idx['foot_' + s]! * 3, b = r.idx['ball_' + s]! * 3, B = r.bind, heel = pt('foot', B[f]!, 0, B[f + 2]! - .05), ball = pt('foot', B[b]!, 0, B[b + 2]!), toe = pt('ball', B[b]!, 0, B[b + 2]! + .06); out[s].push([...heel, ...ball, ...toe]); out.clip = Math.min(out.clip, heel[1]!, ball[1]!, toe[1]!); } }
  return out;
}
describe('gång och löpning', () => {
  for (const [n, r] of R) for (const v of [.6, 1.0, 1.3, 1.75, 3.6, 6.1]) it(`${n} ${v} m/s`, () => {
    const w = walk(r, v), N = w.l.length; let slip = 0, held = 0; for (let i = 0; i < N; i++) { const a = w.l[i]!, b = w.l[(i + 1) % N]!; if (i === N - 1) continue; for (const o of [0, 3]) if (a[o + 1]! < .006 && b[o + 1]! < .006) { slip = Math.max(slip, Math.abs(b[o + 2]! - a[o + 2]!)); held++; } }
    const bob = Math.max(...w.hip) - Math.min(...w.hip), jump = Math.max(...w.hip.map((h, i) => Math.abs(h - w.hip[(i + 1) % N]!))), kj = Math.max(...w.knee.map((h, i) => Math.abs(h - w.knee[(i + 1) % N]!)));
    if (process.env.VISA) console.info(n, v, 'glid mm/bild', (slip * 1000).toFixed(1), 'i marken', held, 'gung cm', (bob * 100).toFixed(1), 'hopp mm', (jump * 1000).toFixed(1), 'knä', w.knee.filter((_, i) => i % 10 === 0).map(Math.round).join(' '), 'höft', w.thigh.filter((_, i) => i % 10 === 0).map(Math.round).join(' '), 'hopp', kj.toFixed(1), 'ner cm', (w.clip * 100).toFixed(1), 'steg', w.len.toFixed(2));
    expect(slip, 'foten glider').toBeLessThan(.004 + w.len * .0035); expect(held).toBeGreaterThan(v > 3 ? 10 : 45); expect(w.clip, 'foten under marken').toBeGreaterThan(-.022); expect(bob).toBeLessThan(v > 3 ? .13 : .07); expect(kj).toBeLessThan(11); expect(Math.max(...w.knee)).toBeGreaterThan(v < .8 ? 35 : 45);
  });
});
