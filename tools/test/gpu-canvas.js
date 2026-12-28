// Injiceras före sidan i testwebbläsaren. Den här containern har ingen skärm/GPU, och Chromiums
// WebGPU-canvas kraschar då. Vi ersätter bara själva canvas-kopplingen med en vanlig GPU-textur.
(() => {
  const orig = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (t, ...a) {
    if (t !== 'webgpu') return orig.call(this, t, ...a);
    if (this.__fake) return this.__fake;
    const cv = this; let cfg = null, tex = null;
    const f = {
      canvas: cv, configure(c) { cfg = c; tex?.destroy(); tex = null; }, unconfigure() { tex?.destroy(); tex = null; }, getConfiguration() { return cfg; },
      getCurrentTexture() {
        if (!tex || tex.width !== cv.width || tex.height !== cv.height) { tex?.destroy(); tex = cfg.device.createTexture({ size: [cv.width, cv.height], format: cfg.format, usage: 0x10 | 0x01 | 0x04 }); }
        return tex;
      },
      async grab() {
        const d = cfg.device, w = tex.width, h = tex.height, half = cfg.format.includes('16float'), bpp = half ? 8 : 4, bpr = Math.ceil(w * bpp / 256) * 256;
        const buf = d.createBuffer({ size: bpr * h, usage: 9 }); const e = d.createCommandEncoder();
        e.copyTextureToBuffer({ texture: tex }, { buffer: buf, bytesPerRow: bpr }, [w, h]); d.queue.submit([e.finish()]); await buf.mapAsync(1);
        const raw = buf.getMappedRange(), out = new Uint8ClampedArray(w * h * 4);
        const f16 = v => { const s = v >> 15, x = (v >> 10) & 31, m = v & 1023; const r = x === 0 ? m / 1024 * 2 ** -14 : (1 + m / 1024) * 2 ** (x - 15); return s ? -r : r; };
        const bgr = cfg.format.startsWith('bgra');
        for (let y = 0; y < h; y++) { const src = half ? new Uint16Array(raw, y * bpr, w * 4) : new Uint8Array(raw, y * bpr, w * 4);
          for (let x = 0; x < w; x++) for (let c = 0; c < 3; c++) out[(y * w + x) * 4 + c] = half ? f16(src[x * 4 + c]) * 255 : src[x * 4 + (bgr ? 2 - c : c)]; }
        for (let i = 3; i < out.length; i += 4) out[i] = 255;
        buf.unmap(); const o = document.createElement('canvas'); o.width = w; o.height = h; orig.call(o, '2d').putImageData(new ImageData(out, w, h), 0, 0); return o.toDataURL('image/png');
      },
    };
    window.__gpuCanvas = f; return (cv.__fake = f);
  };
})();
