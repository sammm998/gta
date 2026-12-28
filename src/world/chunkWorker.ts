import { buildChunk } from './chunkBuild'; import { loadPacked } from './format'; import { buffers } from './meshbuild';
self.onmessage = async (e: MessageEvent<{ key: string; url: string; lod: number; doors: number[][] }>) => {
  const { key, url, lod, doors } = e.data;
  try { const o = buildChunk(key, await loadPacked(url), lod, doors); const b = [...buffers(o.ground), ...buffers(o.decal), ...buffers(o.build), ...buffers(o.water), o.h.buffer, o.props.buffer, o.trees.buffer, o.light.buffer, o.solids.buffer, o.decks.buffer, ...(o.surf ? [o.surf.buffer] : [])] as ArrayBuffer[]; (self as unknown as Worker).postMessage({ key, lod, o }, [...new Set(b)]); }
  catch (err) { (self as unknown as Worker).postMessage({ key, lod, error: String((err as Error).stack ?? err) }); }
};
