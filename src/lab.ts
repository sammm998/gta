// Litet labb för att prova grafikkedjan isolerat: /lab.html
import { BoxGeometry, Mesh, MeshStandardNodeMaterial, PerspectiveCamera, PlaneGeometry, RenderTarget, Scene, SphereGeometry, Vector3 } from 'three/webgpu';
import { createPost, createRenderer } from './gfx/renderer'; import { QUALITY, type QName } from './core/settings'; import { Sky } from './world/sky';
const P = new URLSearchParams(location.search);
const canvas = document.getElementById('c') as HTMLCanvasElement;
const r = await createRenderer(canvas, P.has('gl')); r.setSize(innerWidth, innerHeight, false);
const scene = new Scene(), cam = new PerspectiveCamera(60, innerWidth / innerHeight, .1, 120000); cam.position.set(0, 1.8, 8); cam.lookAt(0, 1.5, 0);
const g = new Mesh(new PlaneGeometry(4000, 4000).rotateX(-Math.PI / 2), new MeshStandardNodeMaterial({ color: 0x777066, roughness: .35 })); g.receiveShadow = true; scene.add(g);
for (let i = 0; i < 12; i++) { const m = new Mesh(i % 2 ? new BoxGeometry(1, 2, 1) : new SphereGeometry(.8, 32, 24), new MeshStandardNodeMaterial({ color: [0xaa3322, 0xdddddd, 0x225588][i % 3], roughness: (i % 4) / 4 + .1, metalness: i % 3 === 1 ? 1 : 0 })); m.position.set((i % 6 - 2.5) * 2, i % 2 ? 1 : .8, -Math.floor(i / 6) * 4); m.castShadow = m.receiveShadow = true; scene.add(m); }
const q = { ...QUALITY[(P.get('q') as QName) ?? 'high'] }; if (P.has('nob')) q.bloom = false; if (P.has('noh')) q.haze = false; if (P.has('not')) q.taa = false; const sky = new Sky(r, scene); const post = createPost(r, scene, cam, q);
sky.sun.shadow.mapSize.set(2048, 2048); Object.assign(sky.sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20, near: 1, far: 400 }); sky.sun.shadow.bias = -.0005; sky.sun.shadow.normalBias = .02;
let n = 0; const hour = +(P.get('h') ?? 18);
(window as never as { lab: object }).lab = { get n() { return n; }, r, sky, post, RT: RenderTarget, scene, cam };
r.setAnimationLoop(() => { sky.update(hour, cam.position, .3, .1); const d = sky.sun.userData.dir as Vector3; sky.sun.position.copy(d).multiplyScalar(200); post.exposure.value = sky.exposure; post.pipeline.render(); n++; if (n % 3 === 0 && P.has('grab')) document.title = canvas.toDataURL('image/png').length + ''; });
import { vec4 as V4, screenUV as SU } from 'three/tsl';
const dev = (r.backend as never as { device?: GPUDevice }).device;
if (dev) { dev.addEventListener('uncapturederror', e => console.log('GPUERR', (e as GPUUncapturedErrorEvent).error.message.slice(0, 1500))); void dev.lost.then(i => console.log('LOST', i.reason, i.message)); }
if (P.has('raw')) { post.pipeline.outputNode = V4(post.scenePass.getTextureNode('output').rgb.mul(+P.get('raw')!), 1) as never; post.pipeline.needsUpdate = true; }
if (P.has('uv')) { post.pipeline.outputNode = V4(SU.x, SU.y, 0, 1) as never; post.pipeline.needsUpdate = true; }
setTimeout(() => console.log('exposure', sky.exposure, 'lux', sky.skyLux, 'el', sky.elevation, sky.sun.intensity, r.backend.constructor.name), 800);
