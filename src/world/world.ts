/** Strömmar kartblock runt kameran: bygger i arbetartrådar, laddar upp få per bildruta, släpper gamla. */
import { BufferAttribute, BufferGeometry, DataUtils, Group, Mesh, type MeshStandardNodeMaterial, type Scene, Vector2, Vector3 } from 'three/webgpu';
import { CHUNK } from '../core/geo'; import type { Quality } from '../core/settings'; import { G, lfData, lfTex, LF, LF_M } from '../gfx/globals'; import { decalMaterial, groundMaterial, waterMaterial } from '../gfx/worldmat'; import { facadeMaterial, uploadStyles } from '../gfx/facade'; import { cutInside } from '../gfx/roommat';
import { type ChunkOut, LFN } from './chunkBuild'; import type { GeoData } from './meshbuild'; import { Terrain } from './terrain';
export const toGeometry = (g: GeoData): BufferGeometry => { const b = new BufferGeometry(); b.setAttribute('position', new BufferAttribute(g.pos, 3)); b.setAttribute('normal', new BufferAttribute(g.nor, 4, true)); b.setAttribute('uv', new BufferAttribute(g.uv, 2)); b.setAttribute('at', new BufferAttribute(g.at, 4)); if (g.ex) b.setAttribute('ex', new BufferAttribute(g.ex, 4)); b.setIndex(new BufferAttribute(g.idx, 1)); b.computeBoundingSphere(); return b; };
export interface Chunk { key: string; cx: number; cz: number; lod: number; group: Group; out: ChunkOut; x: number; z: number }
export class World {
  readonly root = new Group(); readonly terrain = new Terrain(); readonly chunks = new Map<string, Chunk>(); private have = new Set<string>(); private workers: Worker[] = []; private busy: number[] = []; private pend = new Map<string, number>(); private ready: { key: string; lod: number; o: ChunkOut }[] = [];
  readonly mat: { ground: MeshStandardNodeMaterial; decal: MeshStandardNodeMaterial; build: MeshStandardNodeMaterial; water: MeshStandardNodeMaterial };
  onAdd: ((c: Chunk) => void)[] = []; onRemove: ((c: Chunk) => void)[] = []; errors = 0; private bad = new Set<string>();
  /** Området framför varje hotellentré: [x, z, nx, nz, halva bredden, djup]. Hålls fritt från hus, träd och stolpar. */
  private doors: number[][] = [];
  constructor(scene: Scene, readonly q: Quality) { this.mat = { ground: groundMaterial(), decal: decalMaterial(), build: facadeMaterial(), water: waterMaterial() }; for (const m of [this.mat.ground, this.mat.decal, this.mat.build, this.mat.water]) cutInside(m); uploadStyles(); scene.add(this.root, this.terrain.group); this.root.name = 'värld'; }
  async init(): Promise<void> {
    const ix = await (await fetch('/world/index.json')).json() as { chunks?: string[] }; for (const k of ix.chunks ?? []) this.have.add(k); await this.terrain.load(); const H = await (await fetch('/world/hotels.json')).json() as { hotels: { door: number[]; fac: string }[] }; this.doors = H.hotels.map(({ door: [x, z, nx, nz, L] }) => [x!, z!, nx!, nz!, Math.max(16, Math.min(46, L! * .95 + 6)) / 2 + .5, 18]); const S = await (await fetch('/world/shops.json')).json() as { shops: { door: number[]; y: number }[] }; for (const { door: [x, z, nx, nz], y } of S.shops) this.doors.push([x!, z!, nx!, nz!, 6, 9, y + .16]);
    for (let i = 0; i < Math.max(2, Math.min(4, (navigator.hardwareConcurrency || 4) - 1)); i++) { const w = new Worker(new URL('./chunkWorker.ts', import.meta.url), { type: 'module' }); this.busy.push(0); w.onmessage = (e: MessageEvent<{ key: string; lod: number; o?: ChunkOut; error?: string }>) => { this.busy[i]!--; const { key, lod, o, error } = e.data; if (error || !o) { this.pend.delete(key); this.bad.add(key); this.errors++; console.warn('block', key, error); return; } this.ready.push({ key, lod, o }); }; this.workers.push(w); }
  }
  get loading(): number { return this.pend.size + this.ready.length; }
  private want(cx: number, cz: number, p: Vector3): { lod: number; d: number } { const dx = Math.max(0, Math.abs((cx + .5) * CHUNK - p.x) - CHUNK / 2), dz = Math.max(0, Math.abs((cz + .5) * CHUNK - p.z) - CHUNK / 2), d = Math.hypot(dx, dz); return { lod: d < this.q.near ? 0 : d < this.q.mid ? 1 : 2, d }; }
  update(p: Vector3, budget = 1): void {
    const R = Math.ceil(this.q.mid / CHUNK) + 1, c0 = Math.floor(p.x / CHUNK), z0 = Math.floor(p.z / CHUNK); const list: { k: string; lod: number; d: number }[] = [];
    for (let i = -R; i <= R; i++) for (let j = -R; j <= R; j++) { const cx = c0 + i, cz = z0 + j, k = `${cx}_${cz}`; if (!this.have.has(k) || this.bad.has(k)) continue; const { lod, d } = this.want(cx, cz, p); if (lod > 1) continue; const c = this.chunks.get(k); if (this.pend.has(k) || c && (c.lod === lod || c.lod < lod && d < this.q.near + 180)) continue; list.push({ k, lod, d }); }
    list.sort((a, b) => a.d - b.d); for (const { k, lod } of list) { let bi = -1; for (let i = 0; i < this.workers.length; i++) if (this.busy[i]! < 2 && (bi < 0 || this.busy[i]! < this.busy[bi]!)) bi = i; if (bi < 0) break; this.busy[bi]!++; this.pend.set(k, lod); this.workers[bi]!.postMessage({ key: k, url: `/world/c/${k}.bin`, lod, doors: this.doors }); }
    for (let n = 0; n < budget && this.ready.length; n++) { this.ready.sort((a, b) => a.lod - b.lod); const r = this.ready.shift()!; this.pend.delete(r.key); this.add(r.key, r.lod, r.o); }
    for (const c of this.chunks.values()) { const { d } = this.want(c.cx, c.cz, p); if (d > this.q.mid + 350) this.remove(c); }
    this.window(p); this.terrain.update(p);
  }
  private add(key: string, lod: number, o: ChunkOut): void {
    const [cx, cz] = key.split('_').map(Number) as [number, number]; const old = this.chunks.get(key); if (old) this.remove(old, true);
    const group = new Group(); group.position.set(cx * CHUNK, 0, cz * CHUNK); group.updateMatrixWorld(true); const c: Chunk = { key, cx, cz, lod, group, out: o, x: cx * CHUNK, z: cz * CHUNK };
    const mk = (g: GeoData | undefined, m: MeshStandardNodeMaterial, cast: boolean, order = 0) => { if (!g || !g.idx.length) return; const e = new Mesh(toGeometry(g), m); e.castShadow = cast; e.receiveShadow = true; e.matrixAutoUpdate = false; e.updateMatrix(); e.renderOrder = order; group.add(e); };
    mk(o.ground, this.mat.ground, true); mk(o.decal, this.mat.decal, false, 2); mk(o.build, this.mat.build, true); mk(o.water, this.mat.water, false); this.root.add(group); this.chunks.set(key, c); this.terrain.setMask(cx, cz, true); this.light(c); for (const f of this.onAdd) f(c);
  }
  private remove(c: Chunk, swap = false): void { this.root.remove(c.group); c.group.traverse(o => { if ((o as Mesh).geometry) (o as Mesh).geometry.dispose(); }); this.chunks.delete(c.key); if (!swap) this.terrain.setMask(c.cx, c.cz, false); for (const f of this.onRemove) f(c); }
  /** Kopierar blockets ljusfält till den toroidala texturen. */
  private lamps: { x: number; y: number; z: number; r: number; c: [number, number, number] }[] = [];
  /** Lägger till ljuskällor (entréer, skyltar) i ljusfältet. */
  addLamps(l: { x: number; y: number; z: number; r: number; c: [number, number, number] }[]): void { this.lamps.push(...l); for (const c of this.chunks.values()) this.light(c); }
  private lx = 1e9; private lz = 1e9; private half = new WeakMap<Chunk, Uint16Array>(); private lampN = new WeakMap<Chunk, number>();
  /** Fönstret på 2 x 2 km flyttas med spelaren. */
  private window(p: Vector3): void { if (Math.abs(p.x - this.lx) < 260 && Math.abs(p.z - this.lz) < 260) return; this.lx = Math.round(p.x / 100) * 100; this.lz = Math.round(p.z / 100) * 100; (G.lfc.value as Vector2).set(this.lx, this.lz); lfData.fill(0); for (const c of this.chunks.values()) this.light(c); lfTex.needsUpdate = true; }
  private light(c: Chunk): void {
    let H = this.half.get(c); if (!H || this.lampN.get(c) !== this.lamps.length) { let L = c.out.light; const near = this.lamps.filter(q => q.x > c.x - q.r && q.x < c.x + CHUNK + q.r && q.z > c.z - q.r && q.z < c.z + CHUNK + q.r); if (near.length) { L = L.slice(); for (const q of near) { const X = (q.x - c.x) / 2, Z = (q.z - c.z) / 2, R = q.r / 2; for (let j = Math.max(0, Math.floor(Z - R)); j < Math.min(LFN, Z + R); j++) for (let i = Math.max(0, Math.floor(X - R)); i < Math.min(LFN, X + R); i++) { const t = Math.hypot(i - X, j - Z) / R; if (t >= 1) continue; const f = (1 - t * t) ** 2, o = (j * LFN + i) * 4; for (let k = 0; k < 3; k++) L[o + k]! += q.c[k]! * f * .3; } } } H = new Uint16Array(L.length); for (let i = 0; i < L.length; i++) H[i] = DataUtils.toHalfFloat(L[i]!); this.half.set(c, H); this.lampN.set(c, this.lamps.length); }
    const W = LF * LF_M / 2, i0 = Math.max(0, Math.ceil((this.lx - W - c.x) / LF_M)), i1 = Math.min(LFN, Math.floor((this.lx + W - c.x) / LF_M)), j0 = Math.max(0, Math.ceil((this.lz - W - c.z) / LF_M)), j1 = Math.min(LFN, Math.floor((this.lz + W - c.z) / LF_M)); if (i1 <= i0 || j1 <= j0) return; const ox = ((c.cx * LFN) % LF + LF) % LF, oz = ((c.cz * LFN) % LF + LF) % LF;
    for (let j = j0; j < j1; j++) { const r = ((oz + j) % LF) * LF; let i = i0; while (i < i1) { const x = (ox + i) % LF, n = Math.min(i1 - i, LF - x), s = (j * LFN + i) * 4; lfData.set(H.subarray(s, s + n * 4), (r + x) * 4); i += n; } } lfTex.needsUpdate = true;
  }
  /** Markhöjd (terräng + trottoar tillkommer) vid en världspunkt. */
  height(x: number, z: number): number { const cx = Math.floor(x / CHUNK), cz = Math.floor(z / CHUNK), c = this.chunks.get(`${cx}_${cz}`); if (!c) return this.terrain.height(x, z); const H = c.out.h, fx = Math.min(49.9999, (x - c.x) / 10), fz = Math.min(49.9999, (z - c.z) / 10), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, o = j * 51 + i; return (H[o]! * (1 - u) + H[o + 1]! * u) * (1 - v) + (H[o + 51]! * (1 - u) + H[o + 52]! * u) * v; }
}
