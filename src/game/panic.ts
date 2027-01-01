/** Panik när det smäller: folk rycker till, duckar och springer därifrån, bilar gasar i väg, vänder eller överges, och larm går i gång på parkerade bilar. */
import type { Game } from './game'; import type { Car } from './cars'; import type { Ped } from './people'; import type { Driver } from './traffic'; import { Craft } from './craft';
/** En plats där det nyss smällde. t = hur länge till folk håller sig borta, r = hur långt det hördes. */
export interface Hot { x: number; z: number; r: number; t: number }
const R = Math.random, RUN = ['Run!', 'He\'s got a gun!', 'Get down!', 'Somebody\'s shooting!', 'Go, go, go!', 'Oh my God!', 'Call 911!', 'Get out of here!'];
export class Panic {
  readonly hot: Hot[] = []; private cry = 0; private word = 0; private look = 0; readonly alarms = new Map<Car, { t: number; s: number }>();
  constructor(readonly g: Game) { g.onRestore?.push(() => { this.hot.length = 0; }); }
  /** Hörs en smäll här? Ger den plats som ligger närmast i förhållande till hur långt den hördes. */
  near(x: number, z: number, k = 1): Hot | null { let b: Hot | null = null, m = k; for (const h of this.hot) { const d = Math.hypot(h.x - x, h.z - z) / h.r; if (d < m) { m = d; b = h; } } return b; }
  /** Det smäller. r = så långt bort springer folk. */
  bang(x: number, z: number, r: number, not: Ped | null = null): void {
    if (r < 8) return; const g = this.g, HOT = Math.min(45, r * .6), h = this.hot.find(q => Math.hypot(q.x - x, q.z - z) < 25); if (h) { h.x = x; h.z = z; h.r = Math.max(h.r, r); h.t = Math.max(h.t, HOT); } else { this.hot.push({ x, z, r, t: HOT }); if (this.hot.length > 6) this.hot.shift(); } const inn = !!g.inside?.inside; if (inn) g.inside.panic(); else g.people.vim.bang(x, z, r);
    for (const p of g.people.list) { if (p === not || p.cop || p.own || p.st === 'down' || p.st === 'fight' || p.indoor !== inn) continue; const d = Math.hypot(p.x - x, p.z - z); if (d > r) continue;
      if (p.st === 'flee') { p.t = Math.max(p.t, 8 + R() * 9); if (Math.hypot(p.fx - x, p.fz - z) > 12) { p.fx = x; p.fz = z; g.people.away(p); } continue; } if (p.st === 'call' && d > 14 && R() < .65 || p.st === 'cower' && R() < .8) continue; if (p.fear > 0) continue; p.fear = .08 + R() * .5 + d * .005; p.fx = x; p.fz = z; }
    if (inn) return; for (const D of g.traffic.list) { const q = D.car.veh.pos, d = Math.hypot(q.x - x, q.z - z); if (d < Math.min(r, 100)) this.alert(D, x, z, .2 + R() * .8 + d * .006); }
    if (r > 40) for (const c of g.garage.cars) if (!c.occupied && !c.engine && c.meta.kind !== 'mc' && Math.hypot(c.veh.pos.x - x, c.veh.pos.z - z) < 24 && R() < .05) this.alarm(c, 9 + R() * 8);
  }
  /** En förare märker faran efter en liten stund. */
  alert(D: Driver, x: number, z: number, wait: number): void { if (D.car.veh.kind === 'polis' || D.car.siren) return; if (D.flee > 0) { D.flee = Math.max(D.flee, 9 + R() * 8); return; } D.fx = x; D.fz = z; D.fear = D.fear > 0 ? Math.min(D.fear, wait) : wait; }
  /** Billarm: blinkar och tjuter tills det tar slut eller någon sätter sig i bilen. */
  alarm(c: Car, t: number): void { if (c.owner || c.occupied || c.wreck || this.alarms.size > 5 || c instanceof Craft || c.meta.kind === 'mc') return; const a = this.alarms.get(c); if (a) a.t = Math.max(a.t, t); else this.alarms.set(c, { t, s: 0 }); }
  /** Reaktionen: de flesta springer, några kryper ihop. */
  private react(p: Ped): void { const g = this.g; if (p.st === 'down' || p.st === 'call' || p.st === 'fight' || p.st === 'flee' || p.own || p.cop) return; const d = Math.hypot(p.x - p.fx, p.z - p.fz); if (R() < (d < 7 ? .22 : .05)) { p.st = 'cower'; p.t = 1.8 + R() * 4; p.lead = null; } else { g.people.flee(p, p.fx, p.fz); p.t = 11 + R() * 11; p.run = 4.3 + R() * 2.1; if (R() < .34) p.cover = 1.5 + R() * 3; } this.shout(p); }
  /** Skrik, men aldrig alla på en gång. */
  private shout(p: Ped): void { const g = this.g; if (p.d < 14 && this.word <= 0 && R() < .5) { this.word = 5; g.people.say(p, RUN[Math.floor(R() * RUN.length)]!); return; } if (p.d > 55 || this.cry > 0 || R() > .55) return; this.cry = .22 + R() * .5; g.sound?.play('skrik', { x: p.x, y: p.y + 1.6, z: p.z }, .55, { ref: 7, send: .3, rate: (p.fem > .5 ? 1 : .6) * (.9 + R() * .25) }); }
  update(dt: number): void {
    if (dt <= 0) return; const g = this.g; this.cry -= dt; this.word -= dt; for (let i = this.hot.length - 1; i >= 0; i--) if ((this.hot[i]!.t -= dt) <= 0) this.hot.splice(i, 1);
    for (const p of g.people.list) if (p.fear > 0 && (p.fear -= dt) <= 0) { p.fear = 0; this.react(p); }
    // den som går in där det nyss smällt vänder, och ingen slutar springa mitt i det
    if (this.hot.length && (this.look -= dt) < 0) { this.look = .4; for (const p of g.people.list) { if (p.own || p.cop || p.fear > 0 || p.lead) continue; if (p.st === 'walk' || p.st === 'idle' || p.st === 'wait') { const h = this.near(p.x, p.z, .62); if (h) { p.fear = .15 + R() * 1.1; p.fx = h.x; p.fz = h.z; } } else if (p.st === 'flee' && p.t < 1.5 && this.near(p.x, p.z, .8)) p.t += 4; } }
    for (const [c, a] of this.alarms) { if (!g.garage.cars.has(c) || c.owner || c.occupied || (a.t -= dt) <= 0) { c.blink = 0; this.alarms.delete(c); continue; } c.blink = 3; if ((a.s -= dt) <= 0) { a.s = 2.45; const q = c.veh.pos; g.sound?.play('larm', { x: q.x, y: q.y + .8, z: q.z }, .45, { ref: 7, send: .25 }); } }
  }
}
declare module './people' { interface Ped { /** sekunder kvar innan han fattar vad som hänt */ fear: number; /** håller händerna över huvudet en stund */ cover: number } }
declare module './traffic' { interface Driver { fear: number; fx: number; fz: number; /** hur länge flykten stått still */ trap: number; /** hur mycket som krävs för att han ska stanna för rött */ bold: number; /** vad som redan prövats: 1 backat, 2 vänt */ tried: number } }
