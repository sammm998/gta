/** Körfält: var bilarna kör, vart de får svänga och hur de tar sig genom korsningar. Bygger på samma mått som vägmarkeringarna. */
import type { Edge, Nav } from './nav';
/** En punkt på bilens spår: läge, sträcka från start och högsta fart här. */
export interface TP { x: number; y: number; z: number; s: number; v: number }
export interface Frame { n: number; x: Float32Array; y: Float32Array; z: Float32Array; s: Float32Array; nx: Float32Array; nz: Float32Array; L: number }
/** En väg ut ur en korsning. d = 1: från a till b. turn: 0 rakt, 1 vänster, 2 höger, 3 vändning.
side: vilken fil man måste ligga i (1 längst till vänster, 2 längst till höger). */
export interface Exit { e: Edge; d: 0 | 1; turn: 0 | 1 | 2 | 3; ang: number; side: 0 | 1 | 2 }
const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
/** Filens mitt räknat från vägens mitt, åt höger sett från a till b. k = 0 är längst till vänster i körriktningen, -1 är svängfilen i mitten. */
export function laneC(e: Edge, d: 0 | 1, k: number): number { const ct = e.ctr ? 1 : 0, sl = e.ow ? e.sl : (e.w - (e.f + e.bk + ct) * e.lw) / 2, o = sl - e.w / 2; if (e.ow) return o + (k + .5) * e.lw; if (k < 0) return o + (e.bk + .5) * e.lw; return d ? o + (e.bk + ct + k + .5) * e.lw : o + (e.bk - k - .5) * e.lw; }
export const lanesOf = (e: Edge, d: 0 | 1): number => Math.max(1, d ? e.f : e.bk);
export class Lanes {
  private fr = new Map<number, Frame>(); private ex = new Map<number, Exit[]>();
  constructor(readonly nav: Nav) { }
  /** Vägens mittlinje i täta punkter med sidoriktning och krökning. */
  frame(e: Edge): Frame {
    let f = this.fr.get(e.i); if (f) return f; const N = this.nav, X: number[] = [], Y: number[] = [], Z: number[] = [], q: [number, number, number][] = []; for (let k = e.p0; k < e.p1; k++) q.push([N.p[k * 2]! / 10, N.py[k]! / 20, N.p[k * 2 + 1]! / 10]);
    for (let i = 0; i < q.length; i++) { const A = q[i]!; if (i) { const B = q[i - 1]!, L = Math.hypot(A[0] - B[0], A[2] - B[2]), n = Math.ceil(L / 9); for (let j = 1; j < n; j++) { const t = j / n; X.push(B[0] + (A[0] - B[0]) * t); Y.push(B[1] + (A[1] - B[1]) * t); Z.push(B[2] + (A[2] - B[2]) * t); } } X.push(A[0]); Y.push(A[1]); Z.push(A[2]); }
    // mjukar upp hörn i linjen, ändarna ligger fast
    for (let it = 0; it < 3; it++) for (let i = 1; i < X.length - 1; i++) { const a = Math.hypot(X[i]! - X[i - 1]!, Z[i]! - Z[i - 1]!), b = Math.hypot(X[i + 1]! - X[i]!, Z[i + 1]! - Z[i]!), t = a / Math.max(1e-6, a + b), mx = X[i - 1]! + (X[i + 1]! - X[i - 1]!) * t, mz = Z[i - 1]! + (Z[i + 1]! - Z[i - 1]!) * t, w = Math.min(.5, .9 / Math.max(.001, Math.hypot(mx - X[i]!, mz - Z[i]!) * 3)); X[i]! += (mx - X[i]!) * w; Z[i]! += (mz - Z[i]!) * w; }
    const n = X.length, S = new Float32Array(n), nx = new Float32Array(n), nz = new Float32Array(n); for (let i = 1; i < n; i++) S[i] = S[i - 1]! + Math.hypot(X[i]! - X[i - 1]!, Z[i]! - Z[i - 1]!); for (let i = 0; i < n; i++) { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1), dx = X[b]! - X[a]!, dz = Z[b]! - Z[a]!, l = Math.hypot(dx, dz) || 1; nx[i] = -dz / l; nz[i] = dx / l; }
    f = { n, x: new Float32Array(X), y: new Float32Array(Y), z: new Float32Array(Z), s: S, nx, nz, L: S[n - 1]! }; this.fr.set(e.i, f); if (this.fr.size > 4000) for (const k of this.fr.keys()) { this.fr.delete(k); if (this.fr.size < 3000) break; } return f;
  }
  /** Punkt på vägen: u meter från a, c meter åt höger. */
  at(e: Edge, u: number, c: number, o: { x: number; y: number; z: number }): number { const f = this.frame(e); let i = 1; while (i < f.n - 1 && f.s[i]! < u) i++; const a = f.s[i - 1]!, t = (u - a) / Math.max(1e-6, f.s[i]! - a), nx = f.nx[i - 1]! + (f.nx[i]! - f.nx[i - 1]!) * t, nz = f.nz[i - 1]! + (f.nz[i]! - f.nz[i - 1]!) * t; o.x = f.x[i - 1]! + (f.x[i]! - f.x[i - 1]!) * t + nx * c; o.z = f.z[i - 1]! + (f.z[i]! - f.z[i - 1]!) * t + nz * c; o.y = f.y[i - 1]! + (f.y[i]! - f.y[i - 1]!) * t; return Math.atan2(nz, -nx); }
  /** Riktning i ena änden av vägen, i färdriktningen. */
  heading(e: Edge, d: 0 | 1, end: 0 | 1): number { const N = this.nav, a = (d === 1) === (end === 1) ? e.p1 - 1 : e.p0, st = a === e.p0 ? 1 : -1; let b = a, L = 0; while (b + st >= e.p0 && b + st < e.p1 && L < 9) { b += st; L = Math.hypot(N.p[b * 2]! - N.p[a * 2]!, N.p[b * 2 + 1]! - N.p[a * 2 + 1]!) / 10; } const dx = N.p[b * 2]! - N.p[a * 2]!, dz = N.p[b * 2 + 1]! - N.p[a * 2 + 1]!, h = Math.atan2(dx, dz); return end ? wrap(h + Math.PI) : h; }
  /** Alla vägar man får ta från slutet av (e, d). */
  exits(e: Edge, d: 0 | 1): Exit[] {
    const key = e.i * 2 + d, c = this.ex.get(key); if (c) return c; const N = this.nav, n0 = d ? e.b : e.a, seen = new Set([n0]), q = [n0], o: Exit[] = [], h0 = this.heading(e, d, 1); let far = 0;
    while (q.length && far++ < 40) { const n = q.shift()!; for (const i of N.at(n)) { const x = N.edge(i), out = (x.a === n ? 1 : 0) as 0 | 1; if (x.ow && !out) continue; if (x.inside) { const m = out ? x.b : x.a; if (!seen.has(m)) { seen.add(m); q.push(m); } continue; } if (i === e.i || x.cls > 13 || x.cls === 12) continue; const a = wrap(this.heading(x, out, 0) - h0), t = Math.abs(a); if (out ? x.f < 1 : x.bk < 1) continue; o.push({ e: x, d: out, ang: a, turn: t < .62 ? 0 : t > 2.55 ? 3 : a > 0 ? 1 : 2, side: 0 }); } }
    const a = o.filter(x => x.turn !== 3 && !(x.turn === 2 && this.slip(n0, h0, x))); this.sides(e, d, a); const b = a.filter(x => x.e.cls <= 11), r = b.length ? b : a; this.ex.set(key, r); if (this.ex.size > 9000) this.ex.clear(); return r;
  }
  /** Finns en egen svängfil förbi korsningen? Då svänger man där och inte i själva korsningen. */
  private slip(n: number, h0: number, x: Exit): boolean { const N = this.nav, X = N.nx[n * 2]!, Z = N.nx[n * 2 + 1]!, h1 = this.heading(x.e, x.d, 0); for (const i of N.near(X, Z, 45)) { const e = N.edge(i); if (!(e.cls & 1) || e.cls > 9 || e.cls < 3 || !e.ow || e.L > 220 || e.i === x.e.i) continue; const f = this.frame(e), m = f.n >> 1; if (Math.hypot(f.x[m]! - X, f.z[m]! - Z) > 75) continue; if (Math.abs(wrap(this.heading(e, 1, 0) - h0)) < .75 && Math.abs(wrap(this.heading(e, 1, 1) - h1)) < .75) return true; } return false; }
  /** Vilken fil hör till vilken avfart? */
  private sides(e: Edge, d: 0 | 1, a: Exit[]): void { for (const x of a) x.side = x.turn === 3 ? 0 : x.turn; const s = a.filter(x => !x.turn); if (s.length < 2 || lanesOf(e, d) < 2) return; const p = { x: 0, y: 0, z: 0 }, h = this.heading(e, d, 1), n = d ? e.b : e.a, X = this.nav.nx[n * 2]!, Z = this.nav.nx[n * 2 + 1]!; const w = s.map(x => { const f = this.frame(x.e), u = Math.min(f.L, 26); this.at(x.e, x.d ? u : f.L - u, 0, p); return (p.x - X) * -Math.cos(h) + (p.z - Z) * Math.sin(h); }), mi = Math.min(...w), ma = Math.max(...w); if (ma - mi < 1.5) return; const main = s.reduce((q, x) => lanesOf(x.e, x.d) - (x.e.cls & 1 ? 3 : 0) > lanesOf(q.e, q.d) - (q.e.cls & 1 ? 3 : 0) ? x : q); s.forEach((x, i) => { if (x !== main) x.side = w[i]! > w[s.indexOf(main)]! ? 2 : 1; }); }
  /** Får man svänga så här från fil k av n? */
  static fits(turn: number, k: number, n: number, ctr: boolean): boolean { if (turn === 1) return k === (ctr ? -1 : 0) || n >= 4 && k === (ctr ? 0 : 1) || n === 1; if (turn === 2) return k === n - 1; return k >= 0; }
  /** Bästa filen på nästa väg: den som ligger närmast, eller rätt kant efter en sväng. */
  land(x: Exit, k: number, n: number, px: number, pz: number): number { const m = lanesOf(x.e, x.d); if (x.turn === 1) return Math.min(m - 1, Math.max(0, k)); if (x.turn === 2) return m - 1; let b = 0, bd = 1e9; const o = { x: 0, y: 0, z: 0 }, u = x.d ? x.e.ta : this.frame(x.e).L - x.e.tb; for (let i = 0; i < m; i++) { this.at(x.e, u, laneC(x.e, x.d, i), o); const g = Math.hypot(o.x - px, o.z - pz); if (g < bd) { bd = g; b = i; } } void n; return b; }
}
