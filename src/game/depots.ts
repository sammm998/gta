/** Brandstationernas uppställningsplatser: x, z, riktning. src/data/brand.json skapas av tools/map/larm.py ur OpenStreetMap. */
import D from '../data/brand.json'; import { CITY } from '../core/cities';
export const FIRE = D[CITY.id] as unknown as [number, number, number][][];
