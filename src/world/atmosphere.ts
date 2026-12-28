/** Fysikalisk atmosfär (Rayleigh, Mie, ozon) på CPU: ger himmels-LUT, solfärg och dis.
 *  Enheter: 1 = 1 kilolux / 1 kilonit. Solen är 128 klux ovanför atmosfären. */
const RG = 6360, RT = 6460;
const BR = [5.802e-3, 13.558e-3, 33.1e-3], HR = 8, HM = 1.2;
const OZ = [0.650e-3, 1.881e-3, 0.085e-3];
export const SUN_LUX = 128;
const ALT = 0.63; // Las Vegas ligger på ca 630 m

function raySphere(r: number, mu: number, R: number): number {
  const d = r * r * (mu * mu - 1) + R * R; return d < 0 ? -1 : -r * mu + Math.sqrt(d);
}
export interface Air { mie: number; mieAlbedo: [number, number, number]; g: number }
export const DRY: Air = { mie: 3.2e-3, mieAlbedo: [0.95, 0.90, 0.82], g: 0.78 };

function optical(r: number, mu: number, air: Air, out: number[], n = 14): boolean {
  // träffar strålen marken?
  if (mu < 0 && r * r * (mu * mu - 1) + RG * RG > 0 && r * Math.sqrt(1 - mu * mu) < RG - .5) return false;
  const L = raySphere(r, mu, RT); let dr = 0, dm = 0, dO = 0;
  for (let i = 0; i < n; i++) {
    const a = i / n, b = (i + 1) / n, t0 = a * a * L, t1 = b * b * L, t = (t0 + t1) / 2, dt = t1 - t0;
    const h = Math.sqrt(r * r + t * t + 2 * r * mu * t) - RG;
    dr += Math.exp(-h / HR) * dt; dm += Math.exp(-h / HM) * dt; dO += Math.max(0, 1 - Math.abs(h - 25) / 15) * dt;
  }
  for (let c = 0; c < 3; c++) out[c] = Math.exp(-(BR[c]! * dr + air.mie * 1.11 * dm + OZ[c]! * dO));
  return true;
}
/** Solljusets färg efter atmosfären, i klux. */
export function sunLight(el: number, air: Air): [number, number, number] {
  const o = [0, 0, 0]; const r = RG + ALT;
  if (!optical(r, Math.sin(el), air, o, 24)) return [0, 0, 0];
  const k = SUN_LUX * Math.min(1, Math.max(0, (el + 0.0095) / 0.012));
  return [o[0]! * k, o[1]! * k, o[2]! * k];
}
export const LUT_W = 64, LUT_H = 48;
/** v 0..1 -> elevation, tätare mot horisonten. */
export const vToEl = (v: number) => { const q = v * 2 - 1; return Math.sign(q) * q * q * Math.PI / 2; };

