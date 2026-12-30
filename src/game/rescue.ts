/** Utryckningsfordon: polisbilar, ambulanser och brandbilar. Vilka som kör med blåljus, och var de står parkerade. */
import type { Game } from './game'; import type { Car } from './cars'; import type { Veh } from '../gfx/vehicles'; import { HOSPITALS, STATIONS } from './police'; import { FIRE } from './depots'; import { PAINTED } from './blue';
interface Bay { key: string; kind: string; x: number; z: number; yaw: number; car: Car | null; gone: number }
export class Rescue {
  /** Alla som har sirenen på just nu, närmast först. */ readonly live: { car: Car; d: number }[] = []; private bays: Bay[] = []; private t = 0; private lt = 0;
  constructor(readonly g: Game) {
    FIRE.forEach((l, i) => l.forEach(([x, z, yaw], k) => this.bays.push({ key: `${i}:${k}`, kind: k ? 'ambulans' : 'brandbil', x, z, yaw, car: null, gone: 0 })));
    g.parked.special = (x, z, v) => { const s = v >> 5 & 63; for (const q of STATIONS) if (Math.hypot(q.x - x, q.z - z) < 170 && s < 34) return ['polis', { dirt: .06 + (s & 7) * .02 }]; for (const q of HOSPITALS) if (Math.hypot(q.x - x, q.z - z) < 150 && s < 9 && g.vehs.has('ambulans')) return ['ambulans', { ...PAINTED.ambulans, dirt: .06 }]; return null; };
  }
  /** Hämtas när spelet har kommit igång, så att starten inte blir längre. */
  async load(): Promise<void> { for (const k of ['ambulans', 'brandbil']) { await this.g.vehs.ensure(k); await this.g.wait(.5); } }
  update(dt: number): void {
    const g = this.g; if ((this.lt -= dt) <= 0) { this.lt = .1; const L = this.live; L.length = 0; for (const u of g.police.units) if (u.car.siren) L.push({ car: u.car, d: u.d }); for (const D of g.traffic.list) if (D.car.siren) L.push({ car: D.car, d: D.d }); L.sort((a, b) => a.d - b.d); }
    if ((this.t -= dt) > 0) return; this.t = .5; const p = g.player.pos, R = 230;
    for (const b of this.bays) {
      const d = Math.hypot(b.x - p.x, b.z - p.z), c = b.car; if (c) { if (c.owner === 'player' || c.owned || !g.garage.cars.has(c) || Math.hypot(c.veh.pos.x - b.x, c.veh.pos.z - b.z) > 6) { b.car = null; b.gone = 600; } else if (d > R * 1.3) { g.garage.remove(c); b.car = null; } continue; }
      if (b.gone > 0) { b.gone -= .5; continue; } if (d > R || !g.vehs.has(b.kind)) continue; const k = `${Math.floor(b.x / 500)}_${Math.floor(b.z / 500)}`; if (!g.col.cells.has(k)) continue; const y = g.col.ground(b.x, b.z, 1e4, 0).y; if (y < -1e3) continue;
      const s = Math.sin(b.yaw), q = Math.cos(b.yaw); if (g.garage.cars.size && [...g.garage.cars].some(o => Math.abs(o.veh.pos.x - b.x) < 9 && Math.abs(o.veh.pos.z - b.z) < 9 && Math.abs((o.veh.pos.x - b.x) * q - (o.veh.pos.z - b.z) * s) < 2.6)) continue;
      const w = g.garage.spawn(b.kind, b.x, b.z, b.yaw, { ...PAINTED[b.kind], dirt: .06 }, y); if (!w) break; w.tag = 'station'; b.car = w; }
  }
}
