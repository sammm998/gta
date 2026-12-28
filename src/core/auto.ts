/** Håller spelet flytande: väljer grafiknivå efter datorn och sänker eller höjer upplösningen medan man spelar. */
import type { QName } from './settings';
export const STEPS = [1, .88, .77, .67, .58, .5];
const ORDER: QName[] = ['low', 'medium', 'high', 'ultra'];
/** Gissar en nivå av grafikkortets namn. Hellre för låg än för hög: bilden skärps ändå när det finns kraft över. */
export function guess(vendor: string, arch: string, cores: number, webgpu: boolean): QName {
  if (!webgpu || cores <= 2) return 'low'; const v = vendor.toLowerCase(), a = arch.toLowerCase();
  if (/swiftshader|llvmpipe|microsoft/.test(v + a)) return 'low'; if (v === 'nvidia') return /ampere|lovelace|ada|blackwell/.test(a) ? 'high' : /kepler|maxwell|fermi/.test(a) ? 'low' : 'medium'; if (v === 'amd') return /rdna-[34]/.test(a) ? 'high' : /rdna/.test(a) ? 'medium' : 'low';
  if (v === 'apple') return 'medium'; if (v === 'intel') return /xe-hpg|xe2/.test(a) ? 'medium' : 'low'; if (/qualcomm|arm|img|samsung/.test(v)) return 'low'; return cores >= 8 ? 'medium' : 'low';
}
export const lower = (q: QName): QName | null => ORDER[ORDER.indexOf(q) - 1] ?? null;
const KEY = 'neonmirage.niva';
/** Nivån vid start: den som fungerade förra gången, annars en gissning. */
export async function pickLevel(): Promise<QName> {
  const s = ((): string | null => { try { return localStorage.getItem(KEY); } catch { return null; } })(); if (s && ORDER.includes(s as QName)) return s as QName; let v = '', a = '', ok = false;
  try { const g = (navigator as unknown as { gpu?: { requestAdapter(o: object): Promise<{ info?: { vendor?: string; architecture?: string } } | null> } }).gpu, d = await g?.requestAdapter({ powerPreference: 'high-performance' }); if (d) { ok = true; v = d.info?.vendor ?? ''; a = d.info?.architecture ?? ''; } } catch { /* ingen WebGPU */ }
  return guess(v, a, navigator.hardwareConcurrency || 4, ok);
}
export const keepLevel = (q: QName): void => { try { localStorage.setItem(KEY, q); } catch { /* privat läge */ } };
/** Mäter bildrutor i fönster om en sekund. set(k) ändrar upplösningen, load(f) hur mycket folk, trafik och växter som visas. */
export class Auto {
  /** steg i STEPS */ i = 0; /** 0 = allt, 1 = lättare, 2 = lättast */ light = 0; fps = 60; private t = 0; private n = 0; private c = 0; private good = 0; private lock = 0; private since = 0; private bad = 0; /** Ropas när ingenting mer går att sänka. */ onHeavy?: () => void;
  constructor(readonly set: (k: number) => void, readonly load: (level: number) => void) { }
  get k(): number { return STEPS[this.i]!; }
  /** dt = tid sedan förra rutan, cpu = tid i vår egen kod (sekunder). */
  frame(dt: number, cpu: number): void {
    if (dt > .3) { this.t = this.n = this.c = 0; return; } /* laddning eller fliken var dold */ this.t += dt; this.n++; this.c += cpu; if (this.t < 1) return; const T = this.t, fps = this.n / T, busy = this.c / T; this.fps = fps; this.t = this.n = this.c = 0; this.lock -= T; this.since += T;
    if (fps < 44) { this.good = 0; if (++this.bad < 2) return; this.bad = 0; if (this.since < 6) this.lock = 60; this.since = 0;
      if (busy > .62 && this.light < 2) { this.load(++this.light); return; } if (this.i < STEPS.length - 1) { this.i = Math.min(STEPS.length - 1, this.i + (fps < 26 ? 2 : 1)); this.set(this.k); return; } if (this.light < 2) { this.load(++this.light); return; } if (fps < 27) this.onHeavy?.(); return; }
    this.bad = 0; if (fps > 56) this.good += T; else this.good = Math.max(0, this.good - T); if (this.good > 7 && this.lock <= 0) { this.good = 0; this.since = 0; if (this.i > 0) this.set(STEPS[--this.i]!); else if (this.light > 0 && busy < .45) this.load(--this.light); }
  }
}
