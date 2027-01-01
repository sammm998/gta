/** Rapier: stela kroppar för fordon och lösa saker. Mark och väggar kommer från samma kollisionsdata som figurerna går på. */
import RAPIER from '@dimforge/rapier3d-compat'; import { CHUNK } from '../core/geo'; import type { Collide } from './collide';
/** Kolliderar med väggar och fordon men inte med marken (båtar och flygfarkoster känner av marken själva). */
export const NOGROUND = 0xfffffffe;
export { RAPIER }; export const H = 1 / 120;
export class Physics {
  w!: RAPIER.World; private stat = new Map<string, { b: RAPIER.RigidBody; v: object }>(); private acc = 0; readonly pre: ((h: number) => void)[] = []; readonly post: ((h: number) => void)[] = []; events!: RAPIER.EventQueue; private hotV = -1; private hotX = 1e9; private hotZ = 1e9; private hot: RAPIER.RigidBody | null = null;
  constructor(readonly col: Collide) { }
  async init(): Promise<void> { await RAPIER.init(); this.w = new RAPIER.World({ x: 0, y: -9.81, z: 0 }); this.w.timestep = H; this.events = new RAPIER.EventQueue(true); }
  /** Bygger kollisionsytor för block nära spelaren. */
  sync(x: number, z: number): void {
    const want = new Set<string>(); for (const [k, c] of this.col.cells) { const dx = Math.max(0, Math.abs(c.c.x + CHUNK / 2 - x) - CHUNK / 2), dz = Math.max(0, Math.abs(c.c.z + CHUNK / 2 - z) - CHUNK / 2); if (Math.hypot(dx, dz) > 140) continue; want.add(k); const o = this.stat.get(k); if (o?.v === c) continue; if (o) this.w.removeRigidBody(o.b); this.stat.set(k, { b: this.chunk(c.c.x, c.c.z, c.c.out.h, c.bins), v: c }); break; }
    for (const [k, o] of this.stat) if (!want.has(k) && !this.col.cells.has(k)) { this.w.removeRigidBody(o.b); this.stat.delete(k); }
    if (this.hotV !== this.col.version || Math.hypot(x - this.hotX, z - this.hotZ) > 60) { this.hotV = this.col.version; this.hotX = x; this.hotZ = z; this.hotels(x, z); }
  }
  private walls(b: RAPIER.RigidBody, S: number[], cir: number[], deck: number[], ox: number, oz: number): void {
    const v: number[] = [], ix: number[] = []; const quad = (p: number[][]) => { const i = v.length / 3; for (const q of p) v.push(q[0]! - ox, q[1]!, q[2]! - oz); ix.push(i, i + 1, i + 2, i, i + 2, i + 3); };
    for (let i = 0; i < S.length; i += 6) quad([[S[i]!, S[i + 4]!, S[i + 1]!], [S[i + 2]!, S[i + 4]!, S[i + 3]!], [S[i + 2]!, Math.min(S[i + 5]!, S[i + 4]! + 400), S[i + 3]!], [S[i]!, Math.min(S[i + 5]!, S[i + 4]! + 400), S[i + 1]!]]);
    for (let i = 0; i < cir.length; i += 5) { const [x, z, r, y0, y1] = cir.slice(i, i + 5) as [number, number, number, number, number]; for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2, e = a + Math.PI / 2; quad([[x + Math.cos(a) * r, y0, z + Math.sin(a) * r], [x + Math.cos(e) * r, y0, z + Math.sin(e) * r], [x + Math.cos(e) * r, y1, z + Math.sin(e) * r], [x + Math.cos(a) * r, y1, z + Math.sin(a) * r]]); } }
    for (let i = 0; i < deck.length; i += 11) quad([[deck[i]!, deck[i + 2]!, deck[i + 1]!], [deck[i + 3]!, deck[i + 2]!, deck[i + 4]!], [deck[i + 8]!, deck[i + 7]!, deck[i + 9]!], [deck[i + 5]!, deck[i + 7]!, deck[i + 6]!]]);
    if (ix.length) this.w.createCollider(RAPIER.ColliderDesc.trimesh(new Float32Array(v), new Uint32Array(ix)).setFriction(.35).setRestitution(.12), b);
  }
  private chunk(x: number, z: number, h: Float32Array, bins: ({ seg: number[]; cir: number[]; deck: number[] } | undefined)[]): RAPIER.RigidBody {
    const b = this.w.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(x, 0, z)); const g = new Float32Array(51 * 51); for (let i = 0; i < 51; i++) for (let j = 0; j < 51; j++) g[i * 51 + j] = h[j * 51 + i]!; this.w.createCollider(RAPIER.ColliderDesc.heightfield(50, 50, g, { x: 500, y: 1, z: 500 }).setTranslation(250, 0, 250).setFriction(.6).setCollisionGroups(0x0001ffff), b);
    const seen = new Set<string>(), S: number[] = [], C: number[] = [], D: number[] = []; for (const q of bins) { if (!q) continue; for (let i = 0; i < q.seg.length; i += 6) { const k = q.seg.slice(i, i + 6); const id = k.join(); if (!seen.has(id)) { seen.add(id); S.push(...k); } } C.push(...q.cir); for (let i = 0; i < q.deck.length; i += 11) { const k = q.deck.slice(i, i + 11), id = 'd' + k.join(); if (!seen.has(id)) { seen.add(id); D.push(...k); } } } this.walls(b, S, C, D, x, z); return b;
  }
  private hotels(x: number, z: number): void {
    if (this.hot) this.w.removeRigidBody(this.hot); const ox = Math.round(x), oz = Math.round(z); this.hot = this.w.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(ox, 0, oz)); const S: number[] = [], C: number[] = [], D: number[] = [], seen = new Set<string>(); const t: { seg: number[]; cir: number[]; deck: number[] }[] = []; for (let i = -12; i <= 12; i++) for (let j = -12; j <= 12; j++) { t.push(...this.col.dynAt(x + i * 10, z + j * 10)); } for (const q of t) { for (let i = 0; i < q.seg.length; i += 6) { const k = q.seg.slice(i, i + 6), id = k.join(); if (!seen.has(id)) { seen.add(id); S.push(...k); } } C.push(...q.cir); for (let i = 0; i < q.deck.length; i += 11) { const k = q.deck.slice(i, i + 11), id = 'd' + k.join(); if (!seen.has(id)) { seen.add(id); D.push(...k); } } } this.walls(this.hot, S, C, D, ox, oz);
  }
  step(dt: number): number { this.acc = Math.min(.1, this.acc + dt); let n = 0; while (this.acc >= H) { for (const f of this.pre) f(H); this.w.step(this.events); for (const f of this.post) f(H); this.acc -= H; n++; } return this.acc / H; }
}
