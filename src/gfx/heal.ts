/** Skydd mot svart skärm. Går något fel mitt i en ritning står three kvar i ett halvfärdigt läge: slutbilden ritas då på fel ställe för alltid och skärmen blir svart.
 *  Här sparas läget före varje bildruta. Vid ett fel läggs allt tillbaka, så att bara den rutan går förlorad. */
import type { Camera, Scene, WebGPURenderer } from 'three/webgpu'; import { SLIM } from './slim';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
export const HEAL = { /** får veta vad som gick fel */ tell: (_m: string): void => { /* sätts av vakten */ }, /** räddade bildrutor totalt och i rad */ saved: 0, row: 0, /** föremål som gett fel */ objects: 0 };
const PRIV = ['_callDepth', '_currentRenderContext', '_currentRenderObjectFunction', '_handleObjectFunction', '_currentRenderBundle', '_currentSourceMaterial', '_renderObjectFunction', '_mrt', '_compilationPromises'] as const;
const OPEN = ['autoClear', 'autoClearColor', 'autoClearDepth', 'autoClearStencil', 'opaque', 'transparent', 'toneMapping', 'toneMappingExposure', 'outputColorSpace', 'dithering', 'lighting', 'contextNode'] as const;
export const errText = (e: unknown): string => { const x = e as Error | undefined, at = String(x?.stack ?? '').split('\n').slice(1, 4).map(s => s.trim().replace(/^at /, '').replace(/https?:\/\/[^/\s]+\//g, '')).join(' < '); return `${x?.message ?? String(e)} @ ${at}`.slice(0, 420); };
/** Kör f. Blir det fel läggs renderarens och scenens läge tillbaka. Svarar false om rutan gick förlorad. */
export function safe(r: WebGPURenderer, scene: Scene, cam: Camera | null, f: () => void): boolean {
  const R = r as N, a = PRIV.map(k => R[k]), b = OPEN.map(k => R[k]), rt = R._renderTarget, face = R._activeCubeFace, mip = R._activeMipmapLevel, xr = R.xr?.enabled, om = scene.overrideMaterial, bg = scene.background, bn = (scene as N).backgroundNode, nm = scene.name, mask = cam?.layers.mask, fr = R._nodes?.nodeFrame, id = fr?.renderId, stack = R.lighting?._cache?.length ?? 0;
  try { f(); HEAL.row = 0; return true; } catch (e) {
    PRIV.forEach((k, i) => { R[k] = a[i]; }); OPEN.forEach((k, i) => { if (R[k] !== b[i]) R[k] = b[i]; }); R._renderTarget = rt; R._activeCubeFace = face; R._activeMipmapLevel = mip; if (R.xr) R.xr.enabled = xr;
    scene.overrideMaterial = om; scene.background = bg; (scene as N).backgroundNode = bn; scene.name = nm; if (cam) cam.layers.mask = mask!; if (fr) fr.renderId = id; if (R.lighting?._cache) R.lighting._cache.length = stack; SLIM.forget(); HEAL.saved++; HEAL.row++; HEAL.tell(`frame: ${errText(e)}`); return false;
  }
}
