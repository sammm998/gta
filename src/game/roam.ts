/** Folk som går omkring inne i hotellet: ett rutnät över golvet, vägar runt väggar, bord och automater, och mål som disken, hissarna, baren och spelen. Allt i planens egna mått. */
import type { Plan } from '../world/lobby'; import type { Pt } from '../world/meshbuild';
const C = .4, R = .36; type Room = NonNullable<Plan['rooms']>[number];
const within = (r: Pt[], x: number, z: number): boolean => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const a = r[i]!, b = r[j]!; if (a[1] > z !== b[1] > z && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
/** Hallarna framför hissarna på ett plan. */
const halls = (P: Plan, y: number): { x0: number; x1: number; z0: number; z1: number }[] => [...new Set(P.lifts.filter(l => Math.abs(l.y - y) < .3 && l.hall !== undefined).map(l => l.hall!))].map(i => P.ib.zones[i]!);
/** Ett våningsplan: 1 = går att gå på. */
export class Level {
  readonly w: number; readonly h: number; readonly ok: Uint8Array; readonly cells: number[] = []; private g: Float32Array; private from: Int32Array; private st: Int32Array; private dn: Int32Array; private run = 0;
  constructor(P: Plan, readonly y: number, readonly rooms: Room[], readonly x0: number, readonly z0: number, x1: number, z1: number) {
    const w = this.w = Math.ceil((x1 - x0) / C) + 1, h = this.h = Math.ceil((z1 - z0) / C) + 1, ok = this.ok = new Uint8Array(w * h); this.g = new Float32Array(w * h); this.from = new Int32Array(w * h); this.st = new Int32Array(w * h); this.dn = new Int32Array(w * h);
    for (const r of rooms) for (let j = Math.ceil((r.z0 - z0) / C); j <= (r.z1 - z0) / C; j++) for (let i = Math.ceil((r.x0 - x0) / C); i <= (r.x1 - x0) / C; i++) if (r.ring.length === 4 || within(r.ring, x0 + i * C, z0 + j * C)) ok[j * w + i] = 1;
    // öppningarna mellan rummen (väggarna är tjocka): golvet mellan två rum på samma plan
    for (const r of rooms) for (const [X, Z, ux, uz, W, dp] of r.gates) for (let t = dp - 1; t <= .9; t += C / 2) for (let s = -W / 2 + .2; s <= W / 2 - .2; s += C / 2) { const k = this.at(X + ux * t - uz * s, Z + uz * t + ux * s); if (k >= 0) ok[k] = 1; }
    // hissarnas hall är inget eget rum i planen
    for (const q of halls(P, y)) for (let j = Math.ceil((q.z0 - .5 - z0) / C); j <= (q.z1 + .5 - z0) / C; j++) for (let i = Math.ceil((q.x0 - .5 - x0) / C); i <= (q.x1 + .5 - x0) / C; i++) if (i >= 0 && j >= 0 && i < w && j < h) ok[j * w + i] = 1;
    const S = P.ib.solids, cut = (ax: number, az: number, bx: number, bz: number, m: number): void => { const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - m - x0) / C)), i1 = Math.min(w - 1, Math.ceil((Math.max(ax, bx) + m - x0) / C)), j0 = Math.max(0, Math.floor((Math.min(az, bz) - m - z0) / C)), j1 = Math.min(h - 1, Math.ceil((Math.max(az, bz) + m - z0) / C)), dx = bx - ax, dz = bz - az, l = dx * dx + dz * dz || 1; for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = x0 + i * C - ax, z = z0 + j * C - az, t = Math.max(0, Math.min(1, (x * dx + z * dz) / l)); if ((x - dx * t) ** 2 + (z - dz * t) ** 2 < m * m) ok[j * w + i] = 0; } };
    for (let i = 0; i < S.length; i += 6) if (S[i + 4]! < y + 1.6 && S[i + 5]! > y + .2) cut(S[i]!, S[i + 1]!, S[i + 2]!, S[i + 3]!, R); const O = P.ib.circles; for (let i = 0; i < O.length; i += 5) if (O[i + 3]! < y + 1.6 && O[i + 4]! > y + .2) cut(O[i]!, O[i + 1]!, O[i]!, O[i + 1]!, O[i + 2]! + R - .08); for (const p of P.ib.people) if (Math.abs((p.y ?? 0) - y) < 1.4) cut(p.x, p.z, p.x, p.z, .52);
    for (let i = 0, q = P.ib.ramps; i < q.length; i += 11) { const X = [q[i]!, q[i + 3]!, q[i + 5]!, q[i + 8]!], Z = [q[i + 1]!, q[i + 4]!, q[i + 6]!, q[i + 9]!]; for (let z = Math.min(...Z) - .2; z <= Math.max(...Z) + .2; z += C) for (let x = Math.min(...X) - .3; x <= Math.max(...X) + .3; x += C) { const k = this.at(x, z); if (k >= 0) ok[k] = 0; } } // rulltrappor och broar
    // bara det som hänger ihop med ingången räknas
    const seen = new Uint8Array(w * h), q: number[] = [], A = rooms[0]!; for (let t = .8; t < A.d && !q.length; t += C) for (const s of [0, 1, -1, 2, -2]) { const k = this.at(A.at[0] + Math.sin(A.at[2]) * t + Math.cos(A.at[2]) * s, A.at[1] + Math.cos(A.at[2]) * t - Math.sin(A.at[2]) * s); if (k >= 0 && ok[k]) { q.push(k); seen[k] = 1; break; } }
    while (q.length) { const k = q.pop()!, i = k % w; this.cells.push(k); for (const n of [i > 0 ? k - 1 : -1, i < w - 1 ? k + 1 : -1, k - w, k + w]) if (n >= 0 && n < w * h && ok[n] && !seen[n]) { seen[n] = 1; q.push(n); } } ok.set(seen);
  }
  at(x: number, z: number): number { const i = Math.round((x - this.x0) / C), j = Math.round((z - this.z0) / C); return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1 : j * this.w + i; }
  pos(k: number): Pt { return [this.x0 + k % this.w * C, this.z0 + Math.floor(k / this.w) * C]; }
  free(x: number, z: number): boolean { const k = this.at(x, z); return k >= 0 && !!this.ok[k]; }
  /** Närmaste gångbara ruta. */
  near(x: number, z: number, r = 3): number { let b = -1, d = r * r; const n = Math.ceil(r / C), i = Math.round((x - this.x0) / C), j = Math.round((z - this.z0) / C); for (let v = -n; v <= n; v++) for (let u = -n; u <= n; u++) { const a = i + u, c = j + v; if (a < 0 || c < 0 || a >= this.w || c >= this.h || !this.ok[c * this.w + a]) continue; const e = (u * u + v * v) * C * C; if (e < d) { d = e; b = c * this.w + a; } } return b; }
  private clear(a: Pt, b: Pt): boolean { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(l / .2); for (let i = 1; i < n; i++) if (!this.free(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) return false; return true; }
  /** Kortaste vägen (A*), uträtad. */
  path(a: number, b: number): Pt[] | null {
    if (a < 0 || b < 0) return null; const { w, h, ok, g, from, st, dn } = this, run = ++this.run, bx = b % w, bz = Math.floor(b / w), H = (k: number): number => { const x = Math.abs(k % w - bx), z = Math.abs(Math.floor(k / w) - bz); return (Math.max(x, z) + .414 * Math.min(x, z)) * 1.35; }; const heap: [number, number][] = [[H(a), a]]; g[a] = 0; from[a] = -1; st[a] = run;
    const push = (f: number, k: number): void => { let i = heap.push([f, k]) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p]![0] <= heap[i]![0]) break; [heap[p], heap[i]] = [heap[i]!, heap[p]!]; i = p; } }, pop = (): number => { const t = heap[0]!, l = heap.pop()!; if (heap.length) { heap[0] = l; let i = 0; for (;;) { const c = i * 2 + 1; if (c >= heap.length) break; const m = c + 1 < heap.length && heap[c + 1]![0] < heap[c]![0] ? c + 1 : c; if (heap[m]![0] >= heap[i]![0]) break; [heap[m], heap[i]] = [heap[i]!, heap[m]!]; i = m; } } return t[1]; };
    while (heap.length) { const k = pop(); if (k === b) { const o: Pt[] = []; for (let q = b; q >= 0; q = from[q]!) o.push(this.pos(q)); o.reverse(); const r: Pt[] = [o[0]!]; let i = 0; while (i < o.length - 1) { let j = Math.min(o.length - 1, i + 60); while (j > i + 1 && !this.clear(o[i]!, o[j]!)) j--; r.push(o[j]!); i = j; } return r; } if (dn[k] === run) continue; dn[k] = run; const x = k % w, z = Math.floor(k / w); for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { if (!u && !v || x + u < 0 || x + u >= w || z + v < 0 || z + v >= h) continue; const n = k + u + v * w; if (!ok[n] || u && v && (!ok[k + u] || !ok[k + v * w])) continue; const e = g[k]! + (u && v ? 1.414 : 1); if (st[n] !== run || e < g[n]!) { st[n] = run; g[n] = e; from[n] = k; push(e + H(n), n); } } } return null;
  }
}
/** Alla plan i hotellet där det går att gå (rulltrapporna själva räknas bort). */
export function levelsOf(P: Plan): Level[] {
  if (!P.rooms?.length) return []; const by = new Map<number, Room[]>(); for (const r of P.rooms) { const y = Math.round(r.y * 100) / 100; by.set(y, [...by.get(y) ?? [], r]); }
  return [...by].map(([y, L]) => { const A = [...L, ...halls(P, y)]; return new Level(P, y, L, Math.min(...A.map(r => r.x0)) - 1, Math.min(...A.map(r => r.z0)) - 1, Math.max(...A.map(r => r.x1)) + 1, Math.max(...A.map(r => r.z1)) + 1); }).filter(f => f.cells.length > 60);
}
export interface Goal { x: number; z: number; /** åt vilket håll man vänder sig när man är framme (null = strunt samma) */ yaw: number | null; what: 'desk' | 'lift' | 'door' | 'bar' | 'spel' | 'stå' }
/** Ställen att gå till på entréplanet. */
export function goals(P: Plan, f: Level, r: () => number): Goal {
  const v = r(), y0 = f.y < .1; if (y0 && v < .16 && P.desk) { const d = P.desk, a = d.yaw, s = (r() - .5) * 4; return { x: d.x + Math.cos(a) * s, z: d.z - Math.sin(a) * s, yaw: a, what: 'desk' }; } if (y0 && v < .30) { const l = P.lifts[Math.floor(r() * P.lifts.length)]!; if (l) return { x: l.x + Math.sin(l.ry) * 1.2, z: l.z + Math.cos(l.ry) * 1.2, yaw: l.ry + Math.PI, what: 'lift' }; } if (y0 && v < .42) return { x: (r() - .5) * 3, z: 1.2, yaw: null, what: 'door' };
  if (v < .62) { const g = P.ib.items.filter(q => ['kort', 'roulette', 'slot', 'bar'].includes(q.key ?? '') && Math.abs(q.y - f.y) < .5); if (g.length) { const q = g[Math.floor(r() * g.length)]!; return { x: q.x, z: q.z, yaw: null, what: 'spel' }; } } const [x, z] = f.pos(f.cells[Math.floor(r() * f.cells.length)]!); return { x, z, yaw: null, what: 'stå' };
}
