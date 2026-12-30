/** Ansiktets liv: blinkar, flyttar blicken, pratar, ler, blir rädd. Styrkorna blandas i grafikkortet (gfx/figures.ts), formerna ligger i figurfilen (tools/assets/human.py, FACE). */
export type Mood = 'lugn' | 'glad' | 'rädd' | 'arg' | 'sover' | 'död';
const M: Record<Mood, { smile: number; brow: number; jaw: number; lid: number }> = { lugn: { smile: 0, brow: 0, jaw: 0, lid: 0 }, glad: { smile: .62, brow: .22, jaw: .03, lid: .05 }, 'rädd': { smile: -.12, brow: 1, jaw: .3, lid: -.18 }, arg: { smile: -.18, brow: -.85, jaw: .04, lid: .12 }, sover: { smile: 0, brow: 0, jaw: .04, lid: 1 }, 'död': { smile: -.05, brow: .1, jaw: .16, lid: .7 } };
const R = Math.random, clamp = (v: number, a: number, b: number): number => v < a ? a : v > b ? b : v;
/** Hur långt ögonen kan vridas innan huvudet måste med. */
export const GAZE = { x: .52, y: .32 };
export class Face {
  /** 0..1: ögonlock, käke, leende, bryn. Sedan blickens vinkel åt sidan och uppåt i radianer. */
  blink = 0; jaw = 0; smile = 0; brow = 0; yaw = 0; pitch = 0; mood: Mood = 'lugn'; /** sekunder kvar att prata */ talk = 0; /** det blicken fäster vid (världen) */ at: { x: number; y: number; z: number } | null = null; /** hur länge till någon tittar på spelaren */ glance = 0;
  private lid = 0; private nb = R() * 4; private bt = -1; private ns = R(); private sx = 0; private sy = 0; private syl = 0; private jt = 0; private st = 0; private base = R() < .3 ? .16 + R() * .2 : R() * .08; private ng = 1 + R() * 6;
  /** dx, dy, dz: målets riktning sett från huvudet (z rakt fram), eller null. far: för långt bort för att blicken ska märkas. */
  step(dt: number, dx = 0, dy = 0, dz = 0, target = false, near = false): void {
    if (!(dt > 0)) return; dt = Math.min(dt, .25); const m = M[this.mood], still = this.mood === 'sover' || this.mood === 'död';
    // blicken: ögon hoppar från punkt till punkt, de glider inte
    this.ng -= dt; this.glance -= dt; if (this.ng <= 0) { this.ng = 2.5 + R() * 7; if (near && R() < .5) this.glance = .9 + R() * 2.2; }
    this.ns -= dt; if (this.ns <= 0) { this.ns = this.mood === 'rädd' ? .25 + R() * .6 : .5 + R() * 2.4; const w = target ? .05 : 1; this.sx = (R() - .5) * .52 * w; this.sy = ((R() - .55) * .22) * w; }
    let x = this.sx, y = this.sy; if (target) { const a = Math.atan2(dx, dz), b = Math.atan2(dy, Math.hypot(dx, dz)); if (Math.abs(a) < 1.1 && Math.abs(b) < .7) { x = clamp(a + this.sx, -GAZE.x, GAZE.x); y = clamp(b + this.sy, -GAZE.y, GAZE.y); } } if (still) { x = 0; y = -.1; }
    const g = 1 - Math.exp(-dt * 38); this.yaw += (x - this.yaw) * g; this.pitch += (y - this.pitch) * g;
    // blinkning: 0,16 s, ibland två gånger. Ofta när man flyttar blicken långt
    this.nb -= dt; if (this.nb <= 0 && this.bt < 0) { this.bt = 0; this.nb = R() < .14 ? .28 : this.mood === 'rädd' ? 3 + R() * 4 : 1.8 + R() * 4.4; } let b = 0; if (this.bt >= 0) { this.bt += dt; const t = this.bt / .17; if (t >= 1) this.bt = -1; else b = t < .4 ? t / .4 : 1 - (t - .4) / .6; }
    const e = 1 - Math.exp(-dt * 7); this.lid += (m.lid - this.lid) * e; const down = this.pitch < 0 ? -this.pitch * 1.1 : -this.pitch * .35; this.blink = still ? this.lid : clamp(this.lid + down + b * (1 - this.lid - down), -.3, 1);
    // tal: en stavelse i taget
    if (this.talk > 0 && !still) { this.talk -= dt; this.syl -= dt; if (this.syl <= 0) { const p = R() < .16; this.syl = p ? .18 + R() * .25 : .09 + R() * .1; this.jt = p ? 0 : .10 + R() * .34; this.st = (R() - .4) * .3; } } else { this.jt = 0; this.st = 0; }
    const scream = this.mood === 'rädd' && this.talk > 0 ? .35 : 0; this.jaw += (clamp(m.jaw + this.jt + scream, 0, 1) - this.jaw) * (1 - Math.exp(-dt * 20)); this.smile += (m.smile + (this.mood === 'lugn' ? this.base : 0) + this.st - this.smile) * (1 - Math.exp(-dt * (this.talk > 0 ? 12 : 4))); this.brow += (m.brow + (this.talk > 0 ? this.st * .8 : 0) - this.brow) * e;
  }
}
