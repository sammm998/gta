/** Materialbiblioteket: 32 CC0-material (Poly Haven) som två texturfält. A = albedo + råhet, B = normal.xy + AO + metall. */
import { VEGAS } from '../core/cities'; import { CompressedArrayTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, SRGBColorSpace, Source, type Texture, type CompressedTexture, type WebGPURenderer } from 'three/webgpu';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
export const LAYERS = 32;
export const TEX = { asphalt: 0, asphalt2: 1, concrete: 2, tiles: 3, grass: 4, gravel: 5, sandy: 6, dry: 7, rock: 8, sandstone: 9, floor: 10, hex: 11, plaster: 12, brick: 13, conc2: 14, marble: 15, bigtiles: 16, clay: 17, shingle: 18, gravconc: 19, corr: 20, stone: 21, metalbox: 22, oak: 23, darkwood: 24, velvet: 25, rosewood: 26, carpet: 27, parquet: 28, leather: 29, whitetile: 30, sand: 31 } as const;
/** Medelalbedo (linjärt) per lager, från data/cache/pack/stat.json. Används för att normalisera färgen. */
import stat from './texstat.json';
export const MEAN: readonly (readonly number[])[] = stat;
let ktx: KTX2Loader | undefined;
/** Släpper bildens kopia i datorns minne så fort grafikkortet har fått den (omkring 200–260 MB för hela spelet). `dataReady = false` gör att three aldrig försöker skicka den igen. */
export function lean<T extends CompressedTexture>(t: T): T {
  t.onUpdate = () => { if (!t.source.dataReady) return; t.source.dataReady = false; for (const m of t.mipmaps!) (m as { data: Uint8Array }).data = NONE; };
  const make = t.clone.bind(t); t.clone = () => { const c = make() as T; c.source = new Source(t.source.data); c.mipmaps = t.mipmaps!.map(m => ({ ...m })); if (!t.source.dataReady) console.warn('bilden är redan släppt:', t.name); return lean(c); }; return t;
}
/** Bilder som ritats på en duk en enda gång: duken krymps så fort grafikkortet fått bilden (skyltnamnen ensamma tar annars 100 MB). Får inte ritas om efteråt. */
export function once<T extends Texture>(t: T): T { t.onUpdate = () => { const c = t.image as HTMLCanvasElement; if (!t.source.dataReady || !c || c.width < 2) return; t.source.dataReady = false; c.width = c.height = 1; }; return t; }
const NONE = new Uint8Array(0);
class Ktx extends KTX2Loader { override load(url: string, ok: (t: CompressedTexture) => void, prog?: (e: ProgressEvent) => void, bad?: (e: unknown) => void): void { super.load(url, t => ok(t.isCompressedTexture ? lean(t) : t), prog, bad); } }
export const ktx2 = (r: WebGPURenderer): KTX2Loader => ktx ??= new Ktx().setTranscoderPath('/basis/').setWorkerLimit(4).detectSupport(r as never);
/** Lägger lika stora bilder på hög i ett texturfält. skip = hoppa över de största storlekarna. */
export function stack(ts: CompressedTexture[], srgb: boolean, skip = 0): CompressedArrayTexture {
    const t0 = ts[0]!, from = Math.min(skip, t0.mipmaps!.length - 1); const mips = t0.mipmaps!.slice(from).map((m, l) => { const n = m.data.byteLength, d = new Uint8Array(n * ts.length); ts.forEach((t, i) => { const s = t.mipmaps![l + from]!.data as Uint8Array; d.set(new Uint8Array(s.buffer, s.byteOffset, s.byteLength), i * n); }); return { data: d, width: m.width, height: m.height }; });
    const o = new CompressedArrayTexture(mips as never, mips[0]!.width, mips[0]!.height, ts.length, t0.format, t0.type); o.wrapS = o.wrapT = RepeatWrapping; o.minFilter = LinearMipmapLinearFilter; o.magFilter = LinearFilter; o.anisotropy = 8; o.colorSpace = srgb ? SRGBColorSpace : NoColorSpace; o.needsUpdate = true; return lean(o as never);
}
export interface Lib { a: CompressedArrayTexture; b: CompressedArrayTexture }
export let LIB: Lib;
/** Storstädernas reklambilder (tools/assets/storads.cjs): två ark med 12 stående och 6 liggande var. */ export const POSTERS: { t?: CompressedTexture; t2?: CompressedTexture } = {};
export async function loadLibrary(r: WebGPURenderer, progress: (f: number) => void, skip = 0): Promise<Lib> {
  const L = ktx2(r); let done = 0; const one = async (n: string) => { const t = await L.loadAsync(`/tex/${n}.ktx2`) as CompressedTexture; progress(++done / LAYERS / 2); return t; };
  const id = Array.from({ length: LAYERS }, (_, i) => String(i).padStart(2, '0')); const [A, B] = await Promise.all([Promise.all(id.map(i => one('a' + i))), Promise.all(id.map(i => one('b' + i)))]);
  LIB = { a: stack(A, true, skip), b: stack(B, false, skip) }; if (!VEGAS) try { const [t, t2] = await Promise.all(['reklam', 'reklam2'].map(async n => { const q = await L.loadAsync(`/tex/${n}.ktx2`) as CompressedTexture; q.name = n; q.colorSpace = 'srgb'; q.anisotropy = 4; return q; })); POSTERS.t = t!; POSTERS.t2 = t2!; } catch (e) { console.warn('reklam', e); } return LIB;
}
