import { CITY } from '../core/cities'; import { BackSide, Color, DirectionalLight, Mesh, MeshBasicNodeMaterial, PMREMGenerator, Scene, SphereGeometry, Vector3, WebGPURenderer, type RenderTarget } from 'three/webgpu';
import { clean } from '../gfx/clean'; import { now as atOnce } from '../gfx/live';
import { renderGroup, Fn, clamp, dot, exp, float, floor, fract, fog, max, mix, mx_noise_float, normalize, positionLocal, pow, sin, smoothstep, step, uniform, vec2, vec3, vec4 } from 'three/tsl';
import { sunPosition, sunVector } from '../core/geo';
import { type Air, DRY, sampleLut, skyLut, sunLight } from './atmosphere';
import { Clouds } from './clouds'; import { G, fogColor, fogFactor, lutData, lutTex, envSky, skyRadiance } from '../gfx/globals';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;

const hash2 = (p: N): N => fract(sin(dot(p, vec2(127.1, 311.7))).mul(43758.5453));
const fbm = (p: N, oct: number): N => { let s: N = float(0), a = .5, q = p; for (let i = 0; i < oct; i++) { s = s.add(mx_noise_float(q).mul(a)); q = q.mul(2.03).add(17.1); a *= .5; } return s; };

export class Sky {
  readonly sun = new DirectionalLight(0xffffff, 1);
  readonly dome: Mesh; readonly moonDir = new Vector3(); private envScene = new Scene(); private pmrem: PMREMGenerator; private rt?: RenderTarget;
  private last = { el: 99, cloud: -1, dust: -1, az: 99 }; private ground = uniform(new Color()).setGroup(renderGroup); air: Air = { ...DRY };
  private first = true; elevation = 1; azimuth = 0; exposure = .03; skyLux = 10; env = 1;
  readonly date = { y: 2026, m: 10, d: 9 };

  readonly clouds: Clouds;
  constructor(private renderer: WebGPURenderer, readonly scene: Scene) {
    this.pmrem = new PMREMGenerator(renderer); this.clouds = new Clouds(renderer);
    const mk = (forEnv: boolean): Mesh => {
      const m = new MeshBasicNodeMaterial({ side: BackSide, depthWrite: false, fog: false, toneMapped: false });
      m.colorNode = Fn(() => {
        const d = normalize(positionLocal).toVar();
        const up = vec3(d.x, max(d.y, forEnv ? -1 : -.05), d.z).normalize();
        const c = skyRadiance(up).toVar();
        const sd = dot(d, G.sunDir as N), night = smoothstep(.02, -.18, G.sunDir.y);
        // moln: höga tunna slöjor + enstaka cumulus, belysta av solen
        const hy = max(d.y, .02); const p = vec2(d.x, d.z).div(hy.add(.12));
        const w = vec2(G.time.mul(.0009), G.time.mul(.0004));
        const n1 = fbm(vec2(p.x.mul(.55), p.y.mul(1.9)).add(w), forEnv ? 2 : 5);
        const n2 = fbm(p.mul(1.15).add(w.mul(1.6)).add(31), forEnv ? 3 : 6);
        // slöjmoln högt upp. Vid mulet väder täcker ett jämnt molntäcke hela himlen.
        const cir = smoothstep(.02, .55, n1).mul(.42), cum = smoothstep(float(.42).sub((G.cloud as N).mul(.75)), float(.72).sub((G.cloud as N).mul(.45)), n2.add(.12));
        const cov0 = clamp(cir.mul((G.cloud as N).mul(.9).add(.10)).add(cum.mul(smoothstep(.52, .8, G.cloud))), 0, 1).mul(smoothstep(.0, .16, d.y)), puff = this.clouds.sample(d).toVar() as N, cov = cov0.add(puff.w.mul(cov0.oneMinus())) as N;
        const sil = pow(max(sd, 0), 24).mul(3).add(1); const thick = smoothstep(.2, 1, cum).mul(.55).mul(smoothstep(.1, .8, G.cloud));
        const amb = skyRadiance(vec3(d.x, .55, d.z).normalize());
        const cc = vec3(G.sunCol as N).mul(.075).mul(sil).mul(thick.oneMinus()).add(amb.mul(1.15)).add(vec3(G.glow as N).mul(2.2));
        c.assign(mix(c, cc, cov0)); c.assign(c.mul(puff.w.oneMinus()).add(puff.xyz));
        c.addAssign(vec3(.78, .86, 1).mul(G.flash as N).mul(cov.mul(.8).add(.2)).mul(n1.mul(.5).add(.7)));
        // stadens ljuskupol och (svaga) stjärnor
        c.addAssign(vec3(G.glow as N).mul(exp(max(d.y, 0).mul(-5.5))).mul(1.6));
        if (!forEnv) {
          const sp = vec2(d.x, d.z).div(d.y.add(1.05)).mul(330); const id = floor(sp); const h = hash2(id);
          const st = smoothstep(.42, .0, fract(sp).sub(.5).length()).mul(step(.9905, h)).mul(hash2(id.add(7)).pow(3)).mul(night).mul(smoothstep(.08, .5, d.y)).mul(cov.oneMinus());
          c.addAssign(vec3(1, .95, .88).mul(st).mul(CITY.dry > .9 ? .012 : .0022));
          // solskiva + aureol
          const disc = smoothstep(.99994, .999965, sd); c.addAssign(vec3(G.sunCol as N).mul(disc).mul(90).mul(cov.oneMinus().pow(3)));
          c.addAssign(vec3(G.sunCol as N).mul(pow(max(sd, 0), 900)).mul(.35).mul(cov.oneMinus()));
          // måne
          const md = dot(d, uniform(this.moonDir).setGroup(renderGroup) as N); const mdisc = smoothstep(.99995, .999965, md);
          c.addAssign(vec3(.92, .95, 1).mul(mdisc).mul(night).mul(.35).mul(mx_noise_float(d.mul(420)).mul(.3).add(.8)).mul(cov.oneMinus()));
          c.addAssign(vec3(.6, .7, .9).mul(pow(max(md, 0), 1200)).mul(night).mul(.0025));
        } else {
          // staden runt omkring kastar tillbaka varmt ljus lågt ner, och skuggor blir mindre blå
          c.assign(envSky(c, d.y, this.ground as N));
          c.assign(mix(c, vec3(this.ground as N), smoothstep(.0, -.06, d.y)));
        }
        return clean(vec4(c, 1)).rgb;
      })();
      const s = new Mesh(new SphereGeometry(1, 48, 32), m); s.frustumCulled = false; s.renderOrder = -1000; return s;
    };
    this.dome = mk(false); this.dome.scale.setScalar(90000); this.dome.name = 'himmel'; scene.add(this.dome, this.sun, this.sun.target);
    const e = mk(true); e.scale.setScalar(50); this.envScene.add(e);
    scene.fogNode = fog(fogColor(), fogFactor()) as never;
    this.sun.castShadow = true;
  }

