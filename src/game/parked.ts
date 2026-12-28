/** Parkerade bilar: platserna kommer från kartan, bilarna finns bara i närheten. */
import type { Chunk } from '../world/world'; import type { Scatter } from '../world/scatter'; import type { Car, Garage } from './cars';
export const PAINT: [number, number, number][] = [[.70, .70, .68], [.70, .70, .68], [.010, .010, .012], [.012, .013, .016], [.30, .31, .32], [.42, .43, .44], [.075, .08, .088], [.075, .08, .088], [.028, .055, .13], [.20, .016, .018], [.05, .017, .015], [.16, .145, .115], [.022, .06, .052], [.33, .29, .22], [.42, .10, .02], [.015, .03, .075]];
const KIND = ['sedan', 'sedan', 'sedan', 'suv', 'suv', 'suv', 'suv', 'pickup', 'pickup', 'komp', 'komp', 'sedan', 'skap', 'muskel', 'suv', 'sport'], BIKES = ['mc', 'cruiser', 'moped', 'moped'];
export const pickKind = (v: number): string => KIND[v % KIND.length]!; export const paint = (v: number): [number, number, number] => PAINT[(v >> 4) % PAINT.length]!;
export class Parked {
  private spots = new Map<string, number[]>(); private live = new Map<string, Car>(); private taken = new Set<string>(); private t = 0;
  constructor(scat: Scatter, private g: Garage, readonly max: number, readonly r: number) { scat.onParked = (c: Chunk, d: number[]) => this.spots.set(c.key, d); }
  /** Räknas av när spelaren kör iväg med en bil: platsen blir tom. */
  take(c: Car): void { for (const [k, v] of this.live) if (v === c) { this.live.delete(k); this.taken.add(k); } if (!c.tag.startsWith('lån:')) c.tag = c.owned ? 'egen' : 'lånad'; }
  update(dt: number, x: number, z: number, all = false): void {
    if ((this.t -= dt) > 0 && !all) return; this.t = .25; const near: [number, string, number[], number][] = []; for (const [k, d] of this.spots) { const [cx, cz] = k.split('_').map(Number) as [number, number]; const dx = Math.max(0, Math.abs(cx * 500 + 250 - x) - 250), dz = Math.max(0, Math.abs(cz * 500 + 250 - z) - 250); if (Math.hypot(dx, dz) > this.r) continue; for (let i = 0; i < d.length; i += 5) { const e = Math.hypot(d[i]! - x, d[i + 2]! - z); if (e < this.r) near.push([e, `${d[i]!.toFixed(1)},${d[i + 2]!.toFixed(1)}`, d, i]); } }
    near.sort((a, b) => a[0] - b[0]); near.length = Math.min(near.length, this.max); const keep = new Set(near.map(n => n[1])); for (const [k, c] of this.live) { if (c.body && !c.tag) { const [px, pz] = k.split(',').map(Number) as [number, number]; if (Math.hypot(c.veh.pos.x - px, c.veh.pos.z - pz) > .8) c.tag = 'rubbad'; } const moved = c.tag === 'rubbad'; if (!keep.has(k) && !c.owner && !moved) { this.g.remove(c); this.live.delete(k); } else if (moved && Math.hypot(c.veh.pos.x - x, c.veh.pos.z - z) > this.r * 1.3) { this.g.remove(c); this.live.delete(k); } }
    let n = 0; for (const [d, k, l, i] of near) { if (this.live.has(k) || this.taken.has(k)) continue; void d; const v = l[i + 4]! ^ 0x2f5b, c = this.g.spawn((v >> 2) % 19 === 0 ? BIKES[v % 4]! : pickKind(v), l[i]!, l[i + 2]!, l[i + 3]!, { color: paint(v), dirt: .12 + (v >> 8 & 63) / 63 * .55 }); if (!c) break; c.tag = ''; this.live.set(k, c); if (++n >= (all ? 999 : 4)) break; }
  }
}
