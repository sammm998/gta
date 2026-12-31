/** Laddar målningarna till hotellet man går in i. Fyra lager i ett texturfält, bara de som hotellet har; de förra släpps. Lager 4–6 är spelautomaternas bilder (tools/assets/automater.cjs). */
import type { CompressedTexture, Texture, WebGPURenderer } from 'three/webgpu'; import { ktx2, stack } from './textures'; import { setPictures } from './roommat'; import { hangOf } from '../world/konst';
let now = '', shown: Texture | null = null, job: Promise<void> = Promise.resolve();
/** Hänger upp hotellets tavlor. Klart när bilderna är inlagda; går något fel hänger de förra kvar. */
export function hang(r: WebGPURenderer, id: string): Promise<void> {
  const L = hangOf(id), key = L.join(); if (key === now) return job; now = key;
  return job = (async () => { try { const f = await Promise.all([...L, 'spel', 'spel2', 'spel3'].map(n => ktx2(r).loadAsync(`/tex/konst/${n}.ktx2`) as Promise<CompressedTexture>)); if (now !== key) return; const t = stack(f, true); t.name = 'tavlor'; t.anisotropy = 4; const old = shown; setPictures(shown = t); if (old) setTimeout(() => old.dispose(), 4000); } catch (e) { if (now === key) now = ''; console.warn('tavlor', e); } })();
}
