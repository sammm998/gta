/** Materialbiblioteket: 32 CC0-material (Poly Haven) som två texturfält. A = albedo + råhet, B = normal.xy + AO + metall. */
import { CompressedArrayTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, SRGBColorSpace, type CompressedTexture, type WebGPURenderer } from 'three/webgpu';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
export const LAYERS = 32;
export const TEX = { asphalt: 0, asphalt2: 1, concrete: 2, tiles: 3, grass: 4, gravel: 5, sandy: 6, dry: 7, rock: 8, sandstone: 9, floor: 10, hex: 11, plaster: 12, brick: 13, conc2: 14, marble: 15, bigtiles: 16, clay: 17, shingle: 18, gravconc: 19, corr: 20, stone: 21, metalbox: 22, oak: 23, darkwood: 24, velvet: 25, rosewood: 26, carpet: 27, parquet: 28, leather: 29, whitetile: 30, sand: 31 } as const;
/** Medelalbedo (linjärt) per lager, från data/cache/pack/stat.json. Används för att normalisera färgen. */
import stat from './texstat.json';
export const MEAN: readonly (readonly number[])[] = stat;
let ktx: KTX2Loader | undefined;
export const ktx2 = (r: WebGPURenderer): KTX2Loader => ktx ??= new KTX2Loader().setTranscoderPath('/basis/').setWorkerLimit(4).detectSupport(r as never);
export interface Lib { a: CompressedArrayTexture; b: CompressedArrayTexture }
export let LIB: Lib;
export async function loadLibrary(r: WebGPURenderer, progress: (f: number) => void, skip = 0): Promise<Lib> {
  const L = ktx2(r); let done = 0; const one = async (n: string) => { const t = await L.loadAsync(`/tex/${n}.ktx2`) as CompressedTexture; progress(++done / LAYERS / 2); return t; };
  const stack = (ts: CompressedTexture[], srgb: boolean): CompressedArrayTexture => {
    const t0 = ts[0]!, from = Math.min(skip, t0.mipmaps!.length - 1); const mips = t0.mipmaps!.slice(from).map((m, l) => { const n = m.data.byteLength, d = new Uint8Array(n * ts.length); ts.forEach((t, i) => { const s = t.mipmaps![l + from]!.data as Uint8Array; d.set(new Uint8Array(s.buffer, s.byteOffset, s.byteLength), i * n); }); return { data: d, width: m.width, height: m.height }; });
    const o = new CompressedArrayTexture(mips as never, mips[0]!.width, mips[0]!.height, ts.length, t0.format, t0.type); o.wrapS = o.wrapT = RepeatWrapping; o.minFilter = LinearMipmapLinearFilter; o.magFilter = LinearFilter; o.anisotropy = 8; o.colorSpace = srgb ? SRGBColorSpace : NoColorSpace; o.needsUpdate = true; return o;
  };
  const id = Array.from({ length: LAYERS }, (_, i) => String(i).padStart(2, '0')); const [A, B] = await Promise.all([Promise.all(id.map(i => one('a' + i))), Promise.all(id.map(i => one('b' + i)))]);
  LIB = { a: stack(A, true), b: stack(B, false) }; return LIB;
}