  /** Uppdaterar solen från datum + klocktid. force = räkna om allt direkt. */
  update(hour: number, camera: Vector3, cloud: number, dust: number, force = false): void {
    const s = sunPosition(this.date.y, this.date.m, this.date.d, hour); this.elevation = s.elevation; this.azimuth = s.azimuth;
    const v = sunVector(s.elevation, s.azimuth); (G.sunDir.value as Vector3).set(...v); G.sunAz.value.set(Math.sin(s.azimuth), -Math.cos(s.azimuth)); /* klockan hoppade (man har sovit eller rest): molnen ska ha rätt ljus direkt */ const hopp = Math.abs(hour - (G.hour.value as number)); if (hopp > .4 && hopp < 23.6) this.jump = this.jump || !this.first; G.hour.value = hour;
    this.moonDir.set(-v[0] * .8 + .2, Math.max(.25, -v[1] * .8 + .15), -v[2] * .8 - .3).normalize();
    this.dome.position.copy(camera);
    this.air.mie = DRY.mie * (1 + dust * 7); G.cloud.value = cloud; G.dust.value = dust;
    const night = Math.min(1, Math.max(0, (0.055 - s.elevation) / 0.11)); G.night.value = night;
    const L = this.last; const thr = Math.abs(s.elevation) < .2 ? .004 : .012;
    if (force || Math.abs(L.el - s.elevation) > thr || Math.abs(L.az - s.azimuth) > .05 || Math.abs(L.cloud - cloud) > .05 || Math.abs(L.dust - dust) > .04) {
      this.last = { el: s.elevation, az: s.azimuth, cloud, dust }; this.rebuild(cloud, dust, night);
    }
    // sol eller måne som huvudljus
    const day = s.elevation > -.012; const dir = day ? G.sunDir.value as Vector3 : this.moonDir;
    this.sun.userData.dir = dir; this.clouds.update(G.time.value as number);
  }
  /** Sätts när ljuset hoppade. Motorn räknar då om speglingen i ett svep. */ jump = false;
  private rebuild(cloud: number, dust: number, night: number): void {
    skyLut(this.elevation, this.air, lutData); 
    const over = Math.min(1, Math.max(0, cloud - .55) / .4), dim = 1 - over * .8;
    if (over > 0) for (let i = 0; i < lutData.length; i += 4) { const l = (lutData[i]! + lutData[i + 1]! + lutData[i + 2]!) / 3 * (1 - over * .45); for (let c = 0; c < 3; c++) lutData[i + c] = lutData[i + c]! * (1 - over) + l * over * [.97, 1, 1.05][c]!; }
    // sandstorm: himlen blir en jämn, brungul vägg som är ljusast mot solen
    const st = Math.max(0, (dust - .2) / .8), storm = st * st * (3 - 2 * st) * .94; if (storm > 0) { let m = 0, n = 0; for (let i = 0; i < lutData.length; i += 4) { m += lutData[i]! * .3 + lutData[i + 1]! * .5 + lutData[i + 2]! * .2; n++; } m /= n; for (let i = 0; i < lutData.length; i += 4) { const l = Math.min(m * 3.2, (lutData[i]! * .3 + lutData[i + 1]! * .5 + lutData[i + 2]! * .2)) * .35 + m * .72; for (let c = 0; c < 3; c++) lutData[i + c] = lutData[i + c]! * (1 - storm) + l * storm * [1.32, .93, .56][c]!; } }
    // natthimmel: svag blå grundnivå
    for (let i = 0; i < lutData.length; i += 4) { lutData[i]! += .00010 * night; lutData[i + 1]! += .00016 * night; lutData[i + 2]! += .00030 * night; }
    lutTex.needsUpdate = true;
    const low = 1 - .62 * Math.exp(-Math.max(0, this.elevation) / .07); /* dis och damm närmast marken */ const sl = sunLight(this.elevation, this.air).map(c => c * dim * low * (1 - over * .9)).map((c, i) => c * (1 - storm * [.72, .80, .88][i]!)) as [number, number, number];
    (G.sunCol.value as Color).setRGB(...sl);
    const m = Math.max(...sl);
    if (this.elevation > -.012 && m > 1e-4) { this.sun.color.setRGB(sl[0] / m, sl[1] / m, sl[2] / m); this.sun.intensity = m; }
    else { this.sun.color.setRGB(.62, .74, 1); this.sun.intensity = .00035 * (1 - cloud); }
    /* storstädernas himmel är mycket ljusare om natten än öknens */ const g = (CITY.dry > .9 ? .0010 : .0019) * night * (1 + cloud * .35 + dust * 2); (G.glow.value as Color).setRGB(g * 1.0, g * .62, g * .46);
    // irradians från himlen -> markreflex och exponering
    let E = [0, 0, 0];
    for (let a = 0; a < 8; a++) for (let e = 0; e < 5; e++) { const el = (e + .5) / 5 * Math.PI / 2, c = sampleLut(lutData, (a + .5) / 8 * Math.PI, el); for (let k = 0; k < 3; k++) E[k]! += c[k]! * Math.sin(el) * Math.cos(el) * (Math.PI / 10) * (2 * Math.PI / 8); }
    const sy = Math.max(0, Math.sin(this.elevation)); /* öknens sand, Los Angeles ljusa betong och torra gräs, New Yorks asfalt */ const alb = CITY.id === 'vegas' ? [.30, .235, .18] : CITY.id === 'la' ? [.235, .21, .175] : [.185, .175, .16];
    (this.ground.value as Color).setRGB(...([0, 1, 2].map(k => alb[k]! * (sl[k]! * sy * .8 + E[k]!) / Math.PI + (G.glow.value as Color).toArray()[k]! * 3) as [number, number, number]));
    { const w = [0, 0, 0]; for (const a of [.3, 1.2, 2.2, 2.9]) for (const e of [.08, .35, .7]) { const c = sampleLut(lutData, a, e); for (let k = 0; k < 3; k++) w[k]! += c[k]! / 12; } const gr = (this.ground.value as Color).toArray(), gl = (G.glow.value as Color).toArray(); (G.winLum.value as Color).setRGB(...([0, 1, 2].map(k => w[k]! * .62 + gr[k]! * .38 + gl[k]! * 2) as [number, number, number])); }
    (G.groundRad.value as Color).copy(this.ground.value as Color);
    const lux = .2126 * (sl[0] * sy + E[0]!) + .7152 * (sl[1] * sy + E[1]!) + .0722 * (sl[2] * sy + E[2]!); this.skyLux = lux;
    // automatisk exponering: väger mellan ett gråkort på marken och himlen vid horisonten, natten hålls medvetet mörkare
    const hz = [0.3, 1.2, 2.4].reduce((q, a) => q + sampleLut(lutData, a, .12)[1] / 3, 0);
    const wall = (.2126 * sl[0] + .7152 * sl[1] + .0722 * sl[2]) * Math.cos(this.elevation) * .55; /* solbelysta fasader när solen står lågt */ const card = .18 * (Math.max(lux, lux * .45 + wall) + .011 + .010 * night) / Math.PI, key = Math.sqrt(card * Math.max(hz * .3, card * .45));
    const was = this.exposure; this.exposure = (.128 - .013 * night) / Math.max(key, .00140) * (1 - .5 * night); G.lamp.value = Math.min(.12, 1 / (this.exposure * 1.75));
    /* Ett stort hopp i ljus (man har sovit): gamla moln och speglingar skulle blända. */ /* står kvar tills motorn har gjort om speglingarna */ this.jump = this.jump || !this.first && Math.max(was / this.exposure, this.exposure / was) > 2.5; this.clouds.rebuild(cloud, this.first || this.jump); this.first = false;
    this.rt = atOnce(() => this.pmrem.fromScene(this.envScene, 0, .1, 100, { renderTarget: (this.rt ?? null) as never }) as RenderTarget); /* samma bild återanvänds: en ny skulle tvinga fram nya kopplingar för varje föremål i staden */ this.scene.environment = this.rt.texture;
  }
}
