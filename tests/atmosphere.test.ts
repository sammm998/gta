import { describe, expect, it } from 'vitest';
import { sunPosition, sunVector, ll2xz, xz2ll } from '../src/core/geo';
import { DRY, LUT_H, LUT_W, sampleLut, skyLut, sunLight } from '../src/world/atmosphere';
const D = 180 / Math.PI;
describe('sol över Las Vegas', () => {
  it('står högst ca 12:45 sommartid och 77 grader vid midsommar', () => {
    let best = -9, at = 0; for (let h = 10; h < 16; h += 1 / 60) { const e = sunPosition(2026, 6, 21, h).elevation; if (e > best) { best = e; at = h; } }
    expect(best * D).toBeGreaterThan(77); expect(best * D).toBeLessThan(77.6); expect(at).toBeGreaterThan(12.5); expect(at).toBeLessThan(12.85);
  });
  it('går ner i väster vid 19-tiden i oktober-ish och azimut stämmer', () => {
    const p = sunPosition(2026, 9, 22, 18.7); expect(Math.abs(p.elevation * D)).toBeLessThan(2.5); expect(p.azimuth * D).toBeGreaterThan(265); expect(p.azimuth * D).toBeLessThan(275);
    expect(sunVector(p.elevation, p.azimuth)[0]).toBeLessThan(-0.9);
  });
  it('projektionen är reversibel', () => { const [x, z] = ll2xz(36.17, -115.14); const [a, b] = xz2ll(x, z); expect(a).toBeCloseTo(36.17, 9); expect(b).toBeCloseTo(-115.14, 9); expect(z).toBeLessThan(0); });
});
describe('atmosfär', () => {
  const l = new Float32Array(LUT_W * LUT_H * 4);
  it('ger blå himmel och vit sol på dagen, varm sol på kvällen', () => {
    skyLut(1.2, DRY, l); const z = sampleLut(l, 2, 1.2); console.log('zenit mitt på dagen', z, 'horisont', sampleLut(l, 2, .03)); expect(z[2]).toBeGreaterThan(z[0] * 2); expect(z[2]).toBeGreaterThan(2); expect(z[2]).toBeLessThan(25);
    const n = sunLight(1.2, DRY); expect(n[1]).toBeGreaterThan(90);
    const e = sunLight(.07, DRY); console.log('sol dag', n, 'kväll', e); expect(e[0]).toBeGreaterThan(e[2] * 3);
    skyLut(.05, DRY, l); console.log('kväll mot solen', sampleLut(l, .1, .06), 'från solen', sampleLut(l, 3, .06)); skyLut(-.1, DRY, l); console.log('skymning', sampleLut(l, .1, .06), sampleLut(l, 3, 1));
  });
});
