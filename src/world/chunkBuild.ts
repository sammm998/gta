/** Bygger all geometri för ett 500 m-block. Körs i en arbetartråd (och i testerna). */
import { byggplatser } from './byggplats'; import earcut from 'earcut';
import { M, P, TREE, type Packed } from './format';
import { CHUNK } from '../core/geo'; import { Geo, type GeoData, type Pt, area2, inRing, mulberry } from './meshbuild'; import { type CityBit, details, type GlyphW, type Hus } from './detail'; import type { AutoRow, Chain } from './auto'; import { CITY } from '../core/cities'; import spann from '../data/spann.json'; import { stadshus } from './stadshus';
import { hogbana } from './hogbana';

export interface ChunkOut {
  key: string; lo: number; hi: number; h: Float32Array; urban: boolean; strip: boolean; dt: boolean;
  ground: GeoData; decal?: GeoData; build?: GeoData; water?: GeoData; kit?: GeoData | undefined; /** Kvarterets smådelar uppdelade i rutor (arbetartråden, bara nära kvarter). */ kits?: GeoData[]; irons?: GeoData[]; text?: GeoData; /** Räcken, brandtrappor, staket. */ iron?: GeoData | undefined; /** Reklamskärmar. */ led?: GeoData | undefined; wires?: Int32Array | undefined; props: Float32Array; trees: Float32Array; light: Float32Array; /** Ljusfältet som halvflyttal, klart att skickas till grafikkortet. */ half?: Uint16Array; buildings: BInfo[]; solids: Float32Array; surf?: Uint8Array | undefined; decks: Float32Array; waters: { y: number; b: number; r: Pt[] }[]; /** Gatubrunnar: x, y, z i kvarteret (New York: ånga stiger ur en del av dem). */ brunnar?: Float32Array | undefined;
}
/** f = väggen (kantnummer) som vetter mot gatan, -1 om ingen. */
export interface BInfo { t: number; h: number; y: number; r: Pt[]; f?: number }
export const CAP = 0.15; const S = 1 / 50, NG = 51;
const LOW = new Set<number>([M.ROAD, M.LOT, M.RUNWAY, M.SETT]);
/** Kollisionsraster: material per 0,5 m. */
export const SN = 1000;
export const LFN = 250; // ljusfält per block

