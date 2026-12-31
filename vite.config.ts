import { defineConfig } from 'vitest/config'; import { net } from './server/net.mjs';
/** Onlineservern följer med när man utvecklar, så att två flikar kan mötas. */
const online = { name: 'online', configureServer(s: { httpServer: { on(e: string, f: (...a: never[]) => void): void } | null }) { const n = net(); s.httpServer?.on('upgrade', ((q: never, k: never, h: never) => { n.upgrade(q, k, h); }) as never); } };
export default defineConfig({
  base: './', plugins: [online],
  // proven mäter inte fart: en överlastad dator ska inte ge falska fel
  test: { testTimeout: 90000 },
  worker: { format: 'es' },
  build: { target: 'es2022', chunkSizeWarningLimit: 6000, assetsInlineLimit: 0 },
  preview: { port: 5173, allowedHosts: ['.up.railway.app', 'localhost'] },
  server: { port: 5173, ...(process.env.NOHMR ? { hmr: false as const } : {}), watch: { ignored: ['**/data/**', '**/public/world/**', '**/tools/**'] } },
});
