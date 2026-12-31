/** Stadens vanliga butiker: tusentals riktiga butiker i kartans butikshus. Listan görs av tools/map/autoshops.py. Fronterna byggs av bakgrundstråden (shopfront.ts), rummen av shopPlan precis som i de andra butikerna. */
import { geodata } from '../core/cities';
import type { HotelDef } from './hotelkit'; import { shopDef } from './shops'; import { gunzip } from './format';
export interface Chain { kind: string; name: string; sub: string; w: number; col: [string, string, string]; like?: string; /** Varuhus med hög portal. */ big?: number }
/** Det bakgrundstråden behöver: x, z, nx, nz, golvets höjd, husets höjd över golvet, kedja, egen (1 = huset hör till det här blocket). */
export type AutoRow = [number, number, number, number, number, number, number, number];
const R = 9, G = 64;
export class AutoShops {
  chains: Chain[] = []; streets: string[] = []; n = 0; private D: Int32Array = new Int32Array(0); private own = new Map<string, number[]>(); private grid = new Map<number, number[]>(); private defs = new Map<number, HotelDef>();
  private key(i: number, j: number): number { return (i + 4000) * 8000 + j + 4000; }
  async load(): Promise<this> { const [j, b] = await Promise.all([fetch(geodata('auto.json')).then(r => r.json()) as Promise<{ n: number; chains: Chain[]; streets: string[] }>, fetch(geodata('auto.bin')).then(async r => gunzip(await r.arrayBuffer()))]); return this.set(j, new Int32Array(b)); }
  set(j: { chains: Chain[]; streets: string[] }, D: Int32Array): this {
    this.chains = j.chains; this.streets = j.streets; this.D = D; this.n = D.length / R; this.own.clear(); this.grid.clear(); this.defs.clear();
    for (let i = 0; i < this.n; i++) { const o = i * R, k = `${D[o + 7]}_${D[o + 8]}`, g = this.key(Math.floor(D[o]! / 100 / G), Math.floor(D[o + 1]! / 100 / G)); const a = this.own.get(k); if (a) a.push(i); else this.own.set(k, [i]); const q = this.grid.get(g); if (q) q.push(i); else this.grid.set(g, [i]); } return this;
  }
  x(i: number): number { return this.D[i * R]! / 100; } z(i: number): number { return this.D[i * R + 1]! / 100; } y(i: number): number { return this.D[i * R + 3]! / 100 + .16; } dir(i: number): [number, number] { const a = this.D[i * R + 2]! / 1e4; return [Math.sin(a), Math.cos(a)]; } chain(i: number): Chain { return this.chains[this.D[i * R + 4]!]!; }
  private row(i: number, own: number): AutoRow { const o = i * R, D = this.D, [nx, nz] = this.dir(i); return [this.x(i), this.z(i), nx, nz, this.y(i), D[o + 5]! / 10, D[o + 4]!, own]; }
  /** Butikerna i ett kartblock: husets egna, och grannblockens dörrar nära kanten (så att träd och stolpar inte ställs framför dem). */
  rows(key: string, C = 500): AutoRow[] { const [cx, cz] = key.split('_').map(Number) as [number, number], L = (this.own.get(key) ?? []).map(i => this.row(i, 1)), S = new Set(this.own.get(key)); for (let a = Math.floor((cx * C - 12) / G); a <= Math.floor((cx * C + C + 12) / G); a++) for (let b = Math.floor((cz * C - 12) / G); b <= Math.floor((cz * C + C + 12) / G); b++) for (const i of this.grid.get(this.key(a, b)) ?? []) if (!S.has(i)) L.push(this.row(i, 0)); return L; }
  /** Alla inom r meter, i ingen särskild ordning. */
  near(x: number, z: number, r: number, f: (i: number, d: number) => void): void { for (let a = Math.floor((x - r) / G); a <= Math.floor((x + r) / G); a++) for (let b = Math.floor((z - r) / G); b <= Math.floor((z + r) / G); b++) for (const i of this.grid.get(this.key(a, b)) ?? []) { const d = Math.hypot(this.x(i) - x, this.z(i) - z); if (d < r) f(i, d); } }
  closest(x: number, z: number, r: number, ok?: (c: Chain) => boolean): number { let k = -1, m = r; this.near(x, z, r, (i, d) => { if (d < m && (!ok || ok(this.chain(i)))) { m = d; k = i; } }); return k; }
  def(i: number): HotelDef { let d = this.defs.get(i); if (!d) { const c = this.chain(i), o = i * R, [nx, nz] = this.dir(i); d = shopDef({ id: `s${this.D[o]}_${this.D[o + 1]}`, kind: c.kind, name: c.name, sub: c.sub, w: c.w, h: this.D[o + 5]! / 10, col: c.col, street: this.streets[this.D[o + 6]!] ?? '', y: this.D[o + 3]! / 100, door: [this.x(i), this.z(i), nx, nz, c.w + 1], ...(c.like ? { like: c.like } : {}) }); this.defs.set(i, d); if (this.defs.size > 600) this.defs.delete(this.defs.keys().next().value!); } return d; }
  /** Butik efter id (sparat spel). */
  find(id: string): HotelDef | undefined { const m = /^s(-?\d+)_(-?\d+)$/.exec(id); if (!m) return undefined; const i = this.closest(+m[1]! / 100, +m[2]! / 100, 1); return i < 0 ? undefined : this.def(i); }
}