export function buildChunk(key: string, d: Packed, lod = 0, doors: number[][] = [], extra?: Packed, city?: CityBit, glyph: GlyphW = new Float32Array(480).fill(.5), auto: AutoRow[] = [], chains: Chain[] = [], spill: ArrayLike<number> = []): ChunkOut {
  const a = d.a, lo = d.meta.lo as number, urban = !!d.meta.urban, strip = !!d.meta.strip, dt = !!d.meta.dt;
  const [cx, cz] = key.split('_').map(Number) as [number, number]; const rnd = mulberry(cx * 73856093 ^ cz * 19349663);
  const H = new Float32Array(NG * NG); const hq = a.h!; for (let i = 0; i < H.length; i++) H[i] = lo + hq[i]! * S;
  const hAt = (x: number, z: number): number => {
    const fx = Math.min(49.9999, Math.max(0, x / 10)), fz = Math.min(49.9999, Math.max(0, z / 10)), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, o = j * NG + i;
    return (H[o]! * (1 - u) + H[o + 1]! * u) * (1 - v) + (H[o + NG]! * (1 - u) + H[o + NG + 1]! * u) * v;
  };
  /** Hur vriden marken är i en ruta om 10 m (m), och hur fint vägen delas där: en plan triangel får ligga högst ett par centimeter fel. `lyft` = så mycket högre måste rännsten och linjer ligga för att inte sjunka ner i vägen. */
  const vrid = (ix: number, iz: number): number => { const o = Math.min(49, Math.max(0, iz)) * NG + Math.min(49, Math.max(0, ix)); return Math.abs(H[o]! + H[o + NG + 1]! - H[o + 1]! - H[o + NG]!); }, finare = (tw: number): number => tw > 1.1 ? 6 : tw > .42 ? 4 : tw > .1 ? 2 : 1, lyft = (x: number, z: number): number => { const t = vrid(Math.floor(x / 10), Math.floor(z / 10)), n = finare(t); return Math.min(.03, t / (4 * n * n)); };
  const nAt = (x: number, z: number): [number, number, number] => { const e = 7, gx = (hAt(x + e, z) - hAt(x - e, z)) / (Math.min(500, x + e) - Math.max(0, x - e)), gz = (hAt(x, z + e) - hAt(x, z - e)) / (Math.min(500, z + e) - Math.max(0, z - e)), l = 1 / Math.hypot(gx, 1, gz); return [-gx * l, l, -gz * l]; };
  const G = new Geo(), D = new Geo(4), B = new Geo(4), W = new Geo(), J = new Geo(), Y = new Geo();
  const light = new Float32Array(LFN * LFN * 4); const lamp = (x: number, z: number, r: number, c: readonly [number, number, number], y: number, hgt = 8) => {
    const R = Math.ceil(r / 2), ix = Math.floor(x / 2), iz = Math.floor(z / 2);
    for (let j = Math.max(0, iz - R); j <= Math.min(LFN - 1, iz + R); j++) for (let i = Math.max(0, ix - R); i <= Math.min(LFN - 1, ix + R); i++) {
      const dx = (i + .5) * 2 - x, dz = (j + .5) * 2 - z, q = dx * dx + dz * dz, f = Math.max(0, 1 - q / (r * r)); if (f <= 0) continue;
      const e = f * f * hgt * hgt * hgt / Math.pow(q + hgt * hgt, 1.5); const o = (j * LFN + i) * 4; light[o]! += c[0] * e; light[o + 1]! += c[1] * e; light[o + 2]! += c[2] * e;
    } void y;
  };
  /** Gatlykta av sort k (se tools/map/lampspill.py): 0 trottoarlampa, 1 the Strip, 2 varm, 3 vit; +4 hög stolpe; 8 trafikljus. */
  /* New York och Los Angeles har bytt till vita LED-lampor, Las Vegas har kvar en del gula */ const LED = CITY.id !== 'vegas';
  const street = (k: number, x: number, z: number): void => { if (k === 8) { lamp(x, z, 38, [.024, .021, .016], 0, 17); return; } if (!k) { lamp(x, z, 24, LED ? [.036, .031, .0235] : [.040, .031, .019], 0, 6); return; } const q = k & 3, hi = k > 4; lamp(x, z, hi ? 50 : q === 1 ? 44 : 38, q === 1 ? [.098, .080, .055] : q === 2 ? LED ? [.0265, .0218, .0165] : [.030, .018, .007] : [.026, .024, .021], 0, hi ? 19 : 14); };
  // grannkvarterens lyktor lyser in över kanten
  for (let i = 0; i < spill.length; i += 3) street(spill[i + 2]!, spill[i]!, spill[i + 1]!);

  // ------------------------------------------------------------ kollisionsdata
  const surf = lod ? undefined : new Uint8Array(SN * SN).fill(255), decks: number[] = [], brunnar: number[] = [], solids: number[] = [], waters: { y: number; b: number; r: Pt[] }[] = [];
  const raster = (rings: Pt[][], m: number): void => { if (!surf) return; let z0 = 1e9, z1 = -1e9; for (const p of rings[0]!) { z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); } const xs: number[] = []; for (let j = Math.max(0, Math.floor(z0 * 2)); j <= Math.min(SN - 1, Math.ceil(z1 * 2)); j++) { const z = (j + .5) / 2; xs.length = 0; for (const r of rings) for (let i = 0, k = r.length - 1; i < r.length; k = i++) { const A = r[i]!, E = r[k]!; if ((A[1] > z) !== (E[1] > z)) xs.push(A[0] + (E[0] - A[0]) * (z - A[1]) / (E[1] - A[1])); } xs.sort((p, q) => p - q); for (let i = 0; i + 1 < xs.length; i += 2) { const a0 = Math.max(0, Math.round(xs[i]! * 2)), a1 = Math.min(SN, Math.round(xs[i + 1]! * 2)); if (a1 > a0) surf.fill(m, j * SN + a0, j * SN + a1); } } };
  // ------------------------------------------------------------ mark
  /** Triangulerar en yta och klipper mot 10 m-nätet så att den följer terrängen exakt. */
  const surface = (g: Geo, rings: Pt[][], f: (x: number, z: number) => number, mat: number, cell: number, ny = false) => {
    const gata = mat === M.ROAD || mat === M.SETT, hard = mat === M.LOT || mat === M.WALK || mat === M.PLAZA || mat === M.PATH || mat === M.CONC;
    let vin = 0; if (mat === M.SETT) { let b = 0; const r = rings[0]!; r.forEach((p, i) => { const q = r[(i + 1) % r.length]!, l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l > b) { b = l; vin = Math.atan2(q[1] - p[1], q[0] - p[0]); } }); } // gatans riktning
    if (mat === M.KANAL || mat === M.RANN) { /* flodens riktning: alla kanters medelvärde utom de som är kvarterets gräns */ let c = 0, d = 0; const r = rings[0]!; r.forEach((p, i) => { const q = r[(i + 1) % r.length]!; for (const k of [0, 1] as const) if (Math.abs(p[k] - q[k]) < .05 && (p[k] < .1 || p[k] > 499.9)) return; const l = Math.hypot(q[0] - p[0], q[1] - p[1]), t = 2 * Math.atan2(q[1] - p[1], q[0] - p[0]); c += l * Math.cos(t); d += l * Math.sin(t); }); vin = Math.atan2(d, c) / 2; }
    const flat: number[] = [], holes: number[] = []; rings.forEach((r, i) => { if (i) holes.push(flat.length / 2); for (const p of r) flat.push(p[0], p[1]); });
    const tri = earcut(flat, holes.length ? holes : undefined); const vm = new Map<number, number>();
    const vert = (x: number, z: number) => { const k = Math.round(x * 100) * 100003 + Math.round(z * 100); let i = vm.get(k); if (i === undefined) { const n = ny ? [0, 1, 0] as const : nAt(x, z); i = g.v(x, f(x, z), z, n[0], n[1], n[2], x, z, mat, vin); vm.set(k, i); } return i; };
    /** Hörn närmare än 1 cm slås ihop: pyttesmå skärvor kan då vändas upp och ner, de hoppas över. */ const ratt = (a: number, b: number, c: number): boolean => { const P = g.pos; return (P[b * 3 + 2]! - P[a * 3 + 2]!) * (P[c * 3]! - P[a * 3]!) - (P[b * 3]! - P[a * 3]!) * (P[c * 3 + 2]! - P[a * 3 + 2]!) > 0; };
    const clip = (p: Pt[], ax: 0 | 1, c: number, keepLess: boolean): Pt[] => { const o: Pt[] = []; for (let i = 0; i < p.length; i++) { const A = p[i]!, E = p[(i + 1) % p.length]!, da = A[ax] - c, de = E[ax] - c, ia = keepLess ? da <= 1e-7 : da >= -1e-7, ie = keepLess ? de <= 1e-7 : de >= -1e-7; if (ia) o.push(A); if (ia !== ie) { const t = da / (da - de); const q: Pt = [A[0] + (E[0] - A[0]) * t, A[1] + (E[1] - A[1]) * t]; q[ax] = c; o.push(q); } } return o; };
    for (let i = 0; i < tri.length; i += 3) {
      let p: Pt[] = [0, 1, 2].map(k => [flat[tri[i + k]! * 2]!, flat[tri[i + k]! * 2 + 1]!] as Pt); if (Math.abs(area2(p)) < 1e-4) continue; if (area2(p) > 0) p.reverse();
      const x0 = Math.min(p[0]![0], p[1]![0], p[2]![0]), x1 = Math.max(p[0]![0], p[1]![0], p[2]![0]);
      for (let ix = Math.floor(x0 / cell + 1e-6); ix * cell < x1 - 1e-6; ix++) {
        let q = p; if (ix * cell > x0) q = clip(q, 0, ix * cell, false); if ((ix + 1) * cell < x1) q = clip(q, 0, (ix + 1) * cell, true); if (q.length < 3) continue;
        let z0 = 1e9, z1 = -1e9; for (const v of q) { z0 = Math.min(z0, v[1]); z1 = Math.max(z1, v[1]); }
        for (let iz = Math.floor(z0 / cell + 1e-6); iz * cell < z1 - 1e-6; iz++) {
          let r = q; if (iz * cell > z0) r = clip(r, 1, iz * cell, false); if ((iz + 1) * cell < z1) r = clip(r, 1, (iz + 1) * cell, true); if (r.length < 3) continue;
          /* vriden mark (branta gator): rutan delas i 2 × 2 eller 4 × 4, annars går stora plana trianglar genom rännsten och vägmarkeringar */ const tw = cell === 10 ? vrid(ix, iz) : 0, N = gata ? finare(tw) : hard ? tw > .62 ? 4 : tw > .17 ? 2 : 1 : tw > .7 ? 2 : 1;
          for (let a = 0; a < N; a++) { const ra = N === 1 ? r : clip(clip(r, 0, (ix + a / N) * cell, false), 0, (ix + (a + 1) / N) * cell, true); if (ra.length < 3) continue; for (let b = 0; b < N; b++) { const t = N === 1 ? r : clip(clip(ra, 1, (iz + b / N) * cell, false), 1, (iz + (b + 1) / N) * cell, true); if (t.length < 3) continue;
            const v0 = vert(t[0]![0], t[0]![1]); let pv = vert(t[1]![0], t[1]![1]); for (let k = 2; k < t.length; k++) { const v = vert(t[k]![0], t[k]![1]); if (v !== pv && v !== v0 && pv !== v0 && ratt(v0, pv, v)) g.t(v0, pv, v); pv = v; } } }
        }
      }
      p = [];
    }
  };
  const pm = a.pm as Uint8Array, pr = a.pr as Uint16Array, pc = a.pc as Uint16Array, pv = a.pv as Int16Array; let ri = 0, vi = 0;
  const edge0 = (p: Pt, q: Pt) => (p[0] < .03 && q[0] < .03) || (p[1] < .03 && q[1] < .03) || (p[0] > 499.97 && q[0] > 499.97) || (p[1] > 499.97 && q[1] > 499.97);
  const lows: { m: number; rings: Pt[][] }[] = []; const lotPolys: Pt[][][] = [], roadPolys: Pt[][][] = [], grasPolys: { r: Pt[][]; b: readonly [number, number, number, number] }[] = [];
  const ek = (p: Pt, q: Pt) => `${Math.round(p[0] * 50)},${Math.round(p[1] * 50)},${Math.round(q[0] * 50)},${Math.round(q[1] * 50)}`; const lowEdges = new Set<string>();
  // stränder: var sanden möter havet sluttar den ner i vattnet, annars står en kaj av betong rakt upp
  const sandkant = new Set<string>(); if (CITY.sea !== null && pm.includes(M.SAND) && pm.includes(M.WATER)) { let a = 0, b = 0; for (let i = 0; i < pm.length; i++) for (let k = 0; k < pr[i]!; k++) { const n = pc[a++]!, r: Pt[] = []; for (let j = 0; j < n; j++, b++) r.push([pv[b * 2]! * S, pv[b * 2 + 1]! * S]); if (pm[i] === M.SAND) for (let j = 0; j < n; j++) { sandkant.add(ek(r[(j + 1) % n]!, r[j]!)); } } }
  for (let i = 0; i < pm.length; i++) {
    const m = pm[i]!, rings: Pt[][] = [];
    for (let k = 0; k < pr[i]!; k++) { const n = pc[ri++]!, r: Pt[] = []; for (let j = 0; j < n; j++, vi++) r.push([pv[vi * 2]! * S, pv[vi * 2 + 1]! * S]); rings.push(r); }
    raster(rings, m);
    if (m === M.POOL || m === M.WATER) {
      let mn = 1e9; for (const p of rings[0]!) mn = Math.min(mn, hAt(p[0], p[1])); const big = Math.abs(area2(rings[0]!)) > 3e6, hav = m === M.WATER && CITY.sea !== null && mn < CITY.sea + 3.2; const wy = hav ? CITY.sea! : mn + (m === M.POOL ? -.02 : big ? .05 : -.35), by = wy - (m === M.POOL ? 1.6 : hav ? 6 : 2.5);
      waters.push({ y: wy, b: by, r: rings[0]! }); surface(W, rings, () => wy, m, 50, true); surface(G, rings, () => by, m === M.POOL ? M.POOL : M.DIRT, 50, true);
      const lake = m === M.WATER && Math.abs(area2(rings[0]!)) > 6e4; for (const r of rings) { if (hav && sandkant.size) strand(r, wy); skirt(r, (x, z) => hAt(x, z) + CAP, () => by, m === M.POOL || hav ? M.CONC : lake ? M.DIRT : M.CURB, hav ? sandkant : undefined); } continue;
    }
    const low = LOW.has(m) || m === M.BALLAST; surface(G, rings, (x, z) => hAt(x, z) + (low ? 0 : CAP), m, lod ? 50 : 10);
    if (low) { lows.push({ m, rings }); for (const r of rings) for (let j = 0; j < r.length; j++) lowEdges.add(ek(r[j]!, r[(j + 1) % r.length]!)); }
    if (m === M.LOT) lotPolys.push(rings); if (m === M.ROAD || m === M.SETT) roadPolys.push(rings); if (m === M.GRASS && !lod) { let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const p of rings[0]!) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); } grasPolys.push({ r: rings, b: [x0, z0, x1, z1] }); }
  }
  function skirt(r: Pt[], top: (x: number, z: number) => number, bot: (x: number, z: number) => number, mat: number, utom?: Set<string>): void {
    for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, dx = E[0] - A[0], dz = E[1] - A[1], L = Math.hypot(dx, dz); if (L < .02 || edge0(A, E) || utom?.has(ek(A, E))) continue; const nx = dz / L, nz = -dx / L;
      const i = G.v(A[0], bot(A[0], A[1]), A[1], nx, 0, nz, 0, 0, mat); G.v(E[0], bot(E[0], E[1]), E[1], nx, 0, nz, L, 0, mat); G.v(E[0], top(E[0], E[1]), E[1], nx, 0, nz, L, 1, mat); G.v(A[0], top(A[0], A[1]), A[1], nx, 0, nz, 0, 1, mat); G.q(i + 3, i + 2, i + 1, i); }
  }
  /** Sandstrand: 16 m sluttning från strandkanten ut under vattnet. */
  function strand(r: Pt[], wy: number): void {
    const n = r.length, nm = r.map((A, j) => { const E = r[(j + 1) % n]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]) || 1; return [(E[1] - A[1]) / L, -(E[0] - A[0]) / L] as Pt; }), ut = r.map((A, j) => { const a = nm[(j + n - 1) % n]!, b = nm[j]!, x = a[0] + b[0], z = a[1] + b[1], L = Math.hypot(x, z) || 1; return [A[0] - x / L * 16, A[1] - z / L * 16] as Pt; });
    for (let j = 0; j < n; j++) { const A = r[j]!, E = r[(j + 1) % n]!; if (edge0(A, E) || !sandkant.has(ek(A, E))) continue; const a = ut[j]!, e = ut[(j + 1) % n]!, v = (p: Pt, y: number): number => G.v(p[0], y, p[1], 0, 1, 0, p[0], p[1], M.SAND), i = v(A, hAt(A[0], A[1]) + CAP), k = v(E, hAt(E[0], E[1]) + CAP), q = v(e, wy - 1.4), w = v(a, wy - 1.4); const f = (E[1] - A[1]) * (e[0] - A[0]) - (E[0] - A[0]) * (e[1] - A[1]); if (f > 0) G.q(i, k, q, w); else G.q(i, w, q, k); }
  }
  // ------------------------------------------------------------ kantsten + ränndal
  const curbMat = urban ? M.CURB : M.DIRT;
  if (!lod) for (const { m, rings } of lows) for (const r of rings) {
    const n = r.length; const off: Pt[] = []; // ytan ligger alltid till höger om kanten, även runt hål
    for (let j = 0; j < n; j++) { // utåtriktad gering
      const p = r[(j + n - 1) % n]!, c = r[j]!, q = r[(j + 1) % n]!; let ax = c[1] - p[1], az = -(c[0] - p[0]), bx = q[1] - c[1], bz = -(q[0] - c[0]); const la = Math.hypot(ax, az) || 1, lb = Math.hypot(bx, bz) || 1; ax /= la; az /= la; bx /= lb; bz /= lb;
      let mx = ax + bx, mz = az + bz; const l = Math.hypot(mx, mz) || 1; mx /= l; mz /= l; const k = Math.min(2, 1 / Math.max(.4, mx * ax + mz * az)) * -1; off.push([mx * k, mz * k]);
    }
    let run = 0;
    for (let j = 0; j < n; j++) {
      const A = r[j]!, E = r[(j + 1) % n]!; const L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < .02 || edge0(A, E) || lowEdges.has(ek(E, A))) continue;
      const oa = off[j]!, oe = off[(j + 1) % n]!; const nx = -(oa[0] + oe[0]) / 2, nz = -(oa[1] + oe[1]) / 2, st = Math.max(1, Math.ceil(L / (L > 3 && vrid(Math.floor(A[0] / 10), Math.floor(A[1] / 10)) + vrid(Math.floor(E[0] / 10), Math.floor(E[1] / 10)) > .3 ? 3 : 10))); const w = urban ? .16 : .7, tint = m === M.ROAD && strip ? (rnd() < .16 ? 1 : 0) : 0;
      for (let s = 0; s < st; s++) {
        const t0 = s / st, t1 = (s + 1) / st, P0: Pt = [A[0] + (E[0] - A[0]) * t0, A[1] + (E[1] - A[1]) * t0], P1: Pt = [A[0] + (E[0] - A[0]) * t1, A[1] + (E[1] - A[1]) * t1], o0: Pt = [oa[0] + (oe[0] - oa[0]) * t0, oa[1] + (oe[1] - oa[1]) * t0], o1: Pt = [oa[0] + (oe[0] - oa[0]) * t1, oa[1] + (oe[1] - oa[1]) * t1];
        const y0 = hAt(P0[0], P0[1]), y1 = hAt(P1[0], P1[1]), u0 = run + L * t0, u1 = run + L * t1; const top = CAP + .006, inn = urban ? .02 : 0;
        const ii = G.n; // sidan, avrundad topp
        // landsväg: grus och jord som sluttar in över asfaltkanten i stället för en kantsten
        if (!urban) for (const [p, o, y, u] of [[P0, o0, y0, u0], [P1, o1, y1, u1]] as const) { const wi = m === M.ROAD || m === M.SETT ? .34 + .22 * Math.sin(p[0] * .9 + p[1] * 1.3) ** 2 : .5; for (const [a, b, c] of [[-wi, .004, .06], [-wi * .55, .055, .13], [-.02, top - .012, .16], [.7, top - .003, .3]] as const) G.v(p[0] + o[0] * a, y + b, p[1] + o[1] * a, nx * .22, .97, nz * .22, u, c, M.DESERT); }
        else for (const [p, o, y, u] of [[P0, o0, y0, u0], [P1, o1, y1, u1]] as const) { G.v(p[0], y - .02, p[1], nx, .05, nz, u, 0, curbMat, tint); G.v(p[0] + o[0] * inn, y + (urban ? .125 : .05), p[1] + o[1] * inn, nx * .8, .6, nz * .8, u, .13, curbMat, tint); G.v(p[0] + o[0] * (inn + .03), y + top, p[1] + o[1] * (inn + .03), nx * .2, .98, nz * .2, u, .17, curbMat, tint); G.v(p[0] + o[0] * w, y + top - .003, p[1] + o[1] * w, 0, 1, 0, u, .32, curbMat, tint); }
        for (let k = 0; k < 3; k++) { const a0 = ii + k, a1 = ii + k + 1, b0 = ii + 4 + k, b1 = ii + 5 + k; G.q(a0, a1, b1, b0); }
        if (urban && (m === M.ROAD || m === M.SETT)) { // ränndal av betong
          const gw = .42; const i = D.n; for (const [p, o, y, u] of [[P0, o0, y0, u0], [P1, o1, y1, u1]] as const) for (const w2 of [0, gw]) { const px = p[0] - o[0] * w2, pz = p[1] - o[1] * w2; D.v(px, (w2 ? hAt(px, pz) : y) + .014 + lyft(px, pz), pz, 0, 1, 0, u, w2, 3, 0, 0, 0); D.e(0, 0, 0, 0); }
          D.q(i + 1, i, i + 2, i + 3);
        }
      }
      run += L;
    }
  }
  // ------------------------------------------------------------ band: markeringar, slitage, pilar
  const strips = (q: [number, number, number][], half: number, cb: (l: Pt, r: Pt, y: number, v: number, tx: number, tz: number) => void) => {
    let v = 0; const n = q.length;
    for (let i = 0; i < n; i++) {
      const p = q[i]!, a0 = q[Math.max(0, i - 1)]!, b0 = q[Math.min(n - 1, i + 1)]!; let tx = b0[0] - a0[0], tz = b0[1] - a0[1]; const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l; let k = 1; if (i && i < n - 1) { const ex = p[0] - a0[0], ez = p[1] - a0[1], el = Math.hypot(ex, ez) || 1; k = 1 / Math.max(.5, (ex * tx + ez * tz) / el); }
      if (i) v += Math.hypot(p[0] - q[i - 1]![0], p[1] - q[i - 1]![1]); cb([p[0] + tz * half * k, p[1] - tx * half * k], [p[0] - tz * half * k, p[1] + tx * half * k], p[2], v, tx, tz);
    }
  };
  const dens = (q: [number, number, number][], m: number): [number, number, number][] => { const o: [number, number, number][] = [q[0]!]; for (let i = 1; i < q.length; i++) { const A = q[i - 1]!, E = q[i]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]), n = Math.max(1, Math.ceil(L / m)); for (let k = 1; k <= n; k++) { const t = k / n; o.push([A[0] + (E[0] - A[0]) * t, A[1] + (E[1] - A[1]) * t, A[2] + (E[2] - A[2]) * t]); } } return o; };
  const inside = (x: number, z: number) => x > 0 && z > 0 && x < 500 && z < 500; /** Markens höjd. Strax utanför kvarterets kant fortsätter lutningen från kanten: gatans egen höjd är för grov, då hamnar linjer och stjärnor under marken. */
  const gy = (x: number, z: number, y: number, el: boolean) => { if (el) return y; if (inside(x, z)) return hAt(x, z); if (CITY.id === 'vegas') return y; const X = Math.min(499.9, Math.max(.1, x)), Z = Math.min(499.9, Math.max(.1, z)); if (Math.hypot(x - X, z - Z) > 14) return y; const e = hAt(X, Z), h = 2 * e - hAt(2 * X - x, 2 * Z - z); return Math.abs(h - y) < 1.2 ? h : y; };
  const rb = a.rb as Int32Array | undefined, rv = a.rv as Int32Array | undefined; let o = 0;
  /** Asfaltlagningar ritas först, under linjer och pilar. */ const lag: number[] = [];
  const quad = (x: number, z: number, y: number, tx: number, tz: number, w: number, l: number, type: number, p1: number, p2: number, el: boolean) => { // liten dekal: tx,tz = framåt
    const i = D.n; for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) { const px = x - tz * u * w / 2 + tx * v * l / 2, pz = z + tx * u * w / 2 + tz * v * l / 2; D.v(px, gy(px, pz, y, el) + (type === 5 ? .017 : type >= 8 ? .18 : .022) + (el || lod ? 0 : lyft(px, pz)), pz, 0, 1, 0, u * w / 2, v * l / 2, type, p1, p2, 0); D.e(w, l, 0, 0); } if (type === 5) lag.push(i, i + 1, i + 2, i, i + 2, i + 3); else D.q(i, i + 1, i + 2, i + 3);
  };
  /** Trästolpar med elledningar längs småhusgatorna i Los Angeles: x, z, riktning, slump. */ const stolpar: number[] = [], linor: number[] = [];
  if (rb && rv && !lod) for (let i = 0; i < rb.length; i += 13) {
    const [cls, f, b, fl, w100, lw100, sr100, sl100, n, , t0, t1] = rb.subarray(i, i + 13) as unknown as number[] & [number, number, number, number, number, number, number, number, number, number, number, number]; const q: [number, number, number][] = [];
    for (let k = 0; k < n; k++, o++) q.push([rv[o * 3]! * S, rv[o * 3 + 1]! * S, lo + rv[o * 3 + 2]! * S]);
    const ow = !!(fl & 2), el = !!(fl & 4), c0 = fl >> 3 & 3, c1 = fl >> 5 & 3, w = w100 / 100, lw = lw100 / 100; let L = 0; for (let k = 1; k < n; k++) L += Math.hypot(q[k]![0] - q[k - 1]![0], q[k]![1] - q[k - 1]![1]); if (L < 1) continue;
    const Q = dens(q, el ? 10 : 5); let prev = -1; const cols = el ? 1 : Math.max(1, Math.ceil(w / 5)); const mod = 1 + (fl & 1) + (ow ? 2 : 0);
    strips(Q, w / 2, (l, r, y, v) => { const i0 = D.n; for (let k = 0; k <= cols; k++) { const t = k / cols, X = l[0] + (r[0] - l[0]) * t, Z = l[1] + (r[1] - l[1]) * t; D.v(X, gy(X, Z, y, el) + .02 + (el ? 0 : lyft(X, Z)), Z, 0, 1, 0, w * t, v, 0, cls, f, b); D.e(L - v, w, lw, mod + (c0 << 3) + (c1 << 5) + (Math.round(sl100 / 10) << 7)); } if (prev >= 0) for (let k = 0; k < cols; k++) D.q(prev + k, prev + k + 1, i0 + k + 1, i0 + k); prev = i0; void sr100; });
    const at = (d: number, u: number): [number, number, number, number, number] => { let k = 1, s = 0; for (; k < n - 1; k++) { const e = Math.hypot(q[k]![0] - q[k - 1]![0], q[k]![1] - q[k - 1]![1]); if (s + e > d) break; s += e; } const A = q[k - 1]!, E = q[k]!, e = Math.hypot(E[0] - A[0], E[1] - A[1]) || 1, t = (d - s) / e, tx = (E[0] - A[0]) / e, tz = (E[1] - A[1]) / e, c = u - w / 2; return [A[0] + (E[0] - A[0]) * t - tz * c, A[1] + (E[1] - A[1]) * t + tx * c, A[2] + (E[2] - A[2]) * t, tx, tz]; };
    if (CITY.id === 'la' && !el && (cls === 10 || cls === 11) && L > 46) { const A = q[0]!, E = q[n - 1]!, ns = Math.abs(E[1] - A[1]) > Math.abs(E[0] - A[0]), rad = Math.round(((ns ? A[0] : A[1]) + (ns ? cx : cz) * CHUNK) / 60) + (ns ? 500 : 0) /* hela gatan får samma svar */, h1 = Math.abs(Math.sin(rad * 91.7) * 4375.5) % 1; if (h1 < .6) { const sida = h1 < .3 === (ns ? E[1] > A[1] : E[0] > A[0]) ? -1.25 : w + 1.25, m = Math.max(1, Math.round((L - 22) / 38)); let f: readonly number[] | undefined; for (let k = 0; k <= m; k++) { const [x, z, , tx, tz] = at(11 + (L - 22) * k / m, sida); const p = [x, z, Math.atan2(tx, tz), rnd()]; stolpar.push(...p); if (f) linor.push(Math.round(f[0]! / S), Math.round(f[1]! / S), Math.round(x / S), Math.round(z / S), 1, 1); f = p; } } }
    // Hollywood Walk of Fame: en stjärna var 1,83 m på båda trottoarerna, från La Brea till Gower
    if (CITY.id === 'la' && !el && cls >= 4 && cls <= 8) { const A = q[0]!, E = q[n - 1]!, X = (A[0] + E[0]) / 2 + cx * CHUNK, Z = (A[1] + E[1]) / 2 + cz * CHUNK; if (Math.abs(Z) < 11 && X > -770 && X < 1760 && Math.abs(E[1] - A[1]) < Math.abs(E[0] - A[0]) * .25) for (const s of [-1, 1]) for (let d = .92; d < L - .5; d += 1.83) { const [x, z, y, tx, tz] = at(d, s < 0 ? -1.95 : w + 1.95); if ([[0, 0], [1, 0], [-1, 0], [0, 1.2], [0, -1.2]].some(k => { const px = x + tx * k[0]! - tz * k[1]!, pz = z + tz * k[0]! + tx * k[1]!; return roadPolys.some(p => inRing(px, pz, p[0]!) && !p.slice(1).some(h => inRing(px, pz, h))); })) continue; quad(x, z, y, tx, tz, 2.6, 1.83, 8, s, 0, false); } }
    // svängpilar
    const sl = ow ? sl100 / 100 : (w - (f + b + (fl & 1)) * lw) / 2; const fx = (k: number) => sl + ((ow ? 0 : b + (fl & 1)) + k + .5) * lw, bx = (k: number) => sl + (b - k - .5) * lw;
    if (cls <= 8 && cls > 1 && L > 26) {
      if (c1 === 1) for (let k = 0; k < f; k++) if (k === 0 || k === f - 1 || rnd() < .25) for (const dd of [7, 22]) { if (L < dd + 8) continue; const [x, z, y, tx, tz] = at(L - dd, k === 0 && (fl & 1) ? sl + (b + .5) * lw : fx(k)); quad(x, z, y, tx, tz, 1.5, 3.4, 1, k === 0 ? 1 : k === f - 1 ? 2 : 0, 0, el); }
      if (c0 === 1 && !ow) for (let k = 0; k < b; k++) if (k === 0 || k === b - 1) for (const dd of [7, 22]) { if (L < dd + 8) continue; const [x, z, y, tx, tz] = at(dd, bx(k)); quad(x, z, y, -tx, -tz, 1.5, 3.4, 1, k === 0 ? 1 : 2, 0, el); }
    }
    // lagningar, brunnar, fläckar
    if (!el && !lod && cls <= 11) { const N = Math.floor(L / (cls <= 9 ? 16 : 26)); for (let k = 0; k < N; k++) { const d = rnd() * L, u = .8 + rnd() * (w - 1.6), [x, z, y, tx, tz] = at(d, u); if (!inside(x, z)) continue; const s = rnd(); if (s < .34) quad(x, z, y, tx, tz, .8 + rnd() * 2.2, 1.2 + rnd() * 5, 5, rnd(), 0, el); else if (s < .52) { quad(x, z, y, tx, tz, .95, .95, 6, rnd(), 0, el); brunnar.push(x, y, z); } else quad(x, z, y, tx, tz, .7 + rnd() * 1.6, .8 + rnd() * 2.4, 7, rnd(), 0, el); } }
    // p-rutor längs parkeringsgångar
    if (cls === 14 && L > 8 && !lod) for (const s of [-1, 1]) for (let d = 3; d < L - 3; d += 2.75) { const [x, z, y, tx, tz] = at(d, w / 2 + s * (w / 2 + 2.6)); if (inside(x, z) && lotPolys.some(p => inRing(x, z, p[0]!) && !p.slice(1).some(h => inRing(x, z, h)))) quad(x, z, y, -tz * s, tx * s, 2.75, 5.2, 4, 0, 0, el); }
    void [t0, t1];
  }
  // övergångsställen
  const cb = a.cb as Int32Array | undefined; if (cb) for (let i = 0; i < cb.length; i += 5) { const A: Pt = [cb[i]! * S, cb[i + 1]! * S], E: Pt = [cb[i + 2]! * S, cb[i + 3]! * S], L = Math.hypot(E[0] - A[0], E[1] - A[1]), tx = (E[0] - A[0]) / L, tz = (E[1] - A[1]) / L, n = Math.max(1, Math.ceil(L / 8)); for (let k = 0; k < n; k++) { const m = (k + .5) / n, x = A[0] + (E[0] - A[0]) * m, z = A[1] + (E[1] - A[1]) * m; const i0 = D.n; for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) { const px = x - tz * u * 1.6 + tx * v * L / n / 2, pz = z + tx * u * 1.6 + tz * v * L / n / 2; D.v(px, (inside(px, pz) ? hAt(px, pz) : hAt(x, z)) + .026, pz, 0, 1, 0, u * 1.6, (m * L) + v * L / n / 2, 2, cb[i + 4]!, 0, 0); D.e(3.2, L, 0, 0); } D.q(i0, i0 + 1, i0 + 2, i0 + 3); } }

  // ------------------------------------------------------------ broar och gångbroar
  /** Leder trappan upp någonstans? Kartans småtrappor där marken är plan i vår höjddata blir annars räcken utan steg mitt på ett torg. */
  const climbs = (q: [number, number, number][]): boolean => { let L = 0, lo = 1e9, hi = -1e9; q.forEach((p, i) => { lo = Math.min(lo, p[2]); hi = Math.max(hi, p[2]); if (i) L += Math.hypot(p[0] - q[i - 1]![0], p[1] - q[i - 1]![1]); }); return hi - lo > .3 && (hi - lo) / Math.max(1, L) > .1 || q.some(p => p[2] - hAt(p[0], p[1]) > .8); };
  /** Hänger körbanan i kablar här (de stora broarna)? Då står inga pelare under. */
  const SP = (spann as unknown as Record<string, number[][]>)[CITY.id] ?? [], [kx, kz] = key.split('_').map(Number) as [number, number]; const hanger = (x: number, z: number): boolean => SP.some(([X, Z, ux, uz, L]) => { const dx = x + kx * CHUNK - X!, dz = z + kz * CHUNK - Z!; return Math.abs(dx * ux! + dz * uz!) < L! - 8 && Math.abs(dz * ux! - dx * uz!) < 26; });
  const deck = (q: [number, number, number][], w: number, kind: number, stal = false) => { const CC = stal ? M.STAL : M.CONC; // kind 0 väg, 1 gångbro, 2 trappa, 3 rulltrappa
    const Q = q, hw = w / 2, th = kind === 0 ? 1.35 : .55, top = kind === 0 ? M.ROAD : M.CONC; const L: Pt[] = [], R: Pt[] = [], Y: number[] = [], V: number[] = [];
    strips(Q, hw, (l, r, y, v) => { L.push(l); R.push(r); Y.push(y + (kind ? .15 : 0)); V.push(v); });
    for (let i = 1; i < Q.length; i++) {
      const l0 = L[i - 1]!, l1 = L[i]!, r0 = R[i - 1]!, r1 = R[i]!, y0 = Y[i - 1]!, y1 = Y[i]!, v0 = V[i - 1]!, v1 = V[i]!; const g0 = inside(l0[0], l0[1]) ? hAt(l0[0], l0[1]) : y0 - 6; const rise = y0 - g0; if (lod < 2) { decks.push(l0[0], l0[1], y0, r0[0], r0[1], l1[0], l1[1], y1, r1[0], r1[1], kind); if (rise > .5 || kind) for (const [A, E] of [[l0, l1], [r0, r1]] as const) solids.push(A[0], A[1], E[0], E[1], Math.min(y0, y1) + .3, Math.max(y0, y1) + (kind ? 1.1 : .86)); }
      if (kind === 2) { const n = Math.max(1, Math.round(Math.abs(y1 - y0) / .17)); for (let k = 0; k < n; k++) { const t0 = k / n, t1 = (k + 1) / n, yy = y0 + (y1 - y0) * (y1 > y0 ? t1 : t0), lx = (t: number, A: Pt, E: Pt): Pt => [A[0] + (E[0] - A[0]) * t, A[1] + (E[1] - A[1]) * t]; const p = [lx(t0, l0, l1), lx(t1, l0, l1), lx(t1, r0, r1), lx(t0, r0, r1)]; const i0 = G.n; for (const c of p) G.v(c[0], yy, c[1], 0, 1, 0, c[0], c[1], M.CONC); G.q(i0, i0 + 3, i0 + 2, i0 + 1); const up = y1 > y0, A = up ? p[0]! : p[1]!, E = up ? p[3]! : p[2]!, sg = up ? 1 : -1, tx = (l1[0] - l0[0]), tz = (l1[1] - l0[1]), tl = Math.hypot(tx, tz) || 1, j = G.n; for (const [c, y] of [[A, yy - .19], [E, yy - .19], [E, yy], [A, yy]] as const) G.v(c[0], y, c[1], -tx / tl * sg, 0, -tz / tl * sg, 0, y, M.CONC); if (up) G.q(j, j + 1, j + 2, j + 3); else G.q(j, j + 3, j + 2, j + 1); } }
      else { const i0 = G.n; const nn = [0, 1, 0]; for (const [p, y] of [[l0, y0], [l1, y1], [r1, y1], [r0, y0]] as const) G.v(p[0], y, p[1], nn[0]!, nn[1]!, nn[2]!, p[0], p[1], kind === 3 ? M.METAL : top); G.q(i0, i0 + 3, i0 + 2, i0 + 1); }
      // sidor och undersida
      const side = (A: Pt, E: Pt, s: number) => { const tx = E[0] - A[0], tz = E[1] - A[1], tl = Math.hypot(tx, tz) || 1, nx = tz / tl * s, nz = -tx / tl * s; const low = rise < 2.4 && kind === 0 ? Math.min(g0 - .5, y0 - th) : y0 - th, lowE = rise < 2.4 && kind === 0 ? Math.min(g0 - .5, y1 - th) : y1 - th; const j = G.n; G.v(A[0], low, A[1], nx, 0, nz, v0, 0, CC); G.v(E[0], lowE, E[1], nx, 0, nz, v1, 0, CC); G.v(E[0], y1, E[1], nx, 0, nz, v1, th, CC); G.v(A[0], y0, A[1], nx, 0, nz, v0, th, CC); if (s > 0) G.q(j + 3, j + 2, j + 1, j); else G.q(j, j + 1, j + 2, j + 3);
        // räcke: betongbarriär på vägbro, glas/stål på gångbro
        const bw = kind === 0 ? .32 : .06, bh = kind === 0 ? .86 : 1.12, mx = (A[0] + E[0]) / 2 - nx * (bw / 2 + .05), mz = (A[1] + E[1]) / 2 - nz * (bw / 2 + .05); if (rise > .5 || kind) { const i1 = G.n, rot = Math.atan2(tx, tz); G.box(mx, Math.min(y0, y1), mz, bw, bh, tl + .06, rot, kind === 0 ? M.BARRIER : stal ? M.STAL : M.METAL); for (let c = i1; c < G.n; c++) { const px = G.pos[c * 3]! - mx, pz = G.pos[c * 3 + 2]! - mz, t = .5 + (px * tx + pz * tz) / (tl * tl); G.pos[c * 3 + 1]! += (y0 + (y1 - y0) * t) - Math.min(y0, y1); } } };
      side(l0, l1, 1); side(r0, r1, -1);
      const j = G.n; for (const [p, y] of [[l0, y0], [r0, y0], [r1, y1], [l1, y1]] as const) G.v(p[0], y - th, p[1], 0, -1, 0, p[0], p[1], CC); G.q(j, j + 3, j + 2, j + 1);
      if (rise > 3.2 && rise < 75 && (i % 2 === 1) && inside(l0[0], l0[1]) && !hanger(l0[0], l0[1])) { const mx = (l0[0] + r0[0]) / 2, mz = (l0[1] + r0[1]) / 2, tx = l1[0] - l0[0], tz = l1[1] - l0[1], rot = Math.atan2(tx, tz); const onRoad = roadPolys.some(p => inRing(mx, mz, p[0]!) && !p.slice(1).some(h => inRing(mx, mz, h))); if (!onRoad) { const g = hAt(mx, mz) - .5; if (kind === 0) { G.box(mx, y0 - th - 1.3, mz, Math.min(w * .9, 30), 1.3, 1.6, rot, CC); const c = Math.max(1, Math.round(w / 9)); for (let k = 0; k < c; k++) { const u = (k - (c - 1) / 2) * w * .7 / Math.max(1, c - 1 || 1); G.box(mx + Math.cos(rot) * u, g, mz - Math.sin(rot) * u, 1.3, y0 - th - 1.2 - g, 1.3, rot, CC); } } else G.box(mx, g, mz, .7, y0 - th - g, .7, rot, CC); } }
    }
  };
  const lines = (b?: Int32Array, v?: Int32Array, w = 4) => { const r: { h: number[]; q: [number, number, number][] }[] = []; if (!b || !v) return r; let k = 0; const ni = w === 13 ? 8 : 2; for (let i = 0; i < b.length; i += w) { const q: [number, number, number][] = []; for (let j = 0; j < b[i + ni]!; j++, k++) q.push([v[k * 3]! * S, v[k * 3 + 1]! * S, lo + v[k * 3 + 2]! * S]); r.push({ h: [...b.subarray(i, i + w)], q }); } return r; };
  for (const { h, q } of lines(a.db as Int32Array, a.dv as Int32Array, 4)) deck(q, h[1]! / 100, 0);
  const trappor: [number, number, number][][] = []; for (const { h, q } of lines(a.fb as Int32Array, a.fv as Int32Array, 3)) if (!h[0] || climbs(q)) { deck(q, h[1]! / 100, h[0] === 0 ? 1 : h[0] === 2 || h[0] === 4 ? 2 : 3, h[0] === 4); if (h[0] === 4) trappor.push(q); }
  // räls och monorail
  const tracks = lines(a.tb as Int32Array, a.tv as Int32Array, 3); for (const { h, q } of tracks) for (let i = 1; i < q.length; i++) {
    const A = q[i - 1]!, E = q[i]!, tx = E[0] - A[0], tz = E[1] - A[1], L = Math.hypot(tx, tz), rot = Math.atan2(tx, tz), mx = (A[0] + E[0]) / 2, mz = (A[1] + E[1]) / 2, y = Math.min(A[2], E[2]);
    if (h[0]) { G.box(mx, y - 1.5, mz, .75, 1.5, L + .05, rot, M.CONC, 0, 0, 0, true); if (i % 2 && inside(mx, mz)) G.box(A[0], hAt(A[0], A[1]) - .3, A[1], .9, y - 1.4 - hAt(A[0], A[1]), .9, rot, M.CONC); }
    else for (const s of [-.72, .72]) G.box(mx + Math.cos(rot) * s, y + .02, mz - Math.sin(rot) * s, .08, .17, L + .05, rot, M.METAL);
  }

  // ------------------------------------------------------------ byggnader
  const D0 = doors.map(d => [d[0]! - cx * CHUNK, d[1]! - cz * CHUNK, d[2]!, d[3]!, d[4]!, d[5]!, d[6] ?? NaN]).filter(d => d[0]! > -80 && d[0]! < CHUNK + 80 && d[1]! > -80 && d[1]! < CHUNK + 80); const D1 = D0.slice(), AU = auto.map(r => [r[0] - cx * CHUNK, r[1] - cz * CHUNK, r[2], r[3], r[4], r[5], r[6], r[7]] as AutoRow); for (const r of AU) D0.push([r[0], r[1], r[2], r[3], 4.7, 4, r[7] && !lod ? r[4] : NaN]);
  /** Ligger punkten framför en hotellentré? */
  const front = (x: number, z: number, g = 0, D = D0): boolean => D.some(d => { const X = (x - d[0]!) * d[3]! - (z - d[1]!) * d[2]!, Z = (x - d[0]!) * d[2]! + (z - d[1]!) * d[3]!; return Math.abs(X) < d[4]! + g && Z > (g < 0 && !Number.isNaN(d[6]!) ? .6 : -1) /* butikens egen vägg får ha en knyck mitt för dörren */ && Z < d[5]! + g; });
  const blocks = (r: Pt[]): boolean => { if (!D1.length || Math.abs(area2(r)) / 2 > 2600) return false; if (r.some(p => front(p[0], p[1], -1, D1))) return true; for (const d of D1) for (const a of [-.8, 0, .8]) for (const b of d[5]! < 12 ? [1, 4, 7] : [1, 7, 14]) if (inRing(d[0]! + d[3]! * a * d[4]! + d[2]! * b, d[1]! - d[2]! * a * d[4]! + d[3]! * b, r)) return true; return false; };
  const cuts = D0.filter(d => !Number.isNaN(d[6]!));
  const infos: BInfo[] = [], hus: Hus[] = [], fuel = (city?.fuel ?? []).map(f => [f.x - cx * CHUNK, f.z - cz * CHUNK] as Pt), inP = (l: Pt[][][], x: number, z: number) => l.some(p => inRing(x, z, p[0]!) && !p.slice(1).some(h => inRing(x, z, h)));
  /** Vetter väggen mot gågatan Fremont Street? */
  const mall = (x: number, z: number, nx: number, nz: number): boolean => { const X = x + cx * CHUNK - 2399, Z = z + cz * CHUNK + 6303.9, u = X * .884 + Z * .467, v = Z * .884 - X * .467; return u > -20 && u < 560 && Math.abs(v) < 26 && (nz * .884 - nx * .467) * v < -.7 * Math.abs(v); };
  /** Vilka väggar vetter mot parkering eller gata? Där sitter butiksfönster och entréer. */
  const fronts = (r: Pt[], ty: number): Uint8Array => { const o = new Uint8Array(r.length); if (ty < 1 || ty > 10 || ty === 6 || ty === 9) return o; let best = 0; const sc = r.map((A, j) => { const E = r[(j + 1) % r.length]!, dx = E[0] - A[0], dz = E[1] - A[1], L = Math.hypot(dx, dz); if (L < 4) return 0; const nx = dz / L, nz = -dx / L, x = A[0] + dx / 2, z = A[1] + dz / 2; let s = .25; for (const [d, w] of [[7, 1], [14, .9], [24, .7]] as const) { const X = x + nx * d, Z = z + nz * d; if (inP(lotPolys, X, Z)) s = Math.max(s, 1.2 * w); else if (inP(roadPolys, X, Z)) s = Math.max(s, w); } const v = Math.min(L, 80) * s; best = Math.max(best, v); return s > .6 ? v : v * .3; }); if (ty === 2) r.forEach((A, j) => { const E = r[(j + 1) % r.length]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L > 4 && mall((A[0] + E[0]) / 2, (A[1] + E[1]) / 2, (E[1] - A[1]) / L, -(E[0] - A[0]) / L)) o[j] = 1; }); sc.forEach((v, j) => { if (v > (ty === 2 ? Math.min(best * .55, 16) : best * .98) && v > 1.2) o[j] = 1; }); return o; }; const bb = a.bb as Int32Array | undefined, bv = a.bv as Int16Array | undefined; let bo = 0;
  if (bb && bv) for (let i = 0; i < bb.length; i += 10) {
    const ty = bb[i]!, h = bb[i + 1]! / 10, mh = 0 /* kartans lägsta höjd används inte: de få hus som har en står inte på något annat hus och skulle sväva */, seed = bb[i + 3]!, nr = bb[i + 4]!; const rings: Pt[][] = [];
    for (let k = 0; k < nr; k++) { const r: Pt[] = []; for (let j = 0; j < bb[i + 5 + k]!; j++, bo++) r.push([bv[bo * 2]! * S, bv[bo * 2 + 1]! * S]); if (r.length > 2) rings.push(r); }
    if (!rings.length || blocks(rings[0]!) || ty === 11 && fuel.some(f => inRing(f[0], f[1], rings[0]!))) continue; let mn = 1e9, mx = -1e9; for (let j = 0; j < rings[0]!.length; j++) { const p = rings[0]![j]!, q = rings[0]![(j + 1) % rings[0]!.length]!, n = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 8)); /* även marken mellan hörnen, annars syns en springa under långa väggar */ for (let k = 0; k < n; k++) { const y = hAt(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n); mn = Math.min(mn, y); if (!k) mx = Math.max(mx, y); } }
    const base = mx + CAP, y0 = mh > 0 ? base + mh : mn - .4, y1 = base + h; infos.push({ t: ty, h, y: base, r: rings[0]! }); if (!lod && ty !== 11) for (const r of rings) for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, o = cuts.length ? cutAt(A, E, cuts) : []; if (o.length) { const at = (t: number): Pt => [A[0] + (E[0] - A[0]) * t, A[1] + (E[1] - A[1]) * t]; let e: Pt = A; for (const [s, t, lo] of o) { const p = at(s), q = at(t); solids.push(e[0], e[1], p[0], p[1], y0 - 1, y1, p[0], p[1], q[0], q[1], lo + DOORH, y1); e = q; } solids.push(e[0], e[1], E[0], E[1], y0 - 1, y1); } else solids.push(A[0], A[1], E[0], E[1], mh > 0 ? y0 : y0 - 1, y1); }
    const fr = fronts(rings[0]!, ty), cut = new Uint8Array(rings[0]!.length); if (cuts.length) rings[0]!.forEach((A, j) => { if (cutAt(A, rings[0]![(j + 1) % rings[0]!.length]!, cuts).length) cut[j] = fr[j] = 1; }); { const R = rings[0]!; let b = 0, f = -1; fr.forEach((v, j) => { const E = R[(j + 1) % R.length]!, L = Math.hypot(E[0] - R[j]![0], E[1] - R[j]![1]); if (v && L > b) { b = L; f = j; } }); infos[infos.length - 1]!.f = f; } hus.push({ ty, seed, h, mh, base, y1, rings, fr, cut }); building(B, rings, ty, seed, base, y0, y1, h, mh, lod, cuts, fr, !lod && chains.length > 0 && (ty === 2 || ty === 3));
    if (ty === 2 || ty === 3) { const r = rings[0]!; let bl = 0, bj = 0; for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L > bl) { bl = L; bj = j; } } const A = r[bj]!, E = r[(bj + 1) % r.length]!, nx = (E[1] - A[1]) / bl, nz = -(E[0] - A[0]) / bl; for (let d = 6; d < bl; d += 14) lamp(A[0] + (E[0] - A[0]) * d / bl + nx * 4, A[1] + (E[1] - A[1]) * d / bl + nz * 4, 15, [.022, .019, .014], 0, 4); }
    else if (ty === 1 || ty >= 4 && ty <= 8 || ty === 10) { const r = rings[0]!, k = ty === 5 ? 1.5 : 1; for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < 7) continue; const nx = (E[1] - A[1]) / L, nz = -(E[0] - A[0]) / L, m = Math.max(1, Math.round(L / 19)); for (let i = 0; i < m; i++) { const d = (i + .5) / m * L; lamp(A[0] + (E[0] - A[0]) * d / L + nx * 3, A[1] + (E[1] - A[1]) * d / L + nz * 3, 17, [.0095 * k, .0085 * k, .0065 * k], 0, 5); } } }
  }

  // ------------------------------------------------------------ rekvisita och träd
  const pp = a.pp as Int32Array | undefined, props: number[] = [];
  // stolpar och träd får inte stå i körbanan: flytta dem åt sidan, annars bort
  const rbox = roadPolys.map(p => { let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const q of p[0]!) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); z0 = Math.min(z0, q[1]); z1 = Math.max(z1, q[1]); } return [x0, z0, x1, z1] as const; }), road = (x: number, z: number): boolean => roadPolys.some((p, i) => { const b = rbox[i]!; return x > b[0] && x < b[2] && z > b[1] && z < b[3] && inRing(x, z, p[0]!) && !p.slice(1).some(h => inRing(x, z, h)); }), wide = (x: number, z: number, d: number): boolean => road(x, z) || road(x + d, z) || road(x - d, z) || road(x, z + d) || road(x, z - d);
  const blades: Parameters<typeof details>[0]['blades'] = [];
  if (pp) for (let i = 0; i < pp.length; i += 5) { const t = pp[i]!, r = pp[i + 3]! / 65535 * Math.PI * 2, v = pp[i + 4]!; let x = pp[i + 1]! * S, z = pp[i + 2]! * S; if (front(x, z)) continue; if (t !== P.PARKED && t !== P.CONE && t !== P.TOWER && road(x, z)) { const c = Math.cos(r), s = Math.sin(r); let ok = false; for (let d = .5; d <= (t === P.SIGNAL ? 20 : 9) && !ok; d += .5) for (const [a, b] of t === P.SIGNAL ? d < 7 ? [[-c, s], [c, -s]] as const : [[-c, s], [c, -s], [s, c], [s * .7 - c * .7, c * .7 + s * .7]] as const : [[c, -s], [-c, s], [s, c], [-s, -c]] as const) if (!wide(x + a * d, z + b * d, .45)) { x += a * d; z += b * d; ok = true; break; } if (!ok) continue; } props.push(t, x, hAt(x, z) + (t === P.PARKED ? 0 : CAP), z, r, v); const nm = city?.st?.get(i / 5); if (nm && (t === P.SIGNAL || t === P.STOP)) { const hw = v % 256 / 8; blades.push([x, hAt(x, z) + CAP, z, r, t === P.STOP ? 0 : hw < 6 ? 5.2 : hw < 9.6 ? 8.4 : 12, nm[0], nm[1]]); }
    if (t === P.LAMP || t === P.LAMP2) { if (v === 1) { street(0, x, z); continue; } const reach = t === P.LAMP2 ? 3.4 : 2.3; street((strip ? 1 : (cx * 7 + cz * 13 & 3) === 0 ? 2 : 3) + (t === P.LAMP2 ? 4 : 0), x + Math.sin(r) * reach, z + Math.cos(r) * reach); }
    if (t === P.SIGNAL) street(8, x + Math.sin(r + Math.PI) * 2 - Math.cos(r) * 3, z + Math.cos(r + Math.PI) * 2 + Math.sin(r) * 3);
    if (t === P.BUS) lamp(x, z, 9, [.03, .032, .036], 0, 3); }
  // parkeringar: höga stolpar mellan raderna av platser
  // rutor och bilar på planer där kartan saknar körgångar (tools/map/rutor.py): radens början, riktning, antal, rutans mitt i sidled
  const pk = extra?.a.pk as Int32Array | undefined; if (pk) for (let i = 0; i < pk.length; i += 5) {
    const v = pk[i + 2]! / 1e4, n = pk[i + 3]!, o = pk[i + 4]! / 50, s = Math.sign(o), tx = Math.cos(v), tz = Math.sin(v), R = mulberry(pk[i]! * 31 + pk[i + 1]! * 17 + cx * 101 + cz), full = .22 + R() * .5;
    for (let k = 0; k < n; k++) { const d = (k + .5) * 2.75, x = pk[i]! * S + tx * d - tz * o, z = pk[i + 1]! * S + tz * d + tx * o; if (front(x, z, 1) || front(x - tz * s * 2.6, z + tx * s * 2.6, 1)) { R(); R(); continue; } if (!lod) quad(x, z, hAt(x, z), -tz * s, tx * s, 2.75, 5.2, 4, 0, 0, false); const a = R(), b = R(); if (a < full) props.push(P.PARKED, x - tz * s * .2, hAt(x, z), z + tx * s * .2, Math.atan2(-tz * s, tx * s) + (b < .3 ? Math.PI : 0), Math.floor(b * 65535)); }
  }
  if (urban) { const cell = new Map<number, number[]>(), on: Pt[] = []; for (let i = 0; i < props.length; i += 6) { const t = props[i]!; if (t === P.PARKED) { const k = Math.floor(props[i + 1]! / 34) * 64 + Math.floor(props[i + 3]! / 34); let q = cell.get(k); if (!q) cell.set(k, q = []); q.push(i); } else if (t === P.LAMP || t === P.LAMP2) on.push([props[i + 1]!, props[i + 3]!]); }
    for (const q of cell.values()) { if (q.length < 5) continue; const n = q.length; let mx = 0, mz = 0; for (const i of q) { mx += props[i + 1]! / n; mz += props[i + 3]! / n; } q.sort((a, b) => Math.hypot(props[a + 1]! - mx, props[a + 3]! - mz) - Math.hypot(props[b + 1]! - mx, props[b + 3]! - mz)); for (const i of q.slice(0, 6)) { const r = props[i + 4]!, s = Math.sin(r), c = Math.cos(r), x = props[i + 1]! + s * 2.75 + c * 1.35, z = props[i + 3]! + c * 2.75 - s * 1.35; if (x < 1 || z < 1 || x > 499 || z > 499 || on.some(o => Math.hypot(o[0] - x, o[1] - z) < 27) || wide(x, z, .5) || front(x, z, .5) || q.some(j => Math.hypot(props[j + 1]! - x, props[j + 3]! - z) < 1.5) || hus.some(h => inRing(x, z, h.rings[0]!))) continue; on.push([x, z]); props.push(P.LAMP2, x, hAt(x, z) + CAP, z, r, 0); lamp(x + s * 2, z + c * 2, 44, [.024, .024, .023], 0, 16); break; } } }
  const tr = a.tr as Int32Array | undefined, tl: number[] = [];
  /** New York: gatuträdet står i en ruta med jord i trottoaren, ibland med ett lågt staket på tre sidor. Riktningen tas från vägens kant. */
  const grop = (x: number, z: number, frö: number): void => { const at = (X: number, Z: number): number => { const i = Math.floor(X * 2), j = Math.floor(Z * 2); return i < 0 || j < 0 || i >= SN || j >= SN ? 255 : surf![j * SN + i]!; }; if (at(x, z) !== M.WALK) return; let nx = 0, nz = 0, n = 0, d0 = 9; for (let j = -6; j <= 6; j++) for (let i = -6; i <= 6; i++) { const X = i * .5, Z = j * .5, L = Math.hypot(X, Z); if (L > 3.05 || at(x + X, z + Z) !== M.ROAD) continue; nx += X; nz += Z; n++; d0 = Math.min(d0, L); } const L = Math.hypot(nx, nz); if (n < 3 || L < .5) return; nx /= L; nz /= L; /* mot gatan */ const w = Math.min(1.35, Math.max(.95, (d0 - .1) * 1.6)), l = 1.7 + frö % 7 * .12, v = (frö * 13 % 97) / 97; quad(x, z, hAt(x, z), -nz, nx, w, l, 9, v, 0, false);
    if (frö * 7 % 10 < 4) { const P = (s: number, t: number): Pt => [x + nx * s * w / 2 - nz * t * l / 2, z + nz * s * w / 2 + nx * t * l / 2], Q = [P(.9, -1), P(-1, -1), P(-1, 1), P(.9, 1)], H = .46; for (let k = 0; k < 3; k++) { const a = Q[k]!, b = Q[k + 1]!, S1 = Math.hypot(b[0] - a[0], b[1] - a[1]), i = J.n, ya = hAt(a[0], a[1]) + CAP, yb = hAt(b[0], b[1]) + CAP, ux = (b[1] - a[1]) / S1, uz = -(b[0] - a[0]) / S1; for (const [q, y, u, vv] of [[a, ya, 0, 0], [b, yb, S1, 0], [b, yb + H, S1, H], [a, ya + H, 0, H]] as const) J.v(q[0], y, q[1], ux, 0, uz, u, vv, 4, S1, H, 0); J.q(i, i + 1, i + 2, i + 3); } } };
  if (tr) for (let i = 0; i < tr.length; i += 5) { const x = tr[i + 1]! * S, z = tr[i + 2]! * S; if (front(x, z, .5) || road(x, z)) continue; tl.push(tr[i]!, x, hAt(x, z) + CAP - .04, z, tr[i + 3]! / 100 + Math.floor(tr[i + 4]! / 64) * 10); if (surf && CITY.id === 'nyc' && tr[i]! >= TREE.PLAT && tr[i]! <= TREE.EK) grop(x, z, tr[i + 4]!); if (strip && tr[i] === TREE.PALM) lamp(x, z, 7, [.03, .023, .013], 0, 2.2); }
  const rent: number[] = [], busk: number[] = [];
  const ex = details({ lod, urban, cx, cz, B, G, hAt, lamp, solids, props, hus, road, front, x: extra, city, W: glyph, blades, auto: AU.filter(r => r[7]), chains, stad: a.hb || a.vb || a.sb || a.te || a.xb ? (K, T) => { byggplatser(a as unknown as Record<string, ArrayLike<number> | undefined>, { nyc: CITY.id === 'nyc', lod, K, T, hAt, solids, lamp, cuts: (x, z) => front(x, z, .5) }); hogbana(a as unknown as Record<string, ArrayLike<number> | undefined>, { betong: CITY.id === 'la', lod, G, K, T, lo, hAt, inside, decks, solids, lamp, tracks, trappor, names: (d.meta['sn'] as string[] | undefined) ?? [] }); if (!a.hb) return; for (let i = 0; i < stolpar.length; i += 4) { const x = stolpar[i]!, z = stolpar[i + 1]!, s = stolpar[i + 3]!; if (road(x, z) || front(x, z, .5)) continue; K.at(x, hAt(x, z), z, stolpar[i + 2]!).c(['5a4634', '4e3d2e', '665340'][Math.floor(s * 97) % 3]!, .95).cyl(0, -.2, 0, 11.6, .17, .11, 7).box(0, 10.72, 0, 2.7, .12, .12).box(0, 8.15, 0, .5, .09, .09); if (s < .45) K.box(0, 9.85, 0, 2.1, .12, .12); if (s > .7) K.c('8d9294', .5, .5).cyl(.42, 8.7, 0, .95, .26, .26, 9); K.c('3d4a3a', .3, .2); for (const u of [-1.2, -.45, .45, 1.2]) K.cyl(u, 10.78, 0, .14, .045, .035, 5); solids.push(x - .12, z, x + .12, z, hAt(x, z) - 1, hAt(x, z) + 9); } stadshus(a, { dorr: (x: number, z: number) => front(x, z, .7), lod, nyc: CITY.id !== 'la', cx, cz, B, I: J, Y, led: CITY.led ?? [], auto: AU.filter(r => r[7]), chains, K, T, hAt, road, lamp, solids, infos, cuts, skip: blocks, rent, busk, gras: (x, z) => grasPolys.some(({ r, b }) => x > b[0] && x < b[2] && z > b[1] && z < b[3] && inRing(x, z, r[0]!) && !r.slice(1).some(q => inRing(x, z, q))), golv: (p, s) => { const i = G.n; for (const q of p) G.v(q[0], q[1], q[2], 0, 1, 0, q[0], q[2], s ? M.CONC : M.WALK); G.q(i, i + 1, i + 2, i + 3); }, bil: (x, y, z, r, v) => { if (!front(x, z, 1)) props.push(P.PARKED, x, y, z, r, Math.floor(v * 65535)); } }); } : undefined });
  if (rent.length) for (let i = tl.length - 5; i >= 0; i -= 5) for (let k = 0; k < rent.length; k += 5) { const x = tl[i + 1]!, z = tl[i + 3]!, ux = rent[k + 2]! - rent[k]!, uz = rent[k + 3]! - rent[k + 1]!, t = Math.max(0, Math.min(1, ((x - rent[k]!) * ux + (z - rent[k + 1]!) * uz) / (ux * ux + uz * uz || 1))); if (Math.hypot(x - rent[k]! - ux * t, z - rent[k + 1]! - uz * t) < rent[k + 4]!) { tl.splice(i, 5); break; } }
  for (let i = 0; i < busk.length; i += 3) { const x = busk[i]!, z = busk[i + 1]!; if (!front(x, z, 1)) tl.push(TREE.SHRUB, x, hAt(x, z) + CAP - .06, z, busk[i + 2]! + (i / 3 % 5) * 10); }
  const trees = new Float32Array(tl); let hi = -1e9; for (const y of H) hi = Math.max(hi, y); for (let i = 3; i < light.length; i += 4) { const k = (i - 3) / 4; light[i] = hAt((k % LFN) * 2 + 1, Math.floor(k / LFN) * 2 + 1); }
  return { key, lo, hi, h: H, urban, strip, dt, ground: G.out(), decal: D.n && !lod ? D.out(lag) : undefined, build: B.n ? B.out() : undefined, water: W.n ? W.out() : undefined, kit: ex.kit.n ? ex.kit.out() : undefined, text: ex.text.n ? ex.text.out() : undefined, iron: J.n ? J.out() : undefined, led: Y.n ? Y.out() : undefined, wires: linor.length ? new Int32Array([...(extra?.a.pw as Int32Array | undefined ?? []), ...linor]) : extra?.a.pw as Int32Array | undefined, props: new Float32Array(props), trees, light, buildings: infos, solids: new Float32Array(solids), surf, decks: new Float32Array(decks), waters, brunnar: brunnar.length ? new Float32Array(brunnar) : undefined };
}

