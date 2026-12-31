/** Den upphöjda tunnelbanan i New York: alla kvarter med stationer byggs utan fel, perrongerna går att stå på, tågen följer banan och stannar vid stationerna. */
import { beforeAll, describe, expect, it, vi } from 'vitest'; import { existsSync, readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib';
process.env.STAD = 'nyc'; const F = 'public/nyc/x/bana.json';
describe.skipIf(!existsSync(F))('högbanan', () => {
  const D = JSON.parse(readFileSync(F, 'utf8')) as { lines: { p: number[]; st: [number, string, number, number][] }[]; stops: [string, number, number, number, number, [number, number] | null, number[] | null][] };
  let build: typeof import('../src/world/chunkBuild').buildChunk, unpack: typeof import('../src/world/format').parsePacked;
  beforeAll(async () => { vi.resetModules(); ({ buildChunk: build } = await import('../src/world/chunkBuild')); ({ parsePacked: unpack } = await import('../src/world/format')); });
  it('stationer: byggs, har golv i rätt höjd och en väg upp', () => {
    expect(D.stops.length).toBeGreaterThan(150); const K = new Map<string, number[]>(); D.stops.forEach((s, i) => { const k = `${Math.floor(s[1] / 500)}_${Math.floor(s[3] / 500)}`; K.set(k, [...(K.get(k) ?? []), i]); }); let utan = 0; const fel: string[] = [];
    const cache = new Map<string, number[][]>(), decks = (k: string): number[][] => { let d = cache.get(k); if (d) return d; d = []; const f = `public/nyc/c/${k}.bin`; if (existsSync(f)) { const b = gunzipSync(readFileSync(f)), o = build(k, unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer)), [cx, cz] = k.split('_').map(Number) as [number, number]; for (let j = 0; j < o.decks.length; j += 11) { const q = Array.from(o.decks.slice(j, j + 11)); for (const e of [0, 3, 5, 8]) { q[e]! += cx * 500; q[e + 1]! += cz * 500; } d.push(q); } } cache.set(k, d); return d; };
    const inne = (d: number[][], s: (typeof D.stops)[number]): boolean => d.some(q => { const P = [[q[0]!, q[1]!], [q[3]!, q[4]!], [q[8]!, q[9]!], [q[5]!, q[6]!]]; let n = 0; for (let a = 0; a < 4; a++) { const A = P[a]!, B = P[(a + 1) % 4]!; n += Math.sign((B[0]! - A[0]!) * (s[3] - A[1]!) - (B[1]! - A[1]!) * (s[1] - A[0]!)); } return Math.abs(n) === 4 && Math.abs(q[2]! - s[2]) < .1; });
    /* perrongen ligger i kvarteret där dess mitt finns; är den böjd kan det vara grannens */
    for (const [k, L] of K) { const [cx, cz] = k.split('_').map(Number) as [number, number]; expect(existsSync(`public/nyc/c/${k}.bin`), k).toBe(true); for (const i of L) { const s = D.stops[i]!; if (!inne(decks(k), s) && ![[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => inne(decks(`${cx + a!}_${cz + b!}`), s))) fel.push(`${s[0]} ${k}`); if (!s[5] && !s[6]) utan++; } }
    expect(fel).toEqual([]); expect(utan).toBeLessThanOrEqual(3);
  }, 120000);
  it('tågen: jämn fart, stannar vid varje station', async () => {
    const { Subway } = await import('../src/world/subway'); vi.stubGlobal('fetch', async () => ({ ok: true, json: async () => D })); const s = new Subway({ terrain: { height: () => 0 } }); await s.init(); vi.unstubAllGlobals(); expect(s.lines.length).toBe(D.lines.length);
    for (const l of s.lines) { let d0 = 0, stopp = new Set<number>(); for (let t = 0; t < l.T; t += .5) { const [d, v, st] = l.at(t); expect(d).toBeGreaterThanOrEqual(d0 - .01); expect(d - d0).toBeLessThan(t ? 8 : 200); expect(v).toBeLessThanOrEqual(15.6); if (st >= 0) { stopp.add(st); expect(Math.abs(d - l.st[st]![0])).toBeLessThan(75); } d0 = d; } expect(stopp.size).toBe(l.st.length); stopp = new Set(); }
  }, 60000);
});
