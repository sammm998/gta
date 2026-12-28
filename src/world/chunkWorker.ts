import { buildChunk } from './chunkBuild'; import type { CityBit } from './detail'; import { loadPacked } from './format'; import { buffers } from './meshbuild';
self.onmessage = async (e: MessageEvent<{ key: string; url: string; lod: number; doors: number[][]; x?: string; city?: CityBit; glyph: Float32Array }>) => {
  const { key, url, lod, doors, x, city, glyph } = e.data;
  try { const o = buildChunk(key, await loadPacked(url), lod, doors, x ? await loadPacked(x).catch(() => undefined) : undefined, city, glyph); const b = [...buffers(o.ground), ...buffers(o.decal), ...buffers(o.build), ...buffers(o.water), ...buffers(o.kit), ...buffers(o.text), ...(o.wires ? [(o.wires = o.wires.slice()).buffer] : []), o.h.buffer, o.props.buffer, o.trees.buffer, o.light.buffer, o.solids.buffer, o.decks.buffer, ...(o.surf ? [o.surf.buffer] : [])] as ArrayBuffer[]; (self as unknown as Worker).postMessage({ key, lod, o }, [...new Set(b)]); }
  catch (err) { (self as unknown as Worker).postMessage({ key, lod, error: String((err as Error).stack ?? err) }); }
};
