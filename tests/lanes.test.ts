import { describe, expect, it } from 'vitest'; import { laneC, Lanes } from '../src/game/lanes'; import type { Edge } from '../src/game/nav';
const E = (o: Partial<Edge>): Edge => ({ i: 0, a: 0, b: 1, cls: 4, ow: false, f: 2, bk: 2, ctr: false, inside: false, ca: 0, cb: 0, pa: 0, pb: 0, name: 0, w: 15, L: 100, sp: 15, lw: 3.5, sr: .5, sl: .5, ta: 0, tb: 0, p0: 0, p1: 2, ...o });
describe('körfält', () => {
  it('kör på höger sida åt båda hållen', () => { const e = E({}); expect(laneC(e, 1, 0)).toBeCloseTo(1.75); expect(laneC(e, 1, 1)).toBeCloseTo(5.25); expect(laneC(e, 0, 0)).toBeCloseTo(-1.75); expect(laneC(e, 0, 1)).toBeCloseTo(-5.25); });
  it('enkelriktad gata: filerna ligger inom vägbredden', () => { const e = E({ ow: true, f: 4, bk: 0, w: 15, sl: .4 }); for (let k = 0; k < 4; k++) expect(Math.abs(laneC(e, 1, k)) + 1.75).toBeLessThanOrEqual(7.5); });
  it('svängfil i mitten', () => { const e = E({ ctr: true, w: 18.5 }); expect(laneC(e, 1, -1)).toBeCloseTo(0); });
  it('vänstersväng bara från vänster fil, höger från höger', () => { expect(Lanes.fits(1, 0, 3, false)).toBe(true); expect(Lanes.fits(1, 2, 3, false)).toBe(false); expect(Lanes.fits(2, 2, 3, false)).toBe(true); expect(Lanes.fits(2, 0, 3, false)).toBe(false); expect(Lanes.fits(0, 1, 3, false)).toBe(true); });
});
