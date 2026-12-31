/** Målningarna: varje hotells fyra bilder måste finnas som fil, och varje fil måste stå i ASSETS.md. */
import { existsSync, readFileSync } from 'node:fs'; import { describe, expect, it } from 'vitest'; import { hangOf, LAYERS_USED } from '../src/world/konst';
describe('målningar', () => {
  it('alla bilder som används finns', () => { expect(LAYERS_USED.filter(n => !existsSync(`public/tex/konst/${n}.ktx2`))).toEqual([]); });
  it('alla står i ASSETS.md', () => { const s = readFileSync('ASSETS.md', 'utf8'); expect(LAYERS_USED.filter(n => !s.includes('`' + n + '`'))).toEqual([]); });
  it('fyra olika bilder per hotell', () => { for (const id of ['venetian', 'caesars', 'paris', 'bellagio', 'luxor', 'okänt']) expect(new Set(hangOf(id)).size, id).toBe(4); });
});
