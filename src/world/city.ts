/** Hotell och landmärken: laddas en gång, bygger yttre, håller ljus och rörelser igång. */
import type { Scene, Camera } from 'three/webgpu'; import { drawNames } from './hotelkit'; import type { HotelDef, LandmarkDef } from './hotelkit'; import { buildHotel, type Built } from './hotels'; import { LANDMARKS } from './landmarks'; import type { Probe } from '../gfx/probe'; import type { World } from './world'; import { uploadStyles } from '../gfx/facade';
export class City {
  hotels: Built[] = []; marks: Built[] = []; get all(): Built[] { return [...this.hotels, ...this.marks]; } defs: HotelDef[] = []; probe?: Probe | undefined; /** Allt dolt när man är djupt inne i ett hus. */ hidden = false;
  constructor(readonly scene: Scene, readonly world: World) { }
  async init(progress?: (f: number, t: string) => void): Promise<void> {
    const d = await (await fetch('/world/hotels.json')).json() as { hotels: HotelDef[]; landmarks: LandmarkDef[] }; this.defs = d.hotels; const mats = this.world.mat; let i = 0;
    for (const h of d.hotels) { const b = buildHotel(h, mats); this.hotels.push(b); this.scene.add(b.group); if (++i % 4 === 0) { progress?.(i / d.hotels.length, 'Bygger ' + h.name); await new Promise(r => setTimeout(r)); } }
    for (const l of d.landmarks) { const f = LANDMARKS[l.id]; if (!f) continue; const b = f(l, mats); this.marks.push(b); this.scene.add(b.group); } drawNames(); uploadStyles(); if (this.probe) for (const b of this.all) this.probe.add(b, b.group, m => m.parent === b.near || !!m.userData.move); this.world.addLamps(this.all.flatMap(b => b.lamps));
  }
  update(t: number, dt: number, cam: Camera): void { const c = cam.position; for (const b of [...this.hotels, ...this.marks]) { const d = Math.hypot(c.x - b.x, c.z - b.z) - b.r; b.near.visible = d < 520; b.group.visible = d < 9000 && !this.hidden; if (b.tick && d < 1600) b.tick(t, dt); } }
}
