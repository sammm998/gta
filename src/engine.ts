/** Motorn: renderare, himmel, skuggor, efterbehandling och strömmad värld. Delas av spelet och testverktygen. */
import { type Mesh, type Object3D, PerspectiveCamera, Quaternion, Scene, Vector2, Vector3, type WebGPURenderer } from 'three/webgpu';
import { shadowFilter } from './gfx/shadowfilter'; import { CSMShadowNode } from 'three/addons/csm/CSMShadowNode.js';
import { QUALITY, type QName, type Quality } from './core/settings'; import { createPost, createRenderer, type Post } from './gfx/renderer'; import { initRoom } from './gfx/roommat'; import { loadLibrary } from './gfx/textures'; import { G } from './gfx/globals'; import { Probe, setupProbe } from './gfx/probe'; import { Sky } from './world/sky'; import { World } from './world/world'; import { CityLights } from './world/citylights';
export interface Weather { cloud: number; rain: number; dust: number; wet: number }
export class Engine {
  readonly scene = new Scene(); readonly camera: PerspectiveCamera; q!: Quality; r!: WebGPURenderer; sky!: Sky; post!: Post; world!: World; csm?: CSMShadowNode; probe?: Probe; /** Punkt som speglingen utgår från. */ readonly focus = new Vector3(0, -1e4, 0); hour = 17.6; weather: Weather = { cloud: .22, rain: 0, dust: .05, wet: 0 }; /** Gatlyktor på mils avstånd. */ readonly lights = new CityLights(); frames = 0; expo = 0; expoBias = 1; warmth = 0; indoor = 0;
  constructor(readonly canvas: HTMLCanvasElement) { this.camera = new PerspectiveCamera(58, innerWidth / innerHeight, .12, 120000); }
  async init(q: QName, gl: boolean, progress: (f: number, t: string) => void): Promise<void> {
    this.q = { ...QUALITY[q] }; setupProbe(this.q.probe); progress(.02, 'Starting graphics'); this.r = await createRenderer(this.canvas, gl); initRoom(this.r); this.resize();
    await loadLibrary(this.r, f => progress(.05 + f * .35, 'Loading materials'), q === 'low' ? 1 : 0);
    this.sky = new Sky(this.r, this.scene); this.world = new World(this.scene, this.q); progress(.42, 'Loading terrain'); await this.world.init(); this.scene.add(this.lights.group);
    if (this.q.probe) this.probe = new Probe(this.r, this.sky, this.world);
    const s = this.sky.sun; s.shadow.mapSize.set(this.q.shadowMap, this.q.shadowMap); s.shadow.camera.near = 1; s.shadow.camera.far = 1600; s.shadow.bias = -.00003; s.shadow.normalBias = .06; s.shadow.radius = 2; s.shadow.filterNode = shadowFilter(q === 'low' ? 4 : q === 'medium' ? 5 : 8);
    this.csm = new CSMShadowNode(s, { cascades: this.q.cascades, maxFar: this.q.shadowFar, mode: 'practical', lightMargin: 260 }); this.csm.fade = true; (s.shadow as unknown as { shadowNode: unknown }).shadowNode = this.csm;
    this.post = createPost(this.r, this.scene, this.camera, this.q); addEventListener('resize', () => this.resize());
  }
  /** Upplösning i förhållande till grafiknivåns (sänks av automatiken). */ sharp = 1; /** 0 = allt, 1–2 = lättare. */ light = 0;
  setSharp(k: number): void { if (k === this.sharp) return; this.sharp = k; this.resize(); }
  resize(): void { const w = innerWidth, h = innerHeight; this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.r.setPixelRatio(Math.min(devicePixelRatio, 1.5, 1400 / Math.min(w, h) + .2) * this.q.scale * this.sharp); this.r.setSize(w, h, false); this.csm?.updateFrustums(); }
  /** Rutor som skickats till grafikkortet men inte är klara. Är kön full hoppar spelet över en ruta, annars växer minnet. */
  pending = 0; get full(): boolean { return this.pending > 3; }
  private queued(): void { const q = (this.r.backend as never as { device?: { queue: { onSubmittedWorkDone(): Promise<unknown> } } }).device?.queue; if (!q) return; this.pending++; const f = () => { this.pending--; }; q.onSubmittedWorkDone().then(f, f); }
  /** Skuggans marginal följer skuggbildens upplösning. För stor marginal ger ljusläckor där tak möter vägg och figurer som svävar. */
  private margins(): void { for (const l of this.csm!.lights as unknown as { shadow: { bias: number; normalBias: number; mapSize: Vector2; camera: { left: number; right: number; near: number; far: number } } }[]) { const s = l.shadow, k = s.camera, t = (k.right - k.left) / s.mapSize.x; s.normalBias = .01 + t * .85; s.bias = -(.012 + t * .3) / (k.far - k.near); } }
  /** Ritar en av varje sorts föremål bakom laddningsbilden, så att grafikkortets program är byggda innan spelet börjar. Annars hackar det första gången något nytt syns. */
  async warm(progress: (f: number) => void): Promise<void> {
    const all: { o: Object3D; v: boolean; c: boolean }[] = [], seen = new Set<string>(), one: Mesh[] = []; this.scene.traverse(o => { all.push({ o, v: o.visible, c: o.frustumCulled }); const m = o as Mesh; if (!m.isMesh || Array.isArray(m.material)) return; const g = m.geometry, k = [m.material.uuid, m.castShadow, (m as unknown as { isInstancedMesh?: boolean }).isInstancedMesh ? 1 : 0, ...Object.entries(g.attributes).map(([n, a]) => n + a.itemSize + (a as { array?: object }).array?.constructor.name)].join(); if (seen.has(k)) return; seen.add(k); one.push(m); });
    const N = 10; for (let i = 0; i < one.length; i += N) {
      const now = new Set<Object3D>(), up = new Set<Object3D>(); for (const m of one.slice(i, i + N)) { now.add(m); for (let p = m.parent; p; p = p.parent) up.add(p); } for (const { o } of all) { const m = (o as Mesh).isMesh || (o as { isSprite?: boolean }).isSprite || (o as { isLine?: boolean }).isLine; if (now.has(o)) { o.visible = true; o.frustumCulled = false; } else if (up.has(o)) o.visible = true; else if (m) o.visible = false; }
      for (const l of this.csm?.lights ?? []) (l as unknown as { shadow: { needsUpdate: boolean } }).shadow.needsUpdate = true; this.post.pipeline.render(); progress(Math.min(1, (i + N) / one.length)); await new Promise(r => setTimeout(r)); }
    for (const { o, v, c } of all) { o.visible = v; o.frustumCulled = c; } await (this.r.backend as never as { device?: { queue: { onSubmittedWorkDone(): Promise<unknown> } } }).device?.queue.onSubmittedWorkDone(); this.seen = []; this.warmed = one.length;
  }
  warmed = 0;
  /** Bortre skuggbilder ritas inte om varje ruta. Vrids eller flyttas kameran mycket ritas de direkt. */
  private seen: { q: Quaternion; p: Vector3; n: number }[] = [];
  private shadows(): void { const L = this.csm!.lights as unknown as { shadow: { autoUpdate: boolean; needsUpdate: boolean; camera: { right: number } } }[], c = this.camera; L.forEach((l, i) => { const s = l.shadow, o = this.seen[i] ??= { q: new Quaternion(0, 0, 0, 0), p: new Vector3(), n: 99 }; s.autoUpdate = false; o.n++; const every = i === 0 ? 1 + (this.light > 1 ? 1 : 0) : i === 1 ? 2 + this.light : 4 + this.light * 2; if (o.n >= every && (this.frames + i) % 2 === 0 || o.n >= every + 1 || o.n >= 1 && (1 - Math.abs(o.q.dot(c.quaternion)) > .0006 * (i ? 1 : .3) || o.p.distanceToSquared(c.position) > (s.camera.right * .03) ** 2)) { s.needsUpdate = true; o.q.copy(c.quaternion); o.p.copy(c.position); o.n = 0; } }); }
  render(dt: number): void {
    const w = this.weather, c = this.camera.position; G.time.value += dt; this.lights.update(); (G.leaf.value as Vector2).set((this.frames % 8) * 5.588, this.q.taa ? 1 : 0); G.rain.value = w.rain; G.wet.value = w.wet; this.sky.update(this.hour, c, w.cloud, w.dust, this.frames === 0);
    const d = this.sky.sun.userData.dir as Vector3; this.sky.sun.target.position.copy(c); this.sky.sun.position.copy(c).addScaledVector(d, 600); this.sky.sun.target.updateMatrixWorld();
    const e = this.sky.exposure * this.expoBias; if (this.sky.jump) { this.expo = 0; if (!this.probe) this.sky.jump = false; } this.expo = this.expo ? this.expo + (e - this.expo) * Math.min(1, dt * 1.6) : e; if (this.frames < 3) this.expo = e; this.post.exposure.value = this.expo; this.post.contrast.value = 1.16 - .05 * Math.max(0, Math.min(1, this.sky.elevation * 6 + .6)); G.inl.value = 1 / (this.expo * 1.75); this.margins(); this.shadows();
    this.post.haze.value = Math.max(0, Math.min(1, (this.sky.elevation - .35) * 1.6)) * (1 - w.rain) * (1 - this.indoor); this.post.warmth.value = this.warmth; if (this.probe && this.sky.jump && this.frames > 12) { this.sky.jump = false; this.probe.all(this.focus.y < -9e3 ? c : this.focus); } else if (this.probe && (this.frames < 12 || this.frames % (this.q.name === 'medium' ? 2 + this.light : 1 + this.light) === 0)) this.probe.update(this.focus.y < -9e3 ? c : this.focus); this.post.pipeline.render(); this.frames++; this.queued();
  }
}
