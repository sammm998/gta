/** Skuggfilter som känner ytans lutning: varje prov jämförs med ytans eget djup just där.
 *  Då räcker en liten marginal, och skuggan börjar precis där saker möts, utan ränder på flacka ytor. */
import { Matrix3, Matrix4, Vector2, type LightShadow } from 'three/webgpu'; import { add, clamp, float, Fn, interleavedGradientNoise, normalWorldGeometry, renderGroup, screenCoordinate, select, texture, uniform, vec2, vogelDiskSample } from 'three/tsl';
import { G } from './globals'; import type { N } from './worldmat';
/** Material som böjs i hörnprogrammet har ingen pålitlig normal här. */
const BENT = new Set(['människa', 'bil', 'hjul', 'bilglas']);
const lut = new WeakMap<LightShadow, N>();
/** Skuggans lutningsmatris: räknar om en normal i världen till skuggbildens uv och djup. */
const slope = (s: LightShadow): N => { let u = lut.get(s); if (!u) { const m = new Matrix3(), t = new Matrix4(); u = (uniform(m) as N).setGroup(renderGroup).onRenderUpdate(() => { m.getNormalMatrix(t.copy(s.matrix)); return m; }); lut.set(s, u!); } return u!; };
const rs = new WeakMap<LightShadow, N>();
/** Filtrets radie i skuggbildens mått. */
const spread = (s: LightShadow): N => { let u = rs.get(s); if (!u) { u = (uniform(new Vector2()) as N).setGroup(renderGroup).onRenderUpdate((_: unknown, n: { value: Vector2 }) => n.value.set(s.radius / s.mapSize.x, s.radius / s.mapSize.y)); rs.set(s, u!); } return u!; };
/** brus: hur mycket mönstret vrids från bildpunkt till bildpunkt. 0 = jämna kanter, 1 = prickar som TAA sedan jämnar ut på det som står still. Folk och bilar i rörelse behåller prickarna, därför hålls det lågt. */
export const shadowFilter = (samples: number, brus = 1): N => (Fn as N)(({ depthTexture, shadowCoord, shadow, depthLayer }: { depthTexture: N; shadowCoord: N; shadow: LightShadow; depthLayer: number }, b: { material: { name: string } }) => {
  const r = spread(shadow); const phi = (interleavedGradientNoise as N)(screenCoordinate.xy.add((G.leaf as N).x)).mul(Math.PI * 2 * brus).add(.6);
  let g: N = vec2(0); if (!BENT.has(b.material?.name)) { const q = slope(shadow).mul(normalWorldGeometry) as N, z = select(q.z.abs().lessThan(1e-9), float(1e-9), q.z) as N; g = vec2(q.x.div(z).negate(), q.y.div(z)); }
  const at = (i: number): N => { const o = (vogelDiskSample as N)(i, samples, phi).mul(r) as N, d = clamp(o.x.mul(g.x).add(o.y.mul(g.y)), -2e-3, 2e-3); let t: N = texture(depthTexture, shadowCoord.xy.add(o)); if (depthTexture.isArrayTexture) t = t.depth(depthLayer); return t.compare(shadowCoord.z.add(d)); };
  const s: N[] = []; for (let i = 0; i < samples; i++) s.push(at(i)); return s.reduce((a, c) => add(a, c) as N).div(samples);
});
