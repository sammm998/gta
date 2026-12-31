// Packar data/cache/trad/ut/*.png (tools/assets/trad.py) till public/tex/trad/*.ktx2. Användning: node tools/assets/pack_trad.mjs [namn ...]
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'; import sharp from 'sharp'; import { encodeToKTX2 } from 'ktx2-encoder';
const src = 'data/cache/trad/ut', out = 'public/tex/trad'; mkdirSync(out, { recursive: true }); const val = process.argv.slice(2);
for (const f of readdirSync(src).filter(f => f.endsWith('.png') && (!val.length || val.some(v => f.includes(v))))) {
  const srgb = f[0] !== 'n', imageDecoder = async buf => { const { data, info } = await sharp(buf).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
  const k = await encodeToKTX2(new Uint8Array(readFileSync(`${src}/${f}`)), { isUASTC: true, enableRDO: true, rdoQualityLevel: 3, uastcLDRQualityLevel: 1, needSupercompression: true, generateMipmap: true, isPerceptual: srgb, isSetKTX2SRGBTransferFunc: srgb, isKTX2File: true, imageDecoder }); writeFileSync(`${out}/${f.replace('png', 'ktx2')}`, k); console.log(f, (k.length / 1024).toFixed(0) + ' kB');
}
