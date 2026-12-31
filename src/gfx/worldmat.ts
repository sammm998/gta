/** Material för mark, vägmarkeringar och vatten. Allt räknas i världsmeter så att skalan alltid stämmer. */
import { Color, DataTexture, MeshStandardNodeMaterial, Vector4 } from 'three/webgpu';
import { abs, atan, attribute, cameraPosition, clamp, cos, dot, exp, float, floor, fract, fwidth, int, length, max, min, mix, mod, mx_noise_float, normalize, normalWorldGeometry, positionWorld, positionLocal, pow, reflect, roughness, sin, smoothstep, specularColor, specularColorBlended, specularF90, sqrt, step, texture, transformNormalToView, uniform, renderGroup, uniformArray, uv, vec2, vec3, vec4 } from 'three/tsl';
import { skyRadiance, G, cityLight, cityDir, lfOut, TABS } from './globals'; import { PROBE, envF, probeLight, probeFull } from './probe';
import { LIB, MEAN, TEX } from './textures'; import { CITY, VEGAS } from '../core/cities';
/* eslint-disable @typescript-eslint/no-explicit-any */
export type N = any;
export const hash1 = (p: N): N => fract(sin(p.mul(127.1)).mul(43758.5453));
export const hash2 = (p: N): N => fract(sin(dot(p, vec2(127.1, 311.7))).mul(43758.5453));
export const hashV = (p: N): N => fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))).mul(43758.5453));
export const noise = (p: N): N => mx_noise_float(p);
const mean = uniformArray(MEAN.map(m => new Vector4(m[0], m[1], m[2], m[3]))); (mean as N).setGroup(TABS);
/** Normaliserad albedo (medel 1) + råhet från ett lager. */
export const libA = (uvn: N, layer: N): N => { const t = (texture(LIB.a, uvn) as N).depth(layer); return vec4(t.rgb.div(max((mean.element(layer) as N).rgb, .02)), t.a); };
export const libB = (uvn: N, layer: N): N => (texture(LIB.b, uvn) as N).depth(layer);
/** Tangentnormal från B-lagret, styrka s. */
export const tn = (b: N, s: N): N => { const xy = b.xy.mul(2).sub(1).mul(s); return vec3(xy, sqrt(max(float(1).sub(dot(xy, xy)), .05))); };
export const lin = (h: string): [number, number, number] => { const c = new Color('#' + h); return [c.r, c.g, c.b]; };
/** 1 mellan a och b, annars 0. */
export const within = (x: N, a: number, b: number): N => step(a, x).mul(step(x, b));
/** Kantutjämnad linje med bredd w runt 0. */
export const line = (d: N, w: N, aa: N): N => smoothstep(w.add(aa), max(w.sub(aa), 0), abs(d)).mul(min(float(1), w.mul(2).div(max(aa, 1e-4))));

/** Markmaterial: [lager, meter per kakel, färg (sRGB), råhet x, normalstyrka] i samma ordning som M i format.ts. */
const GM: [number, number, string, number, number][] = [
  [TEX.asphalt, 3.2, '66635e', .97, 1], [TEX.asphalt2, 3.4, '64615c', 1, 1], [TEX.concrete, 3, 'b7b1a7', .95, .22], [TEX.concrete, 3.6, 'bcaf9e', .95, .35], [TEX.grass, 2.2, '667a3e', 1, 1], [TEX.gravel, 2.6, 'ac967f', 1, 1.1], [TEX.gravel, 3.1, 'b89f81', 1, 1], [TEX.gravel, 2.2, 'aa937a', 1, 1],
  [TEX.whitetile, 1.4, '86ccd4', .5, .4], [TEX.sand, 5, 'd0b993', 1, .8], [TEX.grass, 2.6, '5d7c38', 1, .8], [TEX.concrete, 5, '918e89', .95, .7], [TEX.gravel, 1.8, '8a8279', 1, 1.2], [TEX.dry, 4, '4d5a56', .6, .6], [TEX.concrete, 2.6, 'aea698', .95, .8], [TEX.grass, 3, '6b7f41', 1, .8],
  [TEX.gravel, 3.7, 'ad9275', 1, 1], [TEX.conc2, 2.2, 'c0bab0', .95, .7], [TEX.conc2, 3.4, 'bbb5aa', .95, .9], [TEX.conc2, 3, 'c3bdb3', .95, .8], [TEX.corr, 2, 'a4a7a9', .8, .25], [TEX.rock, 9, 'a4745a', 1, 1.2],
];
/* gårdarna i New York och Los Angeles är gjuten betong, inte singel */ if (!VEGAS) { GM[14] = [TEX.conc2, 2.4, 'a8a298', .97, .55]; /* havsstrandens sand är blek */ GM[9] = [TEX.sand, 5, 'dfdccf', 1, .4]; }
/* kullarna i Los Angeles: torrt gräs och tät buskmark (chaparral), inte ökengrus */ const LA = CITY.id === 'la', NYC = CITY.id === 'nyc'; if (LA) { GM[6] = [TEX.grass, 3.1, '97885c', 1, 1]; GM[16] = [TEX.gravel, 3.7, 'a08a68', 1, 1]; }
const gA = uniformArray(GM.map(m => new Vector4(...lin(m[2]), m[0]))), gB = uniformArray(GM.map(m => new Vector4(1 / m[1], m[3], m[4], 0))); (gA as N).setGroup(TABS); (gB as N).setGroup(TABS);
/** Lampljus från staden på en yta med given albedo (klux -> knit). */
export const cityE = (albedo: N, ny: N, n?: N): N => { const e = cityLight(positionWorld).mul(albedo).div(Math.PI).mul(max(ny, 0).mul(.5).add(.5)); return n ? e.mul(clamp(dot(cityDir(positionWorld), n.xz).mul(1.15).add(.82), .25, 1.9)) : e; };
/** Regn: mörkare och blankare yta, pölar på plan mark. */
export const wet = (c: N, r: N, n: N, flat: N, /** grus, sand och gräs: vattnet sjunker undan */ porös: N = float(0)): { c: N; r: N; n: N; pud: N } => {
  const W = G.wet as N, q = positionWorld.xz; const pud = smoothstep(.10, .24, noise(q.mul(.16)).add(noise(q.mul(.61)).mul(.35)).add(W.mul(.42)).sub(.38)).mul(W).mul(flat).mul(porös.mul(.88).oneMinus()) as N;
  return { pud, c: c.mul(mix(float(1), float(.5), W.mul(.9))), r: mix(mix(r, r.mul(mix(float(.4), float(.85), porös)), W), /* regndropparna krusar pölarna */ W.mul(.07).add(.03), pud), n: mix(n, vec3(0, 0, 1), max(pud, W.mul(.35))) };
};

