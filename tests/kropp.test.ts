/** Överkroppen får aldrig försvinna. Ett ogiltigt tal (NaN) i ryggens vinklar gör att allt ovanför höften inte ritas. */
import { readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { describe, expect, it } from 'vitest';
import { parsePacked } from '../src/world/format'; import { Rig, scratch } from '../src/anim/rig'; import { mend, newPose, whole } from '../src/anim/pose'; import { Player } from '../src/game/player'; import { HEAL } from '../src/gfx/heal';
/* eslint-disable @typescript-eslint/no-explicit-any */
const b = gunzipSync(readFileSync('public/models/human/cole.bin')), k = parsePacked(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer), h = k.meta as unknown as { bones: string[]; parent: number[] }, rig = new Rig(h.bones, h.parent, k.a.B as Float32Array, k.a.T as Float32Array);
const D = new Float32Array(64 * 12), S = scratch();
async function cole(): Promise<{ p: Player; inp: any; keys: Set<string>; hit: Set<string>; water: { on: boolean } }> {
  const water = { on: false }, figs: any = { ensure: async () => { /* finns */ }, add: () => ({ kind: 'cole', rig, row: 0, x: 0, y: 0, z: 0, yaw: 0, pose: newPose(rig), show: true, seen: true, look: {} }), remove: () => { /* inget */ }, bone: (_f: any, _n: string, o: any) => o };
  const col: any = { push: () => { /* fri väg */ }, ray: () => 1, ground: () => ({ y: water.on ? -3 : 0, w: water.on ? 0 : -1e9, m: 0, nx: 0, ny: 1, nz: 0, on: 1 }) };
  const keys = new Set<string>(), hit = new Set<string>(), inp: any = { mx: 0, my: 0, usingPad: false, locked: true, held: (q: string) => keys.has(q), pressed: (q: string) => hit.has(q) };
  const p = new Player(figs, col, { cars: new Set() } as any); await p.init(); return { p, inp, keys, hit, water };
}
/** Hur högt huvudet är över bäckenet. NaN om något är trasigt. */
const tall = (p: Player): number => { const e = p.fig.pose; rig.solve(e.E, e.hip, 0, 0, 0, 0, D, 0, S); let s = 0; for (let i = 0; i < rig.n * 12; i++) s += D[i]!; return s - s + S.T[rig.idx.head! * 3 + 1]! - S.T[rig.idx.pelvis! * 3 + 1]!; };
describe('hela kroppen syns alltid', () => {
  it('en bildruta med tiden 0 mitt i ett steg (så blir det efter en resa med W nere)', async () => {
    const { p, inp } = await cole(); inp.my = 1; for (let i = 0; i < 30; i++) p.update(1 / 60, inp, 0, 0); const v = p.speed; expect(v).toBeGreaterThan(1.5); p.update(0, inp, 0, 0); expect(tall(p)).toBeGreaterThan(.4); expect(p.speed, 'farten ska inte hacka').toBe(v); for (let i = 0; i < 30; i++) p.update(1 / 60, inp, 0, 0); expect(tall(p)).toBeGreaterThan(.4);
  });
  it('slumpade tangenter och tider i 40 000 bildrutor', async () => {
    let s = 12345; const R = (): number => (s = (s * 16807) % 2147483647) / 2147483647; const { p, inp, keys, hit, water } = await cole(), told: string[] = [], tell = HEAL.tell; HEAL.tell = m => { told.push(m); }; const modes = new Set<string>(); let low = 9, up = 0;
    for (let i = 0; i < 40000; i++) {
      if (i % 40 === 0) { inp.usingPad = R() < .3; const m = inp.usingPad ? R() : 1; inp.mx = Math.round(R() * 2 - 1) * m; inp.my = Math.round(R() * 2 - 1) * m; keys.clear(); for (const q of ['sprint', 'slow']) if (R() < .3) keys.add(q); water.on = R() < .15; p.handsUp = R() < .1; if (R() < .02) p.fall(.8); if (R() < .05) p.jet = R() < .5 ? 1 : -1; p.health = 1; }
      hit.clear(); for (const q of ['jump', 'attack', 'crouch']) if (R() < .02) hit.add(q); const u = R(), dt = u < .15 ? 0 : u < .2 ? 1e-7 : u < .3 ? .1 : 1 / 60 * (.3 + R()); p.update(dt, inp, R() * 6 - 3, R() - .5); p.place(); modes.add(p.mode); const t = tall(p); expect(Number.isFinite(t), `ruta ${i}, ${p.mode}, tid ${dt}`).toBe(true); /* halv sekund till fots: då har Cole hunnit resa sig efter ett fall eller en simtur */ up = p.mode === 'foot' && !p.crouch ? up + dt : 0; if (up > .5) low = Math.min(low, t); if (Math.abs(p.pos.y) > 200) p.pos.y = 0;
    }
    HEAL.tell = tell; expect(told, 'skyddet behövde rycka in').toEqual([]); for (const m of ['foot', 'air', 'swim', 'jet', 'down']) expect(modes.has(m), m).toBe(true); expect(low, 'upprätt till fots').toBeGreaterThan(.4);
  });
  it('skyddet lagar en trasig ställning i stället för att rita en halv människa', async () => {
    const e = newPose(rig); expect(whole(e)).toBe(true); expect(mend(e)).toBe(false); e.E[rig.idx.spine_01! * 3 + 1] = NaN; e.E[7] = Infinity; e.hip[1] = NaN; expect(whole(e)).toBe(false); expect(mend(e)).toBe(true); expect(whole(e)).toBe(true); expect(e.hip[1]).toBe(0);
    const { p, inp } = await cole(), told: string[] = [], tell = HEAL.tell; HEAL.tell = m => { told.push(m); }; inp.my = 1; p.update(1 / 60, inp, 0, 0); (p as any).turn = NaN; for (let i = 0; i < 5; i++) p.update(1 / 60, inp, 0, 0); HEAL.tell = tell; expect(tall(p)).toBeGreaterThan(.4); expect((p as any).turn).not.toBeNaN(); expect(told.length, 'felet rapporteras en gång').toBe(1);
  });
});
