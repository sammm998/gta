/** Det som uppdragen i alla städer delar: vakter att slåss mot, tak att landa på, bilar att följa och jaga, helikopter genom ringar. */
import type { Game } from './game'; import type { Run } from './missions'; import type { Veh } from '../gfx/vehicles'; import type { Heli } from './craft'; import type { Car } from './cars'; import { dist as far0 } from './gps'; import { Wheelman } from './wheelman';
type V3 = [number, number, number]; type P2 = [number, number]; type Talk = [string, string][];
export function kit(g: Game) {
  const P = g.player, dist = (x: number, z: number) => Math.hypot(P.pos.x - x, P.pos.z - z), h = (x: number, z: number) => g.eng.world.height(x, z);
  /** Vattnets yta, eller marken där det inte finns vatten. */
  const water = (x: number, z: number) => { const w = g.col.ground(x, z, h(x, z) + 1.2, .2).w; return w > -1e8 ? w : h(x, z); };
  /** Letar upp en säker plats en bit in på taket nära en punkt. null = huset är inte inläst än. */
  const roof = (x: number, z: number): { x: number; y: number; z: number } | null => { const at = (a: number, b: number) => g.col.ground(a, b, 1e4, .1).y; let b: { x: number; y: number; z: number } | null = null, s = 0; for (let i = -7; i <= 7; i++) for (let j = -7; j <= 7; j++) { const a = x + i * 2, c = z + j * 2, y = at(a, c); if (y < h(a, c) + 15) continue; let n = 0; for (const r of [1.5, 3, 5]) for (let k = 0; k < 8; k++) if (Math.abs(at(a + Math.sin(k * .785) * r, c + Math.cos(k * .785) * r) - y) < .4) n += r === 5 ? 1 : 2; n -= (Math.abs(i) + Math.abs(j)) * .15; if (n > s) { s = n; b = { x: a, y, z: c }; } } return b; };
  /** Två vakter framför Cole. */
  const guards = async (m: Run, x: number, z: number, lines: Talk, n = 2, text = 'Take down the guards'): Promise<void> => { const K: string[] = []; for (let i = 0; i < n; i++) { const k = 'vakt' + i; m.actor(k, i % 2 ? 'v2' : 'v1', x + i * 1.1, z + i * .7, Math.atan2(P.pos.x - x, P.pos.z - z)); K.push(k); } if (lines.length) await m.talk(K[0]!, lines); m.quiet(); m.enemy(...K); m.goal(text, 'Left mouse button to hit'); await m.until(() => m.beaten(...K)); m.quiet(false); };
  /** Sitter Cole inte i något ska han skaffa en bil. En lånebil står i närheten. */
  const ride = async (m: Run, not?: Car): Promise<void> => { if (P.mode === 'car' && P.car !== not) return; m.goal('Get a car', 'Take your own, the parked one or someone else\'s'); await m.until(() => P.mode === 'car' && P.car !== not); };
  /** Följ efter en bil på lagom avstånd, tills den är framme. */
  const follow = async (m: Run, key: string, pts: P2[], v: number, o: { text: string; lost: string; seen: string; far?: number; lines?: Talk }): Promise<void> => {
    const L = m.cars.get(key)!, w = m.drive(key, Wheelman.route(g, [[L.veh.pos.x, L.veh.pos.z], ...pts], 2.6), v, 'v1'), F = o.far ?? 230; m.keep(L, 'The car broke down, and they called for help.'); let far = 0, near = 0;
    m.ticks.push(dt => { const d = L.veh.pos.distanceTo(P.pos); far = d > F ? far + dt : 0; near = d < 15 && P.speed + Math.abs(P.car?.speed ?? 0) > 1 ? near + dt : Math.max(0, near - dt * .5); const red = d > F * .74 || d < 24; m.sub = `${far0(d)}${d > F * .74 ? ', too far' : d < 24 ? ', too close' : ''}`; m.points = [{ x: L.veh.pos.x, z: L.veh.pos.z, color: red ? '#ff6a4d' : '#ffb14a' }]; });
    m.guard(() => far < 7, o.lost); m.guard(() => near < 5, o.seen); m.goal(o.text); if (o.lines) void m.lines(o.lines, true).catch(() => {}); await m.until(() => w.done); m.free();
  };
  /** Jaga en bil: ramma den tills den ger upp, eller häng med ända fram. */
  const chase = async (m: Run, key: string, pts: P2[], v: number, o: { text: string; lost: string; lines?: Talk }): Promise<void> => {
    const L = m.cars.get(key)!, w = m.drive(key, Wheelman.route(g, [[L.veh.pos.x, L.veh.pos.z], ...pts], 2.6), v, 'v1'); w.tough = true; w.stops = true; w.wait = 90; let far = 0; m.quiet();
    m.ticks.push(dt => { const d = L.veh.pos.distanceTo(P.pos); far = d > 340 ? far + dt : 0; m.sub = `${far0(d)} · their car ${Math.max(0, Math.round((L.health - .5) * 200))}%`; m.points = [{ x: L.veh.pos.x, z: L.veh.pos.z, color: '#ff6a4d' }]; });
    m.guard(() => far < 9, o.lost); m.goal(o.text); if (o.lines) void m.lines(o.lines, true).catch(() => {}); await m.until(() => w.done || L.health < .5); m.free(); w.hold = true;
    m.goal('Stop next to their car'); await m.until(() => L.veh.pos.distanceTo(P.pos) < 26 && Math.abs(P.car?.speed ?? 0) < 3); await m.leave('Get out'); m.quiet(false);
  };
  /** En egen helikopter på närmaste platta. */
  const heli = (m: Run, x: number, z: number, o: Partial<Veh>): Heli => { const p = pad(x, z), a = m.car('heli', 'heli', p.x, p.z, p.yaw, o); a.fuel = 1; return a as Heli; };
  const pad = (x: number, z: number, i = 0) => { const L = g.aero.pads.map(p => ({ p, d: Math.hypot(p.x - x, p.z - z) })).sort((a, b) => a.d - b.d)[i]!.p; return { x: L.x, z: L.z, yaw: Math.PI }; };
  /** Ringar i luften: höjden räknas från marken eller vattnet under. */
  const rings = (m: Run, text: string, R: V3[], car: Car, r = 30): Promise<void> => m.rings(text, R.map(([x, y, z]) => [x, Math.max(0, h(x, z)) + y, z]), { r, car });
  /** Hämta lådor som flyter i vattnet. */
  const crates = async (m: Run, b: Car, C: P2[], said?: Talk): Promise<void> => {
    let first = true; for (const [i, [x, z]] of C.entries()) { const w = m.prop('låda', x, water(x, z), z, i); let t = i; m.ticks.push(dt => { t += dt; const q = g.col.ground(w.g.position.x, w.g.position.z, 1e4, 0); if (q.w > -1e8) w.g.position.y = q.w + Math.sin(t * 1.3) * .06; w.g.rotation.z = Math.sin(t * 1.1) * .06; }); if (first && said) void m.lines(said, true).catch(() => {}); first = false;
      await m.go('Go to the crate', x, z, { r: 9, how: 'bil', car: b, stop: false, dy: 9, sub: `Crate ${i + 1} of ${C.length}`, tone: 'teal', name: `Crate ${i + 1}` }); m.goal('Slow down and pick up the crate', `Crate ${i + 1} of ${C.length}`); await m.until(() => b.vel.length() < 3.5 && Math.hypot(b.veh.pos.x - x, b.veh.pos.z - z) < 13); m.unprop(w); g.sound?.play('kasse', null, .5, { bus: 'ui' }); g.hud.news(`<b>Crate ${i + 1}</b> is on board`, 3); }
  };
  /** Kapa kablar på en rad tak med jetpack. */
  const roofs = async (m: Run, A: [string, number, number][], o: { what: string; use: string; prompt: string; done: string }): Promise<void> => {
    m.guard(() => P.mode !== 'foot' || P.jet >= 0 || g.store.has('jetpack') > 0, 'The jetpack is gone.'); m.ticks.push(() => { if (P.jet >= 0 && P.jet < .05) P.jet = .3; }); let i = 0;
    for (const [n, x0, z0] of A) { i++; let x = x0, z = z0, q: ReturnType<Run['prop']> | null = null, y = 0; const mk = g.missions.mk.add(x, h(x, z), z, 3, 'amber', 260); m.goal(`Fly to the roof of ${n}`, `${o.what} ${i} of ${A.length}`); m.points = [{ x, z, color: '#ffb14a' }];
      try { await m.until(() => { if (!q && dist(x, z) < 330) { const r = roof(x0, z0); if (r) { ({ x, y, z } = r); q = m.prop('antenn', x, y, z, i); mk.g.position.set(x, y, z); m.points = [{ x, z, color: '#ffb14a' }]; } } return !!q && dist(x, z) < 14 && Math.abs(P.pos.y - y) < 4; }); } finally { g.missions.mk.drop(mk); }
      await m.use(o.use, o.prompt, x, y, z, { r: 2.4, hold: 1.8, sub: `${o.what} ${i} of ${A.length}` }); g.sound?.play('pip', null, .5, { rate: .7 }); g.hud.news(`<b>${n}</b> ${o.done}`, 3); } m.free();
  };
  return { P, dist, h, water, roof, guards, ride, follow, chase, heli, pad, rings, crates, roofs };
}
