/** Molntussar: cumulusmoln räknas fram med strålgång genom en volym och sparas i en karta över himlen. Räknas om bit för bit när solen eller vädret ändras. */
import { ClampToEdgeWrapping, Data3DTexture, DataTexture, HalfFloatType, LinearFilter, MeshBasicNodeMaterial, QuadMesh, RenderTarget, RepeatWrapping, RGBAFormat, RGFormat, UnsignedByteType, type WebGPURenderer } from 'three/webgpu';
import { renderGroup, Break, Fn, If, Loop, atan, clamp, dot, exp, float, floor, fract, max, min, mix, normalize, pow, sin, smoothstep, sqrt, texture, texture3D, uniform, uv, vec2, vec3, vec4 } from 'three/tsl'; import { mulberry } from './meshbuild';
import { G, skyRadiance } from '../gfx/globals';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
const W = 2048, H = 512, TX = 8, TY = 3, BASE = 2300, TOP = 4700;
const mk = () => { const t = new RenderTarget(W, H, { type: HalfFloatType, format: RGBAFormat, depthBuffer: false }); t.texture.wrapS = RepeatWrapping; t.texture.wrapT = ClampToEdgeWrapping; t.texture.minFilter = t.texture.magFilter = LinearFilter; t.texture.generateMipmaps = false; return t; };
/** Brus som räknas ut en gång på processorn och går runt i kanterna: en volym med blomkålsformer (r = stora, g = små) och en karta över var molnen samlas. */
function volume(): Data3DTexture {
  const n = 64, d = new Uint8Array(n * n * n * 2), r = mulberry(77), cells = (k: number): ((x: number, y: number, z: number) => number) => { const p = new Float32Array(k * k * k * 3); for (let i = 0; i < p.length; i++) p[i] = r(); const m = (a: number): number => (a + k) % k; return (x, y, z) => { const X = Math.floor(x * k), Y = Math.floor(y * k), Z = Math.floor(z * k), fx = x * k - X, fy = y * k - Y, fz = z * k - Z; let b = 9; for (let c = -1; c < 2; c++) for (let e = -1; e < 2; e++) for (let a = -1; a < 2; a++) { const i = (m(X + a) + k * (m(Y + e) + k * m(Z + c))) * 3, dx = a + p[i]! - fx, dy = e + p[i + 1]! - fy, dz = c + p[i + 2]! - fz, q = dx * dx + dy * dy + dz * dz; if (q < b) b = q; } return 1 - Math.min(1, Math.sqrt(b) * 1.05); }; };
  const A = cells(4), B = cells(8), C = cells(15), D = cells(26); let j = 0; for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const u = x / n, v = y / n, w = z / n, b = B(u, v, w), c = C(u, v, w); d[j++] = 255 * Math.min(1, A(u, v, w) * .56 + b * .30 + c * .14); d[j++] = 255 * Math.min(1, b * .42 + c * .34 + D(u, v, w) * .24); }
  const t = new Data3DTexture(d, n, n, n); t.format = RGFormat; t.type = UnsignedByteType; t.wrapS = t.wrapT = t.wrapR = RepeatWrapping; t.minFilter = t.magFilter = LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
function cover2(): DataTexture {
  const n = 256, r = mulberry(1905), o = [3, 6, 11, 23, 45].map(k => ({ k, g: Float32Array.from({ length: k * k }, () => r() * 2 - 1) })), d = new Uint8Array(n * n * 2), q = (t: number): number => t * t * t * (t * (t * 6 - 15) + 10); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let s = 0, a = .52; for (const { k, g } of o) { const X = x / n * k, Y = y / n * k, i = Math.floor(X), j = Math.floor(Y), u = q(X - i), v = q(Y - j), G2 = (a: number, b: number): number => g[(a % k) + k * (b % k)]!; s += a * ((G2(i, j) * (1 - u) + G2(i + 1, j) * u) * (1 - v) + (G2(i, j + 1) * (1 - u) + G2(i + 1, j + 1) * u) * v); a *= .6; } d[(y * n + x) * 2] = 255 * Math.max(0, Math.min(1, s * .62 + .5)); }
  const t = new DataTexture(d, n, n, RGFormat, UnsignedByteType); t.wrapS = t.wrapT = RepeatWrapping; t.minFilter = t.magFilter = LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
