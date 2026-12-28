/** Hur ett vapen hålls: händernas läge räknas ut en gång per figur och vapen, för fem höjdvinklar och för vila. Vapnets egna axlar: z framåt längs pipan, y upp, x vänster, origo vid greppet. */
import { Euler, Matrix4, Quaternion, Vector3 } from 'three/webgpu'; import { type Rig, scratch } from './rig'; import { type Pose, head, leg, newPose, setB, spine } from './pose'; import { type Q, fit } from './ride';
export type V3 = [number, number, number];
/** pistol = två händer framför ansiktet, lang = kolv mot axeln, sla = slagträ, kniv = en hand. */
export type Hold = 'pistol' | 'lang' | 'sla' | 'kniv';
export interface HoldDef { hold: Hold; /** vänsterhandens grepp i vapnets mått */ fore: V3; /** avstånd från greppet till kolvens bakkant */ stock: number }
export interface HoldFit { aim: Pose[]; ready: Pose; /** vapnets läge i högerhandens axlar, för varje ställning */ loc: Loc[]; rest: Loc }
interface Loc { p: Vector3; q: Quaternion }
export const PITCHES = [-55, -27, 0, 27, 55]; const RAD = Math.PI / 180;
const FING = ['index', 'middle', 'ring', 'pinky'];
/** Knyter handen om ett grepp, pekfingret kan ligga vid avtryckaren. */
export function gripHand(r: Rig, p: Pose, s: 'l' | 'r', c: number, trig = c): void { const m = s === 'l' ? 1 : -1; FING.forEach((f, i) => { const k = i ? c : trig; setB(r, p, `${f}_01_${s}`, 0, 0, -70 * k * m); setB(r, p, `${f}_02_${s}`, 0, 0, -88 * k * m); setB(r, p, `${f}_03_${s}`, 0, 0, -56 * k * m); }); setB(r, p, `thumb_01_${s}`, 0, 16 * m, -14 * m); setB(r, p, `thumb_02_${s}`, 0, 0, -20 * m); setB(r, p, `thumb_03_${s}`, 0, 0, -26 * m); }
/** Vrider en punkt i vapnets axlar till kroppens. e = [gir, stigning, rullning] i grader. */
export function turn(v: V3, e: V3): V3 { const [a, b, c] = [e[0] * RAD, -e[1] * RAD, e[2] * RAD]; let [x, y, z] = v; [x, y] = [x * Math.cos(c) - y * Math.sin(c), x * Math.sin(c) + y * Math.cos(c)]; [y, z] = [y * Math.cos(b) - z * Math.sin(b), y * Math.sin(b) + z * Math.cos(b)]; return [x * Math.cos(a) + z * Math.sin(a), y, -x * Math.sin(a) + z * Math.cos(a)]; }
const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
/** Handledens läge i vapnets mått: höger hand sitter bakom pistolgreppet. */
export const WRIST: Record<Hold, V3> = { pistol: [-.010, -.044, -.082], lang: [-.010, -.050, -.080], sla: [-.022, -.058, -.054], kniv: [-.022, -.058, -.054] };
const arms = (s: 'l' | 'r', a: [number, number, number, number, number]): Q => { const m = s === 'l' ? 1 : -1; return [['clavicle_' + s, 1, 0, 14, 16], ['upperarm_' + s, 0, -a[0], 2, 95], ['upperarm_' + s, 1, -a[2] * m, 4, 80], ['upperarm_' + s, 2, a[1] * m, 4, 60], ['lowerarm_' + s, 0, -a[3], 1, 105], ['lowerarm_' + s, 1, -a[4] * m, 3, 100], ['hand_' + s, 2, 0, 5, 45], ['hand_' + s, 0, 0, 5, 45], ['hand_' + s, 1, 0, 9, 30]]; };
function solveHands(r: Rig, p: Pose, d: HoldDef, g: V3, e: V3, both: boolean, L: [number, number, number, number, number], R: [number, number, number, number, number]): void {
  const at = (v: V3): V3 => add(g, turn(v, e)), Z: V3 = [0, 0, 0]; const w = WRIST[d.hold];

  type Goal = [string, number[], number]; const S = (h: 'l' | 'r', q: [string, V3, number][]): Goal[] => q.map(([n, v, k]) => [`${n}_${h}`, at(v), k]), f = d.fore, melee = d.hold === 'sla' || d.hold === 'kniv';
  // höger hand: runt pistolgreppet med tummen bakom, eller runt ett skaft med tummen uppåt
  fit(r, p, Z, arms('r', R), S('r', melee ? [['hand', w, 1], ['middle_01', [-.034, -.012, .014], .8], ['pinky_01', [-.026, -.046, -.014], .6], ['index_01', [-.030, .010, .034], .5]] : [['hand', w, 1], ['middle_01', [-.034, -.042, .004], .8], ['pinky_01', [-.026, -.082, -.010], .6], ['thumb_01', [.006, -.012, -.050], .4]])); if (!both) return;
  // vänster hand: runt högerhanden (pistol), längre ner på skaftet, eller under framstocken med handflatan uppåt
  const lg = S('l', d.hold === 'pistol' ? [['hand', [.048, -.082, -.052], 1], ['middle_01', [.036, -.062, .026], .8], ['pinky_01', [.024, -.100, .016], .6], ['thumb_01', [.028, -.030, -.026], .4]] : melee ? [['hand', [-w[0], w[1], w[2] - .085], 1], ['middle_01', [.034, -.012, -.071], .8], ['pinky_01', [.026, -.046, -.099], .6]] : [['hand', [f[0] + .026, f[1] - .062, f[2] - .062], 1], ['middle_01', [f[0] + .004, f[1] - .048, f[2] + .024], .8], ['pinky_01', [f[0] - .030, f[1] - .040, f[2] + .006], .7], ['thumb_01', [f[0] + .046, f[1] - .034, f[2] - .030], .5]]);
  fit(r, p, Z, arms('l', L), lg);
}
/** Skyttens ställning: vänster fot fram, överkroppen lutar lite framåt. */
export function stance(r: Rig, p: Pose, twist: number): void { leg(r, p, 'l', 15, 6, 8, 16, 2); leg(r, p, 'r', -10, 8, 20, 14, -4); setB(r, p, 'pelvis', 4, -twist * .5, 0); spine(r, p, 5, twist * .5, 0); }
const SC = scratch(80), OUT = new Float32Array(80 * 12), HM = new Matrix4(), WM = new Matrix4(), ONE = new Vector3(1, 1, 1), EU = new Euler();
/** Vapnets läge räknat från högerhandens ben i den här ställningen. */
function local(r: Rig, p: Pose, g: V3, e: V3): Loc { r.solve(p.E, p.hip, 0, 0, 0, 0, OUT, 0, SC); const o = r.idx.hand_r! * 12, D = OUT; HM.set(D[o]!, D[o + 1]!, D[o + 2]!, D[o + 3]!, D[o + 4]!, D[o + 5]!, D[o + 6]!, D[o + 7]!, D[o + 8]!, D[o + 9]!, D[o + 10]!, D[o + 11]!, 0, 0, 0, 1).invert(); const L = { p: new Vector3(), q: new Quaternion() }; WM.compose(new Vector3(...g), L.q.setFromEuler(EU.set(-e[1] * RAD, e[0] * RAD, e[2] * RAD, 'YXZ')), ONE).premultiply(HM).decompose(L.p, L.q, new Vector3()); return L; }
const QT = new Quaternion(), PT = new Vector3(), KP = new Vector3(), KQ = new Quaternion();
/** Vapnets matris i världen utifrån handens matris. kick = rekyl 0..1. */
export function gunMatrix(f: HoldFit, hand: Matrix4, aim: number, pitch: number, kick: number, out: Matrix4): Matrix4 { const P = Math.max(-54.9, Math.min(54.9, pitch)), i = seg(P), k = (P - PITCHES[i]!) / (PITCHES[i + 1]! - PITCHES[i]!), a = aim * aim * (3 - 2 * aim), A = f.loc[i]!, B = f.loc[i + 1]!; QT.copy(A.q).slerp(B.q, k); PT.copy(A.p).lerp(B.p, k); QT.copy(KQ.copy(f.rest.q).slerp(QT, a)); PT.copy(KP.copy(f.rest.p).lerp(PT, a)); out.compose(PT, QT, ONE); if (kick > 0) { KQ.setFromEuler(EU.set(-kick * .10, 0, 0)); WM.compose(KP.set(0, kick * .006, -kick * .022), KQ, ONE); out.multiply(WM); } return out.premultiply(hand); }
const seg = (P: number): number => { let i = 0; while (i < 3 && PITCHES[i + 1]! <= P) i++; return i; };
const FITS = new Map<string, HoldFit>();
/** Slag i fem lägen: [gir, stigning, rullning], grepp (x räknat från mitten, y från axelhöjd, z framåt), ryggens vridning. */
type Key = [V3, V3, number]; const SWING: Record<'sla' | 'kniv', Key[]> = {
  sla: [[[-158, 58, 0], [-.17, -.03, .17], -30], [[-104, 14, 0], [-.21, -.12, .30], -20], [[-14, -4, 0], [.0, -.14, .46], 4], [[72, 4, 0], [.18, -.10, .34], 28], [[132, 30, 0], [.21, .02, .20], 40]],
  kniv: [[[14, 12, 0], [-.21, -.16, .24], -20], [[6, 6, 0], [-.22, -.10, .20], -26], [[4, 2, 0], [-.05, -.06, .56], 18], [[24, 0, 0], [.02, -.08, .50], 24], [[20, 8, 0], [-.12, -.14, .34], 0]] };
