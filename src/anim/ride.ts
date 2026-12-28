/** Räknar ut hur armar och ben ska böjas så att händerna når styret och fötterna fotpinnarna. Görs en gång per figur och fordon. */
import { type Rig, scratch } from './rig'; import { type Pose, addB, hand, head, newPose, setB, spine } from './pose';
export interface RideFit { a: Pose[]; stand: Pose; seat: [number, number, number] }
export interface RideDef { grip: [number, number, number]; peg: [number, number, number]; lean: number; seat: [number, number, number]; hinge: [number, number]; turn: number; foot: number }
const S = scratch(80), OUT = new Float32Array(80 * 12), at = (r: Rig, b: string): [number, number, number] => { const i = r.idx[b]! * 3; return [S.T[i]!, S.T[i + 1]!, S.T[i + 2]!]; };
export type Q = [string, number, number, number, number][]; // ben, axel, start, dämpning, största avvikelse
/** Minsta kvadrat med dämpning: vrid lederna tills benen hamnar i målen. */
export function fit(r: Rig, p: Pose, s: [number, number, number], q: Q, goal: [string, number[], number][]): void {
  const n = q.length, m = goal.length * 3, idx = q.map(([b, a]) => r.idx[b]! * 3 + a), x0 = q.map((v, i) => p.E[idx[i]!] = v[2]), res = (): number[] => { r.solve(p.E, p.hip, s[0], s[1], s[2], 0, OUT, 0, S); return goal.flatMap(([b, g, w]) => at(r, b).map((v, i) => (v - g[i]!) * w)); };
  for (let it = 0; it < 26; it++) { const e = res(), J: number[][] = []; for (let i = 0; i < n; i++) { const o = p.E[idx[i]!]!; p.E[idx[i]!] = o + .4; const f = res(); p.E[idx[i]!] = o; J.push(f.map((v, k) => (v - e[k]!) / .4)); } const A = Array.from({ length: n }, (_, i) => Array.from({ length: n + 1 }, (_, j) => { let v = 0; if (j < n) for (let k = 0; k < m; k++) v += J[i]![k]! * J[j]![k]!; else for (let k = 0; k < m; k++) v -= J[i]![k]! * e[k]!; if (i === j) v += q[i]![3] * 1e-6 + 2e-7; if (j === n) v -= q[i]![3] * 1e-6 * (p.E[idx[i]!]! - x0[i]!); return v; }));
    for (let c = 0; c < n; c++) { let b = c; for (let i = c + 1; i < n; i++) if (Math.abs(A[i]![c]!) > Math.abs(A[b]![c]!)) b = i; [A[c], A[b]] = [A[b]!, A[c]!]; const d = A[c]![c]! || 1e-12; for (let i = 0; i < n; i++) if (i !== c) { const k = A[i]![c]! / d; for (let j = c; j <= n; j++) A[i]![j]! -= k * A[c]![j]!; } } for (let i = 0; i < n; i++) { const d = Math.max(-9, Math.min(9, A[i]![n]! / (A[i]![i]! || 1e-12))); p.E[idx[i]!] = Math.max(x0[i]! - q[i]![4], Math.min(x0[i]! + q[i]![4], p.E[idx[i]!]! + d)); } }
}
export const ARM = (s: 'l' | 'r', m: number, f = 58): Q => [['upperarm_' + s, 0, -f, 3, 90], ['upperarm_' + s, 1, -16 * m, 6, 60], ['upperarm_' + s, 2, 15 * m, 6, 45], ['lowerarm_' + s, 0, -34, 1, 34], ['lowerarm_' + s, 1, -20 * m, 6, 70], ['hand_' + s, 2, 0, 4, 35], ['hand_' + s, 0, 0, 5, 35]];
const LEG = (s: 'l' | 'r', m: number, h = 68, k = 78): Q => [['thigh_' + s, 0, -h, 1, 70], ['thigh_' + s, 1, 4 * m, 8, 35], ['thigh_' + s, 2, 12 * m, 3, 40], ['calf_' + s, 0, k, 1, 78], ['foot_' + s, 0, -4, 1, 45]];
function base(r: Rig, d: RideDef): Pose { const p = newPose(r); setB(r, p, 'pelvis', d.lean * .55 - 4, 0, 0); spine(r, p, d.lean * 1.05 + 3); head(r, p, -d.lean * 1.35); hand(r, p, 'l', .8); hand(r, p, 'r', .8); return p; }
const grip = (d: RideDef, m: number, a: number): [number, number, number] => { const x = d.grip[0] * m - d.hinge[0], z = d.grip[2] - d.hinge[1], s = Math.sin(a), c = Math.cos(a); return [d.hinge[0] + x * c + z * s, d.grip[1], d.hinge[1] - x * s + z * c]; };
export function fitRide(r: Rig, d: RideDef): RideFit {
  const seat = d.seat, legs = (p: Pose, down: boolean) => { for (const [s, m] of [['l', 1], ['r', -1]] as const) { const g = down && s === 'l' ? [.34, d.foot + .02, seat[2] + .06] : [d.peg[0] * m, d.peg[1], d.peg[2]]; fit(r, p, seat, down && s === 'l' ? LEG(s, m, 16, 24) : LEG(s, m), [['foot_' + s, [g[0]!, g[1]! + .085, g[2]! - .10], 1], ['ball_' + s, [g[0]! + .01 * m, g[1]! + .022, g[2]! + .02], .8]]); } }, arms = (p: Pose, a: number) => { for (const [s, m] of [['l', 1], ['r', -1]] as const) { const g = grip(d, m, a), c = Math.cos(a), n = Math.sin(a); fit(r, p, seat, ARM(s, m), [['hand_' + s, [g[0] - n * .078, g[1] + .034, g[2] - c * .078], 1], ['middle_01_' + s, [g[0] + n * .012, g[1] + .036, g[2] + c * .012], .7]]); } };
  const a = [-1, 0, 1].map(k => { const p = base(r, d); legs(p, false); arms(p, k * d.turn); return p; }), stand = base(r, d); legs(stand, true); arms(stand, 0); return { a, stand, seat };
}
/** Blandar fram dagens läge: st = styrutslag -1..1, down = foten i backen 0..1. */
export function ride(r: Rig, p: Pose, f: RideFit, t: number, st: number, down: number, tuck: number): void {
  const k = Math.max(-1, Math.min(1, st)), b = f.a[1]!.E, o = f.a[k < 0 ? 0 : 2]!.E, w = Math.abs(k), s = f.stand.E; for (let i = 0; i < p.E.length; i++) { const v = b[i]! + (o[i]! - b[i]!) * w; p.E[i] = v + (s[i]! - v) * down; } p.hip[0] = p.hip[1] = p.hip[2] = 0; addB(r, p, 'spine_02', Math.sin(t * 1.5) * .6 + tuck * 3, 0, 0); addB(r, p, 'head', -tuck * 3, 0, 0);
}
/** Benet svingas över sadeln. */
export function swing(r: Rig, p: Pose, k: number): void { const s = Math.sin(Math.min(1, k) * Math.PI); addB(r, p, 'thigh_r', 34 * s, 0, -58 * s); addB(r, p, 'calf_r', 30 * s, 0, 0); addB(r, p, 'spine_02', 12 * s, 0, 5 * s); }
/** En uträknad ställning per figur och fordon. */
const FITS = new Map<string, RideFit>();
export function fitFor(r: Rig, who: string, kind: string, m: { grip?: [number, number, number]; peg?: [number, number, number]; lean?: number; eye: [number, number, number]; hinge?: [number, number]; kind: string }): RideFit { const k = who + '|' + kind; let f = FITS.get(k); if (!f) FITS.set(k, f = fitRide(r, { grip: m.grip!, peg: m.peg!, lean: m.lean ?? 10, seat: [0, m.eye[1] - .66 - r.bind[4]!, m.eye[2] - .19], hinge: m.hinge ?? [0, .5], turn: m.kind === 'mc' ? .42 : .3, foot: 0 })); return f; }
