/** Det man kan göra ute på gatan: sitta på bänkar och caféstolar, ta ut pengar i bankomater, åka buss, läsa gratistidningen och köpa något i barerna på Roman Plaza. */
import { TAL } from '../data/tal';
import { CHUNK } from '../core/geo'; import * as P from '../anim/pose'; import { P as PROP } from '../world/format'; import { PLAZA } from '../world/romanplaza'; import type { Game } from './game'; import type { Food } from './hotelinfo'; import { usd } from './store';
interface Spot { t: number; x: number; y: number; z: number; r: number }
const BUSFARE = 6, BUSV = 8.5, KINDS = new Set<number>([PROP.BENCH, PROP.BUS, PROP.ATM, PROP.NEWS, PROP.GRIND, PROP.VAGN]), near = (a: number, b: number, c: number, d: number): number => Math.hypot(a - c, b - d);
/** Busslinjens hållplatser: namn, var bussen går och ungefärligt läge. Närmaste riktiga hållplats i kartan används. */
export const LINES: readonly (readonly [string, string, number, number])[] = TAL?.bus ?? [
  ['South Strip', 'Mandalay Bay, Luxor, the Welcome sign', 17, 2711], ['Center Strip', 'Caesars Palace, Bellagio, Paris', -113, -14], ['Sphere', 'Sands Avenue and the big ball', 711, -866], ['North Strip', 'The STRAT and the wedding chapels', 1404, -3669], ['Fremont Street', 'Downtown, the old casinos', 2819, -6237],
  ['Premium Outlets', 'North outlets', 1750, -6199], ['Chinatown', 'Spring Mountain Road', -2446, -1292], ['Airport', 'Terminals and rental cars', 2229, 3263], ['Summerlin', 'West side, near Red Rock', -14234, -4814], ['Henderson', 'Southeast, on the way to Lake Mead', 12893, 8997]];
const MENU: Record<string, Food[]> = {
  cart: [{ id: 'korv', name: 'Hot dog', info: 'Mustard, onions, no questions', price: 4, health: .16 }, { id: 'korv', name: 'Hot dog, everything', info: 'Kraut, relish, chili. Lean forward.', price: 6, health: .22 }, { id: 'tallrik', name: 'Chicken over rice', info: 'White sauce, red sauce, both', price: 9, health: .42 }, { id: 'chips', name: 'Soft pretzel', info: 'Big as your face, salted', price: 4, health: .14 }, { id: 'notter', name: 'Honey roasted nuts', info: 'You smelled them two blocks away', price: 5, health: .1 }, { id: 'vatten', name: 'Cold water', info: 'From the bottom of the ice', price: 2, health: .06 }],
  frozen: [{ id: 'oldf', name: 'Frozen margarita', info: 'Lime, salt on the rim', price: 16, health: .05 }, { id: 'oldf', name: 'Yard of strawberry daiquiri', info: 'The cup is as long as your arm', price: 24, health: .06 }, { id: 'slush', name: 'Blue raspberry slush', info: 'No alcohol. Blue tongue.', price: 9, health: .08 }, { id: 'vatten', name: 'Ice water', info: 'It is hot out there', price: 4, health: .08 }],
  gelato: [{ id: 'kula', name: 'Two scoops of gelato', info: 'Pistachio and stracciatella', price: 9, health: .18 }, { id: 'kula3', name: 'Three scoops in a cone', info: 'Lemon, mango and dark chocolate', price: 12, health: .24 }, { id: 'affog', name: 'Affogato', info: 'Vanilla drowned in espresso', price: 10, health: .14 }],
  bar: [{ id: 'lager', name: 'Draft lager', info: 'Cold glass', price: 11, health: .04 }, { id: 'vin', name: 'Glass of prosecco', info: 'Bubbles on the terrace', price: 15, health: .04 }, { id: 'oldf', name: 'Negroni', info: 'Gin, bitter, orange', price: 18, health: .04 }, { id: 'tallrik', name: 'Olives and bread', info: 'Warm focaccia, good oil', price: 12, health: .26 }, { id: 'vatten', name: 'Sparkling water', info: 'With lemon', price: 6, health: .08 }],
  hut: [{ id: 'oldf', name: 'Mojito', info: 'Mint, lime and a lot of ice', price: 17, health: .05 }, { id: 'oldf', name: 'Pineapple rum punch', info: 'Served in the pineapple', price: 26, health: .1 }, { id: 'alkfri', name: 'Virgin mojito', info: 'Everything but the rum', price: 12, health: .08 }, { id: 'chips', name: 'Plantain chips', info: 'With garlic sauce', price: 8, health: .2 }] };
