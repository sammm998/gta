// Packar data/cache/pack/*.png till KTX2 (UASTC + RDO + zstd). Användning: node pack_ktx2.mjs [start] [slut]
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync } from 'node:fs';
import sharp from 'sharp';
import { encodeToKTX2 } from 'ktx2-encoder';
const src = 'data/cache/pack', out = 'public/tex'; mkdirSync(out, { recursive: true });
const [a = 0, b = 99] = process.argv.slice(2).map(Number);
const files = readdirSync(src).filter(f => /^[ab]\d+\.png$/.test(f)).filter(f => { const n = +f.slice(1, 3); return n >= a && n < b; });
for (const f of files) {
  const o = `${out}/${f.replace('png', 'ktx2')}`; if (existsSync(o)) continue;
  const srgb = f[0] === 'a';
  const imageDecoder = async buf => { const { data, info } = await sharp(buf).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
  const k = await encodeToKTX2(new Uint8Array(readFileSync(`${src}/${f}`)), { isUASTC: true, enableRDO: true, rdoQualityLevel: 4, uastcLDRQualityLevel: 1, needSupercompression: true, generateMipmap: true, isPerceptual: srgb, isSetKTX2SRGBTransferFunc: srgb, isKTX2File: true, imageDecoder });
  writeFileSync(o, k); console.log(o, (k.length / 1024).toFixed(0) + ' kB');
}
