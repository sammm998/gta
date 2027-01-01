import { DataTexture, FloatType, HalfFloatType, LinearFilter, RepeatWrapping, RGBAFormat, Vector2, Vector3, Vector4, Color, ClampToEdgeWrapping } from 'three/webgpu';
import { Fn, atan, cameraPosition, exp, float, max, min, mix, positionWorld, positionWorldDirection, pow, sign, sin, smoothstep, sqrt, abs, texture, uniform, renderGroup, sharedUniformGroup, vec2, vec3, acos, clamp, dot, asin } from 'three/tsl';
import { LUT_H, LUT_W } from '../world/atmosphere';
import { CITY } from '../core/cities';

/** Tabeller som är lika för alla (husstilar, markmaterial, rum). De ligger i en enda buffert och skickas bara när `TABS.needsUpdate = true`. */
export const TABS = sharedUniformGroup('tabeller', 0) as unknown as { needsUpdate: boolean };
/** Lägger uniformer i den buffert som delas av hela bilden. Annars skickas de en gång per föremål. */
export const shared = <T extends object>(o: T): T => { for (const v of Object.values(o)) if (v && (v as { isUniformNode?: boolean }).isUniformNode) (v as { setGroup(g: unknown): void }).setGroup(renderGroup); return o; };
/** Uniformer som delas av alla material. */
export const G = shared({
  /** Bladens kanter: x = bildrutans förskjutning i brusmönstret, y = 1 när TRAA jämnar ut det. */ leaf: uniform(new Vector2(0, 0)),
  /** Markens reflekterade ljus (undersidan av miljökartan). */
  groundRad: uniform(new Color(0, 0, 0)),
  /** Inomhusljusets skala: 1 = vitt på skärmen vid aktuell exponering. winLum = ljuset som kommer in genom fönster. */
  inl: uniform(1), winLum: uniform(new Color(0, 0, 0)),
  sunDir: uniform(new Vector3(0, 1, 0)), sunCol: uniform(new Color(1, 1, 1)), sunAz: uniform(new Vector2(1, 0)),
  night: uniform(0),                 // 0 dag .. 1 natt: tänder lampor, neon och fönster
  wet: uniform(0), rain: uniform(0), dust: uniform(0), time: uniform(0), wind: uniform(new Vector2(1, .3)),
  lamp: uniform(.01),                // självlysande ytors skala: 1 = vitt på skärmen vid aktuell nattexponering
  lfc: uniform(new Vector2(0, 0)),   // ljusfältets mitt
  fog: uniform(4.5e-5), cloud: uniform(.25), glow: uniform(new Color(0, 0, 0)), hour: uniform(12), indoor: uniform(0), /** Blixtens sken i molnen, knit. */ flash: uniform(0),
});
export const lutData = new Float32Array(LUT_W * LUT_H * 4);
export const lutTex = new DataTexture(lutData, LUT_W, LUT_H, RGBAFormat, FloatType);
lutTex.minFilter = lutTex.magFilter = LinearFilter; lutTex.wrapS = lutTex.wrapT = ClampToEdgeWrapping; lutTex.needsUpdate = true;

/** Ljusfält: gatlyktor, skyltar och butiker upplyser omgivningen. 1024 x 1024 texlar à 2 m, toroidalt. */
export const LF = 1024, LF_M = 2;
export const lfData = new Uint16Array(LF * LF * 4);
export const lfTex = new DataTexture(lfData, LF, LF, RGBAFormat, HalfFloatType);
lfTex.wrapS = lfTex.wrapT = RepeatWrapping; lfTex.minFilter = lfTex.magFilter = LinearFilter; lfTex.needsUpdate = true;

/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
/** Himlen som belyser marken: staden runt omkring kastar tillbaka varmt ljus lågt ner, så att skuggor blir mindre blå. y = riktningens höjd. */
export const envSky = (c: N, y: N, ground: N): N => mix(mix(c, vec3(dot(c, vec3(.2126, .7152, .0722))), .28), vec3(ground).mul(.85), smoothstep(.36, 0, y).mul(.42));
/** Himlens strålning i en riktning (world-space). */
export const skyRadiance = Fn(([d]: [N]) => {
  const h = vec2(d.x, d.z), l = max(sqrt(dot(h, h)), 1e-5);
  const ang = acos(clamp(dot(h.div(l), G.sunAz as N), -1, 1));
  const u = pow(ang.div(Math.PI), 1 / 1.5).mul((LUT_W - 1) / LUT_W).add(.5 / LUT_W);
  const el = asin(clamp(d.y, -1, 1)).div(Math.PI / 2);
  const v = (sign(el) as N).mul(sqrt(abs(el))).add(1).mul(.5);
  return texture(lutTex, vec2(u, v)).rgb;
}) as unknown as (d: N) => N;

