import { defineConfig } from 'vite';
export default defineConfig({
  base: './',
  worker: { format: 'es' },
  build: { target: 'es2022', chunkSizeWarningLimit: 6000, assetsInlineLimit: 0 },
  preview: { port: 5173, allowedHosts: ['.up.railway.app', 'localhost'] },
  server: { port: 5173, ...(process.env.NOHMR ? { hmr: false as const } : {}), watch: { ignored: ['**/data/**', '**/public/world/**', '**/tools/**'] } },
});
