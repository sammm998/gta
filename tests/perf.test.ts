import { describe, expect, it } from 'vitest'; import { tidy } from '../server/perf.mjs';
describe('fartrapport', () => {
  it('släpper bara igenom kända fält', () => { const o = tidy(JSON.stringify({ fps: 41, gpu: 12, vendor: 'intel', name: 'hemlig', hit: ['300:rum', 'x'.repeat(500)] }))!; expect(o.fps).toBe(41); expect(o).not.toHaveProperty('name'); expect((o.hit as string[])[1]!.length).toBe(60); });
  it('avvisar skräp', () => { expect(tidy('hej')).toBeNull(); expect(tidy('{}')).toBeNull(); expect(tidy('null')).toBeNull(); });
  it('tar bort radbrytningar', () => { expect((tidy(JSON.stringify({ fps: 1, err: ['a\nPERF b'] }))!.err as string[])[0]).toBe('a PERF b'); });
});
