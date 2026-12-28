/** Coles ägodelar: pengar, väska, kläder, bilar, hotellrum och sparade spel. Allt ligger i webbläsaren. */
export type RoomKindS = 'standard' | 'svit' | 'penthouse' | 'studio' | 'lagenhet' | 'takvaning' | 'familj' | 'lyx'; /** En bostad man äger: skuld kvar, om den hyrs ut och hur den är inredd. */ export interface OwnHome { paid: number; loan: number; rent?: boolean; style: 'ljus' | 'mork' | 'varm'; late?: number } export interface Stay { hotel: string; name: string; kind: RoomKindS; floor: number; nr: string; until: number; paid: number }
export interface OwnCar { type: string; name: string; color: [number, number, number]; color2?: [number, number, number]; plate: number; fuel: number; x?: number; y?: number; z?: number; yaw?: number; /** står i garaget */ home?: boolean; /** vilket garage, om det inte är Voss Garage */ at?: string; health?: number; dirt?: number }
export interface Data { v: 1; money: number; chips: number; day: number; hour: number; health: number; pos: [number, number, number]; at: { hotel: string; kind: RoomKindS; floor: number; p?: [number, number, number] } | null; outfit: string; /** saker hon har på sig */ wear: string[]; hair: string; clothes: string[]; inv: Record<string, number>; stays: Stay[]; cars: OwnCar[]; deco: Record<string, string[]>; homes: Record<string, OwnHome>; /** vapen hon äger → skott i magasinet */ arms: Record<string, number>; /** vapnet hon har framme */ arm: string; done: string[]; flags: Record<string, number>; stats: Record<string, number>; sky: string }
/** Äldre sparningar hade en annan huvudperson: samma saker, men Coles kläder och hår. */
export function cole(d: Data): Data { const m = (o: string): string => o === 'mara' ? 'cole_jacket' : o.replace(/^mara_/, 'cole_'); if (d.outfit === 'mara') { d.outfit = 'cole'; if (d.hair === 'koppar') d.hair = 'natur'; } else d.outfit = m(d.outfit); d.clothes = [...new Set(['cole', ...d.clothes.map(m)])]; return d; }
export const FRESH = (): Data => ({ v: 1, money: 2400, chips: 500, day: 1, hour: 17.9, health: 1, pos: [0, 0, 0], at: null, outfit: 'cole', wear: [], hair: 'natur', clothes: ['cole', 'cole_jacket', 'cole_tee'], inv: { telefon: 1 }, stays: [], cars: [{ type: 'muskel', name: 'Muscle car', color: [.012, .075, .085], color2: [.02, .02, .022], plate: 7, fuel: .82, health: 1, dirt: .16, x: -28.6, z: 149.5, yaw: 0 }], deco: {}, homes: {}, arms: {}, arm: '', done: [], flags: {}, stats: {}, sky: 'klart' });
export const usd = (n: number): string => '$' + Math.round(n).toLocaleString('en-US');
const KEY = 'neonmirage.spel.'; export interface SlotInfo { slot: number; day: number; hour: number; money: number; place: string; time: number }
export class Store {
  d: Data = FRESH(); onMoney?: (now: number, diff: number, what: string) => void; onChange?: () => void;
  get money(): number { return this.d.money; }
  pay(n: number, what: string): boolean { if (this.d.money < n) return false; this.d.money -= n; this.onMoney?.(this.d.money, -n, what); this.onChange?.(); return true; }
  earn(n: number, what: string): void { this.d.money += n; this.onMoney?.(this.d.money, n, what); this.onChange?.(); }
  give(id: string, n = 1): void { this.d.inv[id] = (this.d.inv[id] ?? 0) + n; if (this.d.inv[id]! <= 0) delete this.d.inv[id]; this.onChange?.(); } has(id: string): number { return this.d.inv[id] ?? 0; }
  stay(hotel: string): Stay | undefined { return this.d.stays.find(s => s.hotel === hotel && s.until >= this.d.day); }
  /** Ny dag: rum vars tid gått ut försvinner. Ger de som gick ut. */
  nextDay(n = 1): Stay[] { this.d.day += n; const out = this.d.stays.filter(s => s.until < this.d.day); this.d.stays = this.d.stays.filter(s => s.until >= this.d.day); this.onChange?.(); return out; }
  bump(k: string, n = 1): void { this.d.stats[k] = (this.d.stats[k] ?? 0) + n; }
  slots(): (SlotInfo | null)[] { return [0, 1, 2, 3].map(i => { try { const j = JSON.parse(localStorage.getItem(KEY + i) ?? 'null') as { info: SlotInfo } | null; return j?.info ?? null; } catch { return null; } }); }
  save(slot: number, place: string, now: number): boolean { try { const info: SlotInfo = { slot, day: this.d.day, hour: this.d.hour, money: this.d.money, place, time: now }; localStorage.setItem(KEY + slot, JSON.stringify({ info, data: this.d })); return true; } catch { return false; } }
  read(slot: number): Data | null { try { const j = JSON.parse(localStorage.getItem(KEY + slot) ?? 'null') as { data: Data } | null; return j?.data?.v === 1 ? cole({ ...FRESH(), ...j.data }) : null; } catch { return null; } }
}
