/** Delar ut det byggda spelet (dist): packat, med rätt cache-regler och utan att läsa utanför mappen. */
import { createReadStream } from 'node:fs'; import { readFile, stat } from 'node:fs/promises'; import { extname, join, normalize, sep } from 'node:path'; import { promisify } from 'node:util'; import { brotliCompress, constants, gzip } from 'node:zlib';
const br = promisify(brotliCompress), gz = promisify(gzip);
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.woff': 'font/woff', '.woff2': 'font/woff2', '.ktx2': 'image/ktx2', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.txt': 'text/plain; charset=utf-8', '.ico': 'image/x-icon' };
const PACK = new Set(['.html', '.js', '.css', '.json', '.wasm', '.svg', '.txt', '.glb']);
export function files(root) {
  const packed = new Map(); let bytes = 0; const pack = (key, path, kind) => { let p = packed.get(key); if (!p) { p = readFile(path).then(b => kind === 'br' ? br(b, { params: { [constants.BROTLI_PARAM_QUALITY]: b.length > 3e6 ? 5 : 8, [constants.BROTLI_PARAM_SIZE_HINT]: b.length } }) : gz(b, { level: 6 })).then(o => { bytes += o.length; if (bytes > 160e6) { packed.clear(); bytes = 0; } return o; }); p.catch(() => packed.delete(key)); packed.set(key, p); } return p; };
  return async (req, res) => {
    if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405, { allow: 'GET, HEAD' }).end(); return; }
    let u; try { u = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { res.writeHead(400).end(); return; }
    if (u.includes('\0')) { res.writeHead(400).end(); return; } if (u.endsWith('/')) u += 'index.html'; const path = normalize(join(root, u)); if (path !== root && !path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    let s; try { s = await stat(path); if (!s.isFile()) throw 0; } catch { res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store' }).end('Not found'); return; }
    const ext = extname(path), tag = `W/"${s.size.toString(36)}-${Math.floor(s.mtimeMs).toString(36)}"`, H = { 'content-type': TYPE[ext] ?? 'application/octet-stream', etag: tag, 'x-content-type-options': 'nosniff', 'cache-control': u.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : ext === '.html' || ext === '.json' ? 'no-cache' : 'public, max-age=3600, stale-while-revalidate=604800' };
    if (req.headers['if-none-match'] === tag) { res.writeHead(304, H).end(); return; }
    const acc = String(req.headers['accept-encoding'] ?? ''), kind = PACK.has(ext) && s.size > 1024 ? /\bbr\b/.test(acc) ? 'br' : /\bgzip\b/.test(acc) ? 'gzip' : '' : '';
    if (PACK.has(ext)) H.vary = 'accept-encoding';
    if (kind) { try { const b = await pack(`${kind} ${path} ${tag}`, path, kind); res.writeHead(200, { ...H, 'content-encoding': kind, 'content-length': b.length }); res.end(req.method === 'HEAD' ? undefined : b); return; } catch { /* skicka opackat */ } }
    res.writeHead(200, { ...H, 'content-length': s.size }); if (req.method === 'HEAD') { res.end(); return; } const f = createReadStream(path); f.on('error', () => res.destroy()); res.on('close', () => f.destroy()); f.pipe(res);
  };
}
