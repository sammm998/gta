/** Halvflyttal: snabb omvandling utan three, så att den kan köras i bakgrundstrådarna. */
const F = new Float32Array(1), I = new Uint32Array(F.buffer);
export function toHalf(v: number): number { F[0] = v; const x = I[0]!, s = (x >>> 16) & 0x8000, e = ((x >>> 23) & 0xff) - 112, m = x & 0x7fffff; if (e >= 31) return s | 0x7bff; if (e <= 0) { if (e < -10) return s; return s | ((m | 0x800000) + (1 << (13 - e)) >>> (14 - e)); } const r = (e << 10 | m >>> 13) + (m >>> 12 & 1); return s | Math.min(r, 0x7bff); }
export function fromHalf(h: number): number { const s = h & 0x8000 ? -1 : 1, e = (h >>> 10) & 31, m = h & 1023; return e ? s * 2 ** (e - 15) * (1 + m / 1024) : s * m * 2 ** -24; }
export function halves(a: Float32Array): Uint16Array { const o = new Uint16Array(a.length); for (let i = 0; i < a.length; i++) { const v = a[i]!; if (v) o[i] = toHalf(v); } return o; }
/** Samma bitar som en Float16Array, som grafikkortet läser direkt (Float16BufferAttribute i three skulle räkna om talen i stället). Äldre webbläsare får vanliga decimaltal. */
export function asHalf(a: Uint16Array): Float32Array { const H = (globalThis as unknown as { Float16Array?: new (b: ArrayBufferLike, o: number, n: number) => Float32Array }).Float16Array; return H ? new H(a.buffer, a.byteOffset, a.length) : Float32Array.from(a, fromHalf); }
