import { describe, expect, it } from 'vitest'; import { Auto, guess, STEPS } from '../src/core/auto';
const run = (a: Auto, s: number, fps: () => number, cpu = .2) => { let t = 0; while (t < s) { const d = 1 / fps(); a.frame(d, d * cpu); t += d; } };
describe('automatisk grafik', () => {
  it('gissar nivå', () => { expect(guess('nvidia', 'lovelace', 16, true)).toBe('high'); expect(guess('intel', 'gen-12lp', 8, true)).toBe('low'); expect(guess('apple', 'common-3', 8, true)).toBe('medium'); expect(guess('', '', 8, false)).toBe('low'); });
  it('sänker upplösningen tills det flyter och höjer igen när det finns kraft', () => { const a = new Auto(() => { }, () => { }); run(a, 30, () => Math.min(60, 24 / a.k ** 2)); expect(a.k).toBeLessThan(.85); expect(a.fps).toBeGreaterThan(36); run(a, 200, () => 60); expect(a.i).toBe(0); });
  it('minskar folk och trafik när processorn är flaskhalsen', () => { let l = 0; const a = new Auto(() => { }, v => { l = v; }); run(a, 20, () => 30 + l * 8, .9); expect(l).toBeGreaterThan(0); expect(a.i).toBe(0); });
  it('säger till när datorn inte orkar', () => { let h = 0; const a = new Auto(() => { }, () => { }); a.onHeavy = () => { h++; }; run(a, 60, () => 15); expect(h).toBeGreaterThan(0); });
  it('tar tillbaka den skarpa bilden när lägre upplösning inte hjälper', () => { let l = 0; const a = new Auto(() => { }, v => { l = v; }); run(a, 60, () => 25); expect(a.i).toBe(0); expect(l).toBe(0); expect(STEPS[a.i]).toBe(1); });
  it('bryr sig inte om enstaka laddningshack', () => { const a = new Auto(() => { }, () => { }); for (let i = 0; i < 900; i++) a.frame(i % 90 ? 1 / 60 : .5, .002); expect(a.i).toBe(0); });
});
import { fromHalf, toHalf } from '../src/core/half';
describe('halvflyttal', () => { it('går fram och tillbaka', () => { for (const v of [0, 1, -2, .5, .001, 1234, 6.1e-5, 1e-6, -311.5]) expect(Math.abs(fromHalf(toHalf(v)) - v)).toBeLessThan(Math.abs(v) * .001 + 1e-7); expect(fromHalf(toHalf(1e9))).toBe(65504); }); });
