/** Vad ansiktena visar: vem som pratar, är rädd, arg eller glad, och vart de tittar. Rörelserna finns i anim/face.ts. */
import { Vector3 } from 'three/webgpu'; import type { Game } from './game'; import type { Ped } from './people'; import type { Fig } from '../gfx/figures';
const rnd = Math.random;
export class Faces {
  private ahead = new Vector3(); private pts = new Map<Ped, Vector3>();
  private clock = 0; private on = false; constructor(readonly g: Game) {}
  /** Den som säger något rör på munnen så länge raden tar att säga. */
  private hook(): void { this.on = true; const P = this.g.people, was = P.onSay; P.onSay = (p, t) => { was?.(p, t); p.fig.face.talk = Math.max(p.fig.face.talk, .7 + t.length * .05); }; }
  /** Pratar två i samma sällskap turas de om. */
  private turn(p: Ped, t: number): boolean { const L = p.lead ?? p, k = Math.floor(t / 2.6 + L.seed * 3); return (k + (p === L ? 0 : p.side > 0 ? 1 : 2)) % (p.lead?.back || p.back ? 3 : 2) === 0; }
  private guest(f: Fig, scared: boolean, talking: boolean, dt: number): void { const F = f.face; F.mood = scared ? 'rädd' : talking ? 'glad' : 'lugn'; if (scared) { if (F.talk <= 0 && rnd() < dt * .4) F.talk = .6 + rnd(); } else if (talking && F.talk <= 0 && rnd() < dt * .35) F.talk = 1 + rnd() * 2; }
  update(dt: number): void {
    if (!(dt > 0) || !this.g.people) return; if (!this.on) this.hook(); const g = this.g, pl = g.player, P0 = pl.fig, E = g.figs.eyes, C = g.eng.camera.position, M = g.missions?.run, t = this.clock += dt;
    if (P0?.show && P0.seen) { g.figs.bone(P0, 'head', E); E.y += .1; } else E.copy(C); this.pts.clear();
    for (const p of g.people.list) {
      const f = p.fig, F = f.face; if (!f.seen || f.d2 > 600) continue; F.at = null; if (p.hp <= 0) { F.mood = 'död'; F.talk = 0; continue; }
      if (p.st === 'flee' || p.st === 'cower' || p.st === 'down' || p.st === 'dodge' || p.st === 'hands' || p.fear > 0) { F.mood = 'rädd'; if (F.talk <= 0 && rnd() < dt * .7) F.talk = .5 + rnd() * .9; if (p.st === 'hands') F.at = E; }
      else if (p.st === 'fight') { F.mood = 'arg'; F.at = E; } else if (p.st === 'call') { F.mood = 'rädd'; F.talk = Math.max(F.talk, .3); } else if (p.chat > 0) { F.mood = 'glad'; F.at = E; if (p.lead) F.talk = 0; }
      else { const L = p.lead ?? p, pair = p.st === 'walk' && !!p.lead && !p.lead.gone || p.style === 4; F.mood = p.cop && p.own ? 'arg' : 'lugn'; if (pair && L.v < 2 && F.talk <= 0 && this.turn(p, t)) { F.talk = .5 + rnd() * .8; F.mood = p.seed % 1 > .4 ? 'glad' : 'lugn'; } if (p.lead && p.lead.v < .15) F.at = this.head(p.lead); }
    }
    for (const q of g.inside.people) if (q.f.seen && q.f.d2 < 600) this.guest(q.f, !!q.scared || (q.panic ?? 0) > 0, /talk|deal|desk|bar/.test(q.p.job ?? ''), dt);
    for (const D of g.traffic.list) if (D.fig) D.fig.face.mood = D.flee > 0 ? 'rädd' : 'lugn';
    if (M?.speaker) { const a = M.folk.get(M.speaker); if (a) { a.fig.face.talk = .3; a.fig.face.at = E; } }
    // Cole tittar dit kameran pekar, och på den han pratar med
    if (P0) { const F = P0.face, d = g.cam.dir, sleep = pl.asleep; F.mood = pl.health <= .02 ? 'död' : sleep ? 'sover' : pl.guard > .5 || g.arms.aim > .5 ? 'arg' : pl.mode === 'down' ? 'rädd' : 'lugn'; F.at = this.ahead.set(C.x + d.x * 25, C.y + d.y * 25, C.z + d.z * 25); if (M?.cole) F.talk = .3; if (g.people.near && g.people.near.chat > 0) F.at = this.head(g.people.near); }
  }
  private head(p: Ped): Vector3 { let v = this.pts.get(p); if (!v) this.pts.set(p, v = new Vector3()); if (p.fig.seen) { this.g.figs.bone(p.fig, 'head', v); v.y += .1; } else v.set(p.x, p.y + 1.6, p.z); return v; }
}
