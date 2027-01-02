import { describe, expect, it } from 'vitest'; import { DRY, LUT_W, LUT_H, sampleLut, skyLut, sunLight } from '../src/world/atmosphere';
/** Himlens färger mot uppmätta: horisonten är nästan vit på dagen (aldrig grön), högt upp klarblå, orange mot solen vid solnedgång. Vänster tal = rött, höger = blått, grönt = 1. */
const R = Math.PI / 180, farg = (el: number, ang: number, h: number): [number, number, number] => { const o = new Float32Array(LUT_W * LUT_H * 4); skyLut(el * R, DRY, o); const v = sampleLut(o, ang * R, h * R); return [v[0] / v[1], v[2] / v[1], v[1]]; };
describe('himlen', () => {
  it('horisonten är vit mitt på dagen', () => { for (const el of [30, 45, 60]) for (const a of [40, 90, 150]) { const [r, b] = farg(el, a, 1); expect(r, `rött ${el} ${a}`).toBeGreaterThan(.92); expect(r).toBeLessThan(1.12); expect(b, `blått ${el} ${a}`).toBeGreaterThan(.88); expect(b).toBeLessThan(1.15); } });
  it('högt upp är den klarblå och mörkare', () => { for (const el of [30, 60]) { const [r, b, l] = farg(el, 120, 45); expect(r).toBeGreaterThan(.55); expect(r).toBeLessThan(.75); expect(b).toBeGreaterThan(1.55); expect(b).toBeLessThan(2); expect(l).toBeLessThan(farg(el, 120, 1)[2] / 3); } });
  it('solnedgången är orange, skymningen blå', () => { const [r, b] = farg(1, 5, 1); expect(r).toBeGreaterThan(1.7); expect(b).toBeLessThan(.5); const s = farg(-5, 150, 45); expect(s[1]).toBeGreaterThan(1.7); expect(s[2]).toBeLessThan(.02); expect(farg(-5, 10, 4)[2]).toBeGreaterThan(s[2] * 3); });
  it('solen blir rödare när den sjunker', () => { const k = [60, 20, 5, 1].map(e => { const s = sunLight(e * R, DRY); return s[2] / s[0]; }); for (let i = 1; i < 4; i++) expect(k[i]!).toBeLessThan(k[i - 1]!); expect(k[0]!).toBeGreaterThan(.65); });
});
