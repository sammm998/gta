/** Stadens lampor på håll: varje gatlykta och porchlampa i dalen som en ljuspunkt, synlig på mil. Tänds på natten. */
import { TAL } from '../data/tal'; import { LOCAL } from '../data/stad';
import { AdditiveBlending, BufferAttribute, Group, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, MeshBasicNodeMaterial, Sphere, Vector3 } from 'three/webgpu';
import { attribute, cameraPosition, cameraProjectionMatrix, cameraViewMatrix, exp, float, length, max, min, mix, positionGeometry, screenSize, sin, smoothstep, step, varying, vec3, vec4 } from 'three/tsl';
import { G, VAL, valData, valTex } from '../gfx/globals'; import type { N } from '../gfx/worldmat'; import type { Nav } from '../game/nav'; import { mulberry } from './meshbuild';
const TILE = 4000;
export class CityLights {
  readonly group = new Group(); count = 0;
  constructor() { this.group.name = 'stadsljus'; this.group.visible = false; }
  build(nav: Nav): void {
    const tiles = new Map<string, number[]>(), r = mulberry(77), dens = new Map<number, number>(), key = (x: number, z: number) => (Math.floor(x / 500) + 400) * 1000 + Math.floor(z / 500) + 400; const mid = { x: 0, y: 0, z: 0, tx: 0, tz: 0 };
    for (let i = 0; i < nav.n; i++) { const e = nav.edge(i); if (e.cls > 11) continue; nav.point(e, e.L / 2, mid); const k = key(mid.x, mid.z); dens.set(k, (dens.get(k) ?? 0) + e.L); }
    const put = (x: number, y: number, z: number, w: number) => { const k = `${Math.floor(x / TILE)}_${Math.floor(z / TILE)}`; let t = tiles.get(k); if (!t) tiles.set(k, t = []); t.push(x, y, z, w); this.count++; glow(x, z, Math.abs(w)); };
    const sum = new Float32Array(VAL.nx * VAL.nz), glow = (x: number, z: number, w: number) => { const i = Math.floor((x - VAL.x0) / VAL.m), j = Math.floor((z - VAL.z0) / VAL.m); if (i >= 0 && j >= 0 && i < VAL.nx && j < VAL.nz) sum[j * VAL.nx + i]! += w; };
    for (let i = 0; i < nav.n; i++) {
      const e = nav.edge(i); if (e.cls > 11 || e.L < 12) continue; nav.point(e, e.L / 2, mid); const urban = dens.get(key(mid.x, mid.z)) ?? 0; if (urban < (e.cls <= 1 ? 2600 : 1500)) continue;
      const big = e.cls <= 7, st = e.cls <= 1 ? 72 : big ? 48 : e.cls === 11 ? 95 : 66, w = e.w / 2 + 1.4, cool = r() < (TAL ? .5 : .3); let side = r() < .5 ? 1 : -1;
      for (let s = st * (.25 + r() * .5); s < e.L; s += st) { nav.point(e, s, mid); side = -side; const o = side * w; put(mid.x - mid.tz * o, mid.y + (big ? 10.5 : 8), mid.z + mid.tx * o, (big ? 1 : .55) * (.7 + r() * .6) * (cool || r() < .12 ? -1 : 1)); }
      // the Strip och Fremont Street: fasader, skyltar och skärmar lyser upp allt omkring
      const nm = nav.name(e); if (TAL && LOCAL ? TAL.busy.test(nm) && Math.hypot(mid.x - LOCAL.core[0], mid.z - LOCAL.core[1]) < LOCAL.core[2] * 1.6 : /Las Vegas Boulevard South/.test(nm) && Math.abs(mid.z) < 5200 || /^Fremont Street/.test(nm) && Math.hypot(mid.x - 2700, mid.z + 6000) < 900) for (let s = 0; s < e.L; s += 40) { nav.point(e, s, mid); for (const [a, b, w] of [[0, 0, 9], [220, 0, 4], [-220, 0, 4], [0, 220, 4], [0, -220, 4]] as const) glow(mid.x + a, mid.z + b, w * (e.ow ? .5 : 1)); }
      // lampor vid husens dörrar
      if (e.cls >= 8 && e.cls <= 10) for (let s = 12 + r() * 20; s < e.L - 6; s += 18 + r() * 40) { nav.point(e, s, mid); const o = (r() < .5 ? 1 : -1) * (w + 8 + r() * 7); put(mid.x - mid.tz * o, mid.y + 2.6, mid.z + mid.tx * o, .05 + r() * .13); }
    }
    for (let j = 0; j < VAL.nz; j++) for (let i = 0; i < VAL.nx; i++) { let a = 0, b = 0; for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { const q = i + u, r2 = j + v; if (q < 0 || r2 < 0 || q >= VAL.nx || r2 >= VAL.nz) continue; const w = (2 - Math.abs(u)) * (2 - Math.abs(v)); a += sum[r2 * VAL.nx + q]! * w; b += w; } const o = (j * VAL.nx + i) * 4; valData[o] = Math.min(.0045, a / b * 8e-5); /* diset över staden: starkast över the Strip och Fremont Street, når tak och torn */ const X = VAL.x0 + (i + .5) * VAL.m, Z = VAL.z0 + (j + .5) * VAL.m, t = Math.max(0, Math.min(1, ((X - 0) * 1700 + (Z - 3500) * -7300) / (1700 ** 2 + 7300 ** 2))), d = Math.hypot(X - t * 1700, Z - 3500 + t * 7300), e = Math.hypot(X - 2750, Z + 6200); valData[o + 1] = valData[o]! * .16 + (LOCAL ? .0013 * Math.exp(-((Math.hypot(X - LOCAL.core[0], Z - LOCAL.core[1]) / LOCAL.core[2]) ** 2)) : .0021 * Math.exp(-((d / 1500) ** 2)) + .0014 * Math.exp(-((e / 900) ** 2))); }
    valTex.needsUpdate = true;
    const m = this.material(), quad = new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3);
    for (const [k, t] of tiles) { const [i, j] = k.split('_').map(Number) as [number, number], g = new InstancedBufferGeometry(); g.setAttribute('position', quad); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aP', new InstancedBufferAttribute(new Float32Array(t), 4)); g.instanceCount = t.length / 4; let y0 = 1e9, y1 = -1e9; for (let q = 1; q < t.length; q += 4) { y0 = Math.min(y0, t[q]!); y1 = Math.max(y1, t[q]!); } g.boundingSphere = new Sphere(new Vector3((i + .5) * TILE, (y0 + y1) / 2, (j + .5) * TILE), Math.hypot(TILE * .71, (y1 - y0) / 2) + 20); const o = new Mesh(g, m); o.name = 'stadsljus'; o.renderOrder = 3; o.castShadow = o.receiveShadow = false; this.group.add(o); }
  }
  private material(): MeshBasicNodeMaterial {
    const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending, fog: false }); m.name = 'stadsljus'; const a = attribute('aP', 'vec4') as N, c = (positionGeometry as N).xy, v = (cameraViewMatrix as N).mul(vec4(a.xyz, 1)) as N, d = length(v.xyz) as N, clip = (cameraProjectionMatrix as N).mul(v) as N;
    const px = float(2).div((cameraProjectionMatrix as N).element(1).element(1).mul((screenSize as N).y)) as N, rp = max(float(.32).div(d.mul(px)), 1.7) as N; // radie i bildpunkter
    m.vertexNode = vec4(clip.xy.add(c.mul(rp).mul(2).div(screenSize as N).mul(clip.w)), clip.zw) as never;
    const I = a.w.abs(), foot = rp.mul(px).mul(d) as N, haze = exp(d.mul((G.fog as N).mul(-1.4))), tw = sin((G.time as N).mul(2.1).add(a.x.mul(3.7)).add(a.z)).mul(smoothstep(1500, 6000, d)).mul(.16).add(1);
    /* lågt ner skymmer hus och träd det mesta: annars läggs tusentals lampor ovanpå varandra till ett vitt band längs horisonten */ const fri = mix(mix(float(.0), float(.10), step(.3, I)), 1, smoothstep(.002, .035, (cameraPosition as N).y.sub(a.y).div(d))) as N;
    const L = min(I.mul(.30).div(foot.mul(foot).mul(1.4)), (G.lamp as N).mul(26)).mul(haze).mul(tw).mul(/* från luften: som på ett foto med lite längre slutartid */ smoothstep(600, 4000, d).mul(3.5).add(1)).mul(fri).mul(smoothstep(320, 800, d)).mul(smoothstep(.25, .8, G.night as N));
    const col = varying(mix(TAL ? vec3(1, .82, .6) : vec3(1, .66, .34), vec3(.86, .93, 1), step(a.w, 0)).mul(L)) as N, u = varying(c) as N; m.colorNode = col.mul(exp(u.dot(u).mul(-3.2)).sub(.04).max(0)); return m;
  }
  update(): void { this.group.visible = (G.night.value as number) > .26; }
}
