/** Växande geometribuffertar som används i arbetartråden. */
export class Geo {
  pos = new Float32Array(3 * 4096); nor = new Int8Array(4 * 4096); uv = new Float32Array(2 * 4096); at = new Float32Array(4 * 4096); idx = new Uint32Array(3 * 4096); n = 0; k = 0;
  constructor(public extra = 0, public ex = new Float32Array(extra ? extra * 4096 : 0)) {}
  private grow(v: number): void {
    if ((this.n + v) * 3 <= this.pos.length) return; const c = Math.max(this.pos.length / 3 * 2, this.n + v);
    const g = <A extends Float32Array | Int8Array>(a: A, s: number): A => { const b = new (a.constructor as { new(n: number): A })(c * s); b.set(a); return b; };
    this.pos = g(this.pos, 3); this.nor = g(this.nor, 4); this.uv = g(this.uv, 2); this.at = g(this.at, 4); if (this.extra) this.ex = g(this.ex, this.extra);
  }
  v(x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, w: number, a: number, b = 0, c = 0, d = 0): number {
    this.grow(1); const i = this.n++; this.pos[i * 3] = x; this.pos[i * 3 + 1] = y; this.pos[i * 3 + 2] = z; this.nor[i * 4] = nx * 127; this.nor[i * 4 + 1] = ny * 127; this.nor[i * 4 + 2] = nz * 127;
    this.uv[i * 2] = u; this.uv[i * 2 + 1] = w; this.at[i * 4] = a; this.at[i * 4 + 1] = b; this.at[i * 4 + 2] = c; this.at[i * 4 + 3] = d; return i;
  }
  e(...q: number[]): void { this.ex.set(q, (this.n - 1) * this.extra); }
  t(a: number, b: number, c: number): void { if (this.k + 3 > this.idx.length) { const b2 = new Uint32Array(this.idx.length * 2); b2.set(this.idx); this.idx = b2; } this.idx[this.k++] = a; this.idx[this.k++] = b; this.idx[this.k++] = c; }
  q(a: number, b: number, c: number, d: number): void { this.t(a, b, c); this.t(a, c, d); }
  /** Låda med mittpunkt i xz, y0..y1, roterad runt y. uv i meter. */
  box(cx: number, y0: number, cz: number, w: number, h: number, d: number, rot: number, a: number, b = 0, c = 0, e = 0, bottom = false): void {
    const s = Math.sin(rot), o = Math.cos(rot), X = (x: number, z: number) => cx + x * o + z * s, Z = (x: number, z: number) => cz - x * s + z * o, y1 = y0 + h;
    const f = [[0, 1, w, d], [1, 0, d, w], [0, -1, w, d], [-1, 0, d, w]] as const;
    for (const [nx, nz, L, D] of f) {
      const tx = nz, tz = -nx, wx = nx * o + nz * s, wz = -nx * s + nz * o; const p = (u: number) => [nx * D / 2 + tx * u * L / 2, nz * D / 2 + tz * u * L / 2] as const; const [ax, az] = p(-1), [bx, bz] = p(1);
      const i = this.v(X(ax, az), y0, Z(ax, az), wx, 0, wz, 0, 0, a, b, c, e); this.v(X(bx, bz), y0, Z(bx, bz), wx, 0, wz, L, 0, a, b, c, e); this.v(X(bx, bz), y1, Z(bx, bz), wx, 0, wz, L, h, a, b, c, e); this.v(X(ax, az), y1, Z(ax, az), wx, 0, wz, 0, h, a, b, c, e); this.q(i, i + 1, i + 2, i + 3);
    }
    const cap = (y: number, n: number) => { const i = this.n; for (const [x, z] of [[-1, 1], [1, 1], [1, -1], [-1, -1]] as const) this.v(X(x * w / 2, z * d / 2), y, Z(x * w / 2, z * d / 2), 0, n, 0, x * w / 2, z * d / 2, a, b, c, e); if (n > 0) this.q(i, i + 1, i + 2, i + 3); else this.q(i + 3, i + 2, i + 1, i); };
    cap(y1, 1); if (bottom) cap(y0, -1);
  }
  /** first = trianglar som ska ritas före alla andra. */
  out(first: number[] = []): GeoData {
    if (first.length) { const k = this.k, a = new Uint32Array(k + first.length); a.set(first); a.set(this.idx.subarray(0, k), first.length); this.idx = a; this.k = a.length; }
    return { pos: this.pos.slice(0, this.n * 3), nor: this.nor.slice(0, this.n * 4), uv: this.uv.slice(0, this.n * 2), at: this.at.slice(0, this.n * 4), idx: this.n < 65536 ? new Uint16Array(this.idx.subarray(0, this.k)) : this.idx.slice(0, this.k), ex: this.extra ? this.ex.slice(0, this.n * this.extra) : undefined };
  }
}
export interface GeoData { pos: Float32Array; nor: Int8Array; uv: Float32Array; at: Float32Array; idx: Uint16Array | Uint32Array; ex?: Float32Array; /** Omslutande klot, räknat i arbetartråden. */ sph?: [number, number, number, number]; /** Stora ytor som ritas på alla avstånd (se rutor). */ stor?: boolean }
/** Klot runt alla punkter. */
export function sphere(p: Float32Array): [number, number, number, number] { let a = 1e9, b = 1e9, c = 1e9, d = -1e9, e = -1e9, f = -1e9; for (let i = 0; i < p.length; i += 3) { const x = p[i]!, y = p[i + 1]!, z = p[i + 2]!; if (x < a) a = x; if (x > d) d = x; if (y < b) b = y; if (y > e) e = y; if (z < c) c = z; if (z > f) f = z; } const X = (a + d) / 2, Y = (b + e) / 2, Z = (c + f) / 2; let r = 0; for (let i = 0; i < p.length; i += 3) { const q = (p[i]! - X) ** 2 + (p[i + 1]! - Y) ** 2 + (p[i + 2]! - Z) ** 2; if (q > r) r = q; } return [X, Y, Z, Math.sqrt(r)]; }
/** Delar en form över ett helt kvarter i rutor (n × n), så att bara det som är nära och i bild behöver ritas. Första biten = stora ytor, som syns långt bort (kanten längre än stor meter). */
export function rutor(g: GeoData, n = 4, size = 500, stor = 4): GeoData[] {
  const I = g.idx, P = g.pos, nt = I.length / 3, nv = P.length / 3, grp = new Uint8Array(nt), cnt = new Uint32Array(n * n + 1), S2 = stor * stor, w = size / n, k = g.ex ? g.ex.length / nv : 0;
  const e = (a: number, b: number): number => (P[a * 3]! - P[b * 3]!) ** 2 + (P[a * 3 + 1]! - P[b * 3 + 1]!) ** 2 + (P[a * 3 + 2]! - P[b * 3 + 2]!) ** 2, lim = (v: number): number => Math.max(0, Math.min(n - 1, Math.floor(v / w)));
  for (let t = 0; t < nt; t++) { const a = I[t * 3]!, b = I[t * 3 + 1]!, c = I[t * 3 + 2]!, q = e(a, b) > S2 || e(b, c) > S2 || e(a, c) > S2 ? 0 : 1 + lim((P[a * 3]! + P[b * 3]! + P[c * 3]!) / 3) + lim((P[a * 3 + 2]! + P[b * 3 + 2]! + P[c * 3 + 2]!) / 3) * n; grp[t] = q; cnt[q]!++; }
  const out: GeoData[] = [], map = new Int32Array(nv), from = new Uint32Array(nv); for (let q = 0; q < cnt.length; q++) { const m = cnt[q]!; if (!m) continue; map.fill(-1); const idx = new Uint32Array(m * 3); let v = 0, j = 0; for (let t = 0; t < nt; t++) if (grp[t] === q) for (let c = 0; c < 3; c++) { const i = I[t * 3 + c]!; let r = map[i]!; if (r < 0) { r = map[i] = v; from[v++] = i; } idx[j++] = r; }
    const o: GeoData = { pos: new Float32Array(v * 3), nor: new Int8Array(v * 4), uv: new Float32Array(v * 2), at: new Float32Array(v * 4), idx: v < 65536 ? new Uint16Array(idx) : idx, ...(k ? { ex: new Float32Array(v * k) } : {}) }; for (let r = 0; r < v; r++) { const i = from[r]!; for (let c = 0; c < 3; c++) o.pos[r * 3 + c] = P[i * 3 + c]!; for (let c = 0; c < 4; c++) { o.nor[r * 4 + c] = g.nor[i * 4 + c]!; o.at[r * 4 + c] = g.at[i * 4 + c]!; } o.uv[r * 2] = g.uv[i * 2]!; o.uv[r * 2 + 1] = g.uv[i * 2 + 1]!; for (let c = 0; c < k; c++) o.ex![r * k + c] = g.ex![i * k + c]!; }
    o.sph = sphere(o.pos); o.stor = q === 0; out.push(o); } return out;
}
export const buffers = (g?: GeoData): ArrayBuffer[] => g ? [g.pos.buffer, g.nor.buffer, g.uv.buffer, g.at.buffer, g.idx.buffer, ...(g.ex ? [g.ex.buffer] : [])] as ArrayBuffer[] : [];

/** Deterministisk slump. */
export const mulberry = (s: number) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
/** Ett snett tak: hur högt taket är vid en punkt (0 vid nederkanten, 1 vid överkanten) och hur långt det är mellan kanterna. rd = väderstrecket det lutar ner mot. */
export const lutning = (r: readonly (readonly [number, number])[], rd: number): { at: (p: readonly [number, number]) => number; djup: number; d: [number, number] } => { const a = rd * Math.PI / 180, d: [number, number] = [Math.sin(a), -Math.cos(a)], S = r.map(p => p[0] * d[0] + p[1] * d[1]), lo = Math.min(...S), hi = Math.max(...S), djup = Math.max(hi - lo, .1); return { at: p => (hi - p[0] * d[0] - p[1] * d[1]) / djup, djup, d }; };
export type Pt = [number, number];
export const area2 = (r: Pt[]): number => { let a = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += r[j]![0] * r[i]![1] - r[i]![0] * r[j]![1]; return a; };
export const inRing = (x: number, z: number, r: Pt[]): boolean => { let k = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const a = r[i]!, b = r[j]!; if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) k = !k; } return k; };
