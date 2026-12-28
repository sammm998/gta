/** En annan spelares bil: följer det som kommer över nätet i stället för egen fysik, men går att krocka med och sitta i. */
import { Quaternion, Vector3 } from 'three/webgpu'; import { Car } from './cars'; import type { Physics } from '../physics/physics'; import { RAPIER } from '../physics/physics'; import type { Veh } from '../gfx/vehicles';
export class Ghost extends Car {
  /** spelarens nummer */ mate = 0; /** Ägarens egen bil: låst för andra. */ mine = false; seats = 4;
  constructor(veh: Veh) { super(veh); this.guided = true; this.tag = 'online'; this.fuel = .8; }
  override wake(ph: Physics): void { if (this.body) return; super.wake(ph); this.body!.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true); }
  override step(): void { /* läget kommer från nätet */ } override after(): void { this.impact = 0; } override show(): void { /* se move */ } override lamps(): void { /* se move */ }
  move(p: Vector3, q: Quaternion, v: Vector3, dt: number): void { const w = this.veh; w.pos.copy(p); w.q.copy(q); this.vel.copy(v); const f = T.set(0, 0, 1).applyQuaternion(q); this.speed = v.dot(f); for (let i = 0; i < w.spin.length; i++) if (!this.meta.parts || this.meta.parts[i]![5] <= 1) w.spin[i] = (w.spin[i]! + this.speed / this.meta.tyre * dt) % 6283.18; if (this.body) { this.body.setNextKinematicTranslation(p); this.body.setNextKinematicRotation(q); } const s = Math.abs(this.speed); this.rpm = this.engine ? 900 + (s % 13) / 13 * 3600 : 0; this.gear = Math.min(6, 1 + Math.floor(s / 13)); }
}
const T = new Vector3();
/** Var en person sitter: 0 = föraren, 1 = bredvid, 2 och 3 = baksätet, därefter rad för rad. Lokala mått. */
export function seatOf(m: Car['meta'], n: number): [number, number, number] { const [x, y, z] = m.eye; if (!n) return [x, y, z]; if (m.kind === 'mc' || m.kind === 'vsk') return [x, y + .05, z - .42]; const ax = Math.abs(x) > .12 ? x : .38; if (n === 1) return [-ax, y, z]; const r = Math.floor(n / 2), b = Math.max(m.rear + .75, z - r * .86); return [(n % 2 ? -1 : 1) * ax, y, b]; }
