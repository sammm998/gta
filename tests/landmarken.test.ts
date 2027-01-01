/** Landmärkena i New York och Los Angeles: byggs utan ogiltiga tal, ligger där kartan säger och blir inte för tunga. Ramper till flytbryggor. */
import { readFileSync, existsSync } from 'fs'; import { describe, expect, it, vi } from 'vitest'; import type { Mesh } from 'three';
/* statyerna är modellfiler som bara kan läsas i webbläsaren */ vi.mock('../src/gfx/models', async orig => ({ ...await orig<object>(), loadModel: () => new Promise(() => {}) }));
const tom = new Proxy(function () {}, { get: (_t, k) => k === 'measureText' ? (q: string) => ({ width: q.length * 60 }) : k === Symbol.toPrimitive ? () => 0 : k === 'length' ? 0 : tom, apply: () => tom, set: () => true }) as never; (globalThis as { document?: unknown }).document ??= { createElement: () => tom };
const { LA } = await import('../src/world/la'), { LA2 } = await import('../src/world/la2'), { LA3 } = await import('../src/world/la3'), { LA4 } = await import('../src/world/la4'), { NYC } = await import('../src/world/nyc'), { NYC2 } = await import('../src/world/nyc2'), { NYC3 } = await import('../src/world/nyc3');
const B = { ...NYC, ...NYC2, ...NYC3, ...LA, ...LA2, ...LA3, ...LA4 } as unknown as Record<string, (l: never, m: never) => { group: { traverse: (f: (o: Mesh) => void) => void }; near: { traverse: (f: (o: Mesh) => void) => void }; solids: number[] }>;
describe.each(['nyc', 'la'])('landmärken i %s', stad => {
  const D = JSON.parse(readFileSync(`public/${stad}/hotels.json`, 'utf8')) as { landmarks: { id: string; k: string; x: number; z: number }[] };
  it.each(D.landmarks.map(l => [l.id, l] as const))('%s', (_id, l) => {
    const b = B[l.k]!(l as never, { build: {} } as never); let n = 0, fel = 0; for (const g of [b.group, b.near]) g.traverse(o => { if (!o.isMesh) return; const p = o.geometry.getAttribute('position').array, q = o.geometry.getAttribute('normal').array; for (let i = 0; i < p.length; i++) if (!Number.isFinite(p[i]!) || !Number.isFinite(q[i]!)) fel++; n += (o.geometry.index?.count ?? p.length / 3) / 3; });
    expect(fel, 'ogiltiga tal').toBe(0); expect(n).toBeGreaterThan(50); expect(n, 'trianglar').toBeLessThan(220000); expect(b.solids.every(Number.isFinite)).toBe(true);
  });
});
describe.each(['nyc', 'la'])('ramper i %s', stad => {
  const f = `public/${stad}/aero.json`, D = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as { gang?: number[][]; piers: { p: number[]; w: number }[] } : { piers: [] };
  it('går från land till en brygga', () => { const G = D.gang ?? []; expect(G.length).toBeGreaterThan(20); let bra = 0; for (const [ax, az, bx, bz] of G as [number, number, number, number][]) { const L = Math.hypot(bx - ax, bz - az); expect(L).toBeGreaterThan(5); expect(L).toBeLessThan(27); let d = 1e9; for (const p of D.piers) if (p.w) for (let i = 0; i + 3 < p.p.length; i += 2) { const x = p.p[i]!, z = p.p[i + 1]!, dx = p.p[i + 2]! - x, dz = p.p[i + 3]! - z, t = Math.max(0, Math.min(1, ((bx - x) * dx + (bz - z) * dz) / (dx * dx + dz * dz || 1))); d = Math.min(d, Math.hypot(bx - x - dx * t, bz - z - dz * t) - p.w / 2); } if (d < 1.4) bra++; } expect(bra / G.length).toBeGreaterThan(.95); });
});
