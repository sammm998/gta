/** Luckor, matvagnar, spelstånd och bänkar som hör till ett landmärke (piren). Landmärket lägger in dem när det byggs, src/game/outside.ts frågar när man står där. Lägen i världens koordinater. */
export interface Serve { x: number; y: number; z: number; r: number; name: string; sub: string; /** nyckel i MENU i outside.ts */ menu?: string; /** spelstånd: 0–4, se MIDWAY i life.ts */ spel?: number }
export const SERVE: Serve[] = []; /** sitsens mitt, sitsens höjd, blickens riktning */ export const SITS: [number, number, number, number][] = [];
