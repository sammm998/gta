/** Tar emot spelets anonyma fartrapporter (POST /perf) och skriver dem i loggen. Sparar ingen adress och inget som pekar ut någon. */
const NUM = ['n', 'cores', 'dpr', 'sharp', 'light', 'fps', 'p95', 'p99', 'max', 'hitches', 'sim', 'draw', 'gpu', 'calls', 'tris', 'heap', 'tex', 'buf', 'hour', 'up', 'cost', 'prog'], STR = { api: 8, vendor: 70, arch: 40, level: 8, res: 12, pos: 16, where: 20, why: 600 }, LIST = { hit: 60, err: 200 };
const clean = (v, n) => String(v ?? '').replace(/[^\x20-\x7e\u00a0-\u024f×]/g, ' ').slice(0, n);
/** Plockar ut bara de kända fälten. Ger null om det inte ser ut som en rapport. */
export function tidy(t) { let q; try { q = JSON.parse(t); } catch { return null; } if (!q || typeof q !== 'object' || !Number.isFinite(q.fps)) return null; const o = {}; for (const k of NUM) if (Number.isFinite(q[k])) o[k] = q[k]; for (const [k, n] of Object.entries(STR)) if (q[k]) o[k] = clean(q[k], n); for (const [k, n] of Object.entries(LIST)) if (Array.isArray(q[k]) && q[k].length) o[k] = q[k].slice(0, 6).map(v => clean(v, n)); return o; }
export function perf(log = console.log) {
  let n = 0, t0 = 0; return (q, r) => { const end = c => { r.writeHead(c, { 'cache-control': 'no-store' }); r.end(); }; if (q.method !== 'POST') { q.resume(); return end(405); } const now = Date.now(); if (now - t0 > 6e4) { t0 = now; n = 0; } if (++n > 120) { q.resume(); return end(429); }
    let s = '', big = false; q.setEncoding('utf8'); q.on('data', c => { if (big) return; s += c; if (s.length > 4096) { big = true; s = ''; end(413); } }); q.on('end', () => { if (big) return; const o = tidy(s); if (!o) return end(400); log('PERF ' + JSON.stringify(o)); end(204); }); q.on('error', () => { /* avbruten */ }); };
}
