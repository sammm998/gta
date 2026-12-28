/** Byggstenar för ljud: allt i spelet räknas fram här, inga inspelningar. Ren matematik som även går att prova i Node. */
export const SR = 32000; export type Buf = Float32Array; const TAU = Math.PI * 2;
export const sec = (s: number): Buf => new Float32Array(Math.max(1, Math.round(s * SR)));
export const rng = (seed: number): (() => number) => { let a = (seed * 2654435761) >>> 0 || 1; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export const hz = (midi: number): number => 440 * Math.pow(2, (midi - 69) / 12);
/** Filter med lågpass, bandpass och högpass på en gång. */
export class SVF {
  lp = 0; bp = 0; hp = 0; private g = 0; private k = 1; private a1 = 0; private a2 = 0; private a3 = 0; private s1 = 0; private s2 = 0; constructor(f = 1000, q = .7) { this.set(f, q); }
  set(f: number, q = .7): this { this.g = Math.tan(Math.PI * Math.min(.49, Math.max(8, f) / SR)); this.k = 1 / q; this.a1 = 1 / (1 + this.g * (this.g + this.k)); this.a2 = this.g * this.a1; this.a3 = this.g * this.a2; return this; }
  run(x: number): number { const v3 = x - this.s2, v1 = this.a1 * this.s1 + this.a2 * v3, v2 = this.s2 + this.a2 * this.s1 + this.a3 * v3; this.s1 = 2 * v1 - this.s1; this.s2 = 2 * v2 - this.s2; this.lp = v2; this.bp = v1; this.hp = x - this.k * v1 - v2; return v2; }
}
/** Sågtand och fyrkant utan vikning. */
export const blep = (p: number, d: number): number => p < d ? (p /= d, p + p - p * p - 1) : p > 1 - d ? (p = (p - 1) / d, p * p + p + p + 1) : 0;
export const saw = (p: number, d: number): number => 2 * p - 1 - blep(p, d);
export const pulse = (p: number, d: number, w = .5): number => { let q = p + 1 - w; q -= Math.floor(q); return (p < w ? 1 : -1) + blep(p, d) - blep(q, d) - (2 * w - 1); };
export const ad = (t: number, a: number, d: number): number => t < 0 ? 0 : t < a ? t / a : Math.exp(-(t - a) / d);
export const adsr = (t: number, len: number, a: number, d: number, s: number, r: number): number => { if (t < 0) return 0; const v = (q: number) => q < a ? q / a : s + (1 - s) * Math.exp(-(q - a) / d); return t < len ? v(t) : v(len) * Math.exp(-(t - len) / r); };
export const soft = (x: number): number => Math.tanh(x);
/** Gör ett ljud som kan gå runt utan skarv: slutet tonas in i början. */
export function loop(b: Buf, fade = .25): Buf { const n = Math.round(fade * SR), L = b.length - n, o = b.slice(0, L); for (let i = 0; i < n; i++) { const t = i / n; o[i] = b[i]! * Math.sqrt(t) + b[L + i]! * Math.sqrt(1 - t); } return o; }
export function norm(b: Buf, peak = .9): Buf { let m = 0; for (const v of b) m = Math.max(m, Math.abs(v)); if (m > 0) { const k = peak / m; for (let i = 0; i < b.length; i++) b[i]! *= k; } return b; }
/** Samma styrka för örat, men aldrig över taket. */
export function level(b: Buf, rms: number, peak = .95): Buf { let s = 0; for (const v of b) s += v * v; const k = rms / (Math.sqrt(s / b.length) || 1); for (let i = 0; i < b.length; i++) { const x = b[i]! * k; b[i] = Math.abs(x) < peak * .7 ? x : Math.sign(x) * (peak * .7 + peak * .3 * Math.tanh((Math.abs(x) - peak * .7) / (peak * .3))); } return b; }
export function fade(b: Buf, a = .003, z = .02): Buf { const n = Math.round(a * SR), m = Math.round(z * SR); for (let i = 0; i < n && i < b.length; i++) b[i]! *= i / n; for (let i = 0; i < m && i < b.length; i++) b[b.length - 1 - i]! *= i / m; return b; }
/** Efterklang (åtta kammar, fyra allpass per sida). Lägger svaret i ut-kanalerna. */
export function reverb(inp: Buf, L: Buf, R: Buf, size: number, damp: number, wet: number): void {
  const C = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617].map(v => Math.round(v * SR / 44100 * (.6 + size * .8))), A = [556, 441, 341, 225].map(v => Math.round(v * SR / 44100)), fb = .72 + size * .22; for (const [out, sp] of [[L, 0], [R, 17]] as const) { const c = C.map(n => new Float32Array(n + sp)), ci = C.map(() => 0), cf = C.map(() => 0), a = A.map(n => new Float32Array(n + sp)), ai = A.map(() => 0); for (let i = 0; i < inp.length; i++) { const x = inp[i]! * .03; let s = 0; for (let j = 0; j < 8; j++) { const b = c[j]!, k = ci[j]!, v = b[k]!; cf[j] = v * (1 - damp) + cf[j]! * damp; b[k] = x + cf[j]! * fb; ci[j] = k + 1 === b.length ? 0 : k + 1; s += v; } for (let j = 0; j < 4; j++) { const b = a[j]!, k = ai[j]!, v = b[k]!; b[k] = s + v * .5; s = v - s; ai[j] = k + 1 === b.length ? 0 : k + 1; } out[i]! += s * wet; } }
}
/** Rummets svar som impuls (till webbläsarens faltning): tidiga ekon och en svans som dör ut. */
export function impulse(seed: number, len: number, early: number[], tail: number, dark: number): [Buf, Buf] { const r = rng(seed), o = [sec(len), sec(len)] as [Buf, Buf]; for (const b of o) { const f = new SVF(6000, .6); for (let i = 0; i < b.length; i++) { const t = i / SR; f.set(400 + dark * Math.exp(-t * 3 / len), .6); b[i] = f.run((r() * 2 - 1) * Math.exp(-t * 6.9 / len) * tail * Math.min(1, t * 60)); } for (const e of early) { const k = Math.round((e * (.93 + r() * .14)) * SR); if (k < b.length) b[k]! += (r() < .5 ? -1 : 1) * .5 / (1 + e * 26); } } return o; }
export { TAU };
