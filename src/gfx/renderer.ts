import { Camera, HalfFloatType, NoToneMapping, PCFShadowMap, RenderPipeline, Scene, SRGBColorSpace, UnsignedByteType, WebGPURenderer, PassNode, Texture } from 'three/webgpu';
import { G } from './globals'; import { clean, cleanMove, patchClean } from './clean'; import { farView, slim } from './slim'; import { live } from './live'; import { leak } from './leak';
import {
  step, builtinAOContext, builtinIndirectSpecularContext, unpackRGBToNormal, context, packNormalToRGB, float, Fn, If, mix, mrt, normalView, output, pass, roughness, metalness, sample, screenSize, screenUV, smoothstep, time, uniform, vec2, vec3, vec4, velocity, velocityViewZ, texture, renderOutput, clamp, dot, min, sin, fract, max, length, exp, depthToViewZ, cameraNear, cameraFar, cameraProjectionMatrixInverse, cameraWorldMatrix, getViewPosition, cameraPosition,
} from 'three/tsl';
import { ao } from 'three/addons/tsl/display/GTAONode.js';
import { ssr } from 'three/addons/tsl/display/SSRNode.js';
import { traa } from 'three/addons/tsl/display/TRAANode.js';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { fxaa } from 'three/addons/tsl/display/FXAANode.js';
import { reprojectedBeauty } from 'three/addons/tsl/display/ReprojectedBeautyNode.js';
import type { Quality } from '../core/settings';

/* eslint-disable @typescript-eslint/no-explicit-any */
export interface Post {
  pipeline: RenderPipeline; scenePass: PassNode;
  exposure: { value: number }; haze: { value: number }; vignette: { value: number }; fade: { value: number }; warmth: { value: number }; /** Kontrast (1 = neutral) och skärpa (0–1). */ contrast: { value: number }; sharp: { value: number }; rainLens: { value: number };
}

export async function createRenderer(canvas: HTMLCanvasElement, forceWebGL: boolean): Promise<WebGPURenderer> {
  const r = new WebGPURenderer({ canvas, antialias: false, reversedDepthBuffer: true, forceWebGL, powerPreference: 'high-performance', outputBufferType: HalfFloatType, trackTimestamp: false } as ConstructorParameters<typeof WebGPURenderer>[0]);
  await r.init();
  r.toneMapping = NoToneMapping; r.outputColorSpace = SRGBColorSpace;
  r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap;
  farView(r); slim(r); live(r); leak(r); patchClean();
  return r;
}

/** Filmisk tonkurva (ACES-liknande RRT/ODT-anpassning av Stephen Hill), bevarar mättad neon bättre med lätt avmättning i högdagrar. */
const filmic = /*@__PURE__*/ Fn(([c0]: [ReturnType<typeof vec3>]) => {
  const c = c0.toVar();
  const a = vec3(dot(vec3(0.59719, 0.35458, 0.04823), c), dot(vec3(0.07600, 0.90834, 0.01566), c), dot(vec3(0.02840, 0.13383, 0.83777), c)).toVar();
  const b = a.mul(a.add(0.0245786)).sub(0.000090537).div(a.mul(a.mul(0.983729).add(0.4329510)).add(0.238081)).toVar();
  return clamp(vec3(dot(vec3(1.60475, -0.53108, -0.07367), b), dot(vec3(-0.10208, 1.10813, -0.00605), b), dot(vec3(-0.00327, -0.07276, 1.07602), b)), 0, 1);
});

