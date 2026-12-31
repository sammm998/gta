/** Kvarterets smådelar delas i rutor: inget får försvinna, flyttas eller hamna i fel ruta. */
import { expect, it } from 'vitest'; import { rutor, type GeoData } from '../src/world/meshbuild'; import { Dk } from '../src/world/detail';
const yta = (g: GeoData): number => { let s = 0; const P = g.pos, I = g.idx; for (let i = 0; i < I.length; i += 3) { const q = [0, 1, 2].map(k => [P[I[i + k]! * 3]!, P[I[i + k]! * 3 + 1]!, P[I[i + k]! * 3 + 2]!]), u = [0, 1, 2].map(k => q[1]![k]! - q[0]![k]!), v = [0, 1, 2].map(k => q[2]![k]! - q[0]![k]!); s += Math.hypot(u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, u[0]! * v[1]! - u[1]! * v[0]!) / 2; } return s; };
it('smådelar delas i rutor utan att något försvinner', () => {
  const K = new Dk(); let r = 7; const R = (): number => (r = r * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 700; i++) { const big = i % 9 === 0; K.at(R() * 500, R() * 30, R() * 500, R() * 6).c('8a4f2f', R()).box(0, 0, 0, big ? 9 : .2 + R(), .5, .4).cyl(1, 0, 0, 1, .1); }
  const g = K.g.out(), L = rutor(g), n = L.reduce((a, q) => a + q.idx.length, 0); expect(n).toBe(g.idx.length); expect(L.length).toBe(17); expect(Math.abs(L.reduce((a, q) => a + yta(q), 0) / yta(g) - 1)).toBeLessThan(1e-4);
  for (const q of L) { let m = 0; for (const i of q.idx) m = Math.max(m, i); expect(m).toBe(q.pos.length / 3 - 1); expect(q.at.length).toBe(q.pos.length / 3 * 4); expect(q.ex!.length).toBe(q.pos.length); if (!q.stor) expect(q.sph![3]).toBeLessThan(110); }
});
