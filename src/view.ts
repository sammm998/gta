/** Kontrollvy för tester: /view.html?x=&z=&y=&yaw=&pitch=&h=&q=&gl&cloud=&rain= . yaw i grader medurs från norr. */
import { Engine } from './engine'; import { extra } from './viewextra'; import type { QName } from './core/settings'; import { xz2ll } from './core/geo';
const P = new URLSearchParams(location.search), n = (k: string, d: number) => P.has(k) ? +P.get(k)! : d; const e = new Engine(document.getElementById('c') as HTMLCanvasElement);
await e.init((P.get('q') as QName) ?? 'high', P.has('gl'), () => {}); e.hour = n('h', 17.6); Object.assign(e.weather, { cloud: n('cloud', .22), rain: n('rain', 0), wet: n('wet', n('rain', 0)), dust: n('dust', .05) }); if (P.has('mid')) e.q.mid = n('mid', 2600); if (P.has('near')) e.q.near = n('near', 650);
const x = n('x', 0), z = n('z', 60); let n0 = 0; const st = { n: 0, ready: false, info: {} as object };
(window as never as { lab: object; eng: Engine }).lab = st; (window as never as { eng: Engine }).eng = e;
await extra(e);
const place = () => { e.camera.fov = n('fov', 58); e.camera.position.set(x, e.world.height(x, z) + n('y', 1.75), z); const a = n('yaw', 0) * Math.PI / 180, p = n('pitch', 0) * Math.PI / 180; e.camera.lookAt(x + Math.sin(a) * Math.cos(p), e.camera.position.y + Math.sin(p), z - Math.cos(a) * Math.cos(p)); e.camera.updateProjectionMatrix(); e.camera.updateMatrixWorld(); };
place(); const t0 = performance.now(); while (true) { e.world.update(e.camera.position, 8); if (!e.world.loading && n0++ > 3) break; await new Promise(r => setTimeout(r, 15)); if (performance.now() - t0 > 60000) break; }
for (let i = 0; i < 45; i++) e.world.terrain.update(e.camera.position, true); place(); await new Promise(r => setTimeout(r, 700)); console.log('världen klar', Math.round(performance.now() - t0), 'ms', e.world.chunks.size, 'block', xz2ll(x, z).map(v => v.toFixed(5)).join(','));
e.r.setAnimationLoop(() => { place(); (window as never as { onView?: (e: Engine) => void }).onView?.(e); e.r.info.autoReset = false; e.r.info.reset(); e.render(1 / 60); st.n++; const i = e.r.info.render; st.info = { anrop: i.drawCalls, trianglar: i.triangles, expo: e.expo }; });
