/** Rutt till ett mål: räknas på gatunätet, följs upp längs vägen och räknas om när man kör fel. */
import type { Nav } from './nav'; import type { Hud } from '../ui/hud';
export interface Target { x: number; z: number; name: string; tag?: string }
export const dist = (m: number): string => m < 995 ? `${Math.max(10, Math.round(m / 10) * 10)} m` : `${(m / 1000).toFixed(m < 9950 ? 1 : 0).replace('.', ',')} km`;
export class Gps {
  target: Target | null = null; route: number[] = []; left = 0; private i = 0; private t = 0; private off = 0; private txt = ''; onArrive?: (t: Target) => void;
  constructor(readonly nav: Nav, readonly hud: Hud) { }
  set(t: Target | null, x = 0, z = 0): boolean { this.target = t; this.route = []; this.i = 0; this.off = 0; this.txt = ''; this.hud.gps(''); if (!t) return true; const r = this.nav.route(x, z, t.x, t.z); this.route = r ?? [x, z, t.x, t.z]; this.t = 0; return !!r; }
  update(dt: number, x: number, z: number): void {
    const T = this.target; if (!T) return; if ((this.t -= dt) > 0) return; this.t = .25; const R = this.route, n = R.length / 2; const D = Math.hypot(T.x - x, T.z - z); if (D < 14) { this.hud.say(`Framme: ${T.name}`, 3); this.set(null); this.onArrive?.(T); return; }
    let b = 1e9, bi = this.i, bt = 0; for (let k = Math.max(0, this.i - 3); k < Math.min(n - 1, this.i + 40); k++) { const ax = R[k * 2]!, az = R[k * 2 + 1]!, dx = R[k * 2 + 2]! - ax, dz = R[k * 2 + 3]! - az, L = dx * dx + dz * dz || 1e-6, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L)), d = Math.hypot(ax + dx * t - x, az + dz * t - z); if (d < b) { b = d; bi = k; bt = t; } } this.i = bi; if (b > 55 && D > 80) { this.off += .25; if (this.off > 2.5) { this.off = 0; const r = this.nav.route(x, z, T.x, T.z); if (r) { this.route = r; this.i = 0; } } } else this.off = 0;
    // resten av vägen och nästa sväng
    let s = 0, turn = 0, td = 0, tx = 0, tz = 0; let px = R[bi * 2]! + (R[bi * 2 + 2]! - R[bi * 2]!) * bt, pz = R[bi * 2 + 1]! + (R[bi * 2 + 3]! - R[bi * 2 + 1]!) * bt; for (let k = bi + 1; k < n; k++) { const qx = R[k * 2]!, qz = R[k * 2 + 1]!; s += Math.hypot(qx - px, qz - pz); if (!turn && k < n - 1 && s < 1500) { const A = this.dirAt(k, -14), B = this.dirAt(k, 14), a = Math.atan2(A[0] * B[1] - A[1] * B[0], A[0] * B[0] + A[1] * B[1]); if (Math.abs(a) > .6) { turn = a; td = s; const q = this.ahead(k, 26); tx = q[0]; tz = q[1]; } } px = qx; pz = qz; } this.left = s;
    let h: string; if (turn && td < 900) { const e = this.nav.nearest(tx, tz, 25, q => !!this.nav.name(q)), nm = e ? this.nav.name(e.e) : ''; h = `<i>${Math.abs(turn) > 2.6 ? '↶' : turn > 0 ? '↱' : '↰'}</i> ${dist(td)}${nm ? ' ' + nm : ''}<small>${dist(s)} till ${T.name}</small>`; } else h = `<i>↑</i> ${dist(s)}<small>${T.name}</small>`; if (h !== this.txt) this.hud.gps(this.txt = h); const w = this.ahead(bi, 60, bt); this.wp = [w[0], w[1]];
  }
  wp: [number, number] = [0, 0];
  private ahead(k: number, d: number, t = 0): [number, number] { const R = this.route, n = R.length / 2; let x = R[k * 2]!, z = R[k * 2 + 1]!; if (t && k < n - 1) { x += (R[k * 2 + 2]! - x) * t; z += (R[k * 2 + 3]! - z) * t; } for (let j = k + 1; j < n; j++) { const L = Math.hypot(R[j * 2]! - x, R[j * 2 + 1]! - z); if (L >= d) return [x + (R[j * 2]! - x) * d / L, z + (R[j * 2 + 1]! - z) * d / L]; d -= L; x = R[j * 2]!; z = R[j * 2 + 1]!; } return [x, z]; }
  /** Riktningen över en sträcka före (d < 0) eller efter punkt k. */
  private dirAt(k: number, d: number): [number, number] { const R = this.route, n = R.length / 2, st = Math.sign(d); let x = R[k * 2]!, z = R[k * 2 + 1]!, l = Math.abs(d); const x0 = x, z0 = z; for (let j = k + st; j >= 0 && j < n && l > 0; j += st) { const L = Math.hypot(R[j * 2]! - x, R[j * 2 + 1]! - z); if (L >= l) { x += (R[j * 2]! - x) * l / L; z += (R[j * 2 + 1]! - z) * l / L; break; } l -= L; x = R[j * 2]!; z = R[j * 2 + 1]!; } const dx = (x - x0) * st, dz = (z - z0) * st, q = Math.hypot(dx, dz) || 1; return [dx / q, dz / q]; }
}
