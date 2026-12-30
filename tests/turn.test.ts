import { describe, expect, it } from 'vitest';
import { arcs, type Arc } from '../src/game/turn';
const WB = 2.9, LOCK = .58;
/** Kör bågarna i småsteg och ger slutläget, eller null om bilen slår i. */
const drive = (L: Arc[], x: number, z: number, a: number, free: (x: number, z: number, a: number) => boolean) => { for (const q of L) for (let s = 0; s < q.len; s += .1) { a += q.dir * .1 * Math.tan(q.k * LOCK) / WB; x += Math.sin(a) * q.dir * .1; z += Math.cos(a) * q.dir * .1; if (!free(x, z, a)) return null; } return { x, z, a }; };
/** Gata längs z med halva bredden h; bilen är tre cirklar framför bakaxeln. */
const street = (h: number, poles: [number, number][] = []) => (x: number, z: number, a: number): boolean => [-.1, 1.4, 2.9].every(p => { const X = x + Math.sin(a) * p, Z = z + Math.cos(a) * p; return Math.abs(X) < h - 1.05 && poles.every(([u, v]) => Math.hypot(X - u, Z - v) > 1.25); });
const mot = (e: { x: number; z: number; a: number }, gx: number, gz: number) => Math.abs(Math.atan2(Math.sin(Math.atan2(gx - e.x, gz - e.z) - e.a), Math.cos(Math.atan2(gx - e.x, gz - e.z) - e.a)));
describe('vända i trånga gator', () => {
  for (const w of [9, 10, 12, 16]) it(`gata på ${w} m`, () => { const f = street(w / 2), L = arcs(-2, 0, 0, WB, 2, -30, f); expect(L).not.toBeNull(); const e = drive(L!, -2, 0, 0, street(w / 2 + .15)); expect(e).not.toBeNull(); expect(mot(e!, 2, -30)).toBeLessThan(.5); expect(L!.length).toBeLessThanOrEqual(5); });
  it('en bred plan kräver bara ett svep', () => { expect(arcs(0, 0, 0, WB, 0, -40, street(30))!.length).toBe(1); });
  it('undviker stolpar', () => { const P: [number, number][] = [[3.6, 5], [-3.6, 7], [3.6, -6]], L = arcs(-2, 0, 0, WB, 2, -30, street(5, P)); expect(L).not.toBeNull(); expect(drive(L!, -2, 0, 0, street(5.15, P.map(([a, b]) => [a * 1.03, b])))).not.toBeNull(); });
  it('börjar inte åt hållet där det tog stopp', () => { expect(arcs(-2, 0, 0, WB, 2, -30, street(5), 1)![0]!.dir).toBe(-1); expect(arcs(-2, 0, 0, WB, 2, -30, street(5), -1)![0]!.dir).toBe(1); });
  it('instängd bil ger ingen lösning', () => { expect(arcs(0, 0, 0, WB, 0, -30, () => false)).toBeNull(); });
});