/** Blöt mark speglar husen omkring i stället för bara himlen. */
/** Husens ljus i marken. Våt mark speglar tydligt; torr asfalt som slitits blank av trafiken ger svaga, utdragna stråk av skyltarna på natten (väg = 1). */
const wetMirror = (n: N, r: N, flat: N, väg: N = float(0)): N => { if (!PROBE.size) return vec3(0); const V = normalize((positionWorld as N).sub(cameraPosition)) as N, R = reflect(V, n) as N, nv = clamp(dot(V, n).negate(), 0, 1), våt = smoothstep(0, .25, G.wet) as N, q = mix(min(r, .5), r, våt) as N, l = probeLight(vec3(R.x, abs(R.y), R.z), q); return max(l, l.mul(.8)).mul(envF(q, nv)).mul(mix((G.night as N).mul(väg).mul(.5), float(1), våt)).mul(flat); };
/** mirror = speglar kvarteret när det är blött. Varianten utan används när själva spegelbilden ritas. */
/** Satellitens markfärg över hela kartan. Ger öknen och bergen rätt ton: brunt vid Hoover Dam, rött vid Red Rock. Bilden sätts av Terrain.load. */
export const satMap = texture(new DataTexture(new Uint8Array([184, 160, 130, 255]), 1, 1)) as N, satBox = uniform(new Vector4(0, 0, 1, 1)).setGroup(renderGroup as never) as N;
/** Grova ytor (sand, grus, torr asfalt) har skrovliga korn som skuggar varandra: utan detta blänker öknen som en våt spegel i motljus. */
export const matte = <T extends MeshStandardNodeMaterial>(m: T, f90?: number): T => { const o = m.setupSpecular.bind(m); (m as N).setupSpecular = () => { o(); const k = f90 !== undefined ? float(f90) as N : mix(float(1), float(.12), smoothstep(.3, .75, roughness)) as N; (specularF90 as N).assign(k); if (f90 === undefined) { const s = mix(float(1), float(.2), smoothstep(.55, .85, roughness)) as N; (specularColor as N).mulAssign(s); (specularColorBlended as N).mulAssign(s); } }; return m; };
/** Stenarna i asfalten: ljusa korn och mörka hål, syns bara nära. */
const grit = (): N => { const lay = (k: number, o: number): N => { const g = (positionLocal as N).xz.mul(k).add(o) as N, i = floor(g) as N, h = hashV(i) as N, t = hash2(i.add(3)) as N, d = length(fract(g).sub(h.mul(.7).add(.15))) as N, f = smoothstep(.62, .16, max(fwidth(g.x), fwidth(g.y))) as N; return smoothstep(t.mul(.34).add(.12), t.mul(.2), d).mul(step(.45, t).mul(t.mul(.75)).sub(step(t, .2).mul(.5))).mul(f); }; return lay(61, 0).add(lay(97, 5.3).mul(.8)).add(1) as N; };
export function groundMaterial(mirror = true): MeshStandardNodeMaterial {
  const m = matte(new MeshStandardNodeMaterial()); m.name = 'mark'; const at = attribute('at', 'vec4') as N, id = at.x, mi = int(id.add(.5));
  const ga = gA.element(mi) as N, gb = gB.element(mi) as N, layer = int(ga.w.add(.5)); const nw = normalize(normalWorldGeometry), wall = step(abs(nw.y), .6), q = positionWorld.xz;
  const p = mix(q, uv(), wall);
  // två förskjutna samplingar vägs med brus så att mönstret inte upprepas
  const w = smoothstep(-.18, .18, noise(p.mul(.071))), u1 = p.mul(gb.x), u2 = vec2(p.y.negate(), p.x).mul(gb.x.mul(.83)).add(.37);
  const ta: N = mix(libA(u1, layer), libA(u2, layer), w); const b2 = libB(u2, layer), tb = mix(libB(u1, layer), vec4(b2.y, b2.x.oneMinus(), b2.z, b2.w), w);
  const road = step(id, 1.5), curb = within(id, 16.5, 17.5), walk = within(id, 1.5, 2.5).add(within(id, 13.5, 14.5)).add(within(id, 17.5, 18.5).mul(wall.oneMinus())), bar = within(id, 18.5, 19.5), metal = within(id, 19.5, 20.5);
  const far = smoothstep(45, 210, length((cameraPosition as N).sub(positionWorld))) as N, loose = step(4.5, id).mul(step(id, 7.5)).add(within(id, 8.5, 9.5)).add(within(id, 14.5, 16.5)).min(1) as N, porös = max(loose, within(id, 3.5, 4.5)) as N; // på håll syns inte plattans mönster, bara stora fläckar
  let c: N = mix(ta.rgb, vec3(1), max(far.mul(loose.mul(.12).add(.86)), walk.mul(.55))).mul(ga.rgb), r: N = ta.a.mul(gb.y); { const big = noise(q.mul(.0062)).mul(.20).add(noise(q.mul(.029).add(7)).mul(.12)).add(noise(q.mul(vec2(.004, .013)).add(3)).mul(.10)) as N; c = c.mul(big.mul(loose.mul(.85).add(.25)).mul(far.mul(.6).add(.4)).add(1)); c = mix(c, c.mul(vec3(1.05, .97, .88)), loose.mul(noise(q.mul(.0035).add(11)).mul(.5).add(.5))); }
  // öken och berg: satellitens färg, och klippa där det är brant
  { const wild = within(id, 5.5, 6.5).add(within(id, 20.5, 21.5)).add(within(id, 15.5, 16.5).mul(.7)).min(1) as N, wp = positionWorld as N, g = vec2(wp.x.sub(satBox.x).div(satBox.z), wp.z.sub(satBox.y).div(satBox.w)), sat = satMap.sample(vec2(g.x, g.y.oneMinus())).rgb as N; const st = smoothstep(.90, .74, abs(nw.y).add(noise(q.mul(.11)).mul(.05))).mul(within(id, 5.5, 6.5).add(within(id, 20.5, 21.5))) as N; /* klippan målas från sidan och uppifrån var för sig och blandas, annars dras mönstret ut till streck */ const side = vec2(mix(q.x, q.y, step(abs(nw.z), abs(nw.x))), wp.y) as N, top = smoothstep(.5, .74, abs(nw.y).add(noise(q.mul(.31)).mul(.08))) as N, rk = mix(libA(side.div(13), TEX.rock as never), libA(q.div(13), TEX.rock as never), top) as N, rk2 = mix(libA(side.yx.div(41).add(.3), TEX.rock as never), libA(q.yx.div(41).add(.3), TEX.rock as never), top) as N; const strata = noise(vec2(wp.y.mul(.21), q.x.add(q.y).mul(.004))).mul(.16).add(noise(vec2(wp.y.mul(.9), q.x.mul(.013))).mul(.09)); const base = mix(ta.rgb, rk.rgb.mul(rk2.rgb.mul(.6).add(.4)), st).mul(mix(float(1), strata.add(1), st)); const near = mix(base, vec3(1), far.mul(st.mul(-.6).add(.97))); const lum = sat.dot(vec3(.3, .55, .15)); const tone = mix(vec3(lum), sat, 1.12).max(.02); c = mix(c, near.mul(tone).mul(1.04), wild); r = mix(r, rk.a.mul(1).max(.8), st.mul(wild));
    // Lake Meads vita kalkrand: berget som torrlagts när vattnet sjunkit
    const ring = smoothstep(-259, -262, wp.y.add(noise(q.mul(.05)).mul(2))).mul(smoothstep(-303, -300, wp.y)).mul(step(27000, wp.x)).mul(wild).mul(smoothstep(.985, .93, abs(nw.y))); c = mix(c, vec3(.60, .56, .50).mul(base.mul(.5).add(.5)), ring.mul(.62)); }
  // flygplatsens betong: gjutna plattor om 7,6 m med svarta fogar och olja
  { const ap = within(id, 10.5, 11.5), s = q.div(7.6), e = abs(fract(s).sub(.5)), fj = smoothstep(.488, .496, max(e.x, e.y)).mul(far.mul(-.7).add(1)), oil = smoothstep(.35, .75, noise(q.mul(.14).add(40)).add(noise(q.mul(.9)).mul(.25))); c = mix(c, c.mul(1.22).mul(hash2(floor(s)).sub(.5).mul(.14).add(1)).mul(fj.mul(-.62).add(1)).mul(oil.mul(-.28).add(1)), ap); }
  // kreosotbuskar på långt håll: de riktiga plantorna slutar ritas vid 200–300 m, sedan målas de som mörka prickar så att öknen inte ser kal ut från luften
  { const s = q.div(5) as N, i = floor(s) as N, h = hashV(i) as N, R = h.x.mul(LA ? 1.3 : .6).add(LA ? 1.1 : .5) as N, d = length(fract(s).sub(h.mul(.6).add(.2))).mul(5) as N, fw = max(fwidth(q.x), fwidth(q.y)).mul(.75).add(.05) as N, dot = smoothstep(R.add(fw), R.sub(fw), d).mul(clamp(R.div(fw), 0, 1)).mul(step(LA ? .14 : .42, hash2(i.add(9)))).mul(smoothstep(LA ? -.75 : -.35, LA ? -.25 : .1, noise(q.mul(.013)))) as N; c = mix(c, c.mul(LA ? vec3(.36, .47, .30) : vec3(.36, .40, .30)), dot.mul(within(id, 5.5, 6.5).add(within(id, 15.5, 16.5).mul(.7))).mul(smoothstep(.93, .97, abs(nw.y))).mul(smoothstep(130, 240, length((cameraPosition as N).sub(positionWorld)))).mul(.85)); }
  c = c.mul(noise(q.mul(.021)).mul(.13).add(noise(q.mul(.13)).mul(.11)).add(1));
  // vägar: tjärlagade sprickor, fina sprickor
  /* lagade sprickor: smala, taggiga strängar av tjära */ const cr = abs(noise(q.mul(.19)).add(noise(q.mul(1.1)).mul(.16)).add(noise(q.mul(5.7)).mul(.022))); const crk = smoothstep(.0075, .002, cr).mul(smoothstep(-.05, .3, noise(q.mul(.033).add(9)))).mul(road);
  c = mix(c, vec3(.021, .02, .019), crk.mul(.75)); r = mix(r, float(.55), crk);
  const fine = smoothstep(.008, .001, abs(noise(q.mul(.77).add(31)))).mul(road).mul(smoothstep(0, .3, noise(q.mul(.05).add(3)))); c = c.mul(fine.mul(-.4).add(1));
  // sten i asfalten, blekta och mörka stråk, oljefläckar
  { const oil = smoothstep(.42, .62, noise(q.mul(.55).add(60)).add(noise(q.mul(3.3)).mul(.22))) as N, sun = noise(q.mul(.045).add(17)).mul(.16) as N; c = mix(c, c.mul(grit()).mul(sun.add(1.10)).mul(oil.mul(-.30).add(1)), road); }
  // gångbanor: fogar var 1.5 m, nyansskillnad mellan plattor, tuggummi
  const g = q.div(1.52), gi = floor(g), j = abs(fract(g).sub(.5)), jo = smoothstep(.485, .496, max(j.x, j.y)); c = c.mul(jo.mul(walk).mul(-.5).add(1)).mul(hash2(gi).sub(.5).mul(.10).mul(walk).add(1));
  { /* borstad betong: fina ränder tvärs gången, slät ljusare kant längs fogen, mörka fläckar efter spill och skuggor av damm längs kanterna */ const fw = max(fwidth(q.x), fwidth(q.y)) as N, nära = clamp(float(1).sub(fw.mul(70)), 0, 1) as N, br = noise(vec2(q.x.add(q.y.mul(.03)).mul(130), q.y.mul(1.7))).mul(.10).mul(nära) as N, m = max(j.x, j.y) as N, kant = smoothstep(.452, .458, m).mul(smoothstep(.486, .480, m)).mul(clamp(float(1).sub(fw.mul(26)), 0, 1)) as N, spill = smoothstep(.34, .60, noise(q.mul(.83).add(21)).add(noise(q.mul(3.9)).mul(.20))) as N, slit = noise(q.mul(vec2(.31, .27)).add(5)).mul(.5).add(noise(q.mul(1.9)).mul(.22)) as N, korn = noise(q.mul(61)).mul(.07).mul(nära) as N; c = mix(c, c.mul(br.mul(kant.oneMinus()).add(korn).add(slit.mul(.13)).add(1)).mul(kant.mul(.07).add(1)).mul(spill.mul(-.17).add(1)), walk); }
  // torg framför hotellen: plattor om 61 cm med smala fogar, mörkare rödbruna band var nionde platta
  if (VEGAS) { const pz = within(id, 2.5, 3.5), P = .61, t = q.div(P) as N, ti = floor(t) as N, e = float(.5).sub(max(abs(fract(t.x).sub(.5)), abs(fract(t.y).sub(.5)))).mul(P) as N, aw = max(fwidth(q.x), fwidth(q.y)) as N, m9 = vec2(mod(ti.x, 9), mod(ti.y, 9)) as N, band = max(step(m9.x, .5), step(m9.y, .5)) as N, h = hash2(ti) as N, nf = clamp(aw.mul(-2.4).add(1), 0, 1) as N; c = mix(c, c.mul(mix(vec3(1), vec3(.66, .50, .42), band.mul(clamp(aw.mul(-.5).add(1), .25, 1)))).mul(h.sub(.5).mul(.20).mul(nf).add(1)).mul(line(e, float(.006), aw).mul(-.55).add(1)), pz); }
  /* New York: mörka plattor av granit i förband, 45 × 90 cm. Los Angeles: ljus betong gjuten i fält om 1,5 m. */ else { const NY = CITY.id === 'nyc', pz = within(id, 2.5, 3.5), pw = NY ? .92 : 1.52, ph = NY ? .46 : 1.52, ro = floor(q.y.div(ph)) as N, X = q.x.div(pw).add(NY ? mod(ro, 2).mul(.5) : float(0)) as N, ti = vec2(floor(X), ro) as N, e = min(float(.5).sub(abs(fract(X).sub(.5))).mul(pw), float(.5).sub(abs(fract(q.y.div(ph)).sub(.5))).mul(ph)) as N, aw = max(fwidth(q.x), fwidth(q.y)) as N, h = hash2(ti) as N, nf = clamp(aw.mul(-1.6).add(1), 0, 1) as N; c = mix(c, c.mul(NY ? vec3(.50, .50, .515) : vec3(.96, .95, .93)).mul(h.sub(.5).mul(NY ? .34 : .10).mul(nf).add(1)).mul(line(e, float(.005), aw).mul(-.5).add(1)), pz); }
  const k = floor(q.mul(1.3)), gum = smoothstep(.05, .036, length(fract(q.mul(1.3)).sub(hashV(k).mul(.7).add(.15)))).mul(step(.66, hash2(k.add(5)))).mul(walk); c = c.mul(gum.mul(-.4).add(1));
  // kantsten: gul målning och svärta nertill
  const paint = curb.mul(at.y).mul(smoothstep(-.35, .15, noise(q.mul(3.1)).add(.2))); c = mix(c, vec3(.60, .37, .035), paint); c = c.mul(mix(float(1), smoothstep(-.03, .12, uv().y).mul(.45).add(.55), curb));
  c = c.mul(smoothstep(.05, .5, noise(vec2(uv().x.mul(.4), uv().y.mul(3)))).mul(bar).mul(-.35).add(1));
  r = max(r, loose.mul(.86)); const flatFar = far.mul(loose).mul(.9).oneMinus() as N, o = wet(c.mul(mix(float(1), tb.z.mul(.5).add(.5), flatFar)), r, tn(tb, gb.z.mul(flatFar)), wall.oneMinus(), porös);
  const T = normalize(mix(vec3(1, 0, 0), vec3(nw.z, 0, nw.x.negate()), wall)), B = normalize(mix(vec3(0, 0, -1), vec3(0, 1, 0), wall)); const nrm = normalize(T.mul(o.n.x).add(B.mul(o.n.y)).add(nw.mul(o.n.z)));
  m.colorNode = o.c; m.roughnessNode = clamp(o.r, .03, 1); m.metalnessNode = metal.mul(.7); m.normalNode = transformNormalToView(nrm as never); /* solbelysta väggar och mark runt om lyser upp skuggorna på gatan */ m.emissiveNode = cityE(o.c, nrm.y).mul(lfOut(positionWorld).mul(road.mul(2.6).sub(.3)).add(1)).add(o.c.mul(vec3(G.groundRad as N)).mul(max(nw.y, 0).mul(.42))).add(mirror ? wetMirror(normalize(mix(nw, nrm, smoothstep(0, .25, G.wet).mul(.7).add(.3))), o.r, wall.oneMinus().mul(porös.mul(.7).oneMinus()), road) : vec3(0)); if (mirror && PROBE.size) m.userData.probe = groundMaterial(false); return m;
}

