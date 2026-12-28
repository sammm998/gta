/** Skydd mot ogiltiga tal i bilden. En enda bildpunkt som blir NaN sprids av kantutjämningen och glöden tills hela skärmen är svart.
 *  Grafikkort får anta att sådana tal aldrig finns (Apple gör det), så en vanlig jämförelse kan räknas bort. Därför läses bitarna i talet i stället. */
import { floatBitsToUint, safeHalfFloat, select, uint, uvec2, uvec4, vec2, vec4 } from 'three/tsl';
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any;
/** Färg: NaN och negativt blir 0, för stort blir 65504 (störst i en halvflyttalsbild). */
export const clean = (c: N): N => { const v = vec4(c).toVar(), b = (floatBitsToUint as N)(v) as N; return select(b.lessThan(uvec4(0x477fe001)), v, select(b.lessThanEqual(uvec4(0x7f800000)), vec4(65504), vec4(0))); };
/** Rörelse per bildpunkt: får vara negativ. */
export const cleanMove = (c: N): N => { const v = vec2(c.x, c.y).toVar(), b = (floatBitsToUint as N)(v).bitAnd(uvec2(0x7fffffff)) as N; return select(b.lessThan(uvec2(uint(0x47000000))), v, vec2(0)); };
/** Kantutjämningen och glöden i three använder safeHalfFloat, som jämför på vanligt sätt. Byt ut dess innehåll mot bitprovet. */
export function patchClean(): void { const f = safeHalfFloat as unknown as { shaderNode?: { jsFunc: (a: N[]) => N } }; if (f.shaderNode) f.shaderNode.jsFunc = ([c]) => clean(c); else console.error('safeHalfFloat kunde inte bytas'); }
