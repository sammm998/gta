// Den enklaste formen av varje figur, till vimlet långt bort (src/gfx/vimmel.ts): bara nya trianglar, hörnen är de i figurens enklaste nivå. node tools/assets/vimmel.mjs
import { MeshoptSimplifier as S } from 'meshoptimizer'; import { readFileSync, writeFileSync } from 'node:fs'; import { gunzipSync, gzipSync } from 'node:zlib'; await S.ready;
const D = 'public/models/human', T = { f4: Float32Array, u1: Uint8Array, u2: Uint16Array, u4: Uint32Array, i2: Int16Array, i1: Int8Array }, MAL = 300;
const FOLK = /FOLK = \[([^\]]+)\]/.exec(readFileSync('src/gfx/folk.ts', 'utf8'))[1].match(/\w+/g), h = {}, bs = []; let o = 0;
for (const n of FOLK) {
  const b = gunzipSync(readFileSync(`${D}/${n}.bin`)), q = b.readUInt32LE(0), H = JSON.parse(b.subarray(4, 4 + q)), L = H.n - 1, get = k => { const [t, a, c] = H.a[k], s = b.subarray(4 + q + a, 4 + q + a + c * T[t].BYTES_PER_ELEMENT); return new T[t](s.buffer.slice(s.byteOffset, s.byteOffset + s.byteLength)); };
  const P = Float32Array.from(get('P' + L)), N = get('N' + L), I = Uint32Array.from(get('I' + L)), nv = P.length / 3, at = new Float32Array(nv * 4); for (let i = 0; i < nv; i++) for (let d = 0; d < 4; d++) at[i * 4 + d] = N[i * 4 + d] / 127;
  let best = null, e = .02; for (; e < .4; e *= 1.4) { const [r] = S.simplifyWithAttributes(I, P, 3, at, 4, [.1, .1, .1, .6], null, MAL * 3, e, ['Permissive', 'Prune']); best = r; if (r.length <= MAL * 3 * 1.25) break; }
  const u = new Uint16Array(best); while (o % 4) { bs.push(Buffer.alloc(1)); o++; } h[n] = ['u2', o, u.length]; bs.push(Buffer.from(u.buffer)); o += u.byteLength; console.log(n, I.length / 3, '→', u.length / 3, 'fel', e.toFixed(3));
}
let j = Buffer.from(JSON.stringify({ a: h })); while ((j.length + 4) % 4) j = Buffer.concat([j, Buffer.from(' ')]); const l = Buffer.alloc(4); l.writeUInt32LE(j.length); const ut = gzipSync(Buffer.concat([l, j, ...bs]), { level: 9 }); writeFileSync('public/models/vimmel.bin', ut); console.log((ut.length / 1024).toFixed(0), 'kB');
