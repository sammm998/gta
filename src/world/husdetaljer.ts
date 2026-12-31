/** Det som gör att hus i Los Angeles och New York inte ser platta ut: balkonger, utskott i andra färger, bilplatser under huset, uppfarter, takpannor. Körs i arbetartråden, anropas av stadshus.ts. */
import { inRing, type Pt } from './meshbuild'; import type { Dk } from './detail'; import type { StilRad } from './stadshus';
type V3 = readonly [number, number, number];
export interface Vagg { A: Pt; E: Pt; L: number; nx: number; nz: number; f: number; x: number; z: number; ry: number; per: number }
export interface HusForm { s: StilRad; col: number; seed: number; h: number; rings: Pt[][]; base: number; y1: number }
export interface Verktyg<H extends HusForm> { K: Dk; lod: number; loc: (w: Vagg, x: number, z: number) => Pt; road: (x: number, z: number) => boolean; inAny: (x: number, z: number, not: number) => boolean; hAt: (x: number, z: number) => number; iron: (a: V3, b: V3, hx: number, hy: number, hz: number, kind: number, col?: number) => void; quad: (p: readonly V3[], n: V3, uv: readonly (readonly [number, number])[], h: H, part: number, ex: readonly [number, number, number, number]) => void; solids: number[]; lamp: (x: number, z: number, r: number, c: V3, y: number, hgt?: number) => void; /** Ställer en parkerad bil. */ bil?: (x: number, y: number, z: number, vrid: number, v: number) => void; /** Här får inga träd stå: linje och halv bredd. */ rent?: number[]; /** Lägger en bit mark: fyra hörn moturs, 0 = trottoar, 1 = betong. */ golv: (p: readonly V3[], sort: number) => void; /** Är det gräs här? */ gras: (x: number, z: number) => boolean; /** Buskar: x, z, storlek. */ busk?: number[]; kulor: string[] }
const CAP = .15;

/** Samma indelning i fack och våningar som fasadens material räknar fram. */
export function fack(h: HusForm, w: Vagg): { n: number; bw: number; nf: number; fh: number; gf: number } { const s = h.s, n = Math.max(1, Math.round(w.L / s.bay)), nf = Math.max(1, Math.floor((h.h - s.gf + .6) / s.fh)); return { n, bw: w.L / n, nf, fh: Math.max(h.h - s.gf, 2.4) / nf, gf: s.gf }; }

