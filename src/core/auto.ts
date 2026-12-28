/** Håller spelet flytande: väljer grafiknivå efter datorn och sänker eller höjer upplösningen medan man spelar. */
import type { QName } from './settings';
export const STEPS = [1, .9, .8, .7];
const ORDER: QName[] = ['low', 'medium', 'high', 'ultra'];
/** Gissar en nivå av grafikkortets namn. Hellre för låg än för hög: bilden skärps ändå när det finns kraft över. */
export function guess(vendor: string, arch: string, cores: number, webgpu: boolean): QName {
  if (!webgpu || cores <= 2) return 'low'; const v = vendor.toLowerCase(), a = arch.toLowerCase();
  if (/swiftshader|llvmpipe|microsoft/.test(v + a)) return 'low'; if (v === 'nvidia') return /ampere|lovelace|ada|blackwell/.test(a) ? 'high' : /kepler|maxwell|fermi/.test(a) ? 'low' : 'medium'; if (v === 'amd') return /rdna-[34]/.test(a) ? 'high' : /rdna/.test(a) ? 'medium' : 'low';
  if (v === 'apple') return 'medium'; if (v === 'intel') return /xe-hpg|xe2/.test(a) ? 'medium' : 'low'; if (/qualcomm|arm|img|samsung/.test(v)) return 'low'; return cores >= 8 ? 'medium' : 'low';
}
export const lower = (q: QName): QName | null => ORDER[ORDER.indexOf(q) - 1] ?? null;
export const higher = (q: QName): QName | null => ORDER[ORDER.indexOf(q) + 1] ?? null;
/* Ny nyckel: nivåer som sparades när spelet laggade ska inte gälla längre. */ const KEY = 'neonmirage.niva2';
/** Nivån vid start: den som fungerade förra gången, annars en gissning. */
export async function pickLevel(): Promise<QName> {
  const s = ((): string | null => { try { return localStorage.getItem(KEY); } catch { return null; } })(); if (s && ORDER.includes(s as QName)) return s as QName; let v = '', a = '', ok = false;
  try { const g = (navigator as unknown as { gpu?: { requestAdapter(o: object): Promise<{ info?: { vendor?: string; architecture?: string } } | null> } }).gpu, d = await g?.requestAdapter({ powerPreference: 'high-performance' }); if (d) { ok = true; v = d.info?.vendor ?? ''; a = d.info?.architecture ?? ''; } } catch { /* ingen WebGPU */ }
  return guess(v, a, navigator.hardwareConcurrency || 4, ok);
}
export const keepLevel = (q: QName): void => { try { localStorage.setItem(KEY, q); } catch { /* privat läge */ } };
type Way = 'res' | 'light';
/** Mäter bildrutor i fönster om en sekund. set(k) ändrar upplösningen, load(n) hur mycket folk, trafik och växter som visas.
 *  Varje sänkning är ett försök: blev det inte snabbare tas den tillbaka, så att bilden aldrig försämras i onödan. */
export class Auto {
  /** steg i STEPS */ i = 0; /** 0 = allt, 1 = lättare, 2 = lättast */ light = 0; fps = 60; private d: number[] = []; private t = 0; private c = 0; private g = 0; private now = 0; private slow = 0; private good = 0; private dead = 0;
  private trial: { way: Way; from: number; fps: number; n: number; sum: number } | null = null; /** När ett sätt får provas igen, och hur länge det vilar nästa gång det inte hjälper. */ private rest: Record<Way, number> = { res: 0, light: 0 }; private pause: Record<Way, number> = { res: 120, light: 120 }; private raised = -99;
  /** Ropas när ingenting mer går att sänka. */ onHeavy?: () => void; /** Ropas när det finns gott om kraft över, trots full skärpa. */ onEasy?: () => void; private easy = 0;
  constructor(readonly set: (k: number) => void, readonly load: (level: number) => void) { }
  get k(): number { return STEPS[this.i]!; }
  private put(w: Way, v: number): void { if (w === 'res') { this.i = v; this.set(this.k); } else { this.light = v; this.load(v); } }
  private can(w: Way): boolean { return this.now >= this.rest[w] && (w === 'res' ? this.i < STEPS.length - 1 : this.light < 2); }
  /** dt = tid sedan förra rutan, cpu = tid i vår egen kod, gpu = tid tills grafikkortet var klart, cost = grafikkortets verkliga arbetstid (sekunder, 0 = okänt). */
  frame(dt: number, cpu: number, gpu = 0, cost = 0): void {
    if (dt > .3) return; /* laddning eller fliken var dold */ this.d.push(dt); this.t += dt; this.c += cpu; this.g += gpu; if (this.t < 1) return;
    const n = this.d.length, T = this.t, busy = this.c / T, card = this.g / n > this.c / n * 1.15 || this.g === 0 && busy < .55; this.d.sort((a, b) => a - b); /* mitten av alla rutor: enstaka hack räknas inte */ const fps = this.fps = 1 / this.d[n >> 1]!; this.d = []; this.t = this.c = this.g = 0; this.now += T;
    const q = this.trial; if (q) { if (++q.n > 1) q.sum += fps; if (q.n < 4) return; this.trial = null; this.slow = 0; const gain = q.sum / 3 / q.fps; if (gain < (q.way === 'res' ? 1.08 : 1.04)) { this.put(q.way, q.from); this.rest[q.way] = this.now + this.pause[q.way]; this.pause[q.way] *= 2; } return; }
    if (fps < 44) { this.good = 0; if (++this.slow < 3) return; if (this.now - this.raised < 8) this.rest.res = 0; for (const w of card ? ['res', 'light'] as const : ['light', 'res'] as const) if (this.can(w)) { const from = w === 'res' ? this.i : this.light; this.trial = { way: w, from, fps, n: 0, sum: 0 }; this.put(w, from + 1); this.dead = 0; return; } if (fps < 24 && (this.dead += T) > 8) { this.dead = 0; this.onHeavy?.(); } return; }
    this.easy = fps > 56 && cost > 0 && cost < .0055 && busy < .45 && this.i === 0 && this.light === 0 ? this.easy + T : 0; if (this.easy > 45) { this.easy = -600; this.onEasy?.(); }
    this.slow = 0; this.good = fps > 56 ? this.good + T : 0; if (this.good > (this.now - this.raised < 90 ? 60 : 10)) { this.good = 0; this.raised = this.now; if (this.i > 0) this.put('res', this.i - 1); else if (this.light > 0 && busy < .5) this.put('light', this.light - 1); }
  }
}
