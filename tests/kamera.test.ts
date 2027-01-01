import { describe, expect, it } from 'vitest'; import { PerspectiveCamera, Vector3 } from 'three'; import { Cam } from '../src/game/camera';
/* Kameran ska inte hamna inne i en bil som stannat bakom ryggen. */
const bil = (x: number, z: number, yaw: number, o: object = {}) => ({ yaw, meta: { kind: 'bil', W: 1.9, front: 2.3, rear: -2.3, top: 1.5, ...o }, veh: { pos: new Vector3(x, 0, z) } });
describe('kameran och bilarna', () => {
  const C = new Cam(new PerspectiveCamera() as never, {} as never), D = (yaw: number, p = 0) => new Vector3(Math.sin(yaw) * Math.cos(p), Math.sin(p), Math.cos(yaw) * Math.cos(p)), P = new Vector3(0, 1.52, 0);
  it('stannar framför bilen bakom ryggen', () => { C.bilar = () => [bil(0, -5, 0, { top: 1.8 })] as never; expect(C.hinder(P, D(0), 2.9, null)).toBeCloseTo(2.58, 2); C.bilar = () => [bil(0, -3.2, Math.PI / 2, { top: 1.8 })] as never; expect(C.hinder(P, D(0), 2.9, null)).toBeCloseTo(3.2 - .95 - .12, 2); });
  it('bilar åt sidan, framför, låga bilar under kameran och motorcyklar räknas inte', () => { C.bilar = () => [bil(3, -3, 0), bil(0, 4, 0), bil(0, -4, 0, { top: 1.2 }), bil(0, -3, 0, { kind: 'mc' })] as never; expect(C.hinder(P, D(0), 2.9, null)).toBe(2.9); });
  it('står man på eller i bilen händer inget', () => { C.bilar = () => [bil(0, 0, 0, { top: 2 })] as never; expect(C.hinder(P, D(.4), 2.9, null)).toBe(2.9); });
});
