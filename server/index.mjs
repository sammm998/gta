/** Spelets server: delar ut det byggda spelet. Startas med `npm start` efter `npm run build`. */
import { createServer } from 'node:http'; import { existsSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { files } from './files.mjs';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '..', 'dist'), ports = [...new Set([Number(process.env.PORT) || 5173, ...(process.env.RAILWAY_ENVIRONMENT_ID ? [5173] : [])])]; // på Railway pekar adressen på 5173, även om PORT är något annat
if (!existsSync(join(root, 'index.html'))) { console.error('Spelet är inte byggt. Kör först: npm run build'); process.exit(1); }
const serve = files(root), on = (q, r) => { serve(q, r).catch(e => { console.error(e); if (!r.headersSent) r.writeHead(500); r.end(); }); };
const all = ports.map((port, i) => { const h = createServer(on); h.keepAliveTimeout = 65000; h.headersTimeout = 70000; h.on('error', e => { console.error(e.message); if (!i) process.exit(1); }); h.listen(port, '0.0.0.0', () => console.log(`NEON MIRAGE: http://localhost:${port}`)); return h; });
for (const s of ['SIGTERM', 'SIGINT']) process.on(s, () => { let n = all.length; for (const h of all) { h.close(() => { if (!--n) process.exit(0); }); h.closeIdleConnections(); } setTimeout(() => process.exit(0), 3000).unref(); });
