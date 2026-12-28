/** Slumpade men trovärdiga färger på kläder och hår. Texturerna är ljusa och färgas här. */
import type { Look } from './figures'; import { lin } from './worldmat';
type V3 = [number, number, number]; const T = ['e9e6df', '20242c', '5b6f8c', '8a2f2f', '2f4b3a', 'c8b48e', '3b3f47', '9db4c8', 'd7a45a', '6a4a6e', 'b9bcc0', '1d3557', 'a65a3a', 'd9c9c0', '4e6b5a', '101114', 'e8e8ea', '7a8f6a'], B = ['2a3448', '1b1c20', '8f8468', '3d4a5f', '5a5148', 'b8ab90', '22252b', '46505f', '6e6353'], H = ['120d0a', '1c120c', '2e1c10', '4a2f1a', '0c0b0b', '6b4524', '8f6a3c', '3a2a20', 'b48c54', '5b5652', '171210'], S = ['f0f0f0', '141416', '4a3524', '8a8a8c', '2a2c33', 'b9b2a6'];
const c = (h: string, k = 1): V3 => lin(h).map(v => Math.min(1.4, v * k)) as V3;
export const STAFF = new Set(['m5', 'v1', 'v2', 'rosa', 'w3', 'w7', 'cop', 'copf', 'mara', 'mara_tee', 'mara_suit', 'mara_sport']);
export function look(kind: string, r: () => number): Look { const p = (a: string[]) => a[Math.floor(r() * a.length)]!; const hair = c(p(H), 2.2); if (kind.startsWith('mara')) return {}; if (STAFF.has(kind)) return { hair }; return { top: c(p(T), 1.25), bottom: c(p(B), 1.5), hair, shoes: c(p(S), 1.1) }; }
