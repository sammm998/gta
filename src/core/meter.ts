/** Mätare: visar var tiden går (F3) och skickar en liten anonym rapport till spelets egen server, så att fel och hack på riktiga datorer går att hitta.
 *  Rapporten innehåller bara siffror om dator och fart: inga namn, inga konton, ingen identitet. Går att stänga av i menyn. */
export interface Hitch { t: number; ms: number; at: string }
export interface Facts { level: string; sharp: number; light: number; w: number; h: number; calls: number; tris: number; x: number; z: number; where: string; heap: number }
const q = (a: number[], p: number): number => a.length ? a[Math.min(a.length - 1, Math.floor(a.length * p))]! : 0, r1 = (v: number): number => Math.round(v * 10) / 10;
export class Meter {
  /** Senaste värden, millisekunder */ gpu = 0; sim = 0; draw = 0; fps = 0; worst = 0; readonly hitches: Hitch[] = []; readonly errors = new Map<string, number>(); private d: number[] = []; private all: number[] = []; private sims: number[] = []; private draws: number[] = []; private gpus: number[] = []; private parts = new Map<string, number>(); private t0 = 0; private tick = 0; private sent = 0; private count = 0; card = { api: '', vendor: '', arch: '' };
  constructor() { const add = (m: string): void => { const k = m.replace(/https?:\/\/[^/\s]+/g, '').slice(0, 180); if (this.errors.size < 12 || this.errors.has(k)) this.errors.set(k, (this.errors.get(k) ?? 0) + 1); }; if (typeof addEventListener === 'function') { addEventListener('error', e => add(`${e.message} @${e.filename?.split('/').pop() ?? ''}:${e.lineno}:${e.colno}`)); addEventListener('unhandledrejection', e => add('löfte: ' + String((e.reason as Error)?.message ?? e.reason))); } this.fail = add; }
  /** Något gick fel (även sådant vi själva fångar). */ fail: (m: string) => void;
  /** Mäter en del av spelet. */
  part<T>(name: string, f: () => T): T { const a = performance.now(); try { return f(); } finally { this.parts.set(name, (this.parts.get(name) ?? 0) + performance.now() - a); } }
  /** En bildruta klar. gap = tid sedan förra (ms), total = vår egen tid (ms). */
  frame(gap: number, total: number): void {
    const now = performance.now(); this.draw = this.parts.get('ritning') ?? 0; this.sim = total - this.draw; if (gap < 1500) { this.d.push(gap); this.all.push(gap); this.sims.push(this.sim); this.draws.push(this.draw); this.gpus.push(this.gpu); if (gap > 70) { let at = 'grafikkort/webbläsare', m = gap * .35; for (const [k, v] of this.parts) if (v > m) { m = v; at = k; } this.hitches.push({ t: Math.round(now / 1000), ms: Math.round(gap), at }); if (this.hitches.length > 40) this.hitches.shift(); this.count++; } } this.parts.clear();
    if (now - this.t0 > 500) { this.d.sort((a, b) => a - b); this.fps = 1000 / (q(this.d, .5) || 1000); this.worst = this.d.at(-1) ?? 0; this.d = []; this.t0 = now; }
  }
  text(f: Facts): string { const h = this.hitches.at(-1); return `${Math.round(this.fps)} fps · longest frame ${Math.round(this.worst)} ms\ngame ${r1(this.sim)} ms · drawing ${r1(this.draw)} ms · graphics card ${r1(this.gpu)} ms\n${f.calls} draw calls · ${(f.tris / 1e6).toFixed(2)} M triangles · ${f.w}×${f.h}\n${f.level} · detail ${Math.round(f.sharp * 100)} % · load ${f.light} · ${this.card.api} ${this.card.vendor} ${this.card.arch}\n${h ? `last hitch ${h.ms} ms: ${h.at}` : 'no hitches'}${this.errors.size ? ` · ${this.errors.size} errors` : ''}`; }
  /** Rapport ungefär var 40:e sekund (den första efter 20). */
  report(f: Facts, on: boolean): void {
    const now = performance.now(); if (!this.tick) this.tick = now + 2e4; if (now < this.tick || this.all.length < 120) return; this.tick = now + 4e4; const s = (a: number[]): number[] => a.sort((x, y) => x - y), a = s(this.all), H = [...this.hitches].sort((x, y) => y.ms - x.ms).slice(0, 6).map(h => `${h.ms}:${h.at}`);
    const body = JSON.stringify({ n: ++this.sent, ...this.card, cores: navigator.hardwareConcurrency || 0, dpr: r1(devicePixelRatio), level: f.level, sharp: f.sharp, light: f.light, res: `${f.w}x${f.h}`, fps: r1(1000 / (q(a, .5) || 1000)), p95: r1(q(a, .95)), p99: r1(q(a, .99)), max: Math.round(a.at(-1) ?? 0), hitches: this.count, hit: H, sim: r1(q(s(this.sims), .5)), draw: r1(q(s(this.draws), .5)), gpu: r1(q(s(this.gpus), .5)), calls: f.calls, tris: r1(f.tris / 1e6), heap: f.heap, pos: `${Math.round(f.x / 250) * 250},${Math.round(f.z / 250) * 250}`, where: f.where, err: [...this.errors].map(([k, v]) => `${v}× ${k}`).slice(0, 6) });
    this.all = []; this.sims = []; this.draws = []; this.gpus = []; this.count = 0; this.hitches.length = 0; if (on) void fetch('/perf', { method: 'POST', body, keepalive: true }).catch(() => { /* ingen server: strunt samma */ });
  }
}
