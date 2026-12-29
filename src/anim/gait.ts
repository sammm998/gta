/** Gång och löpning. Fötterna styr: foten i marken flyttas bakåt exakt lika fort som kroppen går framåt (står alltså stilla på gatan), knä och höft räknas ut från det. */
import type { Rig } from './rig'; import { type Pose, arm, hand, head, leg, setB, spine } from './pose';
const RAD = Math.PI / 180, DEG = 180 / Math.PI, TAU = Math.PI * 2, cl = (x: number, a = 0, b = 1): number => x < a ? a : x > b ? b : x, sm = (x: number): number => { const t = cl(x); return t * t * (3 - 2 * t); }, mix = (a: number, b: number, k: number): number => a + (b - a) * k;
const her = (p0: number, m0: number, p1: number, m1: number, t: number): number => { const a = t * t, b = a * t; return (2 * b - 3 * a + 1) * p0 + (b - 2 * a + t) * m0 + (3 * a - 2 * b) * p1 + (b - a) * m1; };
/** Hur mycket löpning det är vid farten v (0 går, 1 springer). */
export const running = (v: number): number => sm((v - 2.05) / .75);
/** Steglängd för två steg (en hel gångcykel) vid farten v. */
export const stride = (v: number, h: number): number => { const k = h / 1.75, a = .56 + .60 * v, b = .96 + .43 * v, r = running(v); return k * (a + (b - a) * r); };
/** Personligt sätt att gå: armar (1 = vanligt), bredd mellan fötterna, gung, böjd rygg i grader, fötternas vinkel utåt. */
export interface Style { arms: number; wide: number; bob: number; slouch: number; toe: number; sway: number } const PLAIN: Style = { arms: 1, wide: 1, bob: 1, slouch: 0, toe: 6, sway: 1 };
/** Ett sätt att gå för varje person: k = 0..1, slump. */
export const styleOf = (a: number, b: number, c: number, fem = 0): Style => ({ arms: .62 + a * .75, wide: fem > .5 ? .35 + b * .5 : .75 + b * .8, bob: .7 + c * .7, slouch: Math.max(0, (a * 7 + b * 5) % 1 - .45) * 14, toe: 3 + ((b * 13 + c * 3) % 1) * 9, sway: .6 + ((c * 17 + a) % 1) * .8 });
interface Foot { z: number; y: number; pitch: number; toe: number }
/** En fots bana i kroppens mått: q = fas (0 = hälen i marken), S = steglängd, d = andel av tiden i marken, r = löpning, k = rörelsens storlek. */
function foot(r: Rig, q: number, S: number, d: number, run: number, k: number, F: Foot): Foot {
  const f = r.leg.foot, sole = r.leg.sole, heel = .05, reach = S * d, a0 = mix(.395, .37, run) * reach + .015 * k, up = mix(21, 7, run) * k, off = mix(58, 52, run) * k;
  /* fotens vinkel: tårna upp när hälen tar i, platt, sedan lyfter hälen */ const pit = (t: number): number => t < .2 ? up * (1 - sm(t / mix(.17, .12, run))) : -off * Math.pow(cl((t - mix(.52, .42, run)) / mix(.48, .58, run)), 1.9);
  const ank = (z: number, p: number): void => { if (p >= 0) { const a = p * RAD; F.z = z - heel + heel * Math.cos(a) - f * Math.sin(a); F.y = heel * Math.sin(a) + f * Math.cos(a); } else { const a = -p * RAD; F.z = z + sole - sole * Math.cos(a) + f * Math.sin(a); F.y = sole * Math.sin(a) + f * Math.cos(a); } };
  if (q < d) { const t = q / d; F.pitch = pit(t); ank(a0 - S * q, F.pitch); F.toe = F.pitch < 0 ? Math.min(56, -F.pitch) : 0; return F; }
  const u = (q - d) / (1 - d), w = S * (1 - d); ank(a0 - reach, -off); const z0 = F.z, y0 = F.y; ank(a0, up); const z1 = F.z, y1 = F.y; const lift = mix(.016, .07 + S * .050, run) * k;
  F.z = her(z0, w * mix(.30, -.12, run), z1, -w * mix(.72, .42, run), u); F.y = her(y0, mix(.42, .55, run) * k, y1, mix(-.05, -.10, run) * k, u) + lift * Math.pow(Math.sin(Math.PI * Math.pow(u, mix(.92, .75, run))), 2); F.pitch = u < .22 ? -off - mix(5, 16, run) * k * Math.sin(u / .22 * Math.PI / 2) : mix(-off - mix(5, 16, run) * k, up, sm((u - .22) / mix(.6, .7, run))); F.toe = Math.min(56, off) * (1 - sm(u / .35)); return F;
}
const FT: [Foot, Foot] = [{ z: 0, y: 0, pitch: 0, toe: 0 }, { z: 0, y: 0, pitch: 0, toe: 0 }], H0: Foot = { z: 0, y: 0, pitch: 0, toe: 0 };
/** ph = fas 0..1 (vänster häl i marken vid 0), v = m/s, f = kvinnlig höftrörelse 0..1, lean = lutning, turn = sväng -1..1. */
export function gait(r: Rig, p: Pose, ph: number, v: number, f = .5, lean = 0, turn = 0, st: Style = PLAIN): void {
  const run = running(v), wk = 1 - run, k = sm(v / .55), amp = cl(v / 1.35, 0, 1.15), L = r.leg, len = L.thigh + L.shin, S = stride(v, r.height) * cl(v / .12), d = mix(mix(.66, .585, cl((v - .4) / 1.4)), mix(.35, .23, cl((v - 2.6) / 4)), run), F = ph - Math.floor(ph), c = Math.cos(F * TAU), s = Math.sin(F * TAU);
  /* bäckenet: vrids fram med benet, sänks på svingsidan, förs över foten som står */
  const yaw = -c * (4.2 * amp * wk + run * 7) * st.sway, tip = mix(1, 5.5, run) + lean * .25, roll = s * (2 + 2.6 * f) * amp * st.sway * mix(1, .8, run), shift = s * (.017 + .008 * st.wide) * amp * mix(1, .4, run);
  for (const [i, q] of [[0, F], [1, F + .5]] as const) foot(r, q - Math.floor(q), S, d, run, k, FT[i]);
  /* höftledens höjd: längst ner när båda fötterna är i marken (gång), längst ner mitt i steget och ett litet svävande hopp mellan stegen (löpning) */
  const th = Math.sin(yaw * RAD) * -.09, top = len * .996, high = (o: Foot, m: number): number => o.y + Math.sqrt(Math.max(.1, (len * m) ** 2 - o.z * o.z)); let y = 0;
  if (run < 1) { const lo = high(foot(r, 0, S, d, run, k, H0), .9965) + .004, m = Math.min(L.foot + top * .992, lo + (.040 + .016 * amp) * st.bob); y = mix(lo, m, Math.pow(.5 - .5 * Math.cos((F - .035) * 2 * TAU), .8)); y = mix(L.foot + top, y, k); }
  if (run > 0) { const lo = Math.min(high(foot(r, 0, S, d, run, k, H0), .975), high(foot(r, d - 1e-4, S, d, run, k, H0), .99)), T = S / Math.max(1, v), fl = Math.max(.02, .5 - d), top2 = 9.8 * (fl * T) ** 2 / 8, dip = Math.min(.07, top2 * 4 * d / (Math.PI * fl)), g = (F * 2 % 1) / 2, yr = g < d ? lo - dip * Math.sin(Math.PI * g / d) : lo + top2 * 4 * ((g - d) / fl) * (1 - (g - d) / fl); y = mix(y, yr, run); }
  setB(r, p, 'pelvis', tip, yaw, -roll);
  for (const i of [0, 1] as const) { const o = FT[i], m = i ? -1 : 1, hz = th * m, hy = y - m * Math.sin(roll * RAD) * .09, z = o.z - hz, h = hy - o.y, C = cl(Math.hypot(z, h), .2, len * .9995), kn = Math.PI - Math.acos(cl((L.thigh ** 2 + L.shin ** 2 - C * C) / (2 * L.thigh * L.shin), -1, 1)), ta = Math.atan2(z, h) + Math.acos(cl((L.thigh ** 2 + C * C - L.shin ** 2) / (2 * L.thigh * C), -1, 1)), hip = ta * DEG + tip, knee = kn * DEG; /* fötterna går nästan på en linje */ const X = mix(.055, .028, run) * st.wide, out = (Math.atan2(X - .092, len) - 0) * DEG - m * (shift / len * DEG) + m * roll; leg(r, p, i ? 'r' : 'l', hip, out, st.toe * mix(1, .4, run) - m * yaw, knee, tip - hip + knee + o.pitch, o.toe); }
  const up = L.hip; p.hip[0] = shift; p.hip[1] = y - up - r.bind[r.idx.pelvis! * 3 + 1]!; p.hip[2] = 0;
  /* överkroppen vrids mot benen, huvudet hålls stilla */
  const tw = c * (6.5 * amp * wk + run * 12), sl = st.slouch * wk; spine(r, p, 1.5 - tip * .6 + sl + run * 8 + lean, tw - yaw * .6 + turn * 12, roll * .9); head(r, p, -1.2 - sl * .85 - run * 7 - lean * .7 + Math.sin(F * 2 * TAU + .6) * .8 * amp, -tw * .55 - yaw * .3 + turn * 11, -roll * .12);
  /* armarna: släpar lite efter, armbågen böjs mer när armen går fram */
  const A = (q: number): number => Math.cos((q - .035) * TAU) + .12 * Math.cos((q - .035) * 2 * TAU), sw = (15 * amp + 4 * k) * wk * st.arms + run * (30 + 2.4 * cl(v - 3, 0, 4));
  for (const [e, q] of [['l', F + .5], ['r', F]] as const) { const a = A(q), g = A(q - .06); arm(r, p, e, a * sw + mix(-1, 1, run) + sl * .5, mix(6.5, 9, run), mix(5, 26, run), mix(11 + Math.max(0, g + .55) * 11 * amp * st.arms, 86 + g * 13, run), mix(18, 8, run), 3); setB(r, p, 'clavicle_' + e, 0, (e === 'l' ? -1 : 1) * a * (2.2 * amp + run * 3), 0); hand(r, p, e, .24 + run * .36); }
}
