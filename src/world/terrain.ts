/** Fjärrterräng: hela dalen och bergen (USGS) med satellitfärg (Sentinel-2). Hål där kartblock är laddade. */
import { cutInside } from '../gfx/roommat';
import { BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DataTexture, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardNodeMaterial, NearestFilter, RedFormat, SRGBColorSpace, Texture, TextureLoader, UnsignedByteType, Vector3 } from 'three/webgpu';
import { Discard, Fn, cameraPosition, float, length, mix, normalWorldGeometry, normalize, positionWorld, smoothstep, texture, transformNormalToView, uv, vec2, vec3 } from 'three/tsl';
import { loadPacked } from './format'; import { G } from '../gfx/globals'; import { libA, libB, matte, noise, satBox, satMap, tn, type N } from '../gfx/worldmat'; import { TEX } from '../gfx/textures'; import { CHUNK } from '../core/geo';
export const CX0 = -62, CZ0 = -49, CNX = 147, CNZ = 90; // block-index för världens nordvästra hörn
const TS = 1024 * 9; void TS;
export class Terrain {
  readonly group = new Group(); readonly mask = new Uint8Array(CNX * CNZ); private maskTex: DataTexture; private h!: Uint16Array; private nx = 0; private nz = 0; private x0 = 0; private z0 = 0; private lo = 0; private st = 1; private tiles: { cx: number; cz: number; i: number; j: number; lod: number; mesh?: Mesh; mat: MeshStandardNodeMaterial; tex?: Texture; low: Texture }[] = []; private W = 0; private D = 0;
  constructor() { this.maskTex = new DataTexture(this.mask, CNX, CNZ, RedFormat, UnsignedByteType); this.maskTex.minFilter = this.maskTex.magFilter = NearestFilter; this.maskTex.wrapS = this.maskTex.wrapT = ClampToEdgeWrapping; this.maskTex.needsUpdate = true; }
  async load(): Promise<void> {
    const p = await loadPacked('/world/terrain.bin'), m = p.meta as Record<string, number>; this.h = p.a.h as Uint16Array; this.nx = m.nx!; this.nz = m.nz!; this.x0 = m.x0!; this.z0 = m.z0!; this.lo = m.lo!; this.st = m.scale!; this.W = (this.nx - 1) * 40; this.D = (this.nz - 1) * 40;
    const L = new TextureLoader(); const low = await L.loadAsync('/world/sat/low.webp'); low.colorSpace = SRGBColorSpace; satMap.value = low; satBox.value.set(this.x0, this.z0, this.W, this.D);
    for (let j = 0; j < 5; j++) for (let i = 0; i < 8; i++) this.tiles.push({ i, j, cx: this.x0 + (i + .5) * this.W / 8, cz: this.z0 + (j + .5) * this.D / 5, lod: -1, low, mat: this.material(low, true, i, j) });
  }
  get bounds(): { x0: number; z0: number; w: number; d: number } { return { x0: this.x0, z0: this.z0, w: this.W, d: this.D }; }
  height(x: number, z: number): number { const fx = Math.min(this.nx - 1.001, Math.max(0, (x - this.x0) / 40)), fz = Math.min(this.nz - 1.001, Math.max(0, (z - this.z0) / 40)), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, q = (a: number, b: number) => this.lo + this.h[b * this.nx + a]! * this.st; return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - v) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * v; }
  private material(t: Texture, whole: boolean, i: number, j: number): MeshStandardNodeMaterial {
    const m = matte(new MeshStandardNodeMaterial({ roughness: 1 })); m.name = 'fjärr'; const g = vec2(positionWorld.x.sub(this.x0).div(this.W), positionWorld.z.sub(this.z0).div(this.D)); const u: N = whole ? vec2(g.x, g.y.oneMinus()) : vec2(g.x.mul(8).sub(i), g.y.mul(5).sub(j).oneMinus()); void uv;
    const sat = (texture(t, u) as N).rgb, q = positionWorld.xz, nw = normalize(normalWorldGeometry), steep = smoothstep(.9, .72, nw.y); const a = libA(q.div(7), TEX.dry as never), r = libA(q.div(23), TEX.rock as never), nb = tn(mix(libB(q.div(7), TEX.dry as never), libB(q.div(23), TEX.rock as never), steep), float(1)); const far = smoothstep(120, 700, length((cameraPosition as N).sub(positionWorld))) as N, det = mix(mix(a.rgb, r.rgb, steep), vec3(1), far.mul(steep.oneMinus().mul(.5).add(.35)));
    const big = noise(q.mul(.011)).mul(.18).add(noise(q.mul(.06)).mul(.14)).add(1); const c = sat.mul(det.mul(.55).add(.45)).mul(big);
    m.colorNode = Fn(() => { const cell = vec2(positionWorld.x.div(CHUNK).sub(CX0).div(CNX), positionWorld.z.div(CHUNK).sub(CZ0).div(CNZ)); Discard((texture(this.maskTex, cell) as N).r.greaterThan(.5)); return c; })();
    m.normalNode = transformNormalToView(normalize(vec3(nw.x.add(nb.x.mul(.7)), nw.y, nw.z.sub(nb.y.mul(.7)))) as never);
    // stadens ljusmatta i fjärran nattetid: glesa varma punkter där marken är ljusgrå/bebyggd
    const cell = q.div(38), id = cell.floor(), h = id.dot(vec2(127.1, 311.7)).sin().mul(43758.5453).fract(), pt = smoothstep(.12, .02, cell.fract().sub(.5).length()), flat = smoothstep(.992, .999, nw.y), val = smoothstep(260, 40, positionWorld.y).mul(smoothstep(17000, 9000, q.sub(vec2(1500, -2500)).length()));
    m.emissiveNode = mix(vec3(1, .62, .3), vec3(1, .9, .78), h).mul(pt.mul(h.greaterThan(.35).select(1, 0)).mul(.55).add(.0022)).mul(flat).mul(val).mul(G.night); cutInside(m); return m;
  }
  setMask(cx: number, cz: number, on: boolean): void { const i = cx - CX0, j = cz - CZ0; if (i < 0 || j < 0 || i >= CNX || j >= CNZ) return; this.mask[j * CNX + i] = on ? 255 : 0; this.maskTex.needsUpdate = true; }
  private geo(i: number, j: number, st: number): BufferGeometry {
    const n = (this.nx - 1) / 8, m = (this.nz - 1) / 5, i0 = Math.round(i * n), i1 = Math.round((i + 1) * n), j0 = Math.round(j * m), j1 = Math.round((j + 1) * m); const xs: number[] = [], zs: number[] = []; for (let a = i0; a < i1; a += st) xs.push(a); xs.push(i1); for (let b = j0; b < j1; b += st) zs.push(b); zs.push(j1); xs.unshift(i0); xs.push(i1); zs.unshift(j0); zs.push(j1);
    const w = xs.length, d = zs.length, pos = new Float32Array(w * d * 3), nor = new Int8Array(w * d * 4), idx = new Uint32Array((w - 1) * (d - 1) * 6); const H = (a: number, b: number) => this.lo + this.h[Math.min(this.nz - 1, Math.max(0, b)) * this.nx + Math.min(this.nx - 1, Math.max(0, a))]! * this.st;
    for (let b = 0; b < d; b++) for (let a = 0; a < w; a++) { const k = b * w + a, X = xs[a]!, Z = zs[b]!, sk = a === 0 || b === 0 || a === w - 1 || b === d - 1; pos[k * 3] = this.x0 + X * 40; pos[k * 3 + 1] = H(X, Z) - (sk ? 60 * st : .8); pos[k * 3 + 2] = this.z0 + Z * 40; const s = st, gx = (H(X + s, Z) - H(X - s, Z)) / (80 * s), gz = (H(X, Z + s) - H(X, Z - s)) / (80 * s), l = 1 / Math.hypot(gx, 1, gz); nor[k * 4] = -gx * l * 127; nor[k * 4 + 1] = l * 127; nor[k * 4 + 2] = -gz * l * 127; }
    let o = 0; for (let b = 0; b < d - 1; b++) for (let a = 0; a < w - 1; a++) { const k = b * w + a; idx[o++] = k; idx[o++] = k + w; idx[o++] = k + 1; idx[o++] = k + 1; idx[o++] = k + w; idx[o++] = k + w + 1; }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(pos, 3)); g.setAttribute('normal', new BufferAttribute(nor, 4, true)); g.setIndex(new BufferAttribute(idx, 1)); g.computeBoundingSphere(); return g;
  }
  /** Väljer upplösning per ruta. Byter högst en ruta per anrop. */
  update(p: Vector3, force = false): void {
    let done = 0; const s = [...this.tiles].sort((a, b) => Math.hypot(a.cx - p.x, a.cz - p.z) - Math.hypot(b.cx - p.x, b.cz - p.z));
    for (const t of s) { const d = Math.max(0, Math.max(Math.abs(t.cx - p.x) - this.W / 16, Math.abs(t.cz - p.z) - this.D / 10)), lod = d < 1200 ? 2 : d < 9000 ? 4 : 8; if (d < 7000 && !t.tex) { t.tex = new TextureLoader().load(`/world/sat/${t.i}_${t.j}.webp`, x => { x.colorSpace = SRGBColorSpace; x.anisotropy = 8; x.minFilter = LinearMipmapLinearFilter; x.magFilter = LinearFilter; x.wrapS = x.wrapT = ClampToEdgeWrapping; t.mat = this.material(x, false, t.i, t.j); if (t.mesh) t.mesh.material = t.mat; }); }
      if (t.lod === lod) continue; t.lod = lod; const g = this.geo(t.i, t.j, lod); if (t.mesh) { t.mesh.geometry.dispose(); t.mesh.geometry = g; } else { t.mesh = new Mesh(g, t.mat); t.mesh.receiveShadow = true; t.mesh.matrixAutoUpdate = false; this.group.add(t.mesh); } if (!force && ++done >= 1) break; }
  }
}
