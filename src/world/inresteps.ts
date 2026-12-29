/** Rulltrappor och räcken inne i hotellen. */
import type { Ctx } from './inre'; import { mt, type Mt } from './ib'; import { Kit, type V3 } from './kit'; import type { Pt } from './meshbuild'; import { pl } from './inrebits';
/** Hur lång en rulltrappa är på golvet när den stiger så här mycket. */
export const RUN = (rise: number): number => Math.ceil(rise / .2) * .4 + 1.6;
/** Rulltrappor, ett par bredvid varandra. Stiger längs +z från (x, z) och slutar rise meter upp. */
export function escalators(c: Ctx, x: number, z: number, rise: number): void {
  const { b } = c, n = Math.ceil(rise / .2), run = n * .4, dark = pl('17181b', .4, .5), step = pl('5a5d62', .45, .6), steel = pl('b9bcc0', .25, .9), glass = mt(0, 'ffffff', .04);
  for (const e of [-1, 1]) { const X = x + e * .82; for (let i = 0; i < n; i++) b.box(X, i * rise / n, z + .8 + i * .4, 1.02, rise / n, .42, step); for (let i = 0; i < n; i++) b.box(X, (i + 1) * rise / n - .012, z + .8 + i * .4 - .19, 1.02, .014, .03, pl('e8c23a', .5)); b.box(X, 0, z + .3, 1.02, .03, .7, steel); b.box(X, rise, z + run + 1.05, 1.02, .03, .9, steel); b.ramps.push(X - .55, z + .55, 0, X + .55, z + .55, X - .55, z + .6 + run, rise, X + .55, z + .6 + run, 0);
    for (const o of [-.6, .6]) { const q = X + o, Y = (t: number): number => Math.max(0, Math.min(1, t)) * rise, p: V3[] = [[q, .95, z - .1], [q, .98, z + .5]]; for (let i = 0; i <= 8; i++) p.push([q, Y(i / 8) + 1.0, z + .75 + i / 8 * run]); p.push([q, rise + .98, z + run + 1.4]); const k = new Kit(); k.c('121315', .5).tube(p, .045, 6); b.kit(k); b.g.quad([q - .04, 0, z + .5], [q - .04, 0, z + run + .6], [q - .04, rise + .12, z + run + .6], [q - .04, .12, z + .5], dark); b.g.quad([q + .04, 0, z + run + .6], [q + .04, 0, z + .5], [q + .04, .12, z + .5], [q + .04, rise + .12, z + run + .6], dark); b.g.quad([q - .05, .12, z + .5], [q + .05, .12, z + .5], [q + .05, rise + .12, z + run + .6], [q - .05, rise + .12, z + run + .6], steel); b.glass.quad([q, .12, z + .5], [q, rise + .12, z + run + .6], [q, rise + .95, z + run + .6], [q, .95, z + .5], glass);
      const m = Math.ceil(run / 1.2); b.seg(q, z - .1, q, z + .7, 0, 1); for (let i = 0; i < m; i++) b.seg(q, z + .6 + i * run / m, q, z + .6 + (i + 1) * run / m, 0, Y((i + .5) / m) + 1.05); } }
  b.block(x, z + run + .5, 2.9, .2, 0, rise - .4);
}
/** Räcke längs en kant. */
export function rail(c: Ctx, p: Pt[], y: number, q?: Mt): void { const { b } = c, k = new Kit(); k.c(c.T.metal, .22, .95).tube(p.map(v => [v[0], y + 1.08, v[1]] as V3), .035, 6); b.kit(k); for (let i = 0; i + 1 < p.length; i++) { const a = p[i]!, e = p[i + 1]!; b.seg(a[0], a[1], e[0], e[1], y - .2, y + 1.1); if (q) for (const [m, n] of [[a, e], [e, a]] as const) b.g.quad([m[0], y, m[1]], [n[0], y, n[1]], [n[0], y + 1.0, n[1]], [m[0], y + 1.0, m[1]], q); else b.glass.quad([a[0], y + .06, a[1]], [e[0], y + .06, e[1]], [e[0], y + 1.02, e[1]], [a[0], y + 1.02, a[1]], mt(0, 'ffffff', .04)); } }