/** Vägmarkeringar och slitage ovanpå vägbanan. Bandens uv = (meter från vänsterkant, meter längs vägen). */
export function decalMaterial(): MeshStandardNodeMaterial {
  const m = matte(new MeshStandardNodeMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); m.name = 'dekal';
  const at = attribute('at', 'vec4') as N, ex = attribute('ex', 'vec4') as N, U = uv(), u = U.x, v = U.y, ty = at.x, fw = max(fwidth(u), 1e-4), fv = max(fwidth(v), 1e-4), q = positionWorld.xz;
  const T = (k: number): N => within(ty, k - .5, k + .5);
  // --- band
  const cls = at.y, f = at.z, b = at.w, rem = ex.x, W = ex.y, lw = ex.z, pk = floor(ex.w.add(.5)); const mode = mod(pk, 8).sub(1), c0 = mod(floor(pk.div(8)), 4), c1 = mod(floor(pk.div(32)), 4), slp = floor(pk.div(128)).div(10);
  const ow = step(1.5, mode), ctr = mod(mode, 2); const nl = mix(f.add(b).add(ctr), f, ow), sl = mix(W.sub(nl.mul(lw)).mul(.5), slp, ow); const marked = step(cls, 8.5), fwy = step(cls, 3.5);
  const x = u.sub(sl), li = x.div(lw), k = floor(li.add(.5)), d = x.sub(k.mul(lw)); const inner = step(.5, k).mul(step(k, nl.sub(.5)));
  const solidNear = max(step(rem, mix(float(0), float(26), step(.5, c1).mul(step(c1, 1.5)))).mul(max(ow, step(b.add(ctr).sub(.1), li))), step(v, mix(float(0), float(26), step(.5, c0).mul(step(c0, 1.5)))).mul(ow.oneMinus()).mul(step(li, b.add(.1))));
  const dash = max(smoothstep(fv.negate(), fv, min(mod(v, 12.19), float(3.05).sub(mod(v, 12.19)))), solidNear); const two = ow.oneMinus();
  const isB = two.mul(step(abs(k.sub(b)), .1)), isB2 = two.mul(ctr).mul(step(abs(k.sub(b).sub(1)), .1)); const cen = max(isB, isB2), noCtr = ctr.oneMinus();
  const white1 = line(d, float(.055), fw).mul(inner).mul(cen.oneMinus()).mul(dash);
  const dbl = line(abs(d).sub(.13), float(.052), fw).mul(isB).mul(noCtr); const sgn = mix(float(-1), float(1), isB2); // mittfil: heldragen ytterst, streckad innerst
  const tw = line(d.sub(sgn.mul(.13)), float(.052), fw).add(line(d.add(sgn.mul(.13)), float(.052), fw).mul(dash)).mul(cen).mul(ctr);
  const eR = line(d, float(.06), fw).mul(step(abs(k.sub(nl)), .1)).mul(max(fwy, step(.55, W.sub(sl).sub(nl.mul(lw))))), eL = line(d, float(.06), fw).mul(step(abs(k), .1));
  const white0 = max(max(white1, eR), eL.mul(two).mul(step(.55, sl))), yel0 = max(max(dbl, tw), eL.mul(ow).mul(max(fwy, step(.3, sl))));
  const resid = step(8.5, cls).mul(step(cls, 11.5)); void resid;
  const stopF = within(rem, .35, .95).mul(step(.5, c1)).mul(max(ow, step(b.add(ctr), li))).mul(step(li, nl)).mul(step(0, li)), stopB = within(v, .35, .95).mul(step(.5, c0)).mul(two).mul(step(li, b)).mul(step(0, li)); const stop = max(stopF, stopB).mul(step(cls, 11.5)).mul(step(1.5, cls));
  const wh = max(white0.mul(marked), stop), ye = yel0.mul(marked); const wear = smoothstep(-.45, .2, noise(q.mul(1.7)).mul(.6).add(noise(q.mul(9)).mul(.35)).add(noise(q.mul(.07)).mul(.5)).add(.12));
  const mk = max(wh, ye).mul(wear.mul(.8).add(.15));
  // slitage: hjulspår, oljestråk mitt i filen, gummi före stopplinjen
  const lc = fract(li).sub(.5).mul(lw), inl = step(0, li).mul(step(li, nl)); const tr = exp(pow(abs(lc).sub(.82).div(.3), 2).negate()), oil = exp(pow(lc.div(.34), 2).negate()); const nz = noise(vec2(u.mul(.8), v.mul(.05))).mul(.5).add(.6), stopz = smoothstep(38, 2, rem).mul(step(.5, c1)).mul(max(ow, step(b, li)));
  const dark = tr.mul(.15).mul(nz).add(oil.mul(.17).mul(nz).mul(stopz.mul(1.6).add(.6))).mul(inl).mul(step(cls, 13.5)); const skid = smoothstep(.62, .9, noise(vec2(u.mul(3.2), v.mul(.035)).add(hash1(cls).mul(9)))).mul(.28).mul(inl).mul(step(cls, 13.5)); const lapse = smoothstep(.03, .0, abs(x.sub(lw.mul(.02)).sub(k.mul(lw)))).mul(.22).mul(inner);
  const shade = clamp(dark.add(skid).add(lapse), 0, .7);
  const A0 = max(mk, shade.mul(mk.oneMinus())), C0 = mix(mix(vec3(.018, .017, .016), vec3(.70, .70, .67), wh.div(max(max(wh, ye), .001))), vec3(.62, .37, .03), step(.5, ye.div(max(max(wh, ye), .001)))); const col0 = mix(vec3(.018, .017, .016), C0, step(shade, mk));
  // --- pilar (1): skaft + huvud
  const au = u, av = v, kind = at.y; const strS = step(abs(au), .06).mul(within(av, -1.6, .5)), hs = step(abs(au), float(1.6).sub(av).mul(.32)).mul(within(av, .5, 1.6));
  const sg = mix(float(1), float(-1), step(1.5, kind)), tu = au.mul(sg); const shaft = step(abs(tu.sub(.35)), .06).mul(within(av, -1.6, .62)), armv = av.sub(.62).add(tu.sub(.35).mul(-.18)), arm = step(abs(armv), .08).mul(within(tu, -.2, .4)), hd = step(abs(armv), tu.add(.74).mul(.72)).mul(within(tu, -.74, -.2));
  const A1 = mix(max(strS, hs), max(max(shaft, arm), hd), step(.5, kind)).mul(wear.mul(.8).add(.1));
  // --- övergångsställe (2)
  const bars = smoothstep(fv.negate(), fv, float(.3).sub(abs(mod(v, 1.22).sub(.61)))).mul(step(abs(u), 1.45)), ln2 = line(abs(u).sub(1.45), float(.15), fw), A2 = mix(ln2, max(bars, ln2), step(at.y, 1.5)).mul(wear.mul(.8).add(.12));
  // --- ränndal (3), p-ruta (4), lagning (5), brunn (6), fläck (7)
  const jnt = smoothstep(.012, .004, abs(mod(u, 3.05).sub(1.5))), edge3 = smoothstep(.42, .40, v); const A3 = edge3.mul(.93), C3 = vec3(.36, .335, .30).mul(jnt.mul(-.5).add(1)).mul(noise(q.mul(2.3)).mul(.2).add(.85)).mul(smoothstep(.0, .12, v).mul(.35).add(.65));
  const A4 = max(line(abs(u).sub(ex.x.mul(.5)), float(.05), fw), float(0)).mul(step(abs(v), ex.y.mul(.5))).mul(wear.mul(.75).add(.1)), hw = ex.x.mul(.5), hl = ex.y.mul(.5);
  const wob = noise(q.mul(2.2)).mul(.09), ed = max(abs(u).sub(hw), abs(v).sub(hl)).add(.12).add(wob.mul(.6)), A5 = smoothstep(.02, -.02, ed).mul(.93), rim5 = smoothstep(.045, .015, abs(ed.add(.03))), C5 = mix(vec3(.062, .062, .061).mul(at.y.mul(.8).add(.65)).mul(noise(q.mul(11)).mul(.25).add(noise(q.mul(1.3)).mul(.2)).add(1)).mul(grit()), vec3(.014, .014, .014), rim5.mul(.8));
  const rr = length(U), ring = smoothstep(.36, .35, rr), A6 = smoothstep(.47, .46, rr), pt = step(.45, fract(u.mul(9))).mul(step(.45, fract(v.mul(9)))), C6 = mix(vec3(.17, .165, .16), mix(vec3(.05, .048, .045), vec3(.12, .115, .11), pt), ring).mul(smoothstep(.02, .0, abs(rr.sub(.36))).mul(-.7).add(1));
  const A7 = smoothstep(1, .25, length(U.div(vec2(hw, hl))).add(noise(q.mul(1.6)).mul(.6))).mul(at.y.mul(.32).add(.12)), C7 = vec3(.016, .014, .012);
  /* Hollywood Walk of Fame (8): mörk terrazzo med en rosa stjärna med mässingskant, ett runt märke och namnet i mässing. at.y = åt vilket håll spetsen pekar */
  const su = u.mul(at.y) as N, sa = abs(mod(atan(v, su).add(.62832), 1.25664).sub(.62832)) as N, spx = rr.mul(cos(sa)) as N, spy = rr.mul(sin(sa)) as N, RS = .43, ix = RS * .382 * Math.cos(.62832), iy = RS * .382 * Math.sin(.62832), nl8 = Math.hypot(ix - RS, iy), sd = spx.sub(RS).mul(iy / nl8).sub(spy.mul((ix - RS) / nl8)) as N; const f8 = max(fw, fv) as N, inS = smoothstep(f8, f8.negate(), sd) as N, kant = smoothstep(f8.add(.009), float(.009), abs(sd)) as N, mark8 = smoothstep(f8.add(.05), float(.05), length(vec2(su.add(.02), v))) as N, namn8 = step(abs(su.sub(.12)), .016).mul(step(abs(v), hash1(floor(q.x.div(1.83)).add(3)).mul(.07).add(.06))).mul(step(.3, fract(v.mul(31)))).mul(smoothstep(.012, .004, f8)) as N, brass = max(max(kant, mark8), namn8) as N;
  const sp8 = hashV(floor(q.mul(150))) as N, korn = sp8.x.mul(.5).add(.75) as N, near8 = smoothstep(.012, .003, f8) as N, sten8 = mix(float(1), korn, near8) as N, fog8 = max(smoothstep(.012, .004, hw.sub(abs(u))), smoothstep(.012, .004, hl.sub(abs(v)))) as N; const C8 = mix(mix(vec3(.050, .047, .049), vec3(.52, .235, .20), inS).mul(sten8), vec3(.50, .36, .14), brass).mul(fog8.mul(-.45).add(1)).mul(noise(q.mul(.8)).mul(.14).add(1)) as N;
  /* Gatuträdens jordruta i trottoaren (9): jord, bark eller gatsten med en kant av huggen sten. at.y = slump */
  const kant9 = max(abs(u).sub(hw), abs(v).sub(hl)) as N, in9 = smoothstep(-.085, -.095, kant9) as N, sort9 = at.y as N, k9 = hashV(floor(q.mul(38))) as N, sm9 = noise(q.mul(21)).mul(.5).add(.5) as N, jord9 = mix(vec3(.075, .054, .038), vec3(.155, .118, .082), sm9.mul(.6).add(k9.x.mul(.4))) as N, flis9 = mix(vec3(.075, .034, .018), vec3(.19, .105, .055), k9.x.mul(.7).add(sm9.mul(.3))) as N, st9 = fract(vec2(u.div(.115).add(floor(v.div(.115)).mul(.5)), v.div(.115))) as N, sten9 = vec3(.17, .165, .155).mul(hashV(floor(vec2(u.div(.115).add(floor(v.div(.115)).mul(.5)), v.div(.115)))).x.mul(.5).add(.7)).mul(smoothstep(.0, .14, min(min(st9.x, st9.x.oneMinus()), min(st9.y, st9.y.oneMinus()))).mul(.65).add(.35)) as N, löv9 = step(.965, hashV(floor(q.mul(11).add(7))).x).mul(step(.4, fract(q.x.mul(11))).mul(step(.3, fract(q.y.mul(11))))) as N; const C9 = mix(vec3(.21, .205, .195).mul(noise(q.mul(6)).mul(.25).add(.9)), mix(mix(jord9, flis9, step(.45, sort9)), sten9, step(.8, sort9)).mul(mix(float(.55), float(1), smoothstep(-.09, -.22, kant9))), in9).add(löv9.mul(in9).mul(vec3(.10, .085, .015))) as N;
  const white = vec3(.70, .70, .67);
  const col = col0.mul(T(0)).add(white.mul(T(1).add(T(2)).add(T(4)))).add(C3.mul(T(3))).add(C5.mul(T(5))).add(C6.mul(T(6))).add(C7.mul(T(7))).add(LA ? C8.mul(T(8)) : vec3(0)).add(NYC ? C9.mul(T(9)) : vec3(0));
  const al = A0.mul(T(0)).add(A1.mul(T(1))).add(A2.mul(T(2))).add(A3.mul(T(3))).add(A4.mul(T(4))).add(A5.mul(T(5))).add(A6.mul(T(6))).add(A7.mul(T(7))).add(LA ? T(8) : float(0)).add(NYC ? T(9) : float(0));
  const far = smoothstep(700, 420, length(positionWorld.sub(cameraPosition))); const cc = col.mul(mix(float(1), float(.6), G.wet as N));
  m.colorNode = cc; m.opacityNode = clamp(al, 0, 1).mul(far); m.roughnessNode = mix(mix(float(.82), float(.42), T(6).add(T(7).mul(.5)).add(LA ? T(8).mul(.85) : float(0))), float(.12), (G.wet as N).mul(.8)); m.metalnessNode = T(6).mul(.6); /* samma studsljus från gatan som marken får, annars blir rännstenen blå i skuggan */ m.emissiveNode = cityE(cc, float(1)).add(cc.mul(vec3(G.groundRad as N)).mul(.42)); return m;
}

