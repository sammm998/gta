import { describe, expect, it } from 'vitest'; import { readFileSync } from 'fs'; import { linqDorrar, linqTrad } from '../src/world/linq';
/** Butikerna på LINQ Promenade: dörrhålen i husen (linq.ts) och rummen bakom (shops.json, tools/map/linq.py) måste sitta på samma ställe. */
describe('LINQ Promenade', () => {
  it('dörrarna är lika i koden och i butikslistan', () => { const S = (JSON.parse(readFileSync('public/world/shops.json', 'utf8')) as { shops: { id: string; y: number; w: number; h: number; door: number[] }[] }).shops; for (const d of linqDorrar()) { const s = S.find(q => q.id === d.id)!; expect(s, d.id).toBeTruthy(); expect([s.door[0], s.door[1], s.door[2], s.door[3]]).toEqual([d.x, d.z, 0, d.nz]); expect(Math.abs(s.y - d.y)).toBeLessThan(.02); expect(Math.abs(s.w - d.w)).toBeLessThan(.11); expect(s.h).toBe(d.h); } });
  it('träden är lika', () => { const T = [...readFileSync('tools/map/linq.py', 'utf8').match(/^TRAD = \[(.*)\]$/m)![1]!.matchAll(/\((-?[\d.]+), (-?[\d.]+)\)/g)].map(m => [+m[1]!, +m[2]!]); expect(T).toEqual(linqTrad()); });
});
