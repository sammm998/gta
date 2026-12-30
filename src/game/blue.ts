/** Fordon med blåljus: namn i spelet och färger. Vit ambulans med röd rand, röd brandbil. */
import type { Veh } from '../gfx/vehicles';
export const BLUE: Record<string, string> = { polis: 'police car', ambulans: 'ambulance', brandbil: 'fire truck', polisheli: 'police helicopter' };
export const PAINTED: Record<string, Partial<Veh>> = { ambulans: { color: [.74, .74, .72], color2: [.42, .012, .012] }, brandbil: { color: [.40, .010, .010], color2: [.40, .010, .010] } };
