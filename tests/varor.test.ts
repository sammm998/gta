import { existsSync } from 'node:fs'; import { describe, expect, it } from 'vitest'; import { GOODS } from '../src/game/goods'; import { STOCK } from '../src/game/stock'; import { HOMEPRICE } from '../src/game/homes'; import { glyph } from '../src/ui/glyphs';
/* Allt i shoppen (P) ska ha en bild: foto för fordon, kläder och hem, teckning för resten. */
describe('shoppens bilder', () => {
  it('fordon', () => { expect(STOCK.filter(s => !existsSync(`public/shop/${s.id}.webp`)).map(s => s.id)).toEqual([]); expect(STOCK.filter(s => !existsSync(`public/models/car/${s.id}.bin`)).map(s => s.id)).toEqual([]); });
  it('kläder', () => { expect(GOODS.filter(g => g.cat === 'klader' && !existsSync(`public/shop/kl_${g.id}.webp`)).map(g => g.id)).toEqual([]); });
  it('teckningar', () => { expect(GOODS.filter(g => g.cat !== 'klader' && !glyph(g.id)).map(g => g.id)).toEqual([]); });
  it('hem', () => { expect(Object.keys(HOMEPRICE).filter(h => !existsSync(`public/shop/hem_${h}.webp`))).toEqual([]); });
  it('inga dubbletter', () => { expect(new Set(STOCK.map(s => s.id)).size).toBe(STOCK.length); expect(new Set(GOODS.map(s => s.id)).size).toBe(GOODS.length); });
});
