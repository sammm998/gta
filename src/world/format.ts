/** Läser de binära filerna från tools/map/build.py: [u32 längd][JSON][data], gzippat. */
export interface Packed { meta: Record<string, unknown>; a: Record<string, Float32Array | Uint8Array | Int8Array | Uint16Array | Int16Array | Uint32Array | Int32Array> }
const T = { f4: Float32Array, u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array } as const;
export async function gunzip(buf: ArrayBuffer): Promise<ArrayBuffer> {
  const u = new Uint8Array(buf); if (u[0] !== 0x1f || u[1] !== 0x8b) return buf; // servern kan redan ha packat upp
  return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
export function parsePacked(raw: ArrayBuffer): Packed {
  const n = new DataView(raw).getUint32(0, true); const h = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))) as { a: Record<string, [keyof typeof T, number, number]> };
  const base = 4 + n, a: Packed['a'] = {};
  for (const [k, [t, o, c]] of Object.entries(h.a)) a[k] = new T[t](raw, base + o, c);
  return { meta: h as unknown as Record<string, unknown>, a };
}
export async function loadPacked(url: string): Promise<Packed> {
  /* ett svar som aldrig kommer räknas som fel, så att det går att försöka igen */ const r = await fetch(url, typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal ? { signal: AbortSignal.timeout(45000) } : undefined); if (!r.ok) throw new Error(`${url}: ${r.status}`); return parsePacked(await gunzip(await r.arrayBuffer()));
}
/** Markmaterial, samma ordning som i build.py + egna. */
export const M = { ROAD: 0, LOT: 1, WALK: 2, PLAZA: 3, GRASS: 4, GRAVEL: 5, DESERT: 6, MEDIAN: 7, POOL: 8, SAND: 9, GREEN: 10, RUNWAY: 11, BALLAST: 12, WATER: 13, PATH: 14, FIELD: 15, DIRT: 16, CURB: 17, CONC: 18, BARRIER: 19, METAL: 20, CLIFF: 21, /* gatsten */ SETT: 22, /* målat stål */ STAL: 23, /* betongrännan i Los Angeles River och vattenranden i mitten (tools/map/flod.py) */ KANAL: 24, RANN: 25 } as const;
export const P = { LAMP: 0, LAMP2: 1, SIGNAL: 2, STOP: 3, HYDRANT: 4, BIN: 5, BENCH: 6, BUS: 7, POLE: 8, TOWER: 9, UTIL: 10, SPEED: 11, NAME: 12, BOLLARD: 13, NEWS: 14, BILL: 15, PARKED: 16, ATM: 17, CONE: 18, PALMLIGHT: 19, /* New York och Los Angeles (tools/map/gator.py) */ SOPOR: 22, VAGN: 23, BREV: 24, CYKEL: 25, GRIND: 26, /* kafébord på torgen, det andra med parasoll */ BORD: 27, BORD2: 28 } as const;
export const TREE = { PALM: 0, DATE: 1, MESQ: 2, PINE: 3, SHRUB: 4, AGAVE: 5, JOSH: 6, CREO: 7, ROCK: 8, CACT: 9, OLEA: 10, PLAT: 11, LOCUST: 12, EK: 13, HOG: 14, JAC: 15, FIK: 16 } as const;
