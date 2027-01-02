/** Fysikalisk atmosfär (Rayleigh, Mie, ozon) på CPU: ger himmels-LUT, solfärg och dis.
 *  Enheter: 1 = 1 kilolux / 1 kilonit. Solen är 128 klux ovanför atmosfären. */
const RG = 6360, RT = 6460;
/* Värdena är anpassade till skärmens röda, gröna och blå, inte till 680/550/440 nm: annars blir himlen för mättat blå och horisonten grön. Mål på dagen: himlen högt upp 0,62/1/1,8, horisonten 1/1/1,04, solen 1/0,9/0,8. */
const BR = [7.6e-3, 13.7e-3, 26.8e-3], HR = 8, HM = 1.2;
const OZ = [2.6e-3, 2.0e-3, 0.31e-3];
/** Solen utanför luften är 5 800 K: lite varmare än skärmens vita. */
export const SUN_LUX = 128; const SOL = [1.109 * SUN_LUX, .976 * SUN_LUX, .916 * SUN_LUX];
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
  const k = Math.min(1, Math.max(0, (el + 0.0095) / 0.012));
  return [o[0]! * SOL[0]! * k, o[1]! * SOL[1]! * k, o[2]! * SOL[2]! * k];
}
export const LUT_W = 64, LUT_H = 48;
/** v 0..1 -> elevation, tätare mot horisonten. */
export const vToEl = (v: number) => { const q = v * 2 - 1; return Math.sign(q) * q * q * Math.PI / 2; };

/** Ljuset som studsat två gånger eller mer i luften (Hillaire 2020): en tabell över höjd och solhöjd. Utan den blir horisonten grönaktig mitt på dagen, för det blå ljuset studsar mest. Räknas om bara när dammet ändras. */
const MH = 10, MM = 24, MARK = [.27, .24, .20], psi = new Float32Array(MH * MM * 3); let psiMie = -1;
function studs(air: Air, sunT: (h: number, mu: number, c: number) => number): void {
  if (psiMie === air.mie) return; psiMie = air.mie; const NT = 10, NP = 4, NS = 10, od = [0, 0, 0], L = [0, 0, 0], f = [0, 0, 0];
  for (let i = 0; i < MH; i++) for (let j = 0; j < MM; j++) {
    const r0 = RG + (i / (MH - 1)) ** 2 * 60 + .01, ms = -.3 + 1.3 * j / (MM - 1), ss = Math.sqrt(Math.max(0, 1 - ms * ms)); L.fill(0); f.fill(0);
    for (let a = 0; a < NT; a++) { const mu = -1 + (a + .5) * 2 / NT, si = Math.sqrt(1 - mu * mu), q = r0 * r0 * (mu * mu - 1) + RG * RG, mark = mu < 0 && q > 0, D = Math.min(400, mark ? -r0 * mu - Math.sqrt(q) : raySphere(r0, mu, RT));
      for (let b = 0; b < NP; b++) { const cp = Math.cos((b + .5) / NP * Math.PI), w = 1 / (NT * NP); od.fill(0);
        for (let k = 0; k < NS; k++) { const t0 = (k / NS) ** 2 * D, t1 = ((k + 1) / NS) ** 2 * D, t = (t0 + t1) / 2, dt = t1 - t0, r = Math.sqrt(r0 * r0 + t * t + 2 * r0 * mu * t), h = r - RG, smu = (ms * (r0 + t * mu) + t * si * cp * ss) / r, dR = Math.exp(-h / HR), dM = Math.exp(-h / HM), dO = Math.max(0, 1 - Math.abs(h - 25) / 15);
          for (let c = 0; c < 3; c++) { const sca = BR[c]! * dR + air.mie * air.mieAlbedo[c]! * dM, ext = BR[c]! * dR + air.mie * 1.11 * dM + OZ[c]! * dO, T = Math.exp(-(od[c]! + ext * dt * .5)); od[c]! += ext * dt; f[c]! += w * T * sca * dt; L[c]! += w * T * sca * dt * sunT(h, smu, c) / (4 * Math.PI); } }
        if (mark) { const smu = (ms * (r0 + D * mu) + D * si * cp * ss) / RG; if (smu > 0) for (let c = 0; c < 3; c++) L[c]! += w * Math.exp(-od[c]!) * MARK[c]! / Math.PI * smu * sunT(0, smu, c); } } }
    for (let c = 0; c < 3; c++) psi[(i * MM + j) * 3 + c] = L[c]! / (1 - Math.min(.95, f[c]!)); }
}
const psiAt = (h: number, mu: number, c: number): number => { const fi = Math.min(MH - 1.001, Math.sqrt(Math.max(0, h) / 60) * (MH - 1)), fj = Math.min(MM - 1.001, Math.max(0, (mu + .3) / 1.3 * (MM - 1))), i = fi | 0, j = fj | 0, u = fi - i, v = fj - j, k = (a: number, b: number): number => psi[(a * MM + b) * 3 + c]!; return (k(i, j) * (1 - v) + k(i, j + 1) * v) * (1 - u) + (k(i + 1, j) * (1 - v) + k(i + 1, j + 1) * v) * u; };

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
  studs(air, sunT);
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
          const sun = sunT(h, smu, c);
          S[c]! += T * dt * SOL[c]! * (sun * (sR * pR + sM * pM) + psiAt(h, smu, c) * (sR + sM));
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