export function husdetaljer<H extends HusForm>(v: Verktyg<H>) {
  const { K, lod, loc, road, inAny, hAt, iron, quad, solids, golv, gras, kulor } = v; const P = (w: Vagg, x: number, y: number, z: number): V3 => { const q = loc(w, x, z); return [q[0], y, q[1]]; };
  const fritt = (w: Vagg, xs: number[], z: number, hi: number): boolean => xs.every(x => { const p = loc(w, x, z); return !road(p[0], p[1]) && !inAny(p[0], p[1], hi); });

  /** Utskott: varannan del av fasaden hänger ut och har en annan färg, som på de nya lägenhetshusen. Svarar vilka fack som är upptagna. */
  function utskott(h: H, hi: number, w: Vagg, y1: number, rnd: () => number): Set<number> {
    const tagna = new Set<number>(), { n, bw, fh, gf } = fack(h, w); if (n < 4 || h.h < 8.5 || h.h > 44) return tagna; const B = n > 9 && rnd() < .5 ? 3 : 2, steg = B + (rnd() < .4 ? 3 : 2), d = .8 + rnd() * .55, m = Math.floor((n - B) / steg), k0 = Math.floor((n - B - m * steg) / 2), alt = [22, 63, 43, 42, 28, 31, 54, 59, 34, 41, 24, 21][(h.seed * 7 + 3) % 12]!, y0 = h.base + Math.max(gf, gf ? 0 : fh), top = rnd() < .55 ? y1 + .85 : y1 - (h.h > 14 && rnd() < .5 ? fh : 0) - .02; if (top - y0 < fh * .9) return tagna;
    for (let k = k0; k + B <= n; k += steg) {
      const a = k * bw - w.L / 2 + .04, b = (k + B) * bw - w.L / 2 - .04, W = b - a; if (!fritt(w, [a, (a + b) / 2, b], d + .5, hi)) continue; const nn: V3 = [w.nx, 0, w.nz], tx = (w.E[0] - w.A[0]) / w.L, tz = (w.E[1] - w.A[1]) / w.L, ex = [W, 0, alt, 1] as const, u0 = y0 - h.base, u1 = top - h.base; for (let i = 0; i < B; i++) tagna.add(k + i);
      const l = b, r = a; // väggens x växer från E mot A
      quad([P(w, l, y0, d), P(w, l, top, d), P(w, r, top, d), P(w, r, y0, d)], nn, [[W, u0], [W, u1], [0, u1], [0, u0]], h, 0, ex);
      quad([P(w, l, y0, 0), P(w, l, top, 0), P(w, l, top, d), P(w, l, y0, d)], [-tx, 0, -tz], [[d, u0], [d, u1], [0, u1], [0, u0]], h, 4, ex); quad([P(w, r, y0, d), P(w, r, top, d), P(w, r, top, 0), P(w, r, y0, 0)], [tx, 0, tz], [[d, u0], [d, u1], [0, u1], [0, u0]], h, 4, ex);
      quad([P(w, l, top, d), P(w, l, top, -.02), P(w, r, top, -.02), P(w, r, top, d)], [0, 1, 0], [[W, 0], [W, d], [0, d], [0, 0]], h, 4, ex); quad([P(w, l, y0, 0), P(w, l, y0, d), P(w, r, y0, d), P(w, r, y0, 0)], [0, -1, 0], [[W, 0], [W, d], [0, d], [0, 0]], h, 4, ex); if (top > y1) quad([P(w, r, y1 - .9, -.02), P(w, r, top, -.02), P(w, l, top, -.02), P(w, l, y1 - .9, -.02)], [-w.nx, 0, -w.nz], [[W, 0], [W, 1], [0, 1], [0, 0]], h, 4, ex);
    }
    return tagna;
  }

  /** Hus som står på pelare: pelare runt kanten och en indragen foajé av glas mitt under. */
  function pelarhus(h: H, hi: number, mh: number): void {
    const r = h.rings[0]!, n = r.length, y = h.base - .4, H = mh + .4, t = Math.min(1.5, .75 + h.h * .006), sten = kulor[h.col] && h.col ? kulor[h.col]! : h.s.wall; let cx = 0, cz = 0, A2 = 0; for (let i = 0, j = n - 1; i < n; j = i++) { const q = r[j]![0] * r[i]![1] - r[i]![0] * r[j]![1]; A2 += q; cx += (r[j]![0] + r[i]![0]) * q; cz += (r[j]![1] + r[i]![1]) * q; } if (Math.abs(A2) < 60) return; cx /= 3 * A2; cz /= 3 * A2;
    const box = (x: number, z: number, q: number): void => { solids.push(x - q, z - q, x + q, z - q, h.base - .5, h.base + mh, x + q, z - q, x + q, z + q, h.base - .5, h.base + mh, x + q, z + q, x - q, z + q, h.base - .5, h.base + mh, x - q, z + q, x - q, z - q, h.base - .5, h.base + mh); };
    for (let j = 0; j < n; j++) { const A = r[j]!, E = r[(j + 1) % n]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < 5) continue; const tx = (E[0] - A[0]) / L, tz = (E[1] - A[1]) / L, nx = tz, nz = -tx, m = Math.max(1, Math.round(L / 9)), ry = Math.atan2(nx, nz); for (let k = 0; k < m; k++) { const s = Math.min(L - t, Math.max(t, k * L / m)), x = A[0] + tx * s - nx * t, z = A[1] + tz * s - nz * t; if (road(x, z)) continue; K.at(x, y, z, ry).c(sten, .8).box(0, H / 2, 0, t, H, t, 3); box(x, z, t * .55); } }
    const f = .56, q = r.map(p => [cx + (p[0] - cx) * f, cz + (p[1] - cz) * f] as Pt); if (q.some(p => road(p[0], p[1])) || mh > 40) return;
    for (let j = 0; j < n; j++) { const A = q[j]!, E = q[(j + 1) % n]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < .6) continue; const nx = (E[1] - A[1]) / L, nz = -(E[0] - A[0]) / L; K.at((A[0] + E[0]) / 2, y, (A[1] + E[1]) / 2, Math.atan2(nx, nz)).c('1a2226', .07, .5, 2.6, .06).box(0, H / 2, 0, L, H, .06, 3 | 4).c('8f9599', .35, .8); if (!lod) for (let k = 0; k <= L / 1.6; k++) K.box(-L / 2 + Math.min(L, k * 1.6), H / 2, .06, .07, H, .1, 4); solids.push(A[0], A[1], E[0], E[1], h.base - .5, h.base + mh); }
  }

  /** Pelargång framför museer, domstolar och börsen: pelare på socklar, bjälklag med tandsnitt och gavel. Stenen har husets färg. */
  function kolonnad(h: H, hi: number, w: Vagg, y1: number): boolean {
    const top = y1 - h.base; if (w.L < 13 || top < 7.5) return false; const H = Math.min(top - 2.2, 17), r = Math.max(.36, Math.min(.82, H * .052)), d = r * 2.1, steg = Math.max(r * 5.2, 2.6), W = Math.min(w.L - 2.4, Math.max(steg * 3.2, w.L * .74), 46), n = Math.max(2, Math.round(W / steg / 2) * 2 - 1) + 1; if (!fritt(w, [-W / 2, 0, W / 2], d + r + 1.7, hi)) return false;
    const sten = kulor[h.col] && h.col ? kulor[h.col]! : h.s.wall, st = W / (n - 1); K.at(w.x, h.base, w.z, w.ry).c(sten, .82); if (v.lod) { for (let k = 0; k < n; k++) K.cyl(-W / 2 + k * st, 0, d, H, r, r * .84, 6); }
    else for (let k = 0; k < n; k++) { const x = -W / 2 + k * st; K.box(x, .22, d, r * 2.9, .75, r * 2.9, 2).cyl(x, .59, d, .16, r * 1.32, r * 1.32, 14).cyl(x, .75, d, .14, r * 1.14, r * 1.14, 14).cyl(x, .88, d, H - .88 - r * 1.15, r, r * .85, 18).cyl(x, H - r * 1.18, d, .1, r * .98, r * .98, 14).cyl(x, H - r * 1.1, d, r * .8, r * .86, r * 1.22, 14).box(x, H - r * .15, d, r * 2.7, r * .34, r * 2.7);
      const p = loc(w, x, d), q = r * 1.02; solids.push(p[0] - q, p[1] - q, p[0] + q, p[1] - q, h.base - .5, h.base + H, p[0] + q, p[1] - q, p[0] + q, p[1] + q, h.base - .5, h.base + H, p[0] + q, p[1] + q, p[0] - q, p[1] + q, h.base - .5, h.base + H, p[0] - q, p[1] + q, p[0] - q, p[1] - q, h.base - .5, h.base + H); }
    const e = Math.min(1.7, H * .15), D = d + r * 1.25, B = W + r * 2.9; K.box(0, H + e * .24, D / 2, B, e * .48, D, 4).box(0, H + e * .66, D / 2 - .03, B - .06, e * .36, D - .06, 4).box(0, H + e * .92, D / 2 + .16, B + .4, e * .16, D + .3, 4);
    if (!v.lod) for (let x = -B / 2 + .2; x < B / 2; x += .42) K.box(x, H + e * .80, D + .06, .2, .17, .14, 4 | 1);
    /* gavel om bredden är lagom och huset är högt nog bakom */ if (W < 34 && top > H + e + 1) { const g = Math.min(W * .15, top + 2.5 - H - e), y = H + e, b = B / 2 + .2, z = D + .3; K.quad([-b, y, z - .35], [b, y, z - .35], [0, y + g - .2, z - .35], [0, y + g - .2, z - .35]); for (const s of [-1, 1]) { const a: V3 = [s * b, y, z], c: V3 = [0, y + g, z], a2: V3 = [s * b, y, -.1], c2: V3 = [0, y + g, -.1], u: V3 = [s * b, y - .02, z], o: V3 = [0, y + g - .42, z]; if (s < 0) { K.quad(a, c, c2, a2, true); K.quad(u, o, c, a, true); } else { K.quad(a2, c2, c, a, true); K.quad(a, c, o, u, true); } } }
    return true;
  }

  /** En balkong: platta, räcke (järn, puts eller glas) och skjutdörr av glas. y räknas från husets golv. */
  function balkong(h: H, w: Vagg, x: number, y: number, W: number, d: number, typ: number, jarn: number): void {
    const c = kulor[h.col] ?? 'd9d2c4'; K.at(w.x, h.base, w.z, w.ry).c(typ === 1 ? c : 'c9c4b8', .88).box(x, y - .05, d / 2, W, .18, d);
    K.c('e9e6de', .5).box(x, y + 1.13, .04, Math.min(W - .3, 2.2), 2.2, .07, 4).c('141a1f', .06, .35).box(x, y + 1.13, .05, Math.min(W - .3, 2.2) - .14, 2.06, .07, 4).c('e9e6de', .5).box(x, y + 1.13, .06, .06, 2.1, .08, 4);
    if (typ === 1) K.c(c, .9).box(x, y + .52, d - .06, W, 1.02, .12).box(x - W / 2 + .06, y + .52, d / 2, .12, 1.02, d - .1).box(x + W / 2 - .06, y + .52, d / 2, .12, 1.02, d - .1);
    else if (typ === 2) K.c('86a0a6', .07, .45).box(x, y + .55, d - .05, W - .06, .92, .03).box(x - W / 2 + .05, y + .55, d / 2, .03, .92, d - .1).box(x + W / 2 - .05, y + .55, d / 2, .03, .92, d - .1).c('b9bec0', .3, .8).box(x, y + 1.05, d - .05, W, .05, .06);
    else { const Y = h.base + y + .04, a = x - W / 2 + .05, b = x + W / 2 - .05; iron(P(w, a, Y, d - .05), P(w, b, Y, d - .05), 0, 1.02, 0, 0, jarn); iron(P(w, a, Y, .02), P(w, a, Y, d - .05), 0, 1.02, 0, 0, jarn); iron(P(w, b, Y, .02), P(w, b, Y, d - .05), 0, 1.02, 0, 0, jarn); }
    if ((h.seed * 13 + Math.round(x * 3 + y * 7)) % 5 === 0) K.c(['3f6a34', '6b4a2e', '8a8f92', 'b0563a'][Math.abs(Math.round(x + y)) & 3]!, .9).box(x + W * .3, y + .32, d * .45, .42, .55, .42);
  }
  function balkonger(h: H, hi: number, w: Vagg, rnd: () => number, tagna: Set<number>): void {
    if (lod) return; const id = h.s.id, { n, bw, nf, fh, gf } = fack(h, w), f0 = gf > 3 ? 0 : 1; if (nf <= f0 || w.L < 6) return; const andel = id === 'nybygge' ? .85 : id === 'hyreshotell' ? .5 : id === 'stuckatur' ? .62 : id === 'efterkrig' ? .5 : 0; if (rnd() > andel) return;
    const typ = id === 'nybygge' ? (rnd() < .5 ? 2 : 0) : id === 'efterkrig' ? (rnd() < .5 ? 1 : 0) : id === 'hyreshotell' ? Math.floor(rnd() * 3) : rnd() < .4 ? 1 : 0, d = 1.15 + rnd() * .5, steg = id === 'stuckatur' ? 2 : id === 'nybygge' ? 1 : 3 + Math.floor(rnd() * 2), k0 = tagna.size ? 0 : Math.floor(((n - 1) % steg) / 2), W = Math.min(bw * .94, 3.3), jarn = h.seed % 3 === 0 ? 2 : 0; if (W < 1.7) return; let kvar = 64;
    for (let k = k0; k < n; k += tagna.size ? 1 : steg) { if (tagna.has(k)) continue; const x = (k + .5) * bw - w.L / 2; if (!fritt(w, [x - W / 2, x + W / 2], d + .4, hi)) continue; for (let f = f0; f < nf && kvar-- > 0; f++) balkong(h, w, x, gf + f * fh + .1, W, d, typ, jarn); }
  }

  /** Spanskt hus: rad av takpannor på krönet, en liten list av pannor och små järnbalkonger. */
  function spanskt(h: H, hi: number, front: Vagg[], platt: boolean, rnd: () => number): void {
    if (platt) for (const w of front) if (w.L > 2) { K.at(w.x, h.y1, w.z, w.ry).c(['9c5238', '8a4630', 'a8623f'][h.seed % 3]!, .92).quad([-w.L / 2 - .1, -.32, .55], [w.L / 2 + .1, -.32, .55], [w.L / 2 + .1, .1, -.05], [-w.L / 2 - .1, .1, -.05]).quad([w.L / 2 + .1, -.34, .55], [-w.L / 2 - .1, -.34, .55], [-w.L / 2 - .1, -.42, 0], [w.L / 2 + .1, -.42, 0]); if (!lod) for (let x = -w.L / 2; x < w.L / 2; x += .5) K.rod([x, -.29, .56], [x, .12, -.05], .075, 5); }
    if (lod) return; for (const w of front) { const { n, bw, nf, fh, gf } = fack(h, w); if (nf < 2 || w.L < 5) continue; for (let f = 1; f < Math.min(nf, 5); f++) for (let k = 0; k < n; k++) { if (rnd() > .3) continue; const x = (k + .5) * bw - w.L / 2, W = Math.min(1.5, bw * .6), y = gf + f * fh + h.s.sill * fh - .12, Y = h.base + y; if (!fritt(w, [x], .8, hi)) continue; K.at(w.x, h.base, w.z, w.ry).c('3a2c24', .7).box(x, y - .04, .2, W, .08, .4); iron(P(w, x - W / 2, Y, .4), P(w, x + W / 2, Y, .4), 0, .8, 0, 0); iron(P(w, x - W / 2, Y, .02), P(w, x - W / 2, Y, .4), 0, .8, 0, 0); iron(P(w, x + W / 2, Y, .02), P(w, x + W / 2, Y, .4), 0, .8, 0, 0); } }
  }

  /** Luftkylare som sticker ut under fönstren. */
  function kylare(h: H, w: Vagg, rnd: () => number): void { if (lod) return; const { n, bw, nf, fh, gf } = fack(h, w); let kvar = 9; for (let f = gf > 3 ? 0 : 1; f < Math.min(nf, 6); f++) for (let k = 0; k < n && kvar; k++) if (rnd() < .09) { kvar--; const x = (k + .5) * bw - w.L / 2, y = gf + f * fh + h.s.sill * fh + .22; K.at(w.x, h.base, w.z, w.ry).c('cfcac0', .7, .1).box(x, y, .2, .66, .42, .42).c('8b8a85', .7, .2).box(x, y, .42, .58, .34, .02); } }

  /** Vägen ut till gatan från en vägg: svarar hur många meter det är, eller 0 om något står i vägen. */
  function utvag(w: Vagg, hi: number, x: number, hw: number, max = 26): number { for (let z = .6; z < max; z += .5) { const p = loc(w, x, z); if (road(p[0], p[1])) return z; for (const q of [-hw, hw]) { const e = loc(w, x + q, z); if (inAny(e[0], e[1], hi)) return 0; } } return 0; }
  /** Betongremsa på marken från väggen till gatan, med ramp ner över kantstenen. */
  function gang(w: Vagg, x: number, hw: number, z0: number, L: number): void {
    const rad = (z: number, y: number, b: number): [V3, V3] => [-b, b].map(q => { const p = loc(w, x + q, z); return [p[0], hAt(p[0], p[1]) + y, p[1]] as V3; }) as [V3, V3]; let f = rad(z0, CAP + .035, hw); const n = Math.max(1, Math.round((L - .25 - z0) / 1.5)); for (let i = 1; i <= n; i++) { const e = rad(z0 + (L - .25 - z0) * i / n, CAP + .035, hw); golv([e[0], e[1], f[1], f[0]], 1); f = e; } const e = rad(L + .5, .03, hw * 1.12); golv([e[0], e[1], f[1], f[0]], 1); const a = loc(w, x, z0), b = loc(w, x, L); v.rent?.push(a[0], a[1], b[0], b[1], hw + .5);
  }
  /** Framför butiker ska det vara trottoar ända in till väggen, inte gräsmatta. */
  function forgard(w: Vagg): void { if (lod) return; const n = Math.max(1, Math.round(w.L / 3)), s = w.L / n, m = loc(w, 0, 1); if (!gras(m[0], m[1]) && !gras(...loc(w, -w.L * .4, 1)) && !gras(...loc(w, w.L * .4, 1))) return; const y = (x: number, z: number): V3 => { const p = loc(w, x, z); return [p[0], hAt(p[0], p[1]) + CAP + .024, p[1]]; }; for (let i = 0; i < n; i++) { const a = i * s - w.L / 2, b = a + s, x = (a + b) / 2; let D = 0; for (let z = .5; z < 15; z += .5) { if (!gras(...loc(w, x, z))) break; D = z; } if (!D) continue; D += .4; const k = Math.max(1, Math.round(D / 2)); for (let j = 0; j < k; j++) { const z0 = D * j / k - .02, z1 = D * (j + 1) / k; golv([y(a, z1), y(b, z1), y(b, z0), y(a, z0)], 0); } } }
  /** Garageuppfart, ofta med en bil på. */
  function uppfart(h: H, hi: number, w: Vagg, x: number, rnd: () => number): void { if (lod) return; const L = utvag(w, hi, x, 1.7); if (!L) return; gang(w, x, 1.65, .02, L); if (L > 7.5 && rnd() < .62 && v.bil) { const p = loc(w, x, 3.4 + rnd() * Math.min(2, L - 7)); v.bil(p[0], hAt(p[0], p[1]) + CAP + .04, p[1], w.ry + (rnd() < .6 ? Math.PI : 0), rnd()); } }
  /** Buskar längs husväggen, men inte framför dörr och garage. */
  function rabatt(hi: number, w: Vagg, inte: [number, number][], rnd: () => number): void { if (lod || !v.busk || w.L < 5) return; const L = utvag(w, hi, 0, .5); if (L && L < 5.4) return; let kvar = 6; for (let x = -w.L / 2 + .7; x < w.L / 2 - .6 && kvar; x += 1.1 + rnd() * .7) { if (rnd() < .3 || inte.some(q => Math.abs(x - q[0]) < q[1])) continue; const p = loc(w, x, .75 + rnd() * .25); if (inAny(p[0], p[1], hi) || road(p[0], p[1])) continue; kvar--; v.busk.push(p[0], p[1], .5 + rnd() * .45); } }
  function gangvag(hi: number, w: Vagg, x: number): void { if (lod) return; const L = utvag(w, hi, x, .7); if (L > 1.5) gang(w, x, .62, .02, L); }

  /** Bilplatser under huset: välj väggen och hur djupt det går att ta ut. Svarar inget om huset inte passar. */
  function hittaCarport(h: H, hi: number, slump: number): { j: number; dj: number } | undefined {
    if (h.s.id !== 'stuckatur' || h.h < 5.4 || h.h > 13 || h.rings.length > 1 || slump > .55) return; const r = h.rings[0]!; let b: { j: number; dj: number } | undefined, bl = 0;
    r.forEach((A, j) => { const E = r[(j + 1) % r.length]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < 8.5 || L > 30 || L < bl) return; const nx = (E[1] - A[1]) / L, nz = -(E[0] - A[0]) / L, tx = (E[0] - A[0]) / L, tz = (E[1] - A[1]) / L; let ut = 0; for (let d = 2; d < 24; d += .75) { const x = (A[0] + E[0]) / 2 + nx * d, z = (A[1] + E[1]) / 2 + nz * d; if (inAny(x, z, hi)) return; if (road(x, z)) { ut = d; break; } } if (!ut) return; const dj = 5.4; for (const t of [.35, L * .25, L * .5, L * .75, L - .35]) for (const d of [.3, dj * .5, dj + .5]) if (!inRing(A[0] + tx * t - nx * d, A[1] + tz * t - nz * d, r)) return; b = { j, dj }; bl = L; });
    return b;
  }
  /** Bygger det som syns i öppningen: innerväggar, tak med lampor, golv, stolpar och bilar. */
  function carport(h: H, hi: number, w: Vagg, dj: number, rnd: () => number): void {
    const L = w.L - .3, H = 2.6, c = kulor[h.col] ?? 'd9d2c4', b = h.base; K.at(w.x, b, w.z, w.ry).c(c, .92).quad([-L / 2, -.2, -dj], [L / 2, -.2, -dj], [L / 2, H, -dj], [-L / 2, H, -dj]).quad([-L / 2, -.2, 0], [-L / 2, -.2, -dj], [-L / 2, H, -dj], [-L / 2, H, 0]).quad([L / 2, -.2, -dj], [L / 2, -.2, 0], [L / 2, H, 0], [L / 2, H, -dj]).c('d8d4ca', .9).quad([-L / 2, H, -dj], [L / 2, H, -dj], [L / 2, H, 0], [-L / 2, H, 0]).box(0, H - .12, -.12, L + .3, .3, .28).c('8d887e', .92).quad([-L / 2, .02, .1], [L / 2, .02, .1], [L / 2, .02, -dj], [-L / 2, .02, -dj]);
    for (const x of [-L / 2 - .08, L / 2 + .08]) K.c(c, .92).box(x, H / 2 - .1, -.1, .2, H + .2, .24); const n = Math.max(2, Math.round(L / 2.75)), s = L / n; K.c(['e6e2d8', '3b4a50', '8a3c2c'][h.seed % 3]!, .5, .3); for (let i = 1; i < n; i++) if (i % 2 === 0 || n < 4) { K.cyl(-L / 2 + i * s, -.1, -.2, H, .055, .055, lod ? 4 : 8); const p = loc(w, -L / 2 + i * s, -.2); solids.push(p[0] - .06, p[1], p[0] + .06, p[1], b - 1, b + H); }
    const q = [loc(w, -L / 2, 0), loc(w, -L / 2, -dj), loc(w, L / 2, -dj), loc(w, L / 2, 0)]; for (let i = 0; i < 3; i++) solids.push(q[i]![0], q[i]![1], q[i + 1]![0], q[i + 1]![1], b - 1, b + H); if (lod) return;
    for (let i = 0; i < n; i++) { const x = -L / 2 + (i + .5) * s; K.at(w.x, b, w.z, w.ry); if (i) K.c('d9d6cc', .8).box(x - s / 2, .026, -dj * .45, .09, .012, dj * .8, 1); K.c('cfc9bb', .8).box(x, 1.75, -dj + .3, s * .82, .75, .6, 4).c('8f887a', .8).box(x, 1.75, -dj + .605, .02, .7, .02, 4); if (i % 2 === 0) K.c('fff2d6', .4, 0, 9, .8).box(x, H - .05, -dj * .5, .55, .06, .16); if (v.bil && rnd() < .55) { const p = loc(w, x, -dj * .5 + .1); v.bil(p[0], b + .03, p[1], w.ry + (rnd() < .7 ? Math.PI : 0), rnd()); } } const m = loc(w, 0, -2.4); v.lamp(m[0], m[1], 12, [.034, .029, .02], 0, 2.4);
    const U = utvag(w, hi, 0, L * .36); if (U) gang(w, 0, L / 2 - .1, .02, U);
    // husnumret och en stjärna på framsidan, som på femtiotalets hus
    if (h.h > 6) { const y = H + (h.h - H) * .55, x = L * .5 - 1.3; K.at(w.x, b, w.z, w.ry).c(['1f3a4a', 'a8492e', '2a2a2a', 'b8902f'][h.seed & 3]!, .5, .4); if (L / Math.max(1, Math.round(w.L / h.s.bay)) > 2.9 && h.seed % 3) for (let i = 0; i < 4; i++) { const a = i * Math.PI / 4, c1 = Math.cos(a) * .62, s1 = Math.sin(a) * .62; K.rod([x - c1, y - s1, .1], [x + c1, y + s1, .1], .03, 4); } }
  }

  /** Helikopterplattan som varje skyskrapa i Los Angeles måste ha på taket. */
  function platta(x: number, y: number, z: number, R: number): void { K.at(x, y, z, 0).c('6c6f70', .85).cyl(0, 1.35, 0, .35, R, R, lod ? 12 : 28).c('5a5d5e', .8).cyl(0, 0, 0, 1.4, R * .7, R * .7, lod ? 8 : 16); if (lod) return; K.c('eceae2', .8); for (let i = 0; i < 28; i++) { const a = i / 28 * Math.PI * 2, b = (i + 1) / 28 * Math.PI * 2, r0 = R * .84, r1 = R * .92, p = (t: number, r: number): [number, number, number] => [Math.cos(t) * r, 1.715, Math.sin(t) * r]; K.quad(p(a, r0), p(b, r0), p(b, r1), p(a, r1)); } K.box(-1.3, 1.72, 0, .55, .03, 4.4, 1).box(1.3, 1.72, 0, .55, .03, 4.4, 1).box(0, 1.72, 0, 2.2, .03, .55, 1); K.c('ff3a20', .4, 0, 40, .6); for (let i = 0; i < 4; i++) { const a = (i + .5) * Math.PI / 2; K.box(Math.cos(a) * R * .97, 1.85, Math.sin(a) * R * .97, .22, .3, .22); } }
  return { pelarhus, kolonnad, utskott, balkonger, spanskt, kylare, uppfart, gangvag, rabatt, forgard, hittaCarport, carport, platta };
}
