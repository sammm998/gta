/** Vanliga jobb: köra taxi och köra ut mat. Startas i telefonen (T, Work), körs av uppdragsmotorn och pågår tills man slutar passet. */
import { TAL } from '../data/tal';
import type { Game } from './game'; import type { Mission, Run } from './missions'; import type { Car } from './cars'; import type { Ped } from './people'; import type { Fig } from '../gfx/figures'; import type { Choice } from '../ui/panel'; import type { HotelDef } from '../world/hotelkit'; import { FOLK } from '../gfx/folk'; import { G } from '../gfx/globals'; import * as P from '../anim/pose'; import { seatOf } from './ghost'; import { usd } from './store'; import { Vector3 } from 'three/webgpu';
export interface Spot { x: number; z: number; name: string } interface Curb { x: number; z: number; yaw: number } type Job = 'taxi' | 'mat';
const V = new Vector3(), pick = <T>(l: readonly T[]): T => l[Math.floor(Math.random() * l.length)]!, clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));
/** BIG WEDGE PIZZA sägs som Big Wedge Pizza. */
const nice = (n: string): string => n !== n.toUpperCase() ? n : n.toLowerCase().replace(/(^|[\s\-(&/])([a-zà-ÿ])/g, (_, a: string, b: string) => a + b.toUpperCase());
const WHO: Record<'w' | 'm', string[]> = { w: ['Dana', 'Priya', 'Elena', 'Tasha', 'Monique', 'Grace', 'Yuki', 'Carmen'], m: ['Hank', 'Luis', 'Omar', 'Pete', 'Andre', 'Kenji', 'Walter', 'Ravi'] };
const HELLO = ['{to}, please. No rush.', 'Hi! {to}. My feet are done for today.', '{to}. I am already late, so do your thing.', 'Finally, air conditioning. {to}, please.', 'Take me to {to}. I feel lucky tonight.', '{to}. And please, no small talk. Kidding, talk all you want.', 'My phone died. Can you find {to}?'];
const CHAT: readonly (readonly [string, string])[] = TAL?.chat ?? [['First time in Vegas. Is it always this bright?', 'You stop noticing. Then you go home and it is dark.'], ['I won four hundred dollars, then lost five.', 'Sounds like a good night here.'], ['How long have you been driving?', 'Long enough to know every light on this street.'], ['Is it true that the locals never gamble?', 'We just drive the people who do.'], ['My sister is getting married in an hour. By a guy in a cape.', 'Then you picked the right city.'], ['Which buffet should I go to?', 'The one with the longest line.'], ['I was supposed to be on a plane this morning.', 'That is how most people end up living here.']];
const OUCH = ['Hey! Careful!', 'Whoa! Are you trying to kill us?', 'My coffee! Slow down!', 'Do you even have a license?'], BYE = { glad: ['Smooth ride. Keep the change!', 'Best driver in town. Thank you!', 'Perfect. Have a good one!'], ok: ['Thanks. Bye.', 'Here is fine. Thank you.'], sur: ['Never again.', 'I am walking next time.', 'I want to live. Goodbye.'] };
const ORDER = ['Order up! Careful, it is hot.', 'That one is yours. Double bagged.', 'Here you go. Extra napkins inside.', 'Drive it like you made it.'], WARM = ['Still hot! You are the best.', 'Smells amazing. Thank you!', 'Wow, that was fast.'], COLD = ['It is a bit cold, but okay.', 'I almost forgot I ordered this.', 'Did you walk here from Utah?'];
/** Betalning: grundavgift, per km, mest dricks. */
const PAY = { taxi: { base: 18, km: 24, tip: .5 }, mat: { base: 24, km: 20, tip: .8 } } as const;
export class Jobs {
  on: Job | null = null; /** Maträtten som ska hämtas: butikens id. */ private order: { id: string; got: boolean } | null = null; private sum = 0; private n = 0; private stars = 0; private bag = false;
  constructor(readonly g: Game) { g.wear.gear.add('matkasse', 'hand_r', (k, b) => { const h = b('hand_r'), m = b('middle_01_r'), x = (h[0] + m[0]) / 2, y = Math.min(h[1], m[1]) - .02, z = (h[2] + m[2]) / 2; k.c('b98a56', .85).box(x, y - .2, z, .17, .27, .24).c('a2764a', .85).box(x, y - .075, z, .175, .03, .245).c('e8ddc8', .8).box(x + .087, y - .2, z, .004, .11, .13).c('9a3226', .7).box(x + .09, y - .2, z, .004, .05, .07).c('7d5a36', .8); for (const s of [-1, 1]) k.tube([[x + s * .05, y - .065, z - .05], [x + s * .02, y + .02, z - .03], [x + s * .02, y + .02, z + .03], [x + s * .05, y - .065, z + .05]], .006, 5); }); }
  private get F(): Record<string, number> { return this.g.store.d.flags; }
  /** Medelbetyg för ett jobb, 0 = aldrig jobbat. */
  rating(j: Job): number { const n = this.F['jobb_' + j] ?? 0; return n ? (this.F['betyg_' + j] ?? 0) / n : 0; }
  // ------------------------------------------------------------ telefonen
  menu(back?: () => void): void {
    const g = this.g, run = g.missions.run, stuck = !!run || g.inside.inside || g.wanted > 0 || !!g.player.pax, row = (j: Job, label: string, what: string): Choice => { const n = this.F['jobb_' + j] ?? 0; return { label, info: n ? `${what} ${n} done, rating ${this.rating(j).toFixed(1)} of 5` : what, off: stuck, run: () => { g.panel.close(); void this.start(j); } }; };
    const why = run ? 'You are busy with something else right now.' : g.inside.inside ? 'Go outside to start working.' : g.wanted > 0 ? 'Nobody hires you while the police are after you.' : 'Start and stop whenever you like. You are paid after every trip.';
    g.panel.show({ title: 'Work', sub: 'Honest money', text: why, list: [row('taxi', 'Taxi driver', 'Pick people up, drive them smoothly.'), row('mat', 'Food delivery', 'Collect at the counter, deliver while it is hot.'), ...(back ? [{ label: 'Back', run: back }] : [])] });
  }
  async start(j: Job): Promise<boolean> {
    const g = this.g; if (this.on) return false; this.on = j; this.sum = this.n = this.stars = 0; const m: Mission = { id: 'jobb_' + j, title: j === 'taxi' ? 'Taxi shift' : 'Delivery shift', sub: j === 'taxi' ? 'Drive smoothly, tips depend on it' : 'Hot food, happy people', who: '', kind: '', side: true, job: true, at: { x: g.player.pos.x, z: g.player.pos.z, yaw: 0, name: '' }, sms: '', pay: 0, stages: [{ run: r => j === 'taxi' ? this.taxi(r) : this.food(r) }], finish: () => this.end() };
    const ok = await g.missions.start(m); this.end(); return ok;
  }
  /** Passet är slut: vad blev det? Körs en gång, hur det än slutade. */
  private end(): void { const g = this.g, j = this.on; if (!j) return; this.on = null; this.order = null; this.carry(false); if (this.n) g.hud.news(`<b>Shift over</b><br>${this.n} ${j === 'taxi' ? this.n === 1 ? 'ride' : 'rides' : this.n === 1 ? 'delivery' : 'deliveries'}, ${usd(this.sum)} earned. Rating ${(this.stars / this.n).toFixed(1)} of 5.`, 8); else g.hud.say('You ended your shift.', 3); }
  private paid(m: Run, j: Job, fare: number, tip: number, stars: number, text: string): void { const g = this.g, F = this.F, s = Math.round(fare + tip); this.n++; this.sum += s; this.stars += stars; F['jobb_' + j] = (F['jobb_' + j] ?? 0) + 1; F['betyg_' + j] = +((F['betyg_' + j] ?? 0) + stars).toFixed(2); g.store.bump('jobb'); g.store.earn(s, text); g.onSound?.('kassa'); g.hud.news(`<b>${usd(s)}</b> ${text}${tip >= 1 ? `, including ${usd(Math.round(tip))} tip` : ', no tip'}<br>${stars.toFixed(1)} of 5. Your shift so far: ${usd(this.sum)}`, 6); void m; }
  // ------------------------------------------------------------ platser
  /** Går det att köra dit? */
  private road(x: number, z: number, r = 130): boolean { return !!this.g.nav.nearest(x, z, r, e => e.cls >= 2 && e.cls <= 11 && !e.inside); }
  /** Ett ställe folk åker till: hotell eller butik, a till b meter bort. */
  spot(x: number, z: number, a: number, b: number, not = ''): Spot | null {
    const g = this.g, L: Spot[] = [], add = (h: HotelDef): void => { const X = h.door[0] + h.door[2] * 4, Z = h.door[1] + h.door[3] * 4, d = Math.hypot(X - x, Z - z); if (d > a && d < b && h.name !== not) L.push({ x: X, z: Z, name: h.name }); }; for (const h of g.city.defs) add(h); for (const h of g.city.shops) if (h.kind !== 'hem' && h.kind !== 'garage') add(h);
    const A = g.city.auto, near: number[] = []; if (L.length < 6 || Math.random() < .3) A.near(x, z, Math.min(b, 1600), (i, d) => { if (d > a && A.chain(i).name !== not) near.push(i); }); for (let k = 0; k < 6 && near.length; k++) { const i = pick(near), [nx, nz] = A.dir(i); L.push({ x: A.x(i) + nx * 4, z: A.z(i) + nz * 4, name: A.chain(i).name }); }
    for (let k = 0; k < 30 && L.length; k++) { const s = L.splice(Math.floor(Math.random() * L.length), 1)[0]!; if (this.road(s.x, s.z)) return s; } return null;
  }
  /** En gatuadress där någon bor, a till b meter bort. */
  address(x: number, z: number, a: number, b: number): (Spot & { c: Curb }) | null {
    const g = this.g, o = { x: 0, y: 0, z: 0, tx: 0, tz: 0 }; for (let k = 0; k < 60; k++) { const w = Math.random() * Math.PI * 2, r = a + Math.random() * (b - a), q = g.nav.nearest(x + Math.sin(w) * r, z + Math.cos(w) * r, 220, e => e.cls >= (k < 40 ? 9 : 6) && e.cls <= 11 && !e.inside && e.L > 40 && e.name >= 0); if (!q) continue; const n = g.nav.name(q.e); if (!n || q.s < 14 || q.s > q.e.L - 14) continue; g.nav.point(q.e, q.s, o); const s = Math.random() < .5 ? 1 : -1, X = o.x + o.tz * s * 9, Z = o.z - o.tx * s * 9, c = g.missions.curb(X, Z); if (Math.hypot(c.x - X, c.z - Z) > 40) continue; const nr = 1000 + Math.floor(Math.abs(Math.abs(o.tx) > Math.abs(o.tz) ? o.x : o.z) * .62) * 2 + (s > 0 ? 1 : 0); return { x: X, z: Z, name: `${nr} ${n}`, c }; } return null;
  }
  /** Punkten på trottoaren intill en ruta vid kanten, på samma sida som huset. */
  side(c: Curb, x: number, z: number, out = 2.6): { x: number; z: number; yaw: number } { const ox = Math.cos(c.yaw), oz = -Math.sin(c.yaw), s = (x - c.x) * ox + (z - c.z) * oz >= 0 ? 1 : -1; return { x: c.x + ox * s * out, z: c.z + oz * s * out, yaw: Math.atan2(-ox * s, -oz * s) }; }
  private person(): { kind: string; name: string } { const L = FOLK.filter(k => this.g.figs.has(k)), kind = pick(L); return { kind, name: pick(WHO[kind[0] as 'w' | 'm']) }; }
  /** Ställer ut en person när spelaren kommer nära (marken måste vara inläst). Vinkar när bilen är nära. */
  private stand(m: Run, key: string, kind: string, at: { x: number; z: number; yaw: number }, wave = true): void {
    const g = this.g; let up = false; const f = (): void => { if (up || Math.hypot(g.player.pos.x - at.x, g.player.pos.z - at.z) > 170) return; up = true; const p = m.actor(key, kind, at.x, at.z, at.yaw), calm = p.pose!; if (wave) p.pose = (T, t) => { calm(T, t); const d = Math.hypot(g.player.pos.x - p.x, g.player.pos.z - p.z); if (d < 70 && d > 5) { P.arm(p.fig.rig, T, 'r', 26, 142, 0, 34 + Math.sin(t * 9) * 22, 0); P.hand(p.fig.rig, T, 'r', .05); } }; }; m.ticks.push(f); f();
  }
  private drop(m: Run, ...f: ((dt: number) => void)[]): void { m.ticks = m.ticks.filter(q => !f.includes(q)); }
  private km(a: { x: number; z: number }, b: { x: number; z: number }): number { const r = this.g.nav.route(a.x, a.z, b.x, b.z); if (!r) return Math.hypot(a.x - b.x, a.z - b.z) / 720; let s = 0; for (let i = 2; i < r.length; i += 2) s += Math.hypot(r[i]! - r[i - 2]!, r[i + 1]! - r[i - 1]!); return s / 1000; }
  // ------------------------------------------------------------ taxi
  private async taxi(m: Run): Promise<void> {
    const g = this.g, p = g.player; let cab = p.mode === 'car' && p.car?.veh.kind === 'taxi' && !p.car.wreck ? p.car : null; if (cab) { m.cars.set('taxi', cab); cab.fuel = Math.max(.5, cab.fuel); } else { const c = m.curb(p.pos.x, p.pos.z); cab = m.car('taxi', 'taxi', c.x, c.z, c.yaw, { dirt: .05, color: [.62, .34, .02] }); await m.enter(cab, 'Get in your taxi', 'It is parked at the curb'); }
    m.keep(cab, 'Your taxi broke down.'); m.guard(() => cab.veh.pos.distanceTo(p.pos) < 260, 'You left your taxi behind.'); for (let i = 0; ; i++) await this.ride(m, cab, i);
  }
  private async ride(m: Run, cab: Car, i: number): Promise<void> {
    const g = this.g, p = g.player, who = this.person(), key = 'kund' + i, A = this.spot(p.pos.x, p.pos.z, 130, 800) ?? this.spot(p.pos.x, p.pos.z, 90, 4000); if (!A) { m.goal('No customers here', 'Drive closer to the city'); await m.wait(8); return; } const B = this.spot(A.x, A.z, 700, 3200, A.name) ?? this.spot(A.x, A.z, 300, 9000, A.name)!;
    if (i) { m.goal('Waiting for the next customer', 'T: phone to end your shift'); await m.wait(2.5); } g.sound?.play('telefon', null, .35, { bus: 'ui' });
    const c = m.curb(A.x, A.z), s = this.side(c, A.x, A.z); this.stand(m, key, who.kind, s); await m.go(`Pick up ${who.name}`, c.x, c.z, { r: 9, how: 'bil', car: cab, stop: true, dy: 7, name: A.name, sub: A.name });
    // kunden går till bakdörren och sätter sig
    let side = 1; if (!m.folk.has(key)) m.actor(key, who.kind, s.x, s.z, s.yaw); const q = m.ped(key), at = (o: Vector3, out: number): Vector3 => { const e = seatOf(cab.meta, side > 0 ? 2 : 3); return cab.world((side > 0 ? 1 : -1) * (cab.meta.W / 2 + out), 0, e[2], o); }; const off = (s: number): number => { side = s; at(V, .5); return Math.hypot(V.x - q.x, V.z - q.z); }; side = off(1) <= off(-1) ? 1 : -1;
    m.goal('Wait', `${who.name} is getting in`); for (let k = 0; k < 8; k++) { at(V, .5); const d = Math.hypot(V.x - q.x, V.z - q.z); if (d < 1.1) break; await Promise.race([m.walk(key, V.x, V.z, 1.7), m.wait(Math.min(14, d / 1.2 + 2.5))]); if (k > 5) { q.x = V.x; q.z = V.z; } } await m.wait(.25);
    const n = side > 0 ? 2 : 3, look = q.fig.look; p.onDoor?.(true); m.drop(key); let f: Fig | null = g.figs.add(who.kind, look) ?? null; const sit = (): void => { if (!f) return; const e = seatOf(cab.meta, n), y = f.rig.bind[4]!; cab.world(e[0], e[1] - .66 - y, e[2] - .19, V); f.x = V.x; f.y = V.y; f.z = V.z; f.yaw = 0; f.tilt = [cab.veh.q.x, cab.veh.q.y, cab.veh.q.z, cab.veh.q.w]; P.sit(f.rig, f.pose, G.time.value as number, 0); P.setB(f.rig, f.pose, 'pelvis', -16, 0, 0); }; sit();
    try {
      await m.wait(.5); p.onDoor?.(false);
      // resan: taxameter, humör och tid
      const d = m.curb(B.x, B.z), km = this.km(cab.veh.pos, d), par = km * 1000 / 11.5 + 30, fare = PAY.taxi.base + km * PAY.taxi.km; let mood = 1, t = 0, hp = cab.health, v0 = cab.speed, hush = 0; const said = m.lines([[who.name, pick(HELLO).replace('{to}', nice(B.name))], ...(km > 1.2 ? [[who.name, ''], ...((): [string, string][] => { const [a, b] = pick(CHAT); return [[who.name, a], ['Cole', b]]; })()] as [string, string][] : [])].filter(l => l[1]) as [string, string][]).catch(() => {}); void said;
      const feel = (dt: number): void => { t += dt; hush -= dt; const a = Math.abs(cab.speed - v0) / Math.max(dt, 1e-3); v0 = cab.speed; const hit = hp - cab.health; hp = cab.health; if (hit > .004 || a > 26) { mood = Math.max(0, mood - (hit > .004 ? .22 + hit * 2 : .1)); if (hush < 0) { hush = 7; g.hud.talk(who.name, pick(OUCH), 2.6); } } else mood = Math.min(1, mood + dt * .004); if (g.wanted > 0) mood = Math.max(0, mood - dt * .05); m.sub = `${B.name}. ${mood > .72 ? 'Happy' : mood > .4 ? 'A little nervous' : 'Scared'}, ${t < par ? 'on time' : 'running late'}`; };
      m.ticks.push(sit, feel); await m.go(`Drive ${who.name} to their stop`, d.x, d.z, { r: 11, how: 'bil', car: cab, stop: true, dy: 7, name: B.name, sub: B.name }); this.drop(m, sit, feel);
      // framme: kunden kliver ur, betalar och går in
      m.goal('Wait', `${who.name} is getting out`); p.onDoor?.(true); const e = seatOf(cab.meta, n); cab.world((n % 2 ? -1 : 1) * (cab.meta.W / 2 + .55), 0, e[2], V); const out = { x: V.x, z: V.z }; if (f) { g.figs.remove(f); f = null; } const o = m.actor(key, who.kind, out.x, out.z, cab.yaw); Object.assign(o.fig.look, look);
      const late = clamp((t - par) / par, 0, 1), k = clamp(mood - late * .6, 0, 1), stars = clamp(1.4 + k * 3.8, 1, 5), tip = k > .35 ? fare * PAY.taxi.tip * k : 0; g.hud.talk(who.name, pick(k > .72 ? BYE.glad : k > .4 ? BYE.ok : BYE.sur), 3); await m.wait(1.1); p.onDoor?.(false); this.paid(m, 'taxi', fare, tip, stars, `Taxi to ${nice(B.name)}`);
      const w = this.side(d, B.x, B.z, 6); void m.walk(key, w.x, w.z, 1.5).then(() => m.drop(key), () => {}); let life = 40; const bye = (dt: number): void => { if ((life -= dt) < 0) { m.drop(key); this.drop(m, bye); } }; m.ticks.push(bye); await m.wait(1.4);
    } finally { if (f) g.figs.remove(f); }
  }
  // ------------------------------------------------------------ mat
  /** Coles kasse. Syns i handen till fots. */
  private carry(on: boolean): void { if (this.bag === on) return; this.bag = on; this.g.wear.special(on ? ['matkasse'] : []); }
  /** Cole trycker E vid disken. Sant = han hämtade en beställning. */
  counter(h: HotelDef): boolean { const o = this.order; if (!o || o.got || h.id !== o.id) return false; o.got = true; this.g.onSound?.('kassa'); this.g.hud.talk(nice(h.name), pick(ORDER), 3); return true; }
  private async food(m: Run): Promise<void> {
    const g = this.g, p = g.player, A = g.city.auto; if (p.mode !== 'car') { const near = g.shops.nearCar(60); if (!near) { const c = m.curb(p.pos.x, p.pos.z); m.car('jobb', 'komp', c.x, c.z, c.yaw, { color: [.72, .10, .05], dirt: .1 }); g.hud.say('There is a company car at the curb.', 5); } }
    m.ticks.push(() => this.carry(!!this.order?.got && p.mode === 'foot'));
    for (let i = 0; ; i++) {
      // en restaurang i närheten, helst inte samma två gånger
      const L: [number, number][] = []; for (const r of [900, 2500, 9000]) { A.near(p.pos.x, p.pos.z, r, (k, d) => { if (A.chain(k).kind === 'diner' && d > (i ? 60 : 25) && this.road(A.x(k), A.z(k), 90)) L.push([k, d]); }); if (L.length > 2) break; } L.sort((a, b) => a[1] - b[1]); if (!L.length) { m.goal('No restaurants here', 'Drive closer to the city'); await m.wait(8); continue; }
      const h = A.def(pick(L.slice(0, 7))[0]), [dx, dz, nx, nz] = h.door, X = dx + nx * 2.4, Z = dz + nz * 2.4; if (i) { m.goal('Waiting for the next order', 'T: phone to end your shift'); await m.wait(2.5); } g.sound?.play('telefon', null, .35, { bus: 'ui' }); this.order = { id: h.id, got: false }; const nr = 100 + Math.floor(Math.random() * 880);
      m.clear(); m.goal(`Pick up order ${nr}`, `At the counter inside ${h.name}`); g.gps.set({ x: X, z: Z, name: h.name, tag: 'uppdrag' }, p.pos.x, p.pos.z); m.points = [{ x: X, z: Z, color: '#ffb14a' }]; let up = false; const mk = (): void => { if (!up && Math.hypot(p.pos.x - X, p.pos.z - Z) < 200) { up = true; m.mark(X, Z, 1.5); } }; m.ticks.push(mk); await m.until(() => !!this.order?.got); this.drop(m, mk); m.clear();
      // till kunden medan maten är varm
      const T = this.address(X, Z, 350, 1500) ?? this.address(X, Z, 200, 4000); if (!T) { this.order = null; continue; } const who = this.person(), key = 'kund' + i, s = this.side(T.c, T.x, T.z), km = this.km({ x: X, z: Z }, T.c), par = km * 1000 / 10.5 + 55, fare = PAY.mat.base + km * PAY.mat.km; let t = 0; const heat = (dt: number): void => { t += dt; const l = par - t; m.sub = `${T.name}. ${l > 0 ? `Hot for ${Math.floor(l / 60)}:${String(Math.floor(l % 60)).padStart(2, '0')}` : 'Getting cold'}`; }; m.ticks.push(heat); this.stand(m, key, who.kind, s);
      await m.go(`Deliver to ${who.name}`, s.x, s.z, { r: 16, name: T.name, dy: 7, sub: T.name }); if (!m.folk.has(key)) m.actor(key, who.kind, s.x, s.z, s.yaw); const q: Ped = m.ped(key); m.goal(`Give the food to ${who.name}`, T.name); await m.use(`Give the food to ${who.name}`, 'Hand over the food', q.x, q.y, q.z, { r: 2.3 }); this.drop(m, heat); this.order = null; this.carry(false);
      const k = clamp(1 - Math.max(0, t - par) / par, 0, 1), stars = clamp(1.6 + k * 3.4, 1, 5); g.hud.talk(who.name, pick(k > .95 ? WARM : COLD), 3); this.paid(m, 'mat', fare, k > .3 ? fare * PAY.mat.tip * k : 0, stars, `Delivery to ${T.name}`); await m.wait(1.6); let life = 14; const bye = (dt: number): void => { if ((life -= dt) < 0) { m.drop(key); this.drop(m, bye); } }; m.ticks.push(bye);
    }
  }
}
