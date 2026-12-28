/** Vapnens egenskaper. Alla namn är påhittade. Skada 1 = en människas hela hälsa. */
export interface Arm {
  id: string; name: string; info: string; price: number; kind: 'skjut' | 'el' | 'slag';
  /** skott i magasinet */ mag: number; ammo: string; /** håll in för att skjuta flera */ auto: boolean; /** sekunder mellan skotten */ gap: number;
  dmg: number; /** meter där skadan börjar avta */ far: number; range: number;
  /** spridning i grader från höften och med siktet */ wide: number; tight: number; /** rekyl i grader */ kick: number; pellets: number;
  /** laddtid; single = en patron i taget */ load: number; single?: boolean; snd: string; /** hörs så här långt */ loud: number; /** kikarsiktets bildvinkel */ scope?: number; /** räckvidd för slag */ reach?: number;
}
const S = (id: string, name: string, info: string, price: number, o: Partial<Arm>): Arm => ({ id, name, info, price, kind: 'skjut', mag: 1, ammo: '', auto: false, gap: .2, dmg: .4, far: 40, range: 160, wide: 2.4, tight: .5, kick: 1, pellets: 1, load: 1.6, snd: '', loud: 70, ...o });
export const ARMS: Arm[] = [
  S('kniv', 'Ridgeback field knife', 'Carbon steel, 5.5 inches', 65, { kind: 'slag', gap: .46, dmg: .44, reach: 1.15, loud: 0 }),
  S('bat', 'Dust Devil bat', 'Ash, 33 inches', 45, { kind: 'slag', gap: .74, dmg: .5, reach: 1.5, loud: 0 }),
  S('kofot', 'Crowbar', 'Forged steel, 28 inches', 28, { kind: 'slag', gap: .66, dmg: .46, reach: 1.4, loud: 0 }),
  S('elpistol', 'Zapp X stun gun', 'Knocks someone out for five seconds. Range 23 feet.', 390, { kind: 'el', mag: 1, ammo: 'am_el', gap: .5, dmg: 0, far: 7.5, range: 7.5, wide: 1.5, tight: .5, kick: .3, load: 1.3, snd: 'elpistol', loud: 12 }),
  S('pistol', 'Calder 9', 'Pistol, 9 mm, 15 rounds', 540, { mag: 15, ammo: 'am_9', gap: .15, dmg: .36, far: 35, range: 160, wide: 2.4, tight: .45, kick: 1.1, load: 1.5, snd: 'skott_9', loud: 75 }),
  S('revolver', 'Sagebrush .357', 'Stainless revolver, 6 rounds', 690, { mag: 6, ammo: 'am_357', gap: .40, dmg: .72, far: 45, range: 190, wide: 2.8, tight: .4, kick: 2.7, load: 2.7, snd: 'skott_357', loud: 90 }),
  S('kpist', 'Vesper K7', 'Submachine gun, 9 mm, 30 rounds', 1650, { mag: 30, ammo: 'am_9', auto: true, gap: .074, dmg: .25, far: 40, range: 170, wide: 3.2, tight: .9, kick: .52, load: 1.9, snd: 'skott_9k', loud: 75 }),
  S('hagel', 'Boulder 12', 'Pump shotgun, 6 shells', 880, { mag: 6, ammo: 'am_12', gap: .86, dmg: .17, far: 12, range: 60, wide: 3.4, tight: 2.4, kick: 3.8, pellets: 9, load: .55, single: true, snd: 'skott_12', loud: 95 }),
  S('gevar', 'Redstone R5', 'Semi-automatic rifle, 5.56 mm, 30 rounds', 1900, { mag: 30, ammo: 'am_556', gap: .12, dmg: .5, far: 170, range: 500, wide: 3.4, tight: .22, kick: 1.15, load: 2.0, snd: 'skott_556', loud: 110 }),
  S('prick', 'Longview 308', 'Bolt-action rifle with scope, 5 rounds', 2600, { mag: 5, ammo: 'am_308', gap: 1.3, dmg: 1.3, far: 600, range: 1000, wide: 5, tight: .02, kick: 3.2, load: 2.6, snd: 'skott_308', loud: 130, scope: 9 })
];
const M = new Map(ARMS.map(a => [a.id, a])); export const arm = (id: string): Arm | undefined => M.get(id);
/** Askar med patroner: vara, namn, antal i asken, pris. */
export const AMMO: Record<string, { name: string; n: number; price: number }> = { am_9: { name: '9 mm rounds', n: 50, price: 18 }, am_357: { name: '.357 rounds', n: 50, price: 32 }, am_12: { name: 'Shotgun shells', n: 25, price: 16 }, am_556: { name: '5.56 mm rounds', n: 60, price: 34 }, am_308: { name: '.308 rounds', n: 20, price: 38 }, am_el: { name: 'Stun gun cartridges', n: 5, price: 45 } };
/** Skadan på ett visst avstånd. */
export const damageAt = (a: Arm, d: number, head = false): number => d > a.range ? 0 : a.dmg * (d <= a.far ? 1 : Math.max(.3, 1 - (d - a.far) / (a.range - a.far) * .7)) * (head ? 2.6 : 1);
/** Fyller magasinet ur väskan. Ger [skott i magasinet, kvar i väskan]. */
export const refill = (a: Arm, now: number, bag: number): [number, number] => { const k = Math.min(a.single ? 1 : a.mag - now, a.mag - now, bag); return [now + k, bag - k]; };
