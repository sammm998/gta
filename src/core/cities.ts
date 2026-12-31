/** Städerna i spelet. En stad i taget är laddad; man byter genom att flyga (sidan laddas om med den nya staden). Samma siffror som i tools/map/config.py. */
export type CityId = 'vegas' | 'nyc' | 'la';
export interface CityDef {
  id: CityId; name: string; /** Går att resa till. */ open: boolean; state: string; /** Mapp under public med stadens kartdata. */ dir: string;
  /** Origo och höjden över havet vid y = 0. */ lat: number; lon: number; elev: number; /** Solens bana räknas härifrån. */ sun: [number, number]; /** Timmar efter UTC på vintern. */ utc: number;
  start: { x: number; z: number; yaw: number }; /** Havets yta, om staden ligger vid havet. */ sea: number | null; /** Hörnblock och storlek för rutnätet av block. */ grid: [number, number, number, number]; /** Gator med stora reklamskärmar: från (x, z) till (x, z), bredd åt vardera hållet, täthet 0–1, högsta höjd. */ led?: [number, number, number, number, number, number, number][]; /** Torr luft ger klarare himmel (1 = öken). */ dry: number;
}
export const CITIES: Record<CityId, CityDef> = {
  vegas: { id: 'vegas', name: 'Las Vegas', open: true, state: 'Nevada', dir: 'world', lat: 36.11478, lon: -115.17279, elev: 630, sun: [36.17, -115.14], utc: 8, start: { x: -33.6, z: 156.5, yaw: 2.75 }, sea: null, grid: [-62, -49, 147, 90], dry: 1 },
  nyc: { id: 'nyc', name: 'New York', open: true, state: 'New York', dir: 'nyc', lat: 40.758, lon: -73.9855, elev: 0, sun: [40.71, -74.0], utc: 5, start: { x: 27, z: -73, yaw: Math.PI }, sea: -.6, grid: [-13, -29, 36, 53], dry: .25, led: [[-112, 205, 101, -256, 84, 1, 58], [-135, 233, -396, 55, 40, .55, 24], [-1030, 1015, -985, 860, 60, .4, 16]] },
  la: { id: 'la', name: 'Los Angeles', open: true, state: 'California', dir: 'la', lat: 34.1016, lon: -118.3387, elev: 0, sun: [34.05, -118.25], utc: 8, start: { x: -204, z: -4.4, yaw: Math.PI }, sea: -.4, grid: [-38, -14, 65, 56], dry: .55, led: [[-260, 0, 330, 0, 46, .4, 14]] },
};
const ok = (s: unknown): s is CityId => typeof s === 'string' && s in CITIES;
/** Vilken stad gäller? Sidan: adressen (?city=nyc) eller senaste valet. Arbetartrådar: trådens namn. Prov: STAD. */
function pick(): CityId {
  const g = globalThis as { document?: unknown; name?: string; location?: { search: string }; localStorage?: Storage; process?: { env?: Record<string, string> } };
  if (g.document === undefined) { const n = g.name, e = g.process?.env?.STAD; return ok(n) ? n : ok(e) ? e : 'vegas'; }
  const q = new URLSearchParams(g.location?.search ?? '').get('city'); if (ok(q)) return q; try { const s = g.localStorage?.getItem('nm-city'); if (ok(s)) return s; } catch { /* lagringen är avstängd */ } return 'vegas';
}
export const CITY: CityDef = CITIES[pick()], VEGAS = CITY.id === 'vegas';
/** Adressen till en fil med stadens kartdata. */
export const geodata = (p: string): string => `/${CITY.dir}/${p}`;
/** Nästa gång sidan laddas gäller den här staden. */
export function choose(id: CityId): void { try { localStorage.setItem('nm-city', id); } catch { /* adressen får räcka */ } }
