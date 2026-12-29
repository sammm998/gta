import { expect, it } from 'vitest';
import { MAXZ, setZones, zoneBox } from '../src/gfx/roommat';
import type { Zone } from '../src/gfx/roommat';
const z = (x0: number, x1: number): Zone => ({ x0, x1, z0: 0, z1: 9, y: 0, h: 4, sx: 2, sz: 2, E: 1, beam: 1, col: [1, 1, 1], tint: [1, 1, 1], amb: .2 });
/* En tom ljuszon som ligger i rummet gör figurer som råkar stå i den helsvarta. Det hände i varje butiksdörr. */
it('tomma ljuszoner ligger aldrig i rummet', () => {
  const inne = (): number => { let n = 0; for (let i = 0; i < MAXZ; i++) { const b = zoneBox(i); if (Math.abs(b.x) < 5000) n++; expect(b.z).toBeGreaterThan(b.x); expect(b.w).toBeGreaterThan(b.y); } return n; };
  expect(inne()).toBe(0); setZones([z(-5, 5), z(-2, 2), z(3, 4)]); expect(inne()).toBe(3); setZones([z(-5, 5)]); expect(inne()).toBe(1);
});
