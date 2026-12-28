/** Skjutbanans mått i vapenaffären (meter, lokalt i rummet): samma siffror i ritningen och i spelet. */
export const RANGE = { /** rummets djup */ D: 30, /** glasväggen */ glass: 12.6, /** bordet man skjuter över */ table: 15.6, lanes: 5, w: 3, x: (i: number): number => (i - 2) * 3, /** så långt fram tavlan kan stå, från bordet */ far: [6.5, 10, 13.2] as const, /** höjd på tavlans mitt */ y: 1.42 };
/** Poäng för ett skott på tavlan: dx, dy från mitten i meter. 0 = bom. */
export const ring = (dx: number, dy: number): number => { if (Math.abs(dx) > .25 || Math.abs(dy) > .37) return 0; const r = Math.hypot(dx, dy); return r < .03 ? 10 : r > .27 ? 4 : 9 - Math.min(4, Math.floor((r - .03) / .05)); };
