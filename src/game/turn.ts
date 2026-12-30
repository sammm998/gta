/** Vända i trånga gator: räknar ut korta bågar framåt och bakåt som inte slår i något, och kör dem. Som en riktig trepunktsvändning. */
import { Vector3 } from 'three/webgpu'; import type { Game } from './game'; import type { Car } from './cars';
/** En båge: riktning (1 fram, -1 bak), ratt -1..1 och längd i meter. */
export interface Arc { dir: 1 | -1; k: number; len: number }
interface Node { x: number; z: number; a: number; dir: 0 | 1 | -1; cost: number; err: number; up: Node | null; arc: Arc | null }
const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a)), Q = new Vector3(), LOCK = .58, STEP = .9;
/** Fri från hinder om bilen står med bakaxeln i (x, z) och riktningen a? */
export type Free = (x: number, z: number, a: number) => boolean;
/** Bågarna som vrider bilen mot (gx, gz). null = ingen lösning. Bakaxelns plats in, wb = hjulbas, shut = håll där det nyss tog stopp. */
export function arcs(x: number, z: number, a: number, wb: number, gx: number, gz: number, free: Free, shut: 0 | 1 | -1 = 0): Arc[] | null {
  const err = (n: { x: number; z: number; a: number }): number => Math.abs(wrap(Math.atan2(gx - n.x, gz - n.z) - n.a)); let L: Node[] = [{ x, z, a, dir: 0, cost: 0, err: 0, up: null, arc: null }], best: Node | null = null, near: Node | null = null; L[0]!.err = err(L[0]!); const e0 = L[0]!.err;
  for (let depth = 0; depth < 6 && L.length; depth++) {
    const next: Node[] = []; for (const n of L) for (const dir of [1, -1] as const) { if (dir === n.dir || !depth && dir === shut) continue; for (const k of dir > 0 ? [-1, 0, 1, -.5, .5] : [-1, 0, 1]) { let p = { x: n.x, z: n.z, a: n.a }; const w = Math.tan(k * LOCK) / wb, max = dir > 0 ? 15 : 8; for (let s = STEP; s <= max; s += STEP) {
      const m = p.a + dir * w * STEP / 2; p = { x: p.x + Math.sin(m) * dir * STEP, z: p.z + Math.cos(m) * dir * STEP, a: p.a + dir * w * STEP }; if (!free(p.x, p.z, p.a)) break; if (s < 1.7) continue; const q: Node = { ...p, dir, cost: n.cost + s + (dir < 0 ? 1.5 : 0) + 3, err: 0, up: n, arc: { dir, k, len: s } }; q.err = err(q);
      if (q.err < .4 && (dir < 0 || s > 2.5) && q.cost < (best?.cost ?? 1e9)) { let ok = true; for (let d = 1.5; d <= 6 && ok; d += 1.5) ok = free(q.x + Math.sin(q.a) * d, q.z + Math.cos(q.a) * d, q.a); if (ok) best = q; } if (!near || q.err * 6 + q.cost * .12 < near.err * 6 + near.cost * .12) near = q; next.push(q); } } }
    if (best) break; next.sort((p, q) => p.err * 7 + p.cost * .25 - q.err * 7 - q.cost * .25); /* olika lägen, inte åtta nästan likadana */ L = []; for (const q of next) { if (L.length >= 8) break; if (L.every(o => o.dir !== q.dir || Math.hypot(o.x - q.x, o.z - q.z) > 1.2 || Math.abs(wrap(o.a - q.a)) > .3)) L.push(q); } }
  const e = best ?? (near && near.err < e0 - .35 ? near : null); if (!e) return null; const R: Arc[] = []; for (let n: Node | null = e; n?.arc; n = n.up) R.unshift(n.arc); return R;
}
export class Turn {
  private list: Arc[] = []; private s = 0; private still = 0; private wait = 0; private gx = 0; private gz = 0; /** antal vändningar i rad */ tries = 0; /** hur bråttom det är (1 = lugnt) */ rush = 1; private readonly ra: number; private readonly wb: number;
  constructor(readonly g: Game, readonly car: Car) { const m = car.meta; this.ra = m.axles ? m.axles[m.axles.length - 1]! : m.axr; this.wb = m.axf - this.ra; }
  get on(): boolean { return this.list.length > 0; } stop(): void { this.list = []; }
  /** Börjar vända mot (gx, gz). Ger false om det inte går eller nyss prövades. */
  start(gx: number, gz: number, shut: 0 | 1 | -1 = 0): boolean {
    if (this.wait > 0) return false; this.wait = 1.2; this.gx = gx; this.gz = gz; const g = this.g, c = this.car, m = c.meta, y = c.veh.pos.y, hw = m.W / 2, r = hw + .16, c0 = m.rear + hw, c1 = m.front - hw, P = [c0, (c0 + c1) / 2, c1].map(v => v - this.ra), o = c.world(0, 0, this.ra, Q), near: { x: number; z: number; r: number }[] = [], t = { x: 0, z: 0 };
    g.traffic.around(c.veh.pos.x, c.veh.pos.z, 16, q => { if (q.ref === c || Math.abs(q.y - y) > 2.5) return; const n = q.h > .5 ? Math.ceil(q.h / 1.2) : 0; for (let i = -n; i <= n; i++) { const f = n ? i / n * q.h : 0; near.push({ x: q.x + q.sx * f, z: q.z + q.sz * f, r: q.r + r }); } });
    const sx = o.x, sz = o.z, free: Free = (x, z, a) => { for (const p of P) { const X = x + Math.sin(a) * p, Z = z + Math.cos(a) * p; t.x = X; t.z = Z; if (g.col.push(t, y, r, 1.3) && Math.hypot(t.x - X, t.z - Z) > .03) { /* står bilen redan tätt intill får den dra sig undan */ if (Math.hypot(x - sx, z - sz) > 1.6 || Math.hypot(t.x - X, t.z - Z) > .3) return false; } for (const q of near) if ((X - q.x) ** 2 + (Z - q.z) ** 2 < q.r * q.r && Math.hypot(x - sx, z - sz) > 1.6) return false; if (p === P[1]) continue; const G = g.col.ground(X, Z, y + .8, .5); if (Math.abs(G.y - y) > .9 || G.w > G.y + .25) return false; } return true; };
    const L = arcs(o.x, o.z, c.yaw, this.wb, gx, gz, free, shut); if (!L) return false; this.list = L; this.s = 0; this.still = 0; this.tries++; return true;
  }
  /** Kör vändningen. Ger false när den är klar eller avbruten. */
  update(dt: number): boolean {
    this.wait -= dt; const A = this.list[0], c = this.car; if (!A) return false; const v = c.speed * A.dir, left = A.len - this.s, I = c.in; this.s += Math.max(0, v) * dt; I.steer = A.k; I.hand = false; I.throttle = 0; I.brake = 0;
    if (left <= .15) { this.list.shift(); this.s = 0; this.still = 0; I.brake = this.list.length ? 1 : 0; return this.on; }
    if (v < -.4) { I.brake = 1; return true; } if (Math.abs(v) < .7 && Math.abs(c.steer - A.k * LOCK) > .2) { I.brake = .7; return true; } // ställ hjulen först
    const want = Math.min((A.dir > 0 ? 3.6 : 2.8) * this.rush, Math.sqrt(5 * left * this.rush) + .3); if (v < want) I.throttle = A.dir * Math.min(this.rush > 1 ? 1 : .75, .25 + (want - v) * .4); else if (v > want + .5) I.brake = Math.min(.8, (v - want) * .4);
    if (v < .25) { if ((this.still += dt) > .9) { /* tog i något: räkna om härifrån, åt andra hållet först */ this.list = []; this.wait = 0; return this.tries < 9 && this.start(this.gx, this.gz, A.dir); } } else this.still = Math.max(0, this.still - dt); return true;
  }
}
