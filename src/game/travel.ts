/** Resor mellan städerna: biljett, vad som följer med och hur spelet byter stad. En stad i taget är laddad, så sidan laddas om under flygturen. */
import { CITIES, CITY, choose, type CityId } from '../core/cities'; import type { Game } from './game'; import { cole, FRESH, usd, type Data } from './store';
const KEY = 'neonmirage.resa', H: Record<string, [number, number]> = { 'vegas-la': [1.2, 129], 'la-nyc': [5.5, 329], 'nyc-vegas': [5.2, 299] }; /** Vad det kostar att få med bilen. */ const SHIP = 650;
/** Städerna man kan resa till, i ordning. */
export const TOWNS = (Object.keys(CITIES) as CityId[]).filter(k => CITIES[k].open);
export const INFO: Record<CityId, string> = { vegas: 'The Strip, the hotels and the desert', nyc: 'Manhattan, Brooklyn and the harbor', la: 'Hollywood, downtown and the beach' };
/** Timmar i luften och priset. */
export const trip = (a: CityId, b: CityId): { h: number; price: number } => { const q = H[`${a}-${b}`] ?? H[`${b}-${a}`] ?? [3, 199]; return { h: q[0], price: q[1] }; };
/** Lägger undan det som stannar kvar i staden och tar fram det som finns i nästa: bilar, bostäder och hotellrum. */
export function move(d: Data, to: CityId, ship?: number): Data {
  const from = d.city ?? 'vegas', car = ship === undefined ? undefined : d.cars[ship], left = d.cars.filter(c => c !== car), D: Data = { ...d, there: { ...d.there } }; if (from === to) return D;
  D.there![from] = { cars: left, stays: d.stays, homes: d.homes, pos: d.pos }; const T = D.there![to]; delete D.there![to]; D.city = to; D.cars = T ? [...T.cars] : []; D.homes = T?.homes ?? {}; D.stays = (T?.stays ?? []).filter(s => s.until >= d.day); D.at = null; const s = CITIES[to].start; D.pos = T ? T.pos : [s.x, 0, s.z];
  if (car) { const { x: _x, y: _y, z: _z, wait: _w, at: _a, home: _h, ...c } = car; D.cars.push(c); } return D;
}
/** Byter stad: sparar resan och laddar om sidan. */
function leave(d: Data): boolean { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch { return false; } choose(d.city ?? 'vegas'); const u = new URL(location.href); u.searchParams.delete('city'); location.replace(u.pathname + u.search); return true; }
export class Travel {
  constructor(readonly g: Game) { }
  /** Telefonen: flyg till en annan stad. */
  page(back: () => void): void {
    const g = this.g, car = g.player.mode === 'car' || g.wanted > 0 || !!g.missions.run || g.online.on; g.panel.show({ title: 'Flights', sub: `From ${CITY.name}`, text: g.online.on ? 'Leave online play first.' : g.wanted ? 'You can\'t check in while the police are looking for you.' : car ? 'Finish what you are doing first. You need to be on foot.' : 'A taxi takes you to the airport. Your clothes, backpack and money come along. Cars and homes stay here until you are back.', list: [
      ...TOWNS.filter(k => k !== CITY.id).map(k => { const t = trip(CITY.id, k); return { label: CITIES[k].name, info: `${INFO[k]}. ${Math.floor(t.h)} h ${Math.round(t.h % 1 * 60)} min`, right: usd(t.price), off: car || g.store.money < t.price, run: () => this.ask(k, t, back) }; }), { label: 'Back', run: back }] });
  }
  private ask(to: CityId, t: { h: number; price: number }, back: () => void): void {
    const g = this.g, L = g.owned.list.map((o, i) => ({ o, i })).filter(({ o }) => !['bat', 'vskoter', 'plan', 'heli'].includes(o.type) && (o.health ?? 1) > 0 && !g.owned.live.get(o)?.wreck).slice(0, 8), one = (ship?: number) => { const c = t.price + (ship === undefined ? 0 : SHIP); if (g.store.pay(c, `Flight to ${CITIES[to].name}`)) void this.fly(to, t.h, ship); };
    g.panel.show({ title: `Fly to ${CITIES[to].name}`, sub: 'Bring a car?', text: `A car goes on the truck and waits for you at the other end, ${usd(SHIP)}.`, list: [{ label: 'Just me and the backpack', right: usd(t.price), run: () => one() }, ...L.map(({ o, i }) => ({ label: `Bring the ${o.name}`, right: usd(t.price + SHIP), off: g.store.money < t.price + SHIP, run: () => one(i) })), { label: 'Back', run: () => this.page(back) }] });
  }
  /** Flyger: tiden går, klockan ställs om och nästa stad laddas. */
  async fly(to: CityId, h: number, ship?: number): Promise<void> {
    const g = this.g; g.panel.close(); g.cutscene = true; g.hud.black.classList.add('pa'); g.bag.stop(); await new Promise(r => setTimeout(r, 700)); if (g.inside.cur) g.inside.reset(); g.snapshot(); const d = move(g.store.d, to, ship); let t = d.hour + h + 1.5 + (CITY.utc - CITIES[to].utc); while (t >= 24) { t -= 24; d.day++; } while (t < 0) t += 24; d.hour = t; d.stays = d.stays.filter(s => s.until >= d.day);
    if (!leave(d)) { g.hud.black.classList.remove('pa'); g.cutscene = false; g.hud.say('The flight was canceled: your browser won\'t let the game save.', 5); }
  }
  /** En sparning från en annan stad laddas genom att byta stad. */
  other(d: Data): boolean { return (d.city ?? 'vegas') !== CITY.id && leave(d); }
  /** Menyn, innan man börjat spela: välj stad att börja i. */
  begin(to: CityId): void { try { localStorage.removeItem(KEY); } catch { /* */ } choose(to); const u = new URL(location.href); u.searchParams.delete('city'); location.replace(u.pathname + u.search); }
  /** Körs när staden laddats: är vi på väg hit? Då packas väskorna upp. */
  arrived(): Data | null { try { const s = localStorage.getItem(KEY); if (!s) return null; localStorage.removeItem(KEY); const d = { ...FRESH(), ...JSON.parse(s) as Data }; return (d.city ?? 'vegas') === CITY.id ? cole(d) : null; } catch { return null; } }
}
