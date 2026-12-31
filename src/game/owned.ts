/** Coles egna bilar: var de står, garaget, hämtning, lackering och reparation. */
import type { Game } from './game'; import type { Car } from './cars'; import type { OwnCar } from './store'; import type { Veh } from '../gfx/vehicles'; import type { HotelDef } from '../world/hotelkit'; import type { ShopPlan } from '../world/shops'; import type { Space } from '../world/space';
/** Så många fordon kan man äga. */ export const MAXCARS = 20;
export const CARNAME: Record<string, string> = { sedan: 'Sedan', suv: 'SUV', komp: 'Compact EV', pickup: 'Pickup', skap: 'Van', muskel: 'Muscle car', sport: 'Sports car', mc: 'Motorcycle', cruiser: 'Cruiser', moped: 'Moped', bat: 'Motorboat', vskoter: 'Jet ski', plan: 'Airplane', heli: 'Helicopter', kil: 'Vantor Saetta', fiamma: 'Corsari Fiamma', hyper: 'Aurelle Sovrane 16', gt: 'Whitmore Regent GT', monark: 'Halden Baronet', koloss: 'Vantor Colosso' };
export class OwnCars {
  live = new Map<OwnCar, Car>(); private show: Veh[] = []; constructor(readonly g: Game) { }
  get list(): OwnCar[] { return this.g.store.d.cars; } get home(): OwnCar[] { return this.list.filter(c => c.home); }
  /** Bilarna i ett visst garage, och hur många som får plats. */
  inn(h: HotelDef): OwnCar[] { return this.home.filter(c => h.kind === 'garage' ? !c.at : c.at === h.id); } cap(h: HotelDef): number { if (h.kind === 'garage') return 5; const b = this.g.city.homes.find(q => q.id === h.id); return b ? b.ports.length : 0; } full(h: HotelDef | undefined): boolean { return !h || this.inn(h).length >= this.cap(h); }
  of(c: Car | null): OwnCar | null { if (c) for (const [o, x] of this.live) if (x === c) return o; return null; }
  /** Nära garageporten: där bilar ställs in och kommer ut. */
  /** Voss Garage ligger i Las Vegas. I andra städer finns inget. */ get garage(): HotelDef | undefined { return this.g.city.shops.find(s => s.kind === 'garage'); }
  put(o: OwnCar, x: number, z: number, yaw: number, y?: number): Car | null { const c = this.g.garage.spawn(o.type, x, z, yaw, { color: o.color, ...(o.color2 ? { color2: o.color2 } : {}), dirt: o.dirt ?? .1, plate: o.plate }, y); if (!c) return null; c.owned = true; c.tag = 'egen'; c.fuel = o.fuel; c.health = o.health ?? 1; c.wreck = c.health <= 0; o.home = false; delete o.at; this.live.set(o, c); return c; }
  /** Sätter ut alla egna bilar som står ute (nytt eller laddat spel). */
  sync(): void { for (const c of this.live.values()) this.g.garage.remove(c); this.live.clear(); for (const o of this.list) if (!o.home && !o.wait && o.x !== undefined && !this.live.has(o)) this.put(o, o.x, o.z!, o.yaw ?? 0, o.y); }
  /** Bilar som just kommit till stan har ingen plats än: de ställs vid trottoaren nära Cole. */
  place(): void { const p = this.g.player.pos; for (const o of this.list) if (!o.home && !o.wait && o.x === undefined) { const q = this.g.missions.curb(p.x, p.z, 4); o.x = q.x; o.z = q.z; o.yaw = q.yaw; delete o.y; this.put(o, q.x, q.z, q.yaw); } }
  /** Ställer fram egna bilar som inte kunde visas förut, till exempel för att modellen inte hunnit laddas. */
  late(): void { for (const o of this.list) if (!o.home && !o.wait && o.x !== undefined && !this.live.has(o)) this.put(o, o.x, o.z!, o.yaw ?? 0, o.y); this.g.inside.refill(); }
  /** Skriver in lägen före sparning. */
  snap(): void { for (const [o, c] of this.live) { const p = c.veh.pos; o.x = +p.x.toFixed(2); if (c.meta.kind in { bat: 1, vsk: 1, plan: 1, heli: 1 }) o.y = +(p.y + .02).toFixed(2); o.z = +p.z.toFixed(2); o.yaw = +c.yaw.toFixed(3); o.fuel = +c.fuel.toFixed(3); o.health = +c.health.toFixed(3); o.dirt = +c.veh.dirt.toFixed(2); o.color = c.veh.color; o.color2 = c.veh.color2; } }
  /** Något man köpt på plats (båt, plan, helikopter) blir ens eget där det står. */
  adopt(c: Car): void { const v = c.veh, o: OwnCar = { type: v.kind, name: CARNAME[v.kind] ?? c.meta.label, color: [...v.color] as OwnCar['color'], ...(v.color2 ? { color2: [...v.color2] as OwnCar['color'] } : {}), plate: v.plate ?? 0, fuel: c.fuel, health: c.health, dirt: v.dirt }; c.owned = true; c.tag = 'egen'; this.live.set(o, c); this.add(o); this.snap(); }
  add(o: OwnCar): void { this.list.push(o); this.g.store.onChange?.(); }
  /** Ställer in bilen man sitter i. */
  park(o: OwnCar, h?: HotelDef): void { const c = this.live.get(o); if (!c) return; this.snap(); this.live.delete(o); this.g.garage.remove(c); o.home = true; if (h && h.kind !== 'garage') o.at = h.id; else delete o.at; }
  /** En tom plats vid gatan nära en dörr, med nosen längs vägen. */
  curb(h: { door: [number, number, number, number, number] }): { x: number; z: number; yaw: number } { const [x, z, nx, nz] = h.door, g = this.g; let b = { x: x + nx * 7 - nz * 7, z: z + nz * 7 + nx * 7, yaw: Math.atan2(nz, -nx) }, m = 1e9; for (const d of [6.5, 9, 12, 16]) for (const s of [0, 6, -6, 10, -10, 14, -14]) for (const yaw of [Math.atan2(nz, -nx), Math.atan2(nx, nz)]) { const px = x + nx * d - nz * s, pz = z + nz * d + nx * s; if (!g.free(px, pz, yaw)) continue; const c = d + Math.abs(s) * .5 + (Math.abs(s) < 5 && d < 9 ? 6 : 0) + (Math.abs(g.col.ground(px, pz, h_y(g, px, pz), .5).y - g.col.ground(x + nx * 3, z + nz * 3, h_y(g, x + nx * 3, z + nz * 3), .5).y) > .5 ? 12 : 0); if (c < m) { m = c; b = { x: px, z: pz, yaw }; } } return b; }
  /** Bilarna som visas i en butik eller hemma i garaget. */
  fill(s: Space): void { this.clear(); const P = s.plan as ShopPlan, V = this.g.vehs; for (const c of P.cars ?? []) { const v = V.add(c.kind, { color: c.color.slice() as Veh['color'], ...(c.color2 ? { color2: c.color2 } : {}), dirt: c.dirt, lights: 0, place: 1 }); if (v) { v.pos.copy(s.world(c.x, c.i < 0 ? .95 : 0, c.z)); v.q.setFromAxisAngle(UP, c.yaw + s.yaw); this.show.push(v); } } if (P.slots) this.inn(s.h).slice(0, P.slots.length).forEach((o, i) => { const q = P.slots![i]!, v = V.add(o.type, { color: o.color, ...(o.color2 ? { color2: o.color2 } : {}), dirt: o.dirt ?? .1, plate: o.plate, lights: 0 }); if (v) { v.pos.copy(s.world(q.x, 0, q.z)); v.q.setFromAxisAngle(UP, q.yaw + s.yaw); this.show.push(v); } }); }
  shown(i: number): Veh | undefined { return this.show[i]; }
  clear(): void { for (const v of this.show) this.g.vehs.remove(v); this.show = []; }
}
import { Vector3 } from 'three/webgpu'; const UP = new Vector3(0, 1, 0), h_y = (g: Game, x: number, z: number): number => g.eng.world.height(x, z) + 2.5;