export class Clouds {
  private a = mk(); private b = mk(); private cover = uniform(.2).setGroup(renderGroup); private seed = uniform(0).setGroup(renderGroup); private spin = uniform(0).setGroup(renderGroup); private quad: QuadMesh; private n = -1; private map: N = texture(this.a.texture);
  constructor(private r: WebGPURenderer) { const m = new MeshBasicNodeMaterial({ depthTest: false, depthWrite: false, fog: false, toneMapped: false }); m.fragmentNode = this.march(); this.quad = new QuadMesh(m); }
  /** Molnens ljus (rgb) och täckning (a) i en riktning. */
  sample(d: N): N { const el = clamp(d.y, 0, 1), v = sqrt(el), u = (atan(d.z, d.x) as N).div(Math.PI * 2).add(this.spin); return this.map.sample(vec2(fract(u), v.mul((H - 1) / H).add(.5 / H))).mul(smoothstep(.012, .06, d.y)); }
  private march(): N {
    const cover = this.cover as N, seed = this.seed as N;
    const vol = texture3D(volume()) as N, map = texture(cover2()) as N;
    // var det finns moln, och hur höga de blir: platt undersida, rundad topp, blomkål i kanten
    const dens = (p: N, fine: boolean): N => { const c = smoothstep(cover.mul(-.62).add(.66), cover.mul(-.62).add(.90), map.sample(p.xz.div(34000).add(seed)).level(0).r) as N, h = p.y.sub(BASE).div(TOP - BASE) as N, prof = smoothstep(0, .045, h).mul(smoothstep(c.mul(.92).add(.08), c.mul(.30), h)) as N; const q = p.div(vec3(4300, 3500, 4300)) as N; let s = vol.sample(q).level(0).r as N; if (fine) s = s.sub(vol.sample(q.mul(3.7).add(.37)).level(0).g.oneMinus().mul(.20)); return clamp(s.sub(mix(float(fine ? .78 : .86), float(fine ? .20 : .30), c.mul(prof))).mul(3.6), 0, 1).mul(prof).mul(smoothstep(0, .12, c)); };
    return Fn(() => {
      const st = uv() as N, v = st.y as N, el = v.mul(v) as N, az = st.x.mul(Math.PI * 2) as N, ce = sqrt(max(el.mul(el).oneMinus(), 0)) as N, d = vec3((az as N).cos().mul(ce), max(el, .004), (az as N).sin().mul(ce)).toVar() as N;
      // jordens krökning: molnbasen närmar sig horisonten på 60–80 km
      const R = 3.2e6, hit = (h: number): N => { const b = d.y.mul(R) as N; return sqrt(b.mul(b).add(2 * R * h)).sub(b); }; const t0 = hit(BASE) as N, t1 = min(hit(TOP), t0.add(16000)) as N; const n = 44, dt = t1.sub(t0).div(n).toVar() as N;
      const jit = fract(sin(dot(floor(st.mul(vec2(W, H))) as N, vec2(12.9898, 78.233)) as N).mul(43758.5453)) as N; const t = t0.add(dt.mul(jit)).toVar() as N, T = float(1).toVar() as N, L = vec3(0).toVar() as N, far = float(0).toVar() as N;
      const S = normalize(vec3((G.sunDir as N).x, max((G.sunDir as N).y, .05), (G.sunDir as N).z)) as N, mu = dot(d, S) as N; const hg = (g: number): N => float((1 - g * g) / (4 * Math.PI)).div(pow(float(1 + g * g).sub(mu.mul(2 * g)), 1.5)); const ph = hg(.62).mul(.55).add(hg(-.18).mul(.45)).toVar() as N;
      const top = skyRadiance(vec3(d.x.mul(.3), .9, d.z.mul(.3))).toVar() as N, /* marken under lyser upp undersidan. Molnen är grå i skuggan, bara lite färgade av marken */ g0 = vec3(G.groundRad as N) as N, low = mix(vec3(dot(g0, vec3(.2126, .7152, .0722))).mul(vec3(.97, 1, 1.06)), g0, .22).mul((G.night as N).mul(-.82).add(1)).mul(.95).toVar() as N, sunC = vec3(G.sunCol as N).toVar() as N;
      Loop(n, () => {
        const p = d.mul(t).toVar() as N; p.y.assign(t.mul(d.y).add(t.mul(t).div(2 * R))); const q = dens(p, true).toVar() as N;
        If(q.greaterThan(.004), () => {
          const od = float(0).toVar() as N; let s = 70; for (let i = 0; i < 5; i++) { od.addAssign(dens(p.add(S.mul(s)), false).mul(s * .85)); s *= 1.95; }
          const k = .021, tau = q.mul(dt).mul(k) as N, /* ljus som studsat många gånger tränger långt in: därför är tjocka moln grå, inte svarta */ sun = exp(od.mul(-k)).mul(.68).add(exp(od.mul(-k * .22)).mul(.24)).add(exp(od.mul(-k * .045)).mul(.13)) as N; const h = clamp(p.y.sub(BASE).div(TOP - BASE), 0, 1) as N;
          const src = sunC.mul(sun).mul(ph.add(.105)).mul(1.35).add(mix(low, top, h.mul(.75).add(.25)).mul(.92)).add(vec3(G.glow as N).mul(h.mul(-.7).add(1)).mul(.7)) as N; const a = exp(tau.negate()) as N; far.addAssign(T.mul(a.oneMinus()).mul(t)); L.addAssign(src.mul(T).mul(a.oneMinus())); T.mulAssign(a);
        });
        t.addAssign(dt); If(T.lessThan(.015), () => { Break(); });
      });
      const al = T.oneMinus() as N, dist = far.div(max(al, 1e-3)) as N, air = exp(dist.div(-38000)) as N, hz = skyRadiance(d) as N; // luften framför molnen bleker dem mot horisonten
      return vec4(mix(hz.mul(al), L, air), al);
    })();
  }
  /** Börja om kartan med nytt ljus eller ny molnmängd. now = allt på en gång (vid start). */
  rebuild(cloud: number, now = false): void { (this.cover as { value: number }).value = cloud; this.n = 0; if (now) { while (this.n >= 0) this.step(); } }
  /** En ruta av kartan per bildruta, sedan byts den in. */
  step(): void {
    if (this.n < 0) return; const r = this.r, t = this.b, i = this.n % TX, j = Math.floor(this.n / TX), w = W / TX, h = Math.ceil(H / TY); t.viewport.set(0, 0, W, H); t.scissor.set(i * w, j * h, w, Math.min(h, H - j * h)); t.scissorTest = true;
    const old = r.getRenderTarget(), ac = r.autoClear; r.setRenderTarget(t); r.autoClear = false; this.quad.render(r); r.setRenderTarget(old); r.autoClear = ac;
    if (++this.n >= TX * TY) { this.n = -1; const q = this.a; this.a = this.b; this.b = q; this.map.value = this.a.texture; }
  }
  update(time: number): void { this.spin.value = (time * 1.1e-5) % 1; this.step(); }
}
