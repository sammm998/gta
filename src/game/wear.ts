/** Coles kläder, hår och saker hon bär. */
import type { Game } from './game'; import { Gear } from '../gfx/gear'; import { HAIR, OUTFIT, good } from './goods';
/** Var på kroppen: två saker på samma ställe går inte att ha samtidigt. */
const SPOT: Record<string, string> = { stetson: 'huvud', keps: 'huvud', lurar: 'öron', solglas: 'ögon', mask: 'ögon', ryggsack: 'rygg', klocka: 'arm', guldklocka: 'arm', kedja: 'hals', ring: 'finger' };
export class Wear {
  readonly gear: Gear; hand = ''; outfit = 'cole'; private extra: string[] = []; constructor(readonly g: Game) { this.gear = new Gear(g.figs); g.eng.scene.add(this.gear.group); }
  get on(): string[] { return this.g.store.d.wear; }
  /** Klär på en klädsel. save = false när man bara provar. */
  async dress(id: string, save = true): Promise<void> { const o = OUTFIT[id] ?? OUTFIT.cole!, hair = HAIR.find(h => h.id === this.g.store.d.hair)?.tint; await this.g.player.wear(this.kind(o.kind), { ...(o.top ? { top: o.top } : {}), ...(o.bottom ? { bottom: o.bottom } : {}), ...(hair ? { hair } : {}), ink: this.ink }); this.outfit = id; if (save) this.g.store.d.outfit = id; this.put(); }
  /** Coles egen keps sitter fast i grundkläderna: med en annan hatt på huvudet används samma kläder utan keps. */
  private kind(k: string): string { return k === 'cole' && this.on.some(q => SPOT[q] === 'huvud') ? 'cole_bar' : k; }
  /** Uppdaterar det som syns på kroppen. */
  put(): void { const l = [...this.on, ...this.extra, ...(this.hand ? [this.hand] : [])]; this.gear.set(this.g.player.fig, l); }
  /** Tatueringarna på vänster och höger arm. */
  get ink(): [number, number] { const F = this.g.store.d.flags; return [F.ink_l ?? 0, F.ink_r ?? 0]; }
  /** Visar en tatuering på armen; save = false provar bara. */
  tattoo(ink = this.ink): void { const f = this.g.player.fig; this.g.figs.setLook(f, { ...f.look, ink }); }
  hold(id: string): void { if (this.hand !== id) { this.hand = id; this.put(); } }
  special(l: string[]): void { this.extra = l; this.put(); }
  toggle(id: string): boolean { const d = this.g.store.d, i = d.wear.indexOf(id); if (i >= 0) d.wear.splice(i, 1); else { d.wear = d.wear.filter(w => SPOT[w] !== SPOT[id]); d.wear.push(id); } if (SPOT[id] === 'huvud' && this.kind((OUTFIT[this.outfit] ?? OUTFIT.cole!).kind) !== this.g.player.outfit) void this.dress(this.outfit, false); else this.put(); this.g.store.onChange?.(); return i < 0; }
  wears(id: string): boolean { return this.on.includes(id); } canWear(id: string): boolean { return id in SPOT; }
  hair(id: string): void { this.g.store.d.hair = id; const f = this.g.player.fig, t = HAIR.find(h => h.id === id)?.tint, l = { ...f.look }; if (t) l.hair = t; else delete l.hair; this.g.figs.setLook(f, l); }
  name(id: string): string { return OUTFIT[id]?.name ?? good(id)?.name ?? id; }
}
