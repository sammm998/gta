/** Instansfält: tusentals träd och saker ritas med få anrop. Väljer detaljnivå och döljer det som inte syns. */
import { Frustum, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, type PerspectiveCamera, Sphere, Vector3 } from 'three/webgpu';
import type { Lods } from '../gfx/models'; import { withInst } from '../gfx/models';
interface Kind { lods: Lods; dist: number[]; rad: number; h: number; max: number; mesh: InstancedMesh[][]; ai: InstancedBufferAttribute[]; n: number[]; /** kännetecken för vilka saker som visas: samma tal = inget att skicka om */ sig: number[]; was: number[]; cells: Map<string, Float32Array>; cast: number }
/** Data per instans: x, y, z, rot, skala, a, b, c (aI = [a, b, c, skala]). */
export const FS = 8;
export class Field {
  readonly group = new Group(); private kinds = new Map<string, Kind>(); private fr = new Frustum(); private m = new Matrix4(); private s = new Sphere(); private last = new Matrix4(); private dirty = true; tick = 0; /** Fler fält som väljs om samtidigt (gravstenar). */ extra?: (cam: PerspectiveCamera) => void;
  constructor() { this.group.name = 'fält'; }
  add(name: string, lods: Lods, dist: number[], rad: number, h: number, max: number, cast = 90): void {
    const k: Kind = { lods, dist, rad, h, max, mesh: [], ai: [], n: lods.map(() => 0), sig: lods.map(() => 0), was: lods.map(() => -1), cells: new Map(), cast };
    lods.forEach((L, i) => { const ai = new InstancedBufferAttribute(new Float32Array(max * 4), 4); k.ai.push(ai); const im = L.map(p => { const e = new InstancedMesh(withInst(p.geo, ai), p.mat, max); e.frustumCulled = false; e.count = 0; e.castShadow = i < 2; e.receiveShadow = true; e.matrixAutoUpdate = false; e.name = name + i; this.group.add(e); return e; }); for (const e of im.slice(1)) e.instanceMatrix = im[0]!.instanceMatrix; const mx = im[0]!.instanceMatrix; mx.clone = () => mx; /* sakerna står still: förra rutans läge är samma buffert */ k.mesh.push(im); }); this.kinds.set(name, k); this.dirty = true;
  }
  has(n: string): boolean { return this.kinds.has(n); }
  set(kind: string, cell: string, d: Float32Array | null): void { const k = this.kinds.get(kind); if (!k) return; if (d && d.length) k.cells.set(cell, d); else k.cells.delete(cell); this.dirty = true; }
  drop(cell: string): void { for (const k of this.kinds.values()) k.cells.delete(cell); this.dirty = true; }
  touch(): void { this.dirty = true; }
  update(cam: PerspectiveCamera, q = 1): void {
    this.tick++; const v = cam.matrixWorld.elements, l = this.last.elements; let df = 0; for (let i = 0; i < 12; i++) df += Math.abs(v[i]! - l[i]!) * 5; for (let i = 12; i < 15; i++) df += Math.abs(v[i]! - l[i]!) * .16; /* urvalet görs med marginal runt bilden, så att det räcker att göra om det när man vridit sig några grader eller gått några meter */ if (!this.dirty && df < 1) return; const fresh = this.dirty; this.dirty = false; this.last.copy(cam.matrixWorld); this.extra?.(cam);
    this.fr.setFromProjectionMatrix(this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth); const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, f = (cam.projectionMatrix.elements[5]! / 1.8) * q;
    for (const k of this.kinds.values()) {
      k.n.fill(0); k.sig.fill(7); let ci = 0; const far = k.dist[k.lods.length - 1]! * f, D = k.dist.map(d => (d * f) ** 2);
      for (const [cell, d] of k.cells) { ci += 7919; const c = cell.indexOf('_'); if (c > 0) { const X = (+cell.slice(0, c) + .5) * 500, Z = (+cell.slice(c + 1) + .5) * 500; if (Math.abs(X - cx) > far + 270 || Math.abs(Z - cz) > far + 270) continue; }
        for (let i = 0; i < d.length; i += FS) { const x = d[i]!, y = d[i + 1]!, z = d[i + 2]!, s = d[i + 4]!, dx = x - cx, dz = z - cz, dy = y - cy, q2 = dx * dx + dz * dz + dy * dy; let L = 0; while (L < D.length && q2 > D[L]!) L++; if (L >= k.lods.length) continue; const n = k.n[L]!; if (n >= k.max) continue; if (q2 > k.cast * k.cast) { this.s.center.set(x, y + k.h * s * .5, z); this.s.radius = k.rad * s + 7 + Math.sqrt(q2) * .13; if (!this.fr.intersectsSphere(this.s)) continue; }
          const M = k.mesh[L]![0]!.instanceMatrix.array as Float32Array, o = n * 16, r = d[i + 3]!, a = Math.cos(r) * s, b = Math.sin(r) * s; M[o] = a; M[o + 1] = 0; M[o + 2] = -b; M[o + 3] = 0; M[o + 4] = 0; M[o + 5] = s; M[o + 6] = 0; M[o + 7] = 0; M[o + 8] = b; M[o + 9] = 0; M[o + 10] = a; M[o + 11] = 0; M[o + 12] = x; M[o + 13] = y; M[o + 14] = z; M[o + 15] = 1; const A = k.ai[L]!.array as Float32Array; A[n * 4] = d[i + 5]!; A[n * 4 + 1] = d[i + 6]!; A[n * 4 + 2] = d[i + 7]!; A[n * 4 + 3] = s; k.n[L] = n + 1; k.sig[L] = Math.imul(k.sig[L]!, 31) + ci + i | 0; } }
      k.mesh.forEach((ms, L) => { const n = k.n[L]!; for (const e of ms) { e.count = n; e.visible = n > 0; } if (n && (k.sig[L] !== k.was[L] || fresh)) { k.was[L] = k.sig[L]!; const im = ms[0]!.instanceMatrix; im.clearUpdateRanges(); im.addUpdateRange(0, n * 16); im.needsUpdate = true; const a = k.ai[L]!; a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; } });
    }
  }
  /** Alla instanser av en sort nära en punkt (för krockar och fotgängare). */
  near(kind: string, x: number, z: number, r: number, f: (d: Float32Array, i: number) => void): void { const k = this.kinds.get(kind); if (!k) return; for (const d of k.cells.values()) for (let i = 0; i < d.length; i += FS) if (Math.abs(d[i]! - x) < r && Math.abs(d[i + 2]! - z) < r) f(d, i); }
}
void Vector3;
