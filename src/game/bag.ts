/** Väskan och prylarna: äta, ta på sig saker, kikare, kamera och ficklampa. */
import type { Game } from './game'; import type { Choice } from '../ui/panel'; import { CATN, good } from './goods'; import { el } from '../ui/hud'; import { usd } from './store';
export class Bag {
  tool: '' | 'kikare' | 'kamera' = ''; lamp = false; private view = el('div', 'optik', '<i></i>', document.getElementById('ui')!); private want = false; extra: (() => Choice[])[] = [];
  constructor(readonly g: Game) { }
  open(): void {
    const g = this.g, S = g.store, L: Choice[] = []; for (const f of this.extra) L.push(...f()); const ids = Object.keys(S.d.inv).filter(k => good(k)); const by = (c: string) => ids.filter(k => good(k).cat === c);
    for (const id of by('pryl')) L.push({ label: good(id).name, info: id === 'ficklampa' ? (this.lamp ? 'Lyser. Tryck för att släcka.' : 'Tänd') : 'Använd', run: () => { g.panel.close(); this.use(id); } }); for (const id of by('tillbehor')) L.push({ label: good(id).name, info: g.wear.wears(id) ? 'Ta av' : 'Ta på', right: g.wear.wears(id) ? 'på' : '', run: () => { g.wear.toggle(id); this.open(); } }); for (const id of by('mat')) { const x = good(id); L.push({ label: x.name, info: id === 'forband' ? 'Läker skador' : x.drink ? 'Drick' : 'Ät', right: S.has(id) > 1 ? `${S.has(id)} st` : '', run: () => { g.panel.close(); this.eat(id); } }); }
    g.panel.show({ title: 'Väskan', sub: `${usd(S.money)}. Dag ${S.d.day}`, text: L.length ? '' : 'Väskan är tom. Butikerna finns på kartan.', list: L, foot: g.wear.name(g.wear.outfit) }); void CATN;
  }
  private eat(id: string): void { const g = this.g, x = good(id), p = g.player; if (p.mode !== 'foot' && p.mode !== 'car') { g.hud.say('Inte just nu.', 2); return; } g.store.give(id, -1); p.health = Math.min(1, p.health + (x.hp ?? .05)); if (id === 'energi') p.stam = 1; if (id === 'forband') g.hud.say('Du lägger om såren.', 2.5); g.inside.consume({ id, name: x.name, info: '', price: 0, health: x.drink ? .05 : .2 }, id === 'forband'); }
  use(id: string): void { if (id === 'ficklampa') { this.lamp = !this.lamp; this.g.wear.hold(this.lamp ? 'ficklampa' : ''); return; } if (id !== 'kikare' && id !== 'kamera') return; if (this.g.player.mode !== 'foot') { this.g.hud.say('Kliv ur först.', 2); return; } this.tool = id; this.view.className = 'optik pa ' + id; this.g.cam.scope = id === 'kikare' ? 7.5 : 38; }
  stop(): void { if (!this.tool) return; this.tool = ''; this.view.className = 'optik'; this.g.cam.scope = 0; }
  update(): void {
    const g = this.g, I = g.input; if (!g.panel.open && !g.modal && I.pressed('bag') && !g.cutscene) { I.eat('bag'); this.open(); return; } if (!this.tool) return; if (g.player.mode !== 'foot' || I.pressed('use') || I.pressed('aim') || I.pressed('pause') || I.pressed('enter')) { I.eat('use'); I.eat('pause'); I.eat('enter'); this.stop(); return; } g.ask = ['E', 'Lägg undan']; const c = g.cam, [a, b] = this.tool === 'kikare' ? [3, 20] : [9, 55]; if (I.wheel) c.scope = Math.max(a!, Math.min(b!, c.scope * (1 + I.wheel * .14))); if (this.tool === 'kamera' && I.pressed('attack')) this.want = true;
  }
  /** Direkt efter ritningen: fotot tas av det som syns. */
  shot(): void { if (!this.want) return; this.want = false; const g = this.g; g.onSound?.('kamera'); this.view.classList.add('blixt'); setTimeout(() => this.view.classList.remove('blixt'), 160); g.store.bump('foton'); const n = g.store.d.stats.foton ?? 1; g.eng.canvas.toBlob(b => { if (!b) { g.hud.say('Bilden blev inte av.', 2); return; } const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `neon-mirage-${n}.png`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); g.hud.news(`Foto ${n} sparades på din dator.`, 3); }, 'image/png'); }
  reset(): void { this.stop(); this.lamp = false; this.g.wear.hold(''); }
}