export function createPost(renderer: WebGPURenderer, scene: Scene, camera: Camera, q: Quality): Post {
  const pipeline = new RenderPipeline(renderer);
  pipeline.outputColorTransform = false;
  const exposure = uniform(1), haze = uniform(0), vignette = uniform(0.35), fade = uniform(0), warmth = uniform(0), rainLens = uniform(0), contrast = uniform(1.2), sharp = uniform(.85);
  const beauty = pass(scene, camera);
  beauty.renderTarget.texture.type = HalfFloatType;
  let depthNode = beauty.getTextureNode('depth');
  let color: any, aoTex: any = null;
  if (!q.pre && (q.ao || q.taa)) { // utan förpass: rörelser skrivs samtidigt som färgen, kontaktskuggan räknas ur djupet och läggs på efteråt
    beauty.setMRT(mrt({ output: clean(output), velocity: cleanMove(velocity) } as never)); const vel = beauty.getTextureNode('velocity'); (beauty.getTexture('velocity') as Texture).type = HalfFloatType; depthNode = beauty.getTextureNode('depth'); color = beauty.getTextureNode('output');
    if (q.taa) color = (traa(color, depthNode as never, vel as never, camera) as any).getTextureNode();
    if (q.ao) { const g = ao(depthNode, null as never, camera); g.resolutionScale = q.aoScale; g.radius.value = 1.2; g.thickness.value = 1.5; g.distanceExponent.value = 1.4; g.scale.value = 1.15; g.samples.value = 8; aoTex = g.getTextureNode(); }
  } else if (q.ao || q.ssr || q.taa) {
    const pre = pass(scene, camera, { samples: 0 } as never); pre.transparent = false;
    pre.setMRT(mrt({ output: vec4(packNormalToRGB(normalView), roughness), velocity: vec4(velocity as never, velocityViewZ, metalness) } as never));
    const nr = pre.getTextureNode('output'), vel = pre.getTextureNode('velocity'); depthNode = pre.getTextureNode('depth');
    (pre.getTexture('output') as Texture).type = UnsignedByteType; (pre.getTexture('velocity') as Texture).type = HalfFloatType;
      const N = sample((uv: any) => unpackRGBToNormal(nr.sample(uv).xyz)) as any;
      const ctx: any[] = [];
    if (q.ao) {
      const g = ao(depthNode, N, camera); g.resolutionScale = q.aoScale; g.radius.value = 1.2; g.thickness.value = 1.5; g.distanceExponent.value = 1.4; g.scale.value = 1.15; g.samples.value = q.ssr ? 12 : 8;
      const at = g.getTextureNode() as any, px = vec2(1, 1).div(screenSize).mul(1 / q.aoScale) as any, tap = (x: number, y: number): any => at.sample(screenUV.add(px.mul(vec2(x, y)))).r, soft = tap(-1.5, -.5).add(tap(.5, -1.5)).add(tap(1.5, .5)).add(tap(-.5, 1.5)).add(tap(0, 0)).div(5), vz0 = (depthToViewZ as any)(depthNode.sample(screenUV).r, cameraNear, cameraFar, camera).negate();
      ctx.push(builtinAOContext(mix(float(1), soft, smoothstep(.45, 1.9, vz0).mul(.7).add(.3)) as never));
    }
    if (q.ssr) {
      const prev = reprojectedBeauty(beauty, pre);
      const s = ssr(prev, depthNode, N, { roughnessNode: nr.a, metalnessNode: vel.a as never, reflectNonMetals: true, camera } as never);
      s.maxDistance.value = 45; s.thickness.value = .35; s.quality.value = .35; s.resolutionScale = q.ssrScale;
      ctx.push(builtinIndirectSpecularContext(s as never));
    }
    if (ctx.length) beauty.contextNode = context(Object.assign({}, ...ctx.map(c => c.value ?? c.contextValue ?? {})) as never);
    color = beauty.getTextureNode('output');
    if (q.taa) { const t = traa(color, depthNode as never, vel as never, camera); color = (t as any).getTextureNode(); }
  } else color = beauty.getTextureNode('output');

  // --- slutbild: värmedis, glöd, exponering, tonmappning, gradering, korn
  const luma = (c: never) => dot(c as never, vec3(0.2126, 0.7152, 0.0722));
  const uvw: any = Fn(() => {
    const uv = screenUV.toVar();
    const d = depthNode.sample(uv).r; const vz = (depthToViewZ as any)(d, cameraNear, cameraFar, camera).negate();
    const far = smoothstep(60, 700, vz).mul(haze).mul(smoothstep(0.62, 0.44, uv.y).oneMinus().oneMinus());
    const w = sin(uv.y.mul(420).add(time.mul(7))).mul(sin(uv.y.mul(170).sub(time.mul(4.3)).add(uv.x.mul(37)))).mul(0.0011);
    const drop = rainLens.mul(sin(uv.x.mul(61).add(sin(uv.y.mul(43)).mul(3))).mul(sin(uv.y.mul(57).add(time.mul(.6)))).mul(.0016));
    return uv.add(vec2(w.mul(far).add(drop), w.mul(far).mul(.8).add(drop)));
  })();
  // skärpa: lyfter fram fina detaljer utan att ge glorior (samma idé som RCAS). Räknas i ett sammanpressat ljusomfång.
  const col: any = Fn(() => {
    const at = (q.haze ? uvw : screenUV) as any, px = vec2(1, 1).div(screenSize) as any, k = exposure.mul(1.75) as any, tm = (c: any): any => { const x = clean(c).rgb.mul(k); return x.div(max(max(x.r, x.g), x.b).add(1)); };
    const e = tm(color.sample(at)).toVar(), b = tm(color.sample(at.add(px.mul(vec2(0, -1))))).toVar(), d = tm(color.sample(at.add(px.mul(vec2(-1, 0))))).toVar(), f = tm(color.sample(at.add(px.mul(vec2(1, 0))))).toVar(), h = tm(color.sample(at.add(px.mul(vec2(0, 1))))).toVar();
    const mn = min(min(b, d), min(f, h)) as any, mx = max(max(b, d), max(f, h)) as any, lo = min(mn, e).div(mx.mul(4).add(1e-4)) as any, hi = float(1).sub(max(mx, e)).div(mn.mul(4).sub(4)) as any, lb = max(lo.negate(), hi) as any, lobe = max(float(-.1875), min(max(max(lb.r, lb.g), lb.b), 0)).mul(sharp) as any;
    const s = clamp(b.add(d).add(f).add(h).mul(lobe).add(e).div(lobe.mul(4).add(1)), 0, .9995).toVar() as any; return vec4(s.div(max(max(s.r, s.g), s.b).oneMinus()).div(k), 1);
  })();
  const bl = bloom(color, 0.085, 0.72, 0); bl.setResolutionScale?.(q.bloomScale);
  // kontaktskugga utan förpass: mest i ytor som ligger i skugga, nästan inget i direkt sol eller på lampor
  const occ: any = aoTex ? Fn(() => { const px = vec2(1, 1).div(screenSize).mul(1 / q.aoScale) as any, tap = (x: number, y: number): any => aoTex.sample(screenUV.add(px.mul(vec2(x, y)))).r, soft = tap(-1.5, -.5).add(tap(.5, -1.5)).add(tap(1.5, .5)).add(tap(-.5, 1.5)).add(tap(0, 0)).div(5), vz = (depthToViewZ as any)(depthNode.sample(screenUV).r, cameraNear, cameraFar, camera).negate(); const k = smoothstep(.45, 1.9, vz).mul(.7).add(.3).mul(smoothstep(.62, .12, luma(col.rgb as never).mul(exposure as never))).mul(smoothstep(260, 120, vz)); return mix(float(1), soft, k); })() : float(1);
  const base: any = col.rgb.mul(occ), lit = mix(base, base.add(bl.rgb), q.bloom ? 1 : 0);
  const graded = Fn(() => {
    const c = max(lit, vec3(0)).mul(exposure).toVar();
    c.mulAssign(mix(vec3(1), vec3(1.06, 1.0, .92), warmth));
    { const Y = max(luma(c as never), 1e-5); c.mulAssign(clamp((Y.div(.10) as any).pow((contrast.sub(1) as any).mul(mix(float(1), mix(float(.35), float(1), G.night as never), step(Y as never, float(.10))))), .25, 1.6)); }    // kontrast kring en medelgrå yta: djupare skuggor, ljusare solsken. På dagen dras skuggorna inte ner lika hårt: man ska se in i dem
    c.assign(filmic(c.mul(1.75) as never));
    const L = luma(c as never);
    c.assign(mix(vec3(L), c, 1.1));                                        // lätt mättnad
    c.assign(mix(c, c.mul(vec3(.94, .985, 1.05)), smoothstep(.35, 0, L).mul(.55)));   // svalare skuggor
    const p = screenUV.sub(.5); c.mulAssign(float(1).sub(dot(p, p).mul(vignette)));
    const n = fract(sin(dot(screenUV.add(fract(time)), vec2(12.9898, 78.233))).mul(43758.5453)).sub(.5);
    c.mulAssign(fade.oneMinus());
    // linjär -> sRGB
    const o = mix(c.mul(12.92), c.max(0.0031308).pow(1 / 2.4).mul(1.055).sub(.055), c.step(vec3(0.0031308)));
    return vec4(o.add(n.mul(.016).mul(L.oneMinus().mul(.6).add(.4))), 1);                       // filmkorn, lika svagt i mörker som i ljus
  })();
  pipeline.outputNode = (q.taa ? graded : fxaa(graded as never)) as never;
  void [If, texture, renderOutput, length, exp, cameraProjectionMatrixInverse, cameraWorldMatrix, getViewPosition, cameraPosition];
  return { pipeline, scenePass: beauty, exposure, haze, vignette, fade, warmth, rainLens, contrast, sharp };
}
