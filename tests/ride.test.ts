/** Händerna ska sitta på styret och fötterna på fotpinnarna, för huvudpersonen i alla kläder. */
import { describe, expect, it } from 'vitest'; import { readFileSync, readdirSync } from 'node:fs'; import { gunzipSync } from 'node:zlib';
import { parsePacked } from '../src/world/format'; import { Rig, scratch } from '../src/anim/rig'; import { newPose } from '../src/anim/pose'; import { fitFor, ride } from '../src/anim/ride';
const buf = (p: string): ArrayBuffer => { const b = gunzipSync(readFileSync(p)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer; };
const who = readdirSync('public/models/human').filter(f => /^(cole.*|cop|copf|m\d+|w\d+)\.bin$/.test(f)).map(f => f.slice(0, -4)), S = scratch(80), OUT = new Float32Array(80 * 12);
describe('åka motorcykel', () => { for (const kind of ['mc', 'cruiser', 'moped', 'vskoter']) it(kind, () => {
  const m = parsePacked(buf(`public/models/car/${kind}.bin`)).meta as unknown as Parameters<typeof fitFor>[3], bad: string[] = [];
  for (const w of who) { const h = parsePacked(buf(`public/models/human/${w}.bin`)), hm = h.meta as unknown as { bones: string[]; parent: number[] }, r = new Rig(hm.bones, hm.parent, h.a.B as Float32Array, h.a.T as Float32Array), f = fitFor(r, w, kind, m), p = newPose(r); ride(r, p, f, 0, 0, 0, 0); r.solve(p.E, p.hip, f.seat[0], f.seat[1], f.seat[2], 0, OUT, 0, S);
    for (const [s, q] of [['l', 1], ['r', -1]] as const) { const i = r.idx['middle_01_' + s]! * 3, d = Math.hypot(S.T[i]! - m.grip![0] * q, S.T[i + 1]! - m.grip![1], S.T[i + 2]! - m.grip![2]); if (d > .085) bad.push(`${w} ${s} ${d.toFixed(2)} m (${[0, 1, 2].map(k => S.T[i + k]!.toFixed(2))})`); const F = r.idx['ball_' + s]! * 3, e = Math.hypot(S.T[F]! - m.peg![0] * q, S.T[F + 1]! - m.peg![1], S.T[F + 2]! - m.peg![2]); if (e > .09) bad.push(`${w} fot ${s} ${e.toFixed(2)} m`); } }
  expect(bad).toEqual([]);
}); });
