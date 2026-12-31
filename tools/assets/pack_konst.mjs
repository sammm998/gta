// Packar data/cache/konst/*.png till public/tex/konst/*.ktx2 (ETC1S: liten fil, målningar tål det). node tools/assets/pack_konst.mjs [namn,namn]
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs'; import sharp from 'sharp'; import { encodeToKTX2 } from 'ktx2-encoder';
const src = 'data/cache/konst', out = 'public/tex/konst'; mkdirSync(out, { recursive: true }); const only = process.argv[2]?.split(',');
for (const f of readdirSync(src).filter(f => f.endsWith('.png') && (!only || only.includes(f.slice(0, -4))))) {
  const imageDecoder = async buf => { const { data, info } = await sharp(buf).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
  const k = await encodeToKTX2(new Uint8Array(readFileSync(`${src}/${f}`)), { isUASTC: false, qualityLevel: 200, compressionLevel: 2, generateMipmap: true, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, isKTX2File: true, needSupercompression: false, imageDecoder }); writeFileSync(`${out}/${f.replace('png', 'ktx2')}`, k); console.log(f, (k.length / 1024).toFixed(0) + ' kB'); }
