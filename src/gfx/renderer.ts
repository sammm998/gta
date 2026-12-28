import { Camera, HalfFloatType, NoToneMapping, PCFShadowMap, RenderPipeline, Scene, SRGBColorSpace, UnsignedByteType, WebGPURenderer, PassNode, Texture } from 'three/webgpu';
import {
  builtinAOContext, builtinIndirectSpecularContext, unpackRGBToNormal, context, packNormalToRGB, float, Fn, If, mix, mrt, normalView, output, pass, roughness, metalness, sample, screenSize, screenUV, smoothstep, time, uniform, vec2, vec3, vec4, velocity, velocityViewZ, texture, renderOutput, clamp, dot, sin, fract, max, length, exp, depthToViewZ, cameraNear, cameraFar, cameraProjectionMatrixInverse, cameraWorldMatrix, getViewPosition, cameraPosition,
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
  exposure: { value: number }; haze: { value: number }; vignette: { value: number }; fade: { value: number }; warmth: { value: number }; rainLens: { value: number };
}

export async function createRenderer(canvas: HTMLCanvasElement, forceWebGL: boolean): Promise<WebGPURenderer> {
  const r = new WebGPURenderer({ canvas, antialias: false, reversedDepthBuffer: true, forceWebGL, powerPreference: 'high-performance', outputBufferType: HalfFloatType, trackTimestamp: false } as ConstructorParameters<typeof WebGPURenderer>[0]);
  await r.init();
  r.toneMapping = NoToneMapping; r.outputColorSpace = SRGBColorSpace;
  r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap;
  r.highPrecision = true;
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
  const exposure = uniform(1), haze = uniform(0), vignette = uniform(0.35), fade = uniform(0), warmth = uniform(0), rainLens = uniform(0);
  const beauty = pass(scene, camera);
  beauty.renderTarget.texture.type = HalfFloatType;
  let depthNode = beauty.getTextureNode('depth');
  let color: any;
  if (q.ao || q.ssr || q.taa) {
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
  const col = q.haze ? color.sample(uvw) : color;
  const bl = bloom(color, 0.085, 0.72, 0); bl.setResolutionScale?.(q.bloomScale);
  const lit = mix(col.rgb, col.rgb.add(bl.rgb), q.bloom ? 1 : 0);
  const graded = Fn(() => {
    const c = max(lit, vec3(0)).mul(exposure).toVar();
    c.mulAssign(mix(vec3(1), vec3(1.06, 1.0, .92), warmth));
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
  return { pipeline, scenePass: beauty, exposure, haze, vignette, fade, warmth, rainLens };
}
