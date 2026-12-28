/** Fasader: fönster med djup, gardiner och möblerade rum bakom glaset (interior mapping), butiksfronter, tak och nattljus. */
import { CanvasTexture, LinearFilter, LinearMipmapLinearFilter, MeshStandardNodeMaterial, Vector4 } from 'three/webgpu';
import { abs, attribute, cameraPosition, clamp, dot, float, floor, fract, fwidth, int, length, max, min, mix, mod, normalize, normalWorldGeometry, positionWorld, round, select, sin, smoothstep, step, texture, transformNormalToView, uniformArray, uv, vec2, vec3 } from 'three/tsl';
import { G, skyRadiance } from './globals'; import { TEX } from './textures'; import { cityE, hash1, hash2, libA, libB, lin, noise, tn, within, type N } from './worldmat'; import { SHOPS } from '../world/names';
/* eslint-disable @typescript-eslint/no-explicit-any */
export interface Style { bay: number; fh: number; w: number; h: number; sill: number; gf: number; mode: number; layer: number; wall: string; pal: number; glass: string; mirror: number; acc: string; lit: number; wash?: string; washI?: number }
/** mode: 0 hål i vägg, 1 storefront i bottenvåningen, 2 glasfasad, 3 parkeringshus, 4 korrugerad plåt, 5 band med lameller, 6 balkonger */
const S = (o: Partial<Style>): Style => ({ bay: 3.6, fh: 3.1, w: .42, h: .46, sill: .3, gf: 0, mode: 0, layer: TEX.plaster, wall: 'd8cbb6', pal: 1, glass: '26323a', mirror: .1, acc: '7c6a58', lit: .3, ...o });
export const GENERIC: Style[] = [
  S({ bay: 4.4, fh: 2.9, w: .36, h: .42, sill: .32, lit: .45 }), S({ bay: 3.9, fh: 2.9, w: .5, h: .5, sill: .26, lit: .5, mode: 6 }), S({ bay: 4.5, fh: 5, w: 0, h: 0, gf: 3.4, mode: 1, lit: .8 }), S({ bay: 9, fh: 9, w: 0, h: 0, gf: 3.6, mode: 1, layer: TEX.conc2, wall: 'd3c8b5', lit: .7 }),
  S({ bay: 1.6, fh: 3.8, w: .94, h: .56, sill: .3, gf: 4.4, mode: 0, layer: TEX.plaster, glass: '30505e', mirror: .45, lit: .22 }), S({ bay: 3.6, fh: 3, w: .62, h: .56, sill: .26, gf: 5, mode: 0, glass: '3a4c58', mirror: .3, lit: .4 }), S({ bay: 8.4, fh: 3.2, w: .93, h: .52, sill: .38, mode: 3, layer: TEX.conc2, wall: 'bdb6aa', pal: 0, lit: 1 }), S({ bay: 8, fh: 5, w: .14, h: .22, sill: .6, gf: 0, mode: 4, layer: TEX.corr, wall: 'c9c5bb', pal: .5, lit: .12 }),
  S({ bay: 3.4, fh: 3.8, w: .56, h: .5, sill: .28, gf: 0, layer: TEX.brick, wall: 'b98a6c', pal: .3, lit: .15 }), S({ bay: 6, fh: 3, w: 0, h: 0, lit: 0 }), S({ bay: 4.2, fh: 7, w: .28, h: .62, sill: .22, wall: 'e4d8c2', pal: .4, lit: .3 }), S({ bay: 6, fh: 6, w: 0, h: 0, wall: 'dcdcd8', pal: 0, layer: TEX.corr, lit: 0 }),
];
export const STYLES: Style[] = [...GENERIC];
export const MAXSTY = 240;
const PALETTE = ['d9c7ab', 'cdb798', 'e3d6c0', 'c4a988', 'd6bca0', 'e8dfcf', 'b99c7e', 'cfae94', 'ddcdb8', 'd2b48f', 'c9bda9', 'ead9bd', 'bfa48c', 'd8c4b0', 'e0cbb0', 'cbb59d'];
const tab = uniformArray(Array.from({ length: MAXSTY * 6 }, () => new Vector4()));
export function uploadStyles(): void { const a = tab.array as Vector4[]; STYLES.forEach((s, i) => { a[i * 6]!.set(s.bay, s.fh, s.w, s.h); a[i * 6 + 1]!.set(s.sill, s.gf, s.mode, s.layer); a[i * 6 + 2]!.set(...lin(s.wall), s.pal); a[i * 6 + 3]!.set(...lin(s.glass), s.mirror); a[i * 6 + 4]!.set(...lin(s.acc), s.lit); a[i * 6 + 5]!.set(...lin(s.wash ?? 'ffc98a'), s.washI ?? 0); }); }
const pal = uniformArray(PALETTE.map(h => new Vector4(...lin(h), 0)));

