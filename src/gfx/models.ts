/** Laddar GLB (meshopt + KTX2) och gör om materialen så att stadsljus, väta och vind fungerar på dem. */
import { cutInside } from './roommat';
import { BufferGeometry, InstancedBufferAttribute, Mesh, MeshStandardNodeMaterial, type CompressedTexture, type Material, type MeshStandardMaterial, type WebGPURenderer } from 'three/webgpu';
import { attribute, dot, float, fract, max, mix, normalWorld, positionGeometry, positionLocal, positionView, screenCoordinate, sin, smoothstep, texture, uniform, vec2, vec3, vec4, uv } from 'three/tsl';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { ktx2 } from './textures'; import { G } from './globals'; import { cityE, matte, type N } from './worldmat';
export interface Part { geo: BufferGeometry; mat: Material } export type Lods = Part[][];
let loader: GLTFLoader | undefined; let R: WebGPURenderer; export const setModelRenderer = (r: WebGPURenderer): void => { R = r; };
/** Hämtar en packad bild (KTX2). */ export const bild = (url: string): Promise<CompressedTexture> => ktx2(R).loadAsync(url) as Promise<CompressedTexture>;
export const gltf = (): GLTFLoader => { if (!loader) { loader = new GLTFLoader(); loader.setKTX2Loader(ktx2(R)); loader.setMeshoptDecoder(MeshoptDecoder); } return loader; };
/** Nodmaterial från ett vanligt glTF-material. sway = vindrörelse (lövverk), inst = har per-instans-attributet aI. */
export function convert(m0: Material, sway = 0, inst = false): MeshStandardNodeMaterial {
  const s = m0 as MeshStandardMaterial, m = new MeshStandardNodeMaterial(); m.userData.src = m0; m.name = s.name || 'modell'; if (s.alphaTest) { matte(m, .16); /* på håll tunnas kronorna ut av ett brus som TRAA jämnar till mjuka kanter, i stället för hårda klumpar */ const p = (screenCoordinate as N).xy.add((G.leaf as N).x), n = fract(fract(dot(p, vec2(.06711056, .00583715))).mul(52.9829189)) as N; m.alphaTestNode = mix(float(s.alphaTest), n.mul(.54).add(.18), smoothstep(22, 90, (positionView as N).z.negate()).mul((G.leaf as N).y)) as never; } m.side = s.side; m.alphaTest = s.alphaTest; m.transparent = false; if (s.normalMap) { m.normalMap = s.normalMap; m.normalScale.copy(s.normalScale); }
  const base: N = s.map ? texture(s.map, uv()) : vec4(1, 1, 1, 1); let c: N = (uniform(s.color) as N).mul(base.rgb); const vc = s.vertexColors ? attribute('color', 'vec4') as N : null; if (vc) c = c.mul(vc.rgb); if (inst) { const a = attribute('aI', 'vec4') as N; c = c.mul(a.xyz); }
  c = c.mul(mix(float(1), float(.7), G.wet as N)); m.colorNode = vec4(c, base.a); if (s.roughnessMap) { const arm = texture(s.roughnessMap, uv()) as N; m.roughnessNode = max(arm.g.mul(s.roughness).mul(mix(float(1), float(.6), G.wet as N)), .05); m.metalnessNode = arm.b.mul(s.metalness); m.aoNode = arm.r; } else { m.roughnessNode = float(s.roughness); m.metalnessNode = float(s.metalness); }
  let e: N = cityE(c, normalWorld.y, normalWorld); if (s.emissiveMap) e = e.add((texture(s.emissiveMap, uv()) as N).rgb.mul((uniform(s.emissive) as N)).mul((G.lamp as N).mul(4))); if (vc) e = e.add(c.mul(max(vc.a.sub(.6), 0)).mul((G.lamp as N).mul(6).mul(G.night as N).add(.3))); if (m.alphaTest) e = e.add(c.mul(vec3(G.sunCol as N)).mul(max((G.sunDir as N).y, 0)).mul(.022)); m.emissiveNode = e;
  if (sway) { const p: N = positionLocal, gy: N = (positionGeometry as N).y, w: N = gy.mul(gy).mul(sway); m.positionNode = p.add((vec3 as N)(sin((G.time as N).mul(1.3).add(p.x.mul(.7)).add(p.y)).mul(w), 0, sin((G.time as N).mul(1.07).add(p.z.mul(.8))).mul(w))); } cutInside(m); return m;
}
const cache = new Map<string, Promise<Lods>>();
/** Hämtar public/models/{n}.glb som detaljnivåer (nod L0, L1 ..). */
export function loadModel(n: string, sway = 0, inst = false): Promise<Lods> {
  const k = `${n}|${sway}|${inst}`; let p = cache.get(k); if (p) return p;
  p = gltf().loadAsync(`/models/${n}.glb`).then(g => { const L: Lods = [], mm = new Map<Material, Material>(); g.scene.updateMatrixWorld(true); for (const c of g.scene.children) { const i = +c.name.slice(1); if (!/^L\d/.test(c.name)) continue; const parts: Part[] = []; c.traverse(o => { const e = o as Mesh; if (!e.isMesh) return; const s = e.material as Material; let t = mm.get(s); if (!t) mm.set(s, t = convert(s, s.alphaTest ? sway : 0, inst)); const geo = e.geometry.clone().applyMatrix4(e.matrixWorld); parts.push({ geo, mat: t }); }); L[i] = parts; } return L.filter(Boolean); }); cache.set(k, p); return p;
}
export const withInst = (g: BufferGeometry, a: InstancedBufferAttribute): BufferGeometry => { const o = new BufferGeometry(); for (const [k, v] of Object.entries(g.attributes)) o.setAttribute(k, v); o.setIndex(g.index); o.setAttribute('aI', a); o.boundingSphere = g.boundingSphere; return o; };