export function holdFor(r: Rig, who: string, id: string, d: HoldDef): HoldFit {
  const k = who + '|' + id; let F = FITS.get(k); if (F) return F; const B = r.bind, b = (n: string): V3 => { const i = r.idx[n]! * 3; return [B[i]!, B[i + 1]!, B[i + 2]!]; }, sh = b('upperarm_r'), both = d.hold !== 'kniv', now = (p: Pose, n: string): V3 => { r.solve(p.E, p.hip, 0, 0, 0, 0, OUT, 0, SC); const i = r.idx[n]! * 3; return [SC.T[i]!, SC.T[i + 1]!, SC.T[i + 2]!]; };
  const loc: Loc[] = [], long = d.hold === 'lang', aim = PITCHES.map((pt, i) => { const p = newPose(r); stance(r, p, 0); p.hip[1] = 0; let g: V3, e: V3 = [0, pt, 0];
    if (d.hold === 'sla' || d.hold === 'kniv') { const q = SWING[d.hold][i]!; e = q[0]; spine(r, p, 6 + (i === 2 ? 6 : 0), q[2], 0); head(r, p, 0, -q[2] * .9, 0); g = [q[1][0], sh[1] + q[1][1], sh[2] + .05 + q[1][2]]; }
    else { const tw = long ? -34 : -7; spine(r, p, (long ? 7 : 5) - pt * .34, tw, 0); head(r, p, -pt * .46 + (long ? 13 : 3), -tw * .86, long ? 14 : 0); if (long) setB(r, p, 'spine_03', p.E[r.idx.spine_03! * 3]!, p.E[r.idx.spine_03! * 3 + 1]!, 4);
      const hd = now(p, 'head'), s0 = now(p, 'upperarm_r'); if (long) g = add([s0[0] * .74, s0[1] + .058, s0[2] + .050], turn([0, -.02, d.stock], e)); else g = add([.004, hd[1] + .012, hd[2] + .02], turn([0, -.052, .45], e)); }
    gripHand(r, p, 'r', .86, .5); gripHand(r, p, 'l', long ? .66 : .84); solveHands(r, p, d, g, e, both, d.hold === 'pistol' ? [66, 4, 34, 40, 40] : long ? [60, 4, 24, 56, -70] : [50, 10, 30, 70, 20], d.hold === 'pistol' ? [72, 2, 14, 30, 40] : long ? [40, 46, 10, 104, 40] : [54, 14, 16, 60, 30]); if (d.hold === 'kniv') { setB(r, p, 'upperarm_l', -34, -34, 14); setB(r, p, 'lowerarm_l', -104, -30, 0); gripHand(r, p, 'l', .75); } loc.push(local(r, p, g, e)); return p; });
  const ready = newPose(r); leg(r, ready, 'l', 3, 4, 7, 6, 2); leg(r, ready, 'r', 2, 4, 9, 6, 2); spine(r, ready, 2); let e: V3, g: V3, L: [number, number, number, number, number] = [26, 6, 30, 78, 30], R: [number, number, number, number, number] = [6, 14, 10, 60, 40], two = both;
  if (long) { e = [44, -36, 10]; g = [sh[0] * .80, sh[1] - .27, sh[2] + .17]; L = [22, 4, 30, 70, 30]; R = [-8, 26, 4, 84, 40]; } else if (d.hold === 'pistol') { e = [14, -52, 0]; g = [-.05, sh[1] - .36, sh[2] + .24]; R = [22, 4, 26, 62, 40]; } else if (d.hold === 'sla') { e = [-4, -66, 0]; g = [sh[0] * 1.36, sh[1] - .57, sh[2] + .11]; R = [6, 8, 6, 24, 10]; two = false; } else { e = [4, -18, 0]; g = [sh[0] * 1.3, sh[1] - .50, sh[2] + .20]; R = [4, 8, 8, 44, 20]; two = false; }
  gripHand(r, ready, 'r', .86, long || d.hold === 'pistol' ? .22 : .86); gripHand(r, ready, 'l', two ? .66 : .3); solveHands(r, ready, d, g, e, two, L, R); if (!two) { setB(r, ready, 'upperarm_l', -4, -6, 9); setB(r, ready, 'lowerarm_l', -22, -10, 0); }
  F = { aim, ready, loc, rest: local(r, ready, g, e) }; FITS.set(k, F); return F;
}
const UP = ['clavicle', 'upperarm', 'lowerarm', 'hand', 'thumb_01', 'thumb_02', 'thumb_03', ...FING.flatMap(f => [f + '_01', f + '_02', f + '_03'])]; const idxs = new Map<Rig, { arm: number[]; back: number[] }>();
const parts = (r: Rig): { arm: number[]; back: number[] } => { let q = idxs.get(r); if (!q) idxs.set(r, q = { arm: UP.flatMap(n => [r.idx[n + '_l'], r.idx[n + '_r']]).filter((v): v is number => v !== undefined), back: ['spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'].map(n => r.idx[n]!) }); return q; };
/** Lägger vapenställningen ovanpå kroppens rörelse. aim 0 = vila, 1 = siktar; pitch i grader; twist = hur mycket benen är vridna mot siktet. */
export function applyHold(r: Rig, T: Pose, f: HoldFit, aim: number, pitch: number, twist = 0, kick = 0, legs = true): void {
  const P = Math.max(-54.9, Math.min(54.9, pitch)), i = seg(P), k = (P - PITCHES[i]!) / (PITCHES[i + 1]! - PITCHES[i]!), A = f.aim[i]!.E, B = f.aim[i + 1]!.E, R = f.ready.E, q = parts(r), a = aim * aim * (3 - 2 * aim);
  for (const b of q.arm) for (let d = 0; d < 3; d++) { const j = b * 3 + d; T.E[j] = R[j]! + (A[j]! + (B[j]! - A[j]!) * k - R[j]!) * a; }
  for (const b of q.back) for (let d = 0; d < 3; d++) { const j = b * 3 + d, v = A[j]! + (B[j]! - A[j]!) * k; T.E[j] = T.E[j]! + (v - T.E[j]!) * a; } if (a > 0 && twist) { for (const n of ['spine_01', 'spine_02', 'spine_03']) T.E[r.idx[n]! * 3 + 1]! -= twist * a / 3; }
  if (kick > 0) { T.E[r.idx.spine_03! * 3]! -= kick * 4; T.E[r.idx.clavicle_r! * 3 + 1]! -= kick * 3; } if (legs && a > .01) { const S = f.aim[2]!.E; for (const n of ['thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', 'pelvis']) for (let d = 0; d < 3; d++) { const j = r.idx[n]! * 3 + d; T.E[j] = T.E[j]! + (S[j]! - T.E[j]!) * a; } } else if (a > .01) { const o = r.idx.pelvis! * 3, q1 = r.idx.spine_01! * 3; for (let d = 0; d < 3; d++) T.E[q1 + d]! -= (T.E[o + d]! - f.aim[2]!.E[o + d]! - (d === 1 ? twist : 0)) * a; /* ryggen tar upp höfternas gung, så att siktet är stadigt */ }
}