export const DOORH = 3.7;
/** Butiksdörrar i väggen A-E: vilka delar av väggen som öppnas (0 till 1, i ordning) och golvets höjd. */
export function cutAt(A: Pt, E: Pt, cuts: number[][]): [number, number, number][] {
  const o: [number, number, number][] = [], L = Math.hypot(E[0] - A[0], E[1] - A[1]); for (const d of cuts) {
    if (Math.min(Math.hypot(A[0] - d[0]!, A[1] - d[1]!), Math.hypot(E[0] - d[0]!, E[1] - d[1]!)) > L + 5) continue; const X = (p: Pt) => (p[0] - d[0]!) * d[3]! - (p[1] - d[1]!) * d[2]!, Z = (p: Pt) => (p[0] - d[0]!) * d[2]! + (p[1] - d[1]!) * d[3]!, a = X(A), b = X(E); if (Math.abs(a) < 4.1 && Math.abs(b) < 4.1 && Math.abs(Z(A)) < 1.2 && Math.abs(Z(E)) < 1.2) return [[0, 1, d[6]!]];
    if (Math.abs(b - a) < L * .9 || Math.abs(Z(A)) > 1.2 && Math.abs(Z(E)) > 1.2) continue; const u = (-4.1 - a) / (b - a), v = (4.1 - a) / (b - a), s = Math.max(0, Math.min(u, v)), t = Math.min(1, Math.max(u, v)); if ((t - s) * L < .2 || Math.abs(Z([A[0] + (E[0] - A[0]) * (s + t) / 2, A[1] + (E[1] - A[1]) * (s + t) / 2])) > .8) continue; o.push([s, t, d[6]!]); }
  if (o.length < 2) return o; o.sort((p, q) => p[0] - q[0]); return o.filter((p, i) => !i || p[0] >= o[i - 1]![1]);
}
/** En byggnad: väggar, tak, taksargar och takutrustning. at = (stil, frö, höjd, del) del: 0 vägg 1 tak 2 sarg 3 utrustning. ex = (vägglängd, avstånd i omkrets, tak-lutning, okänd). */
export function building(B: Geo, rings: Pt[][], ty: number, seed: number, base: number, y0: number, y1: number, h: number, mh: number, lod = 0, cuts: number[][] = [], fr?: Uint8Array, /** Inga målade butiksskyltar: de riktiga butikerna har egna. */ plain = false): void {
  const rnd = mulberry(seed * 7919 + Math.round(rings[0]![0]![0] * 97)); const house = ty === 0 || ty === 9 && h < 4 || ty === 1 && h < 9 && seed < 170; const roofOnly = ty === 11; const par = house || roofOnly ? 0 : ty === 3 || ty === 7 ? .9 : .65; let per = 0;
  if (!roofOnly) for (const r of rings) {
    const hole = area2(r) < 0; void hole;
    for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, dx = E[0] - A[0], dz = E[1] - A[1], L = Math.hypot(dx, dz); if (L < .05) continue; const nx = dz / L, nz = -dx / L;
      const o: [number, number, number][] = []; let done = 0; if (cuts.length) for (const [s, t, lo] of cutAt(A, E, cuts)) { o.push([done, s, y0], [s, t, lo + DOORH]); done = t; } o.push([done, 1, y0]); for (const [s, t, lo] of o) { if ((t - s) * L < .02 || lo >= y1) continue; const i = B.n, P: Pt = [A[0] + dx * s, A[1] + dz * s], Q: Pt = [A[0] + dx * t, A[1] + dz * t]; for (const [p, y, u] of [[P, lo, L * (1 - s)], [P, y1, L * (1 - s)], [Q, y1, L * (1 - t)], [Q, lo, L * (1 - t)]] as const) { B.v(p[0], y, p[1], nx, 0, nz, u, y - base, ty, seed, h, 0); B.e(L, per, plain ? 1 : 0, r === rings[0] && fr?.[j] ? 1 : 0); } B.q(i, i + 1, i + 2, i + 3); } per += L;
      if (par) { const k = B.n, t = .28; for (const [p, o, y, n] of [[A, 0, y1, 1], [E, 0, y1, 1], [E, t, y1, 1], [A, t, y1, 1], [A, t, y1 - par, 0], [E, t, y1 - par, 0], [E, t, y1, 0], [A, t, y1, 0]] as const) { B.v(p[0] - nx * o, y, p[1] - nz * o, n ? 0 : -nx, n, n ? 0 : -nz, p === A ? 0 : L, y - base, ty, seed, h, 2); B.e(L, per, 0, 0); } B.q(k + 3, k + 2, k + 1, k); B.q(k + 4, k + 5, k + 6, k + 7); }
    }
  }
  const flat = (rs: Pt[][], y: number, up: boolean, part: number) => { const f: number[] = [], hl: number[] = []; rs.forEach((r, i) => { if (i) hl.push(f.length / 2); for (const p of r) f.push(p[0], p[1]); }); const t = earcut(f, hl.length ? hl : undefined), i0 = B.n; for (let i = 0; i < f.length; i += 2) { B.v(f[i]!, y, f[i + 1]!, 0, up ? 1 : -1, 0, f[i]!, f[i + 1]!, ty, seed, h, part); B.e(0, 0, 0, 0); } for (let i = 0; i < t.length; i += 3) { const a = t[i]!, b = t[i + 1]!, c = t[i + 2]!; const s = (f[b * 2 + 1]! - f[a * 2 + 1]!) * (f[c * 2]! - f[a * 2]!) - (f[b * 2]! - f[a * 2]!) * (f[c * 2 + 1]! - f[a * 2 + 1]!); if ((s > 0) === up) B.t(i0 + a, i0 + b, i0 + c); else B.t(i0 + a, i0 + c, i0 + b); } };
  if (roofOnly) { flat(rings, y1, true, 1); flat(rings, y1 - .7, false, 3); for (const r of rings) for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < .05) continue; const nx = (E[1] - A[1]) / L, nz = -(E[0] - A[0]) / L, i = B.n; for (const [p, y, u] of [[A, y1 - .7, 0], [A, y1, 0], [E, y1, L], [E, y1 - .7, L]] as const) { B.v(p[0], y, p[1], nx, 0, nz, u, y - base, ty, seed, h, 3); B.e(L, 0, 0, 0); } B.q(i, i + 1, i + 2, i + 3); } return; }
  if (mh > 2) flat(rings, y0, false, 3);
  if (house) hip(B, rings[0]!, y1, ty, seed, h); else {
    flat(rings, y1 - par, true, 1); // takutrustning
    const r = rings[0]!; let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const p of r) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); }
    const ar = Math.abs(area2(r)) / 2, n = lod ? 0 : Math.min(26, Math.round(ar / (ty === 5 ? 160 : 300))); let ln = 0, rot = 0; for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, l = Math.hypot(E[0] - A[0], E[1] - A[1]); if (l > ln) { ln = l; rot = Math.atan2(E[0] - A[0], E[1] - A[1]); } }
    for (let k = 0, g = 0; k < n && g < n * 6; g++) { const x = x0 + rnd() * (x1 - x0), z = z0 + rnd() * (z1 - z0); if (![[-2.4, -2.4], [2.4, -2.4], [2.4, 2.4], [-2.4, 2.4]].every(q => inRing(x + q[0]!, z + q[1]!, r)) || rings.slice(1).some(q => inRing(x, z, q))) continue; k++; const s = rnd(); if (s < .6) { B.box(x, y1 - par, z, 1.5 + rnd(), 1.1 + rnd() * .5, 2.1 + rnd() * 1.2, rot, ty, seed, h, 3); } else if (s < .85) B.box(x, y1 - par, z, .5, .8, .5, rot, ty, seed, h, 3); else { B.box(x, y1 - par, z, 3.4, 2.6, 4, rot, ty, seed, h, 3); } }
  }
}
/** Valmat tak: krymper konturen inåt i steg, vilket ger samma form som en rak skelettkonstruktion. */
export function hip(B: Geo, r0: Pt[], y: number, ty: number, seed: number, h: number): void {
  const ov = .5, sl = .36; let r = offset(r0, -ov); if (!r) r = r0; const yb = y - .12; { // takfot
    for (let j = 0; j < r.length; j++) { const A = r[j]!, E = r[(j + 1) % r.length]!, L = Math.hypot(E[0] - A[0], E[1] - A[1]); if (L < .05) continue; const nx = (E[1] - A[1]) / L, nz = -(E[0] - A[0]) / L, i = B.n; for (const [p, yy, u] of [[A, yb - .16, 0], [A, yb + .02, 0], [E, yb + .02, L], [E, yb - .16, L]] as const) { B.v(p[0], yy, p[1], nx, 0, nz, u, 0, ty, seed, h, 3); B.e(L, 0, 0, 0); } B.q(i, i + 1, i + 2, i + 3); }
    const f = r.flat(), t = earcut(f), i0 = B.n; for (const p of r) { B.v(p[0], yb - .16, p[1], 0, -1, 0, p[0], p[1], ty, seed, h, 3); B.e(0, 0, 0, 0); } for (let i = 0; i < t.length; i += 3) { const a = t[i]!, b = t[i + 1]!, c = t[i + 2]!, s = (f[b * 2 + 1]! - f[a * 2 + 1]!) * (f[c * 2]! - f[a * 2]!) - (f[b * 2]! - f[a * 2]!) * (f[c * 2 + 1]! - f[a * 2 + 1]!); if (s < 0) B.t(i0 + a, i0 + b, i0 + c); else B.t(i0 + a, i0 + c, i0 + b); } }
  // varje kant ger ett takfall mot sin egen mittlinje: höjd = lutning * avstånd till närmaste kant, samplad i ett inre nät
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const p of r) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); }
  let cur = r, yy = yb + .02; const st = Math.max(.9, Math.min(x1 - x0, z1 - z0) / 5);
  for (let k = 0; k < 14; k++) {
    let nx = offset(cur, st), s = st; if (!nx) { s = st * .5; nx = offset(cur, s); }
    if (!nx) { // sista ytan: topp i tyngdpunkten av varje triangel
      let cx = 0, cz = 0, A = 0; for (let i = 0, j = cur.length - 1; i < cur.length; j = i++) { const q = cur[j]![0] * cur[i]![1] - cur[i]![0] * cur[j]![1]; A += q; cx += (cur[j]![0] + cur[i]![0]) * q; cz += (cur[j]![1] + cur[i]![1]) * q; } if (Math.abs(A) < 1e-6) return; cx /= 3 * A; cz /= 3 * A;
      const pd = inRing(cx, cz, cur) ? s * .7 * sl : 0; if (!pd) { const f = cur.flat(), t = earcut(f), i0 = B.n; for (const p of cur) { B.v(p[0], yy, p[1], 0, 1, 0, p[0], p[1], ty, seed, h, 1); B.e(0, 0, 1, 0); } for (let i = 0; i < t.length; i += 3) B.t(i0 + t[i]!, i0 + t[i + 2]!, i0 + t[i + 1]!); return; }
      for (let j = 0; j < cur.length; j++) tri3(cur[j]!, cur[(j + 1) % cur.length]!, [cx, cz], yy, yy, yy + pd); return;
    }
    stitch(cur, nx, yy, yy + s * sl); cur = nx; yy += s * sl;
  }
  function tri3(A: Pt, E: Pt, C: Pt, ya: number, ye: number, yc: number): void { const ux = E[0] - A[0], uz = E[1] - A[1], uy = ye - ya, vx = C[0] - A[0], vz = C[1] - A[1], vy = yc - ya; let nx = vy * uz - vz * uy, ny = vz * ux - vx * uz, nz = vx * uy - vy * ux; let l = Math.hypot(nx, ny, nz); if (l < 1e-6) return; const fl = ny < 0; if (fl) l = -l; nx /= l; ny /= l; nz /= l; const el = Math.hypot(ux, uz) || 1, du = (p: Pt) => ((p[0] - A[0]) * ux + (p[1] - A[1]) * uz) / el, dv = (p: Pt) => Math.abs((p[0] - A[0]) * uz - (p[1] - A[1]) * ux) / el * 1.06; const i = B.n; for (const [p, q] of [[A, ya], [E, ye], [C, yc]] as const) { B.v(p[0], q, p[1], nx, ny, nz, du(p), dv(p), ty, seed, h, 1); B.e(0, 0, 1, 0); } if (fl) B.t(i, i + 1, i + 2); else B.t(i, i + 2, i + 1); }
  function stitch(o: Pt[], n: Pt[], ya: number, yb2: number): void { // para ihop närmaste punkter runt båda ringarna
    let j = 0, best = 1e9; for (let k = 0; k < n.length; k++) { const q = (n[k]![0] - o[0]![0]) ** 2 + (n[k]![1] - o[0]![1]) ** 2; if (q < best) { best = q; j = k; } }
    let i = 0, a = 0, b = 0; const D = (p: Pt, q: Pt) => (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2;
    while (a < o.length || b < n.length) { const O = o[i % o.length]!, O2 = o[(i + 1) % o.length]!, N = n[j % n.length]!, N2 = n[(j + 1) % n.length]!; if (b >= n.length || a < o.length && D(O2, N) <= D(O, N2)) { tri3(O, O2, N, ya, ya, yb2); i++; a++; } else { tri3(O, N2, N, ya, yb2, yb2); j++; b++; } }
  }
}
/** Förskjuter en moturs ring inåt (d > 0) eller utåt (d < 0). null om den kollapsar eller korsar sig själv. */
export function offset(r: Pt[], d: number): Pt[] | null {
  const n = r.length, o: Pt[] = [], A0 = area2(r); if (Math.abs(A0) < 1e-4) return null; const sg = A0 > 0 ? 1 : -1;
  for (let j = 0; j < n; j++) { const p = r[(j + n - 1) % n]!, c = r[j]!, q = r[(j + 1) % n]!; let ax = c[0] - p[0], az = c[1] - p[1], bx = q[0] - c[0], bz = q[1] - c[1]; const la = Math.hypot(ax, az), lb = Math.hypot(bx, bz); if (la < .04 || lb < .04) continue; ax /= la; az /= la; bx /= lb; bz /= lb; const k = 1 + ax * bx + az * bz; if (k < .12) return null; o.push([c[0] + (-(az + bz) / k) * d * sg, c[1] + ((ax + bx) / k) * d * sg]); }
  if (o.length < 3) return null; const A1 = area2(o); if (A1 * sg <= .3 || d > 0 && Math.abs(A1) >= Math.abs(A0)) return null;
  // kant som bytt riktning = kollaps: slå ihop punkterna
  const m = o.length; const out: Pt[] = []; for (let j = 0; j < m; j++) { const a = o[j]!, b = o[(j + 1) % m]!; if (m === n) { const p = r[j]!, q = r[(j + 1) % n]!; if ((b[0] - a[0]) * (q[0] - p[0]) + (b[1] - a[1]) * (q[1] - p[1]) <= 0) { o[(j + 1) % m] = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; continue; } } out.push(a); }
  return out.length < 3 || area2(out) * sg <= .3 ? null : out;
}
