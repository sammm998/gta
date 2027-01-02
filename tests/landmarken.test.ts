/** Landmärkena i New York och Los Angeles: byggs utan ogiltiga tal, ligger där kartan säger och blir inte för tunga. Ramper till flytbryggor. */
import { readFileSync, existsSync } from 'fs'; import { describe, expect, it, vi } from 'vitest'; import type { Mesh } from 'three';
/* statyerna är modellfiler som bara kan läsas i webbläsaren */ vi.mock('../src/gfx/models', async orig => ({ ...await orig<object>(), loadModel: () => new Promise(() => {}) }));
const tom = new Proxy(function () {}, { get: (_t, k) => k === 'measureText' ? (q: string) => ({ width: q.length * 60 }) : k === Symbol.toPrimitive ? () => 0 : k === 'length' ? 0 : tom, apply: () => tom, set: () => true }) as never; (globalThis as { document?: unknown }).document ??= { createElement: () => tom };
const { STADSMARKEN } = await import('../src/world/stadsmarken');
const B = STADSMARKEN as unknown as Record<string, (l: never, m: never) => { group: { traverse: (f: (o: Mesh) => void) => void }; near: { traverse: (f: (o: Mesh) => void) => void }; solids: number[]; ox: number; oy: number; oz: number }>;
describe.each(['nyc', 'la'])('landmärken i %s', stad => {
  const D = JSON.parse(readFileSync(`public/${stad}/hotels.json`, 'utf8')) as { landmarks: { id: string; k: string; x: number; z: number }[] };
  it.each(D.landmarks.map(l => [l.id, l] as const))('%s', (_id, l) => {
    const b = B[l.k]!(l as never, { build: {} } as never); let n = 0, fel = 0; const sett = new Set<unknown>(); for (const g of [b.group, b.near]) g.traverse(o => { if (!o.isMesh || sett.has(o)) return; sett.add(o); const p = o.geometry.getAttribute('position').array, q = o.geometry.getAttribute('normal').array; for (let i = 0; i < p.length; i++) if (!Number.isFinite(p[i]!) || !Number.isFinite(q[i]!)) fel++; n += (o.geometry.index?.count ?? p.length / 3) / 3; });
    /* smådelar som bara ritas nära: räkna den plats där flest syns samtidigt */ const B2 = (b as unknown as { bitar?: { m: { traverse: (f: (o: Mesh) => void) => void }; x: number; z: number; r: number }[] }).bitar ?? [], tri = (g: { traverse: (f: (o: Mesh) => void) => void }) => { let q = 0; g.traverse(o => { if (o.isMesh) q += (o.geometry.index?.count ?? 0) / 3; }); return q; }; if (B2.length) n += Math.max(...B2.map(c => B2.reduce((q, o) => q + (Math.hypot(o.x - c.x, o.z - c.z) < o.r ? tri(o.m) : 0), 0))) - B2.reduce((q, o) => q + tri(o.m), 0);
    expect(fel, 'ogiltiga tal').toBe(0); expect(n).toBeGreaterThan(20); /* piren har bergochdalbana, pariserhjul, karusell och elva hus */ expect(n, 'trianglar').toBeLessThan(l.id === 'pier' ? 390000 : 150000); expect(b.solids.every(Number.isFinite)).toBe(true);
  });
});
describe.each(['nyc', 'la'])('ramper i %s', stad => {
  const f = `public/${stad}/aero.json`, D = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as { gang?: number[][]; piers: { p: number[]; w: number }[] } : { piers: [] };
  it('går från land till en brygga', () => { const G = D.gang ?? []; expect(G.length).toBeGreaterThan(20); let bra = 0; for (const [ax, az, bx, bz] of G as [number, number, number, number][]) { const L = Math.hypot(bx - ax, bz - az); expect(L).toBeGreaterThan(5); expect(L).toBeLessThan(27); let d = 1e9; for (const p of D.piers) if (p.w) for (let i = 0; i + 3 < p.p.length; i += 2) { const x = p.p[i]!, z = p.p[i + 1]!, dx = p.p[i + 2]! - x, dz = p.p[i + 3]! - z, t = Math.max(0, Math.min(1, ((bx - x) * dx + (bz - z) * dz) / (dx * dx + dz * dz || 1))); d = Math.min(d, Math.hypot(bx - x - dx * t, bz - z - dz * t) - p.w / 2); } if (d < 1.4) bra++; } expect(bra / G.length).toBeGreaterThan(.95); });
});
describe('butikerna i Los Angeles landmärken', () => {
  const S = (JSON.parse(readFileSync('public/la/shops.json', 'utf8')) as { shops: { id: string; name: string; y: number; door: number[] }[] }).shops.filter(q => !q.id.startsWith('museet_')), M = (JSON.parse(readFileSync('public/la/hotels.json', 'utf8')) as { landmarks: { id: string; y: number }[] }).landmarks;
  it('väggens hål ligger precis vid butikens dörr och golv', async () => {
    const { OV_DORR } = await import('../src/world/la10'), { FN_DORR } = await import('../src/world/la11'), { WL_DORR } = await import('../src/world/la12'), { PIR_DORR } = await import('../src/world/la'), WY = M.find(l => l.id === 'wiltern')!.y, PY = 6.43 - M.find(l => l.id === 'pier')!.y, D = [...OV_DORR.map(d => ['ovation', d] as const), ...FN_DORR.map(d => ['fnbank', d] as const), ...WL_DORR.map(([x, z, nx, nz, y]) => ['wiltern', [x, z, nx, nz, y - WY]] as const), ...PIR_DORR.map(([x, z, nx, nz]) => ['pier', [x!, z!, nx!, nz!, PY]] as const)]; expect(S.length).toBe(D.length);
    for (const [i, s] of S.entries()) { const [id, [x, z, nx, nz, y]] = D[i]!, L = M.find(l => l.id === id)!; expect(Math.hypot(s.door[0]! - x, s.door[1]! - z), s.name).toBeLessThan(.1); expect(Math.hypot(s.door[2]! - nx, s.door[3]! - nz), s.name).toBeLessThan(.01); expect(Math.abs(s.y - L.y - y), s.name).toBeLessThan(.06); }
  });
});
describe('museernas dörrar', () => {
  for (const stad of ['nyc', 'la']) { const S = (JSON.parse(readFileSync(`public/${stad}/shops.json`, 'utf8')) as { shops: { id: string; y: number; door: number[] }[] }).shops.filter(q => q.id.startsWith('museet_')), M = (JSON.parse(readFileSync(`public/${stad}/hotels.json`, 'utf8')) as { landmarks: { id: string; k: string; x: number; y: number; z: number }[] }).landmarks, HOR: Record<string, string> = { museet_met: 'metmuseum', museet_brooklyn: 'brooklynmuseum', museet_getty: 'getty', museet_broad: 'bikakan' };
    it.each(S.map(s => [s.id, s] as const))('%s är öppen genom husets vägg', (id, s) => { const l = M.find(q => q.id === HOR[id])!, b = B[l.k]!(l as never, { build: {} } as never), [x, z, nx, nz] = s.door as [number, number, number, number], q = b.solids, mitt: number[] = [], sidan: number[] = [], y = s.y + 1 - b.oy; expect(q.length).toBeGreaterThan(20);
      const korsar = (ax: number, az: number, bx: number, bz: number, i: number): boolean => { const X = q[i]!, Z = q[i + 1]!, U = q[i + 2]!, V = q[i + 3]!, d = (px: number, pz: number, rx: number, rz: number, tx: number, tz: number) => (rx - px) * (tz - pz) - (rz - pz) * (tx - px); return d(X, Z, U, V, ax, az) * d(X, Z, U, V, bx, bz) < 0 && d(ax, az, bx, bz, X, Z) * d(ax, az, bx, bz, U, V) < 0; };
      for (let i = 0; i < q.length; i += 6) if (q[i + 4]! < y && q[i + 5]! > y) for (const t of [-2.5, 0, 2.5, -7, 7]) { const ox = x + nz * t - b.ox, oz = z - nx * t - b.oz; if (korsar(ox + nx * 2, oz + nz * 2, ox - nx * 2, oz - nz * 2, i)) (Math.abs(t) < 5 ? mitt : sidan).push(i); } expect(mitt, 'vägg mitt i dörren').toEqual([]); expect(sidan.length, 'vägg bredvid dörren').toBeGreaterThan(0); }); }
});
describe('fasadens höjd', () => {
  it('når alltid väggens topp, annars saknas fönster på de övre våningarna', async () => {
    const { HB } = await import('../src/world/hotelkit'), b = new HB(0, 0, 0, 1); b.wall([[0, 0], [0, 20], [20, 20], [20, 0]], 30, 80, 0, 50, 30); b.wall([[0, 0], [0, 20], [20, 20], [20, 0]], 30, 80, 0);
    const { at, n } = b.fac; expect(n).toBeGreaterThanOrEqual(32); for (let i = 0; i < n; i++) expect(at[i * 4 + 2]).toBe(50);
  });
});
describe('torg och gårdar', () => {
  it('stengolv och gräs får sin egen yta, bara grusade tak ser ut som tak', async () => {
    const { HB } = await import('../src/world/hotelkit'), { yta } = await import('../src/world/nyc'), { TEX } = await import('../src/gfx/textures'), R: [number, number][] = [[0, 0], [0, 9], [9, 9], [9, 0]];
    const del = (lager: number): number => { const b = new HB(0, 0, 0, 1); b.roof(R, 1, yta('a8a8a8', lager, 0)); return b.fac.at[3]!; }; expect(del(TEX.tiles)).toBe(7); expect(del(TEX.grass)).toBe(7); expect(del(TEX.gravconc)).toBe(1);
  });
});