let atlas: CanvasTexture | undefined; const AC = 4, AR = 16;
/** Skyltatlas: vita bokstäver på svart. */
export function signAtlas(): CanvasTexture {
  if (atlas) return atlas; const W = 512, H = 96, c = document.createElement('canvas'); c.width = W * AC; c.height = H * AR; const g = c.getContext('2d')!; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
  const F = ['900 58px "Arial Black",Impact,sans-serif', '700 60px Georgia,serif', '700 56px "Trebuchet MS",sans-serif', 'italic 700 60px Georgia,serif', '700 58px "Courier New",monospace', '900 64px Impact,"DejaVu Sans Condensed",sans-serif'];
  for (let i = 0; i < AC * AR; i++) { const x = (i % AC + .5) * W, y = (Math.floor(i / AC) + .5) * H; g.font = F[i * 7 % F.length]!; g.fillText(SHOPS[i % SHOPS.length]!, x, y, W - 34); }
  atlas = new CanvasTexture(c); atlas.minFilter = LinearMipmapLinearFilter; atlas.magFilter = LinearFilter; atlas.generateMipmaps = true; atlas.anisotropy = 4; atlas.flipY = false; return atlas;
}

export function facadeMaterial(): MeshStandardNodeMaterial {
  const m = new MeshStandardNodeMaterial(); m.name = 'fasad'; const at = attribute('at', 'vec4') as N, ex = attribute('ex', 'vec4') as N, U = uv(); const st = int(at.x.add(.5)).mul(6), row = (k: number): N => tab.element(st.add(k)) as N;
  const A = row(0), B = row(1), C = row(2), D = row(3), E = row(4), F = row(5), seed = at.y, HT = at.z, part = at.w, L = max(ex.x, .1), x = U.x, y = U.y, mode = B.z; const nw = normalize(normalWorldGeometry); const isW = step(part, .5), roof = within(part, .5, 1.5), equip = within(part, 2.5, 3.5);
  const T = normalize(vec3(nw.z, 1e-5, nw.x.negate())), V = positionWorld.sub(cameraPosition), dist = length(V), fx = max(fwidth(x), 1e-4), fy = max(fwidth(y), 1e-4); const night = G.night as N;
  // --- indelning
  const nb = max(round(L.div(A.x)), 1), bw = L.div(nb), bi = floor(x.div(bw)), px = x.sub(bi.add(.5).mul(bw)), y2 = y.sub(B.y), nf = max(floor(HT.sub(B.y).add(.6).div(A.y)), 1), fh = max(HT.sub(B.y), 2.4).div(nf), fi = floor(y2.div(fh)), py = y2.sub(fi.mul(fh)), up = step(0, y2).mul(step(y2, HT.sub(B.y).sub(.02)));
  const rnd = hash2(vec2(bi.add(seed.mul(1.37)), fi.add(ex.y.mul(.173)))), rnd2 = hash1(rnd.add(.37)), rnd3 = hash1(rnd.add(.71)); const blank = step(rnd3, select(mode.lessThan(.5).and(at.x.lessThan(1.5)), float(.38), float(0)) as N).add(step(L, 1.6)).min(1);
  const wh = A.w.mul(fh), cy = B.x.mul(fh).add(wh.mul(.5)), ww = A.z.mul(bw); const fade = smoothstep(.28, .8, max(fx.div(max(bw, .1)), fy.div(fh)));
  const rect = (a: N, b: N, w: N, h: N): N => smoothstep(fx, fx.negate(), abs(a).sub(w.mul(.5))).mul(smoothstep(fy, fy.negate(), abs(b).sub(h.mul(.5))));
  const up1 = rect(px, py.sub(cy), ww, wh).mul(up).mul(blank.oneMinus()).mul(step(.01, A.z)), avg = A.z.mul(A.w).mul(up).mul(blank.oneMinus()); const openU = mix(up1, avg, fade);
  // butiksfront i bottenvåningen: glas mellan 0.45 och gf-0.5
  const gfOn = step(1, B.y).mul(step(y2, 0)), sw = bw.div(max(round(bw.div(1.7)), 1)), sx = mod(x, sw).sub(sw.mul(.5)), sh = B.y.sub(.9), shopWall = step(.32, hash2(vec2(floor(x.div(bw.mul(2))), seed))); const big = step(2.5, at.x).mul(step(at.x, 3.5)); const cen = step(abs(x.sub(L.mul(.5))), 9); const gOpen = rect(sx, y.sub(.4).sub(sh.mul(.5)), sw.sub(.09), sh).mul(gfOn).mul(mix(shopWall, cen, big)).mul(step(5, L));
  const open = max(openU, gOpen).mul(isW), isG = step(.001, gOpen).mul(gfOn);
  // --- infälld ruta: parallax i smygen
  const rx = dot(V, T), rz = max(dot(V, nw).negate(), .02), ry = V.y; const rec = mix(float(.14), float(.02), step(.4, D.w)); const ox = px.add(rx.div(rz).mul(rec)), oy = py.add(ry.div(rz).mul(rec)); const inG = smoothstep(fx, fx.negate(), abs(ox).sub(ww.mul(.5).sub(.05))).mul(smoothstep(fy, fy.negate(), abs(oy.sub(cy)).sub(wh.mul(.5).sub(.05))));
  const mull = smoothstep(.028, .02, abs(ox)).mul(step(1.1, ww)).mul(step(mode, .5)).mul(fade.oneMinus()); const glass = mix(mix(inG, float(1), fade).mul(mull.oneMinus()), float(1), isG).mul(open);
  // --- rummet bakom glaset
  const rw = mix(bw, bw.mul(1), isG), rh = mix(fh, B.y, isG), dep = mix(float(4.6), float(9), isG), o = vec3(px.add(rw.mul(.5)), mix(py, y, isG), 0), rd = vec3(rx, ry, rz); const sf = (v: N): N => select(abs(v).lessThan(1e-4), float(1e-4), v) as N;
  const dx = sf(rd.x), dy = sf(rd.y); const txx = select(dx.greaterThan(0), rw.sub(o.x), o.x.negate()).div(dx) as N, tyy = select(dy.greaterThan(0), rh.sub(o.y), o.y.negate()).div(dy) as N, tzz = dep.div(rz); const t = min(min(txx, tyy), tzz), hit = o.add(rd.mul(t)); const isB = step(tzz, min(txx, tyy)), isY = step(tyy, min(txx, tzz)).mul(isB.oneMinus()), ceil = isY.mul(step(0, rd.y));
  const hx = hit.x.div(rw), hy = hit.y.div(rh), hz = hit.z.div(dep); const wallc = mix(vec3(.62, .52, .40), vec3(.55, .56, .55), rnd2), floorc = mix(vec3(.17, .09, .06), vec3(.22, .20, .19), rnd3);
  const bed = isB.mul(within(hx, .2, .8)).mul(step(hy, .42)), pic = isB.mul(within(hx, .32, .68)).mul(within(hy, .5, .72)), door = isB.mul(isG); let rc: N = mix(mix(wallc, floorc, isY.mul(ceil.oneMinus())), vec3(.75, .72, .66), ceil); rc = mix(rc, vec3(.16, .11, .08), bed.mul(isG.oneMinus())); rc = mix(rc, mix(vec3(.4, .18, .1), vec3(.1, .25, .32), rnd), pic.mul(isG.oneMinus()));
  // butik: hyllrader med varor
  const sty2 = hash2(vec2(floor(x.div(bw.mul(2))), seed.add(7))), gx = hx.mul(26), gy = hy.mul(11); const goods = step(.16, fract(gx)).mul(step(.3, fract(gy).add(hash2(vec2(floor(gx), floor(gy))).mul(-.35).add(.3)))).mul(step(.18, hash2(vec2(floor(gx.div(4)), floor(gy).add(floor(hz.mul(5))))))).mul(within(hy, .05, .72)).mul(isB.max(step(.5, isB.add(isY).oneMinus()))), gh = hash2(vec2(floor(gx).add(floor(hz.mul(12))), floor(gy))), shue = vec3(sin(sty2.mul(6.28)).mul(.5).add(.5), sin(sty2.mul(6.28).add(2.09)).mul(.5).add(.5), sin(sty2.mul(6.28).add(4.19)).mul(.5).add(.5)), gc = mix(mix(vec3(.62, .58, .52), vec3(.10, .09, .09), step(.6, gh)), shue.mul(.55).add(.08), step(.78, fract(gh.mul(7.3)))).mul(fract(gh.mul(13)).mul(.5).add(.55)); rc = mix(rc, mix(shue.mul(.12).add(.24), gc, smoothstep(34, 9, dist).mul(.8).add(.1)), goods.mul(isG)); void door;
  const lampy = vec2(hx.sub(mix(float(.16), float(.84), step(.5, rnd3))), hy.sub(.42)), glow = float(1).div(dot(lampy, lampy).mul(22).add(1)); const li = mix(glow.mul(1.6).add(.35), float(1.25), isG).mul(hz.mul(-.35).add(1));
  const act = mix(E.w, float(.85), isG), lit = step(rnd.mul(.999), act).mul(night), warm = mix(vec3(1, .66, .34), vec3(1, .86, .68), rnd2), roomI = mix(rnd2.mul(rnd2).mul(2.6).add(.9).mul(fade.mul(1.1).add(1)), float(1.7), isG).mul(G.lamp as N);
  const day = skyRadiance(vec3(nw.x, .35, nw.z).normalize()).mul(.16); const interior = rc.mul(day.mul(hz.oneMinus().mul(.8).add(.25)).add(warm.mul(lit).mul(roomI).mul(li)));
  // gardiner
  const cx = px.add(rx.div(rz).mul(.24)), op = rnd3.mul(1.25).sub(.1), cur = smoothstep(op.sub(.02), op.add(.02), abs(cx).div(max(ww.mul(.5), .1))).mul(isG.oneMinus()).mul(step(mode, 2.5)), pleat = sin(cx.mul(46)).mul(.18).add(.82), curc = mix(vec3(.70, .66, .58), vec3(.45, .40, .36), rnd2).mul(pleat); const inside = mix(interior, curc.mul(day.mul(1.6).add(warm.mul(lit).mul(roomI).mul(.42))), cur);
  const park = step(2.5, mode).mul(step(mode, 3.5)); const parkL = within(hx, .3, .7).mul(ceil).mul(3).add(.35).mul(night).mul(G.lamp as N).mul(.55);
  const inC = mix(inside, vec3(.42, .40, .37).mul(day.mul(.8).add(vec3(1, .93, .8).mul(parkL))), park.mul(isG.oneMinus()));
  // --- vägg
  const q = vec2(x.add(ex.y), y), la = int(B.w.add(.5)); const pi = int(mod(seed, 16)); const wa: N = libA(q.div(3), la), wb = libB(q.div(3), la); let wc: N = wa.rgb.mul(mix(C.rgb, (pal.element(pi) as N).rgb, C.w)); const streak = noise(vec2(x.mul(1.3).add(seed), y.mul(.09))).mul(.5).add(noise(q.mul(.23)).mul(.5)), grime = smoothstep(1.4, 0, y).mul(.2).add(smoothstep(1.6, 0, HT.sub(y)).mul(.16));
  wc = wc.mul(streak.mul(.16).add(1)).mul(grime.oneMinus()); const under = smoothstep(ww.mul(.5), ww.mul(.45), abs(px)).mul(smoothstep(cy.sub(wh.mul(.5)).sub(1.1), cy.sub(wh.mul(.5)), py)).mul(step(py, cy.sub(wh.mul(.5)))).mul(up).mul(blank.oneMinus()).mul(fade.oneMinus()); wc = wc.mul(under.mul(smoothstep(-.2, .5, noise(vec2(x.mul(5), y.mul(.2))))).mul(-.2).add(1));
  const slab = smoothstep(.17, .15, py).mul(up).mul(step(.5, mode)).mul(fade.oneMinus()), trim = max(slab, rect(px, py.sub(cy), ww.add(.2), wh.add(.2)).mul(up).mul(blank.oneMinus()).mul(step(mode, .5)).mul(step(.1, A.z)).mul(fade.oneMinus())); wc = mix(wc, E.rgb.mul(streak.mul(.1).add(1)), trim.mul(mix(float(.35), float(.8), step(11.5, at.x))));
  // port till garage/lastkaj på hus och industri
  const gar = within(at.x, -.5, .5).add(within(at.x, 6.5, 7.5)), gp = rect(x.sub(L.mul(.28)), y.sub(1.15), mix(float(4.6), float(4), step(6, at.x)), mix(float(2.3), float(4.6), step(6, at.x))).mul(gar).mul(step(9, L)).mul(step(.45, hash1(ex.y.mul(.31).add(seed)))); wc = mix(wc, vec3(.62, .60, .56).mul(smoothstep(.0, .08, abs(fract(y.mul(1.9)).sub(.5))).mul(.3).add(.7)), gp);
  // skyltar över butiksfönstren
  const tw = max(L.div(max(floor(L.div(11)), 1)), 4), ti = floor(x.div(tw)), tx = x.sub(ti.add(.5).mul(tw)), th = hash2(vec2(ti.add(ex.y.mul(.31)), seed.add(3))), sC = B.y.add(.75), sW = min(tw.mul(.72), 7.2), sH = sW.mul(.17), su = vec2(tx.div(sW).add(.5), y.sub(sC).div(sH).negate().add(.5)); const inS = within(su.x, 0, 1).mul(within(su.y, 0, 1)).mul(within(at.x, 1.5, 3.5)).mul(isW).mul(step(sC.add(.6), HT)).mul(step(8, L)).mul(big.oneMinus().max(cen));
  const si = floor(th.mul(AC * AR)), txt = (texture(signAtlas(), vec2(mod(si, AC).add(su.x.mul(.98).add(.01)).div(AC), floor(si.div(AC)).add(su.y.mul(.96).add(.02)).div(AR))) as N).r.mul(inS); const hue = vec3(sin(th.mul(61)).mul(.5).add(.5), sin(th.mul(61).add(2.1)).mul(.5).add(.5), sin(th.mul(61).add(4.2)).mul(.5).add(.5)).pow(1.6), box = step(.5, hash1(th.add(.13))); const sBg = mix(wc, hue.mul(.55).add(.03), box), sFg = mix(hue.mul(.85).add(.08), vec3(.88), box); const signC = mix(sBg, sFg, txt), signE = sFg.mul(txt).mul(1.7).add(hue.mul(box).mul(.22)).mul(night).mul(G.lamp as N).mul(inS);
  wc = mix(wc, signC, inS);
  // --- tak och utrustning
  const pitched = ex.z, tile = step(.42, hash1(seed.mul(.0137))), rl = select(pitched.lessThan(.5), int(TEX.gravconc), select(tile.greaterThan(.5), int(TEX.clay), int(TEX.shingle))) as N; const rq = U.div(mix(float(4), float(2.4), pitched)), ra: N = libA(rq, rl), rb = libB(rq, rl); const rtint = mix(mix(vec3(.50, .48, .44), vec3(.66, .65, .62), hash1(seed)), mix(vec3(.23, .19, .165), mix(vec3(.42, .22, .14), vec3(.46, .33, .23), hash1(seed.add(2))), tile), pitched); const rc2 = ra.rgb.mul(rtint).mul(noise(positionWorld.xz.mul(.12)).mul(.25).add(1));
  const eq = vec3(.52, .52, .50).mul(step(.18, fract(y.mul(5))).mul(.25).add(.75)).mul(noise(positionWorld.xyz.mul(1.4)).mul(.2).add(.95)); const solid = mix(mix(wc, rc2, roof), mix(eq, wc, step(ex.x, .05).oneMinus().mul(0)), equip);
  // --- sammanställning
  const mir = D.w.mul(isG.oneMinus()), gcol = mix(vec3(.012, .014, .016), D.rgb, mir.max(.25)); const base = mix(solid, gcol, glass); const W = G.wet as N;
  m.colorNode = base.mul(mix(float(1), float(.72), W.mul(glass.oneMinus()).mul(roof.mul(.6).add(.4)))); m.roughnessNode = clamp(mix(mix(wa.a, ra.a, roof).mul(mix(float(1), float(.55), W.mul(roof))), float(.055), glass), .04, 1); m.metalnessNode = mix(equip.mul(.35).add(step(3.5, mode).mul(step(mode, 4.5)).mul(.35).mul(isW)), mir.mul(.85), glass);
  const nt: N = mix(tn(wb, float(.8)), tn(rb, float(1)), roof), Tn = mix(T, normalize(vec3(1, 1e-4, 0)), roof.mul(pitched.oneMinus())), Bn = mix(vec3(0, 1, 0), normalize(vec3(0, .3, -1)), roof); const wav = vec2(noise(vec2(bi.mul(3.1), fi.mul(7.7)).add(seed)), noise(vec2(bi.mul(5.3).add(9), fi.mul(2.9)))).mul(.012).mul(glass).mul(isW); const nrm = normalize(Tn.mul(nt.x.mul(glass.oneMinus()).add(wav.x)).add(Bn.mul(nt.y.mul(glass.oneMinus()).add(wav.y))).add(nw.mul(nt.z)));
  m.normalNode = transformNormalToView(nrm as never);
  const wash = F.rgb.mul(F.w).mul(night).mul(.15).mul(smoothstep(0, .15, HT.sub(y).div(max(HT, 1))).mul(.35).add(.65)).mul(mix(float(1), smoothstep(.95, .05, y.div(max(HT, 1))).mul(1.2).add(.35), step(20, HT))).mul(isW);
  m.emissiveNode = inC.mul(glass).mul(mix(vec3(1), D.rgb.mul(1.3).add(.42), mir)).mul(mir.mul(-.4).add(1)).add(cityE(base, nw.y).mul(glass.oneMinus())).add(solid.mul(wash).mul(glass.oneMinus()).div(Math.PI)).add(signE);
  void dist; return m;
}
