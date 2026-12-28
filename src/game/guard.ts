/** Vakt mot svart skärm. Tre skydd:
 *  1. Slutar grafikkortet svara sparas spelet, sidan startas om och man fortsätter där man var.
 *  2. Blir bilden svart fast den inte ska vara det rättas det som brukar vara fel, och hjälper inte det startas grafiken om.
 *  3. Tal som blivit ogiltiga (NaN) rättas innan de hinner sprida sig till bilden. Allt skrivs i fartrapporten. */
import type { Game } from './game'; import type { QName } from '../core/settings'; import { keepLevel, lower } from '../core/auto'; import { saveOptions } from '../ui/menu'; import { AIRCRAFT } from './craft'; import { HEAL } from '../gfx/heal';
const KEY = 'neonmirage.igen', OK = Number.isFinite;
/** Sparas i fliken mellan omstarterna. n = antal omstarter i rad, gl = sista utvägen: äldre grafikläge. */
export interface Again { t: number; n: number; play: boolean; net: boolean; gl: boolean; yaw: number; why: string }
export const again = (): Again | null => { try { const a = JSON.parse(sessionStorage.getItem(KEY) ?? 'null') as Again | null; return a && Date.now() - a.t < 6e5 ? a : null; } catch { return null; } };
export class Guard {
  private good = { x: 0, z: 0, yaw: 0 }; private n = 0; private dark = 0; private light = 0; private next = 0; private busy = false; private since = 0; private healed = 0; private cv: HTMLCanvasElement | null = null; private told = new Set<string>(); private hurry = 0; down = false;
  constructor(readonly g: Game) {
    const r = g.eng.r as unknown as { onDeviceLost: (i: { message?: string; reason?: string | null }) => void; onError: (i: { type?: string; message?: string }) => void }, lost = r.onDeviceLost.bind(r), err = r.onError.bind(r);
    r.onDeviceLost = i => { lost(i); this.restart(`graphics lost: ${i.reason ?? ''} ${i.message ?? ''}`); }; r.onError = i => { err(i); const m = String(i.message ?? '').replace(/\s+/g, ' '); this.tell(`gpu ${i.type ?? ''}: ${m}`); /* Bilden som skickades går inte att visa: titta efter svart direkt i stället för var fjärde sekund. */ if (/Invalid (CommandBuffer|RenderPipeline)/.test(m)) { this.hurry = performance.now() + 4000; this.next = Math.min(this.next, performance.now() + 250); } };
    HEAL.tell = m => { console.error('graphics:', m); this.tell(m); if (HEAL.row > 40) this.restart('no picture'); };
  }
  /** Skriver felet i rapporten och skickar den direkt, en gång per sort. */
  tell(m: string): void { this.g.speed.fail(m); const k = m.slice(0, 60); if (this.told.has(k) || this.told.size > 8) return; this.told.add(k); if (this.g.o.stats) this.g.speed.send(this.g.facts(), m); }
  /** Sparar och börjar om med samma plats, tid och bil i minnet. */
  restart(why: string): void {
    if (this.down) return; this.down = true; const g = this.g, a = again(), n = (a?.n ?? 0) + 1; this.tell(why); let play = false; if (g.state !== 'start') try { play = g.save(0); } catch (e) { g.speed.fail('save: ' + String(e)); }
    /* Andra gången i rad: grafiken var för tung. Fjärde gången: äldre men säkrare grafikläge. */ if (n >= 2) { const q = lower(g.level as QName); if (q) keepLevel(q); if (g.o.q !== 'auto') { g.o.q = 'auto'; saveOptions(g.o); } }
    try { sessionStorage.setItem(KEY, JSON.stringify({ t: Date.now(), n, play, net: !!g.online?.on, gl: n >= 4 || !!a?.gl, yaw: g.player.yaw, why: why.slice(0, 80) } satisfies Again)); } catch { /* privat läge */ }
    g.hud.wait('Restarting the graphics. You will continue where you were.'); setTimeout(() => location.reload(), 900);
  }
  /** Efter omstarten: fortsätt direkt. */
  async resume(): Promise<void> { const a = again(), g = this.g; if (!a || !a.play || Date.now() - a.t > 12e4) return; try { await g.load(0); g.player.yaw = g.cam.yaw = a.yaw; g.cam.snap(); g.hud.news(a.n > 1 ? 'The graphics restarted on a lighter setting.' : 'The graphics restarted. Click to continue.', 7); } catch (e) { g.speed.fail('resume: ' + String(e)); g.hud.black.classList.remove('pa'); } }
  /** Varje ruta, före ritningen. */
  check(): void {
    const g = this.g, e = g.eng, p = g.player, c = e.camera, bad: string[] = [];
    if (!OK(e.hour)) { bad.push('hour'); e.hour = OK(g.o.hour) ? g.o.hour : 18; } if (!OK(e.expo) || e.expo < 0 || e.expo > 1e4) { bad.push('expo'); e.expo = 0; } if (!OK(e.expoBias) || e.expoBias <= 0) { bad.push('bias'); e.expoBias = 1; } if (!OK(e.warmth)) e.warmth = 0; if (!OK(e.indoor)) e.indoor = 0; for (const k of ['cloud', 'rain', 'dust', 'wet'] as const) if (!OK(e.weather[k])) { bad.push(k); e.weather[k] = 0; }
    const car = p.mode === 'car' ? p.car : null, q = c.position, r = c.quaternion, okP = OK(p.pos.x + p.pos.y + p.pos.z + p.yaw), okC = !car || OK(car.veh.pos.x + car.veh.pos.y + car.veh.pos.z);
    if (okP && okC) { if (++this.n % 30 === 0 && !g.inside.inside && p.mode === 'foot') this.good = { x: p.pos.x, z: p.pos.z, yaw: p.yaw }; } else { bad.push(okC ? 'player' : 'car ' + (car?.meta.kind ?? '')); this.rescue(); }
    if (!OK(q.x + q.y + q.z + r.x + r.y + r.z + r.w) || Math.abs(q.x) + Math.abs(q.z) > 2e5) { bad.push('camera'); g.cam.reset(); if (!OK(q.x + q.y + q.z)) q.set(p.pos.x, p.pos.y + 2, p.pos.z + 4); if (!OK(r.x + r.y + r.z + r.w)) c.lookAt(p.pos.x, p.pos.y + 1.4, p.pos.z); c.updateMatrixWorld(); }
    if (bad.length) this.tell(`NaN ${bad.join(' ')} in ${p.mode}${car ? ' ' + car.meta.kind : ''}${car && AIRCRAFT(car) ? ' air' : ''}`);
  }
  private rescue(): void { const g = this.g, p = g.player, G = this.good, c = p.car; if (c) { p.out(); if (c.body) c.sleep(g.ph); if (!OK(c.veh.pos.x)) { c.set(G.x + 3, g.eng.world.height(G.x + 3, G.z) + .6, G.z, G.yaw); } } p.vel.set(0, 0, 0); p.speed = 0; p.mode = 'foot'; p.teleport(G.x, G.z, G.yaw); g.cam.reset(); }
  /** Efter ritningen: är bilden svart? Prövas var fjärde sekund, bara när inget annat ska täcka skärmen. */
  look(): void {
    const g = this.g, t = performance.now(), B = g.hud.black.classList.contains('pa'); if (g.state === 'start' || document.hidden || this.down) { this.since = 0; return; }
    if (B) { if (!this.since) this.since = t; const s = (t - this.since) / 1000; if (g.state === 'play' && (s > 40 && !g.eng.world.loading || s > 100)) { this.since = 0; this.tell(`dark cover stuck ${Math.round(s)} s, ${g.player.mode}, loading ${g.eng.world.loading}`); g.hud.black.classList.remove('pa'); g.cutscene = false; if (g.police.busy) g.police.reset(); if (g.player.mode === 'busy') g.player.mode = 'foot'; if (g.player.health < .2) g.player.health = .6; } this.next = t + 3000; return; } this.since = 0;
    if (this.busy || t < this.next) return; this.next = t + (t < this.hurry ? 250 : this.dark ? 700 : 4000); this.busy = true; const src = g.eng.canvas; createImageBitmap(src, { resizeWidth: 16, resizeHeight: 9, resizeQuality: 'low' }).then(b => { const k = this.cv ??= Object.assign(document.createElement('canvas'), { width: 16, height: 9 }), x = k.getContext('2d', { willReadFrequently: true })!; x.globalCompositeOperation = 'copy'; x.drawImage(b, 0, 0); b.close(); const d = x.getImageData(0, 0, 16, 9).data; let m = 0; for (let i = 0; i < d.length; i++) if (i % 4 !== 3) m = Math.max(m, d[i]!); this.seen(m); }).catch(() => { this.next = t + 6e4; }).finally(() => { this.busy = false; });
  }
  /** m = ljusaste värdet i bilden, 0–255. Provet räknas bara om det har fungerat tidigare på den här datorn. */
  private seen(m: number): void {
    if (m > 2) { this.light++; if (this.healed) this.tell(`picture came back after repair ${this.healed}`); this.dark = this.healed = 0; return; } if (this.light < 3 || this.g.hud.black.classList.contains('pa')) return; const quick = performance.now() < this.hurry; if (++this.dark < 3) return; this.dark = 0; const g = this.g, e = g.eng, q = e.camera.position;
    this.tell(`black picture ${this.healed}: expo ${e.expo.toPrecision(3)} bias ${e.expoBias.toFixed(2)} hour ${e.hour.toFixed(2)} cam ${q.toArray().map(v => v.toFixed(0)).join(',')} calls ${e.r.info.render.drawCalls} pend ${e.pending}`); this.told.clear(); if (++this.healed > 1 || quick) { this.restart('black picture'); return; } e.repair();
  }
}