/** Vattenyta: sjö, pool, fontän. at.x = M.WATER eller M.POOL. Poolen är genomskinlig, sjön djup och mörk. */
export function waterMaterial(mirror = true): MeshStandardNodeMaterial {
  const m = new MeshStandardNodeMaterial(); m.name = 'vatten'; const at = attribute('at', 'vec4') as N, pool = within(at.x, 7.5, 8.5), q = positionWorld.xz, t = G.time as N; const dist = length(positionWorld.sub(cameraPosition)), V = normalize(cameraPosition.sub(positionWorld)) as N, vy = max(V.y, .015) as N;
  // Krusningar: riktade vågor med vandrande fas. Vågor mindre än en bildpunkt tonas bort och blir råhet i stället för brus.
  const foot = dist.mul(.0011).div(vy.add(.05)), warp = noise(q.mul(.045).add(t.mul(.03))).mul(5), gust = noise(q.mul(.018).sub(t.mul(.02))).mul(.5).add(.75); let g: N = vec2(0), lost: N = float(0);
  for (const [a, len, sl] of [[.3, 5.2, .012], [1.15, 3.1, .016], [-.5, 1.9, .02], [2.0, 1.15, .024], [.75, .68, .026], [-1.2, .41, .026], [1.7, .23, .022]] as const) { const d = [Math.cos(a), Math.sin(a)] as const, k = 6.283 / len, keep = smoothstep(len * .55, len * .12, foot); g = g.add(vec2(d[0], d[1]).mul(sin(q.x.mul(d[0]).add(q.y.mul(d[1])).mul(k).add(t.mul(Math.sqrt(9.8 * k) * .8)).add(warp.mul(1 + k * .09))).mul(sl).mul(keep))); lost = lost.add(keep.oneMinus().mul(sl)); }
  g = g.mul(gust).add(vec2(noise(q.mul(9).add(t.mul(7))), noise(q.mul(9).add(41).sub(t.mul(7)))).mul(.12).mul(G.rain)); const nrm = normalize(vec3(g.x, 1, g.y).mul(vec3(clamp(vy.mul(3.2).add(.12), 0, 1), 1, clamp(vy.mul(3.2).add(.12), 0, 1)))) as N;
  const cz = abs(noise(q.mul(1.5).add(vec2(t.mul(.35), t.mul(.2)))).add(noise(q.mul(1.9).sub(t.mul(.3))))), ca = pow(smoothstep(.35, 0, cz), 3), sun = max(G.sunDir.y as N, 0);
  const through = pow(vy, .6); const tile = smoothstep(.46, .49, max(abs(fract(q.mul(3.3)).sub(.5)).x, abs(fract(q.mul(3.3)).sub(.5)).y)).mul(-.12).add(1);
  const poolC = vec3(.10, .52, .60).mul(tile).mul(ca.mul(1.1).mul(sun).add(.75)), lakeC = mix(vec3(.014, .046, .048), vec3(.04, .11, .105), through.mul(.6)); const c = mix(lakeC, poolC, pool), ro = clamp(lost.mul(1.1).add(.045), .045, .2) as N;
  m.colorNode = c; m.roughnessNode = ro; m.metalnessNode = float(0); m.normalNode = transformNormalToView(nrm as never); let mir: N = vec3(0);
  if (mirror && PROBE.size) { const R = reflect(V.negate(), nrm) as N; const Rn = normalize(vec3(R.x, abs(R.y).add(.03), R.z)) as N, pr = probeFull(Rn, max(ro, .12)) as N; /* öppet hav och floder speglar himlen: omgivningens lilla bild är tagen vid kameran och stämmer bara nära */ mir = (VEGAS ? pr : mix(skyRadiance(Rn).mul(vec3(.92, .96, 1)), pr, smoothstep(260, 25, dist).mul(.75)) as N).mul(envF(ro, clamp(dot(V, nrm), .02, 1))).add(c.mul(skyRadiance(vec3(0, 1, 0)))); m.envNode = vec3(0) as never; m.userData.probe = waterMaterial(false); }
  m.emissiveNode = cityE(c, float(1)).add(vec3(.05, .52, .66).mul(G.lamp as N).mul(G.night).mul(pool).mul(ca.mul(.5).add(.6)).mul(.8)).add(mir); return m;
}
void [atan];
