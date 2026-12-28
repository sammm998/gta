import { describe, expect, it } from 'vitest';
import { asHalf, fromHalf, halves, toHalf } from '../src/core/half';
describe('halvflyttal', () => {
  it('behåller värdet fram och tillbaka', () => { for (const v of [0, 1, -1, .1, .25, 2.5, 41, 1000]) expect(fromHalf(toHalf(v))).toBeCloseTo(v, v > 100 ? 0 : 2); });
  it('ger grafikkortet samma tal, inte bitarna som heltal', () => { const a = asHalf(halves(new Float32Array([41, .1, .25, 2.5]))); [41, .1, .25, 2.5].forEach((v, i) => expect(a[i]).toBeCloseTo(v, 2)); });
});