/** Medelljuset från lamporna i hela dalen, rutor om 250 m. Används utanför ljusfältets fönster. Fylls av CityLights. */
export const VAL = { nx: 294, nz: 180, m: 250, x0: -31000, z0: -24500 }, valData = new Float32Array(VAL.nx * VAL.nz * 4), valTex = new DataTexture(valData, VAL.nx, VAL.nz, RGBAFormat, FloatType);
valTex.minFilter = valTex.magFilter = LinearFilter; valTex.wrapS = valTex.wrapT = ClampToEdgeWrapping; valTex.needsUpdate = true;
/** 0 i ljusfältets fönster, 1 utanför. */
export const lfOut = (p: N): N => smoothstep(860, 1010, max(abs(p.x.sub((G.lfc as N).x)), abs(p.z.sub((G.lfc as N).y))));
/** Ljuset från LED-taket över Fremont Street, som byter färg med bilden: a = grundfärg och styrka på färgvågen, b = vågens takt längs gatan och läge. Sätts varje bildruta av canopy() i landmarks.ts. */
export const LEDTAK = { A: [2399, -6303.9], E: [2772.8, -6106.4], a: uniform(new Vector4(0, 0, 0, 0)).setGroup(renderGroup as never) as N, b: uniform(new Vector2(0, 0)).setGroup(renderGroup as never) as N };
const ledtak = (p: N): N => { const [ax, az] = LEDTAK.A as [number, number], [ex, ez] = LEDTAK.E as [number, number], L = Math.hypot(ex - ax, ez - az), dx = (ex - ax) / L, dz = (ez - az) / L, u = p.x.sub(ax).mul(dx).add(p.z.sub(az).mul(dz)) as N, v = abs(p.x.sub(ax).mul(dz).sub(p.z.sub(az).mul(dx))) as N; return vec3(LEDTAK.a.xyz).add(sin(vec3(0, 2.09, 4.19).add(u.mul(LEDTAK.b.x)).add(LEDTAK.b.y)).mul(.5).add(.5).mul(LEDTAK.a.w)).mul(smoothstep(21, 11, v)).mul(smoothstep(-9, 6, u)).mul(smoothstep(L + 9, L - 6, u)).mul(smoothstep(30, 16, p.y.add(15))); };
/** Upplysning (klux) från stadens lampor vid en världspunkt. */
export const cityLight = Fn(([p]: [N]) => {
  const t = texture(lfTex, vec2(p.x, p.z).div(LF * LF_M));
  const h = max(p.y.sub(t.a), 0);
  /* hela stadens dis lyser svagt även högt upp, på tak och torn */ const val = texture(valTex, vec2(p.x.sub(VAL.x0).div(VAL.nx * VAL.m), p.z.sub(VAL.z0).div(VAL.nz * VAL.m))) as N, warm = CITY.id === 'vegas' ? vec3(1, .76, .47) : vec3(1, .87, .69), c = mix(t.rgb.mul(exp(h.mul(CITY.id === 'vegas' ? -.11 : -.155))), warm.mul(val.r), lfOut(p)).add(warm.mul(val.g).mul(CITY.id === 'vegas' ? 1 : .42).mul(exp(h.mul(-.006)))) as N, e = mix(vec3(dot(c, vec3(.2126, .7152, .0722))).mul(vec3(1.02, 1, .96)), c, .62).mul(G.night).mul(/* i storstäderna ska det bli ljuspölar under lyktorna och mörkare emellan */ CITY.id === 'vegas' ? 3.4 : 1.45) as N;
  // mjukt tak: rakt under en lykta blir ytan ljus men inte utbränd
  const ut = e.div(dot(e, vec3(.2126, .7152, .0722)).div((G.lamp as N).mul(1.9)).add(1)) as N; return CITY.id === 'vegas' ? ut.add(ledtak(p).mul(G.night).mul(G.lamp as N)) : ut;
}) as unknown as (p: N) => N;

/** Riktningen till det starkaste ljuset i närheten (vågrätt), längd 0..1. Ger form åt bilar, folk och stolpar på natten. */
export const cityDir = Fn(([p]: [N]) => { const s = (x: number, z: number): N => (texture(lfTex, vec2(p.x.add(x), p.z.add(z)).div(LF * LF_M)) as N).g; const a = s(5, 0), b = s(-5, 0), c = s(0, 5), d = s(0, -5); return vec2(a.sub(b), c.sub(d)).div(a.add(b).add(c).add(d).add(1e-4)).mul(2.2); }) as unknown as (p: N) => N;

export const fogColor = Fn(() => {
  const d = positionWorldDirection.toVar();
  const dir = vec3(d.x, max(d.y, .0).mul(.6).add(.012), d.z).normalize();
  const c = skyRadiance(dir);
  return c.add(vec3(G.glow as N).mul(1.4)).add(vec3(.55, .40, .26).mul(min(G.dust, .25)).mul(max(G.sunDir.y, 0).mul(9).add(.02)));
});
export const fogFactor = Fn(() => {
  const H = 1100; const p = positionWorld, c = cameraPosition; const v = p.sub(c); const dist = sqrt(dot(v, v));
  const y0 = max(c.y, -100), dy = max(p.y, -300).sub(y0);
  const k = exp(y0.div(-H)); const t = dy.div(H); const m = mix(float(1).sub(exp(t.negate())).div(t), float(1).sub(t.mul(.5)), smoothstep(.02, .001, abs(t)));
  return float(1).sub(exp((G.fog as N).mul(G.dust.mul(9).add(max(G.dust.sub(.2), 0).pow(2).mul(150)).add(G.rain.mul(14)).add(1)).mul(dist).mul(k).mul(m).negate()));
});
void [atan];
