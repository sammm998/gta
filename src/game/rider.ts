/** Hjälmen sitter på huvudet: följer benet när figuren har räknats ut. */
import { Matrix4 } from 'three/webgpu'; import type { Fig, Figures } from '../gfx/figures'; import type { Veh } from '../gfx/vehicles';
const M = new Matrix4();
export function onBone(F: Figures, f: Fig, v: Veh, bone: string, x: number, y: number, z: number): void { F.matrix(f, bone, M); const i = f.rig.idx[bone]! * 3, B = f.rig.bind; v.pos.set(B[i]! + x, B[i + 1]! + y, B[i + 2]! + z).applyMatrix4(M); v.q.setFromRotationMatrix(M); }
export const wearHelmet = (F: Figures, f: Fig, v: Veh): void => onBone(F, f, v, 'head', 0, .068, .016);