/** Beräknar himlens strålning. Bredd = vinkel från solens azimut (0..pi), höjd = elevation. */
export function skyLut(el: number, air: Air, out: Float32Array): void {
  const r0 = RG + ALT, sy = Math.sin(el), sx = Math.cos(el), N = 20;
  const tr = [0, 0, 0], g = air.g;
  // Transmittans mot solen beroende på höjd: tabell för fart
  const TH = 24, tab = new Float32Array(TH * 32 * 3);
  for (let i = 0; i < TH; i++) for (let j = 0; j < 32; j++) {
    const h = (i / (TH - 1)) ** 2 * 60 + .001, mu = -0.3 + 1.3 * j / 31;
    const ok = optical(RG + h, mu, air, tr, 10); for (let c = 0; c < 3; c++) tab[(i * 32 + j) * 3 + c] = ok ? tr[c]! : 0;
  }
  const sunT = (h: number, mu: number, c: number) => {
    const fi = Math.min(TH - 1.001, Math.sqrt(Math.max(0, h) / 60) * (TH - 1)), fj = Math.min(30.999, Math.max(0, (mu + .3) / 1.3 * 31));
    const i = fi | 0, j = fj | 0, u = fi - i, v = fj - j, k = (a: number, b: number) => tab[(a * 32 + b) * 3 + c]!;
    return (k(i, j) * (1 - v) + k(i, j + 1) * v) * (1 - u) + (k(i + 1, j) * (1 - v) + k(i + 1, j + 1) * v) * u;
  };
  const ms = 0.055 + 0.03 * Math.max(0, sy); // ungefärlig multipelspridning
  for (let y = 0; y < LUT_H; y++) {
    const e = vToEl((y + .5) / LUT_H), mu = Math.sin(e), ce = Math.cos(e);
    const hitG = mu < 0; const L = hitG && raySphere(r0, mu, RG) !== -1 && r0 * Math.sqrt(1 - mu * mu) < RG
      ? -r0 * mu - Math.sqrt(Math.max(0, r0 * r0 * (mu * mu - 1) + RG * RG)) : raySphere(r0, mu, RT);
    const Lc = Math.min(L, 320);
    for (let x = 0; x < LUT_W; x++) {
      const a = (x / (LUT_W - 1)) ** 1.5 * Math.PI, cg = Math.max(-1, Math.min(1, ce * Math.cos(a) * sx + mu * sy));
      const pR = 3 / (16 * Math.PI) * (1 + cg * cg);
      const pM = (1 - g * g) / (4 * Math.PI * (1 + g * g - 2 * g * cg) ** 1.5);
      const od = [0, 0, 0], S = [0, 0, 0];
      for (let i = 0; i < N; i++) {
        const t0 = (i / N) ** 2 * Lc, t1 = ((i + 1) / N) ** 2 * Lc, t = (t0 + t1) / 2, dt = t1 - t0;
        const r = Math.sqrt(r0 * r0 + t * t + 2 * r0 * mu * t), h = r - RG;
        const px = ce * Math.cos(a) * t, py = r0 + mu * t, pz = ce * Math.sin(a) * t;
        const smu = (px * sx + py * sy) / Math.sqrt(px * px + py * py + pz * pz);
        const dR = Math.exp(-h / HR), dM = Math.exp(-h / HM), dO = Math.max(0, 1 - Math.abs(h - 25) / 15);
        for (let c = 0; c < 3; c++) {
          const sR = BR[c]! * dR, sM = air.mie * air.mieAlbedo[c]! * dM, ext = sR + air.mie * 1.11 * dM + OZ[c]! * dO;
          const T = Math.exp(-(od[c]! + ext * dt * .5)); od[c]! += ext * dt;
          const sun = sunT(h, smu, c), glow = sunT(h, Math.max(smu, 0.02 + smu * .3), c) * Math.min(1, Math.max(0, (el + .31) / .31) ** 3);
          S[c]! += T * dt * SUN_LUX * (sun * (sR * pR + sM * pM) + glow * ms * (sR + sM));
        }
      }
      const o = (y * LUT_W + x) * 4; out[o] = S[0]!; out[o + 1] = S[1]!; out[o + 2] = S[2]!; out[o + 3] = 1;
    }
  }
}
export function sampleLut(lut: Float32Array, ang: number, el: number): [number, number, number] {
  const fx = Math.min(LUT_W - 1.001, (Math.min(Math.PI, Math.abs(ang)) / Math.PI) ** (1 / 1.5) * (LUT_W - 1));
  const q = Math.sign(el) * Math.sqrt(Math.abs(el) / (Math.PI / 2)); const fy = Math.min(LUT_H - 1.001, Math.max(0, (q + 1) / 2 * LUT_H - .5));
  const x = fx | 0, y = fy | 0, u = fx - x, v = fy - y, k = (i: number, j: number, c: number) => lut[(j * LUT_W + i) * 4 + c]!;
  return [0, 1, 2].map(c => (k(x, y, c) * (1 - u) + k(x + 1, y, c) * u) * (1 - v) + (k(x, y + 1, c) * (1 - u) + k(x + 1, y + 1, c) * u) * v) as [number, number, number];
}