const LEAD = TAL?.lead ?? ['Heat wave enters its ninth day. Pool chairs now rent by the hour.', 'Man wins jackpot, tips valet with the car.', 'City council votes to keep the lights on. All of them.', 'Lost iguana found at blackjack table, up four hundred.', 'Wedding chapel marries record 61 couples in one Saturday.', 'Construction on Las Vegas Boulevard to finish “soon”, again.', 'Traffic cone theft doubles. Police have no leads, fewer cones.', 'Retired dancer, 81, opens boxing gym for beginners.', 'Study: nobody has ever read the back of a casino carpet.', 'Desert tortoise delays morning traffic by forty minutes.'];
export class Outside {
  private cache = new WeakMap<object, Spot[]>(); private seat: { x: number; y: number; z: number; back: [number, number, number] } | null = null; private busy = false;
  constructor(readonly g: Game) { }
  /** Bänkar, hållplatser, bankomater och tidningsställ i kvarteret runt en punkt. */
  private spots(x: number, z: number): Spot[] {
    const w = this.g.eng.world, o: Spot[] = [], seen = new Set<string>(); for (const [dx, dz] of [[2.5, 2.5], [-2.5, 2.5], [2.5, -2.5], [-2.5, -2.5]] as const) { const k = `${Math.floor((x + dx) / CHUNK)}_${Math.floor((z + dz) / CHUNK)}`; if (seen.has(k)) continue; seen.add(k); const c = w.chunks.get(k); if (!c || c.lod) continue; let L = this.cache.get(c.out); if (!L) { L = []; const p = c.out.props; for (let i = 0; i < p.length; i += 6) if (KINDS.has(p[i]!)) L.push({ t: p[i]!, x: p[i + 1]! + c.x, y: p[i + 2]!, z: p[i + 3]! + c.z, r: p[i + 4]! }); this.cache.set(c.out, L); } o.push(...L); } return o;
  }
  get sitting(): boolean { return !!this.seat; }
  update(dt: number): void {
    const g = this.g, p = g.player, v = p.pos; if (this.busy || g.cutscene) return;
    if (this.seat) { if (p.mode !== 'busy') { this.seat = null; return; } p.stam = Math.min(1, p.stam + dt * .12); p.health = Math.min(1, p.health + dt * .004); g.ask = ['E', 'Get up']; if (g.input.pressed('use') || g.input.pressed('jump') || Math.hypot(g.input.mx, g.input.my) > .4) { g.input.eat('use'); g.input.eat('jump'); this.rise(); } return; }
    if (p.mode !== 'foot' || g.inside.inside || g.panel.open || g.ask || g.missions?.grab) return;
    let best = 1e9, word = '', run: (() => void) | null = null; const see = (d: number, max: number, t: string, f: () => void): void => { if (d < max && d / max < best) { best = d / max; word = t; run = f; } };
    if (near(v.x, v.z, PLAZA.x, PLAZA.z) < 95) { for (const s of PLAZA.serve) see(near(v.x, v.z, s.x, s.z), s.r, s.menu ? `Order at ${s.name}` : 'What\'s on tonight?', () => s.menu ? this.g.inside.food(s.name, 'Roman Plaza', MENU[s.menu]!) : this.tonight()); }
    for (const s of PLAZA.seats) if (Math.abs(s[1] - .48 - v.y) < .7) see(near(v.x, v.z, s[0], s[2]) + .35, 1.35, 'Sit down', () => this.sit(s[0], s[1], s[2], s[3]));
    for (const s of this.spots(v.x, v.z)) { if (Math.abs(s.y - v.y) > 1) continue; const dx = v.x - s.x, dz = v.z - s.z; if (dx * dx + dz * dz > 12) continue; const c = Math.cos(s.r), q = Math.sin(s.r), X = dx * c - dz * q, Z = dx * q + dz * c;
      if (s.t === PROP.VAGN) { if (Z > 0) see(Math.hypot(Math.max(0, Math.abs(X) - .7), Z - 1), 1.3, 'Buy street food', () => g.inside.food('Street cart', 'Cash only', MENU.cart!)); } else if (s.t === PROP.ATM) { if (Z > 0) see(Math.hypot(X, Z - .5), 1.1, 'Use the ATM', () => g.life.atm()); } else if (s.t === PROP.NEWS) { if (Z > -.3) see(Math.hypot(Math.max(0, Math.abs(X) - .8), Z - .4), .9, 'Take a free paper', () => this.paper()); }
      else if (s.t === PROP.GRIND) { if (TAL?.tube) see(Math.hypot(Math.max(0, Math.abs(X) - .8), Z - .6), 2.2, 'Take the subway', () => this.bus(true)); }
      else if (s.t === PROP.BUS) see(Math.hypot(Math.max(0, Math.abs(X) - 1.5), Math.max(0, Math.abs(Z) - .6)), 1.6, 'Take the bus', () => this.bus()); else { const u = Math.max(-.58, Math.min(.58, Math.round(X / .58) * .58)); see(Math.hypot(X - u, Z), 1.25, 'Sit down', () => this.sit(s.x + u * c, s.y + .48, s.z - u * q, s.r)); } }
    if (!run) return; g.ask = ['E', word]; if (g.input.pressed('use')) { g.input.eat('use'); (run as () => void)(); }
  }
  /** Sätter sig: y är sitsens höjd, yaw vart man tittar. */
  sit(x: number, y: number, z: number, yaw: number): void {
    const g = this.g, p = g.player; if (p.mode !== 'foot' || this.seat) return; this.seat = { x, y, z, back: [p.pos.x, p.pos.y, p.pos.z] }; p.mode = 'busy'; p.speed = 0; p.vel.set(0, 0, 0); p.pos.set(x, y + .09 - p.fig.rig.bind[4]!, z); p.yaw = yaw; p.custom = (T, t) => { P.sit(p.fig.rig, T, t, 0); p.yaw = yaw; };
  }
  rise(): void { const p = this.g.player, s = this.seat; if (!s) return; this.seat = null; p.custom = null; p.mode = 'foot'; p.pos.set(...s.back); this.g.col.push(p.pos, p.pos.y, .29); }
  // --- bussen
  private bus(tube = false): void {
    const U = tube ? TAL?.tube : undefined, FARE = U?.fare ?? BUSFARE, LL = U?.lines ?? LINES; const g = this.g, S = g.store, F = S.d.flags, p = g.player.pos, pass = F.busskort === S.d.day, m = (x: number, z: number): number => near(p.x, p.z, x, z); if (g.wanted) { g.hud.say('Not now, not while the police are looking.', 3); return; }
    g.panel.show({ title: U?.name ?? 'Bus stop', sub: U ? 'Trains all night, every night' : 'Every ten minutes, day and night', text: pass ? 'Your day pass is valid until midnight.' : `A day pass is ${usd(FARE)}. You have ${usd(S.money)}.`, list: [...LL].filter(l => m(l[2], l[3]) > 350).sort((a, b) => m(a[2], a[3]) - m(b[2], b[3])).map(l => ({ label: l[0], info: l[1], right: pass ? 'free' : usd(FARE), off: !pass && S.money < FARE, run: () => { if (!pass) { if (!S.pay(FARE, U ? 'Subway day pass' : 'Bus day pass')) return; F.busskort = S.d.day; } g.panel.close(); void this.ride(l, tube); } })) });
  }
  private async ride(l: readonly [string, string, number, number], tube = false): Promise<void> {
    const g = this.g, b = g.hud.black.classList, P0 = g.player.pos, d = near(P0.x, P0.z, l[2], l[3]); this.busy = true; g.cutscene = true; try {
      b.add('pa'); await g.wait(.6); if (g.inside.cur) g.inside.reset(); await g.goto(l[2], l[3], 0); const s = this.spots(l[2], l[3]).filter(q => q.t === (tube ? PROP.GRIND : PROP.BUS)).sort((a, c) => near(a.x, a.z, l[2], l[3]) - near(c.x, c.z, l[2], l[3]))[0];
      if (s) { const yaw = s.r + Math.PI / 2 - .35; g.player.teleport(s.x + Math.sin(s.r) * 1.05 + Math.cos(s.r) * .9, s.z + Math.cos(s.r) * 1.05 - Math.sin(s.r) * .9, yaw); g.col.push(g.player.pos, g.player.pos.y, .3); /* längs gatan: bakom ryggen står kuren */ g.cam.yaw = yaw; g.cam.pitch = -.06; g.cam.snap(); } const min = 4 + d / (tube ? BUSV * 1.8 : BUSV) / 60, h = g.eng.hour + min / 60; if (h >= 24) g.midnight(); g.eng.hour = h % 24; await g.wait(.4); g.hud.say(`${l[0]}. The ride took ${Math.round(min)} minutes.`, 4);
    } finally { b.remove('pa'); g.cutscene = false; this.busy = false; }
  }
  // --- tidningen och biljettluckan
  private paper(): void {
    const g = this.g, d = g.store.d.day, a = LEAD[(d * 7) % LEAD.length]!, c = LEAD[(d * 7 + 3) % LEAD.length]!; g.panel.show({ title: TAL?.paper ?? 'The Neon Post', sub: `Day ${d}. Free, and worth every cent.`, text: `${a}\n\n${c}`, list: [{ label: 'What\'s on tonight', info: 'Back page', run: () => this.tonight() }, { label: 'Fold it up', run: () => g.panel.close() }] });
  }
  /** Saker att göra i kväll: väljer man en läggs vägen dit ut på kartan. */
  private tonight(): void {
    const g = this.g, v = g.player.pos, all = g.allPlaces(), pick = (f: (n: { name: string; cat: string; sub?: string }) => boolean) => all.filter(f).sort((a, b) => near(a.x, a.z, v.x, v.z) - near(b.x, b.z, v.x, v.z))[0]; const kind = (k: string) => { const s = g.city.shops.filter(q => q.kind === k).sort((a, b) => near(a.door[0], a.door[1], v.x, v.z) - near(b.door[0], b.door[1], v.x, v.z))[0]; return s && pick(q => q.name === s.name); };
    const L = ([['The circus', kind('cirkus')], ['A movie', kind('bio')], ['Dancing', kind('klubb')], ['The arcade', kind('arkad')], ['A wedding', kind('kapell')], ['The shooting range', kind('vapen')], [TAL ? 'The city from the air' : 'The Strip from the air', pick(q => q.name === 'Helicopter tour')], ['A ride on the monorail', pick(q => q.name.startsWith('Monorail'))]] as const).filter(q => q[1]);
    g.panel.show({ title: 'What\'s on tonight', sub: 'Pick something and follow the route', list: L.map(([t, q]) => ({ label: t, info: q!.name, right: `${(near(q!.x, q!.z, v.x, v.z) / 1000).toFixed(1)} km`, run: () => { g.panel.close(); g.gps.set({ x: q!.x, z: q!.z, name: q!.name }, v.x, v.z); g.hud.say(`Route set to ${q!.name}.`, 3); } })) });
  }
}
