/** Riktig plan spegel: ritar rummet en gång till från andra sidan glaset. Allt bakom spegelplanet klipps bort i rumsmaterialen (ROOM.mir). */
import { HalfFloatType, Mesh, MeshBasicNodeMaterial, PerspectiveCamera, PlaneGeometry, RenderTarget, Vector2, Vector3, type Scene, type WebGPURenderer } from 'three/webgpu'; import { screenUV, texture } from 'three/tsl';
const n = new Vector3(), o = new Vector3(), v = new Vector3(), t = new Vector3(), sz = new Vector2();
export class Mirror {
  readonly mesh: Mesh; readonly rt = new RenderTarget(8, 8, { type: HalfFloatType }); readonly cam = new PerspectiveCamera();
  constructor(w: number, h: number) { const m = new MeshBasicNodeMaterial({ fog: false }); m.colorNode = (texture(this.rt.texture, screenUV.flipX()) as never as { mul(k: number): never }).mul(.92); this.mesh = new Mesh(new PlaneGeometry(w, h), m); this.mesh.visible = false; }
  render(r: WebGPURenderer, scene: Scene, c: PerspectiveCamera, scale = .6): void {
    this.mesh.updateWorldMatrix(true, false); o.setFromMatrixPosition(this.mesh.matrixWorld); n.set(0, 0, 1).transformDirection(this.mesh.matrixWorld); v.setFromMatrixPosition(c.matrixWorld); if (t.subVectors(v, o).dot(n) < 0) return; r.getDrawingBufferSize(sz); const W = Math.max(8, Math.round(sz.x * scale)), H = Math.max(8, Math.round(sz.y * scale)); if (this.rt.width !== W || this.rt.height !== H) this.rt.setSize(W, H);
    const V = this.cam; V.fov = c.fov; V.aspect = c.aspect; V.near = c.near; V.far = c.far; V.updateProjectionMatrix(); const d = t.dot(n); V.position.copy(v).addScaledVector(n, -2 * d); const look = new Vector3(0, 0, -1).transformDirection(c.matrixWorld), up = new Vector3(0, 1, 0).transformDirection(c.matrixWorld); look.addScaledVector(n, -2 * look.dot(n)); up.addScaledVector(n, -2 * up.dot(n)); V.up.copy(up); V.lookAt(look.add(V.position)); V.updateMatrixWorld(); const tone = r.toneMapping, old = r.getRenderTarget(), mrt = r.getMRT(); this.mesh.visible = false; r.toneMapping = 0; r.setMRT(null); r.setRenderTarget(this.rt); r.render(scene, V); r.setRenderTarget(old); r.setMRT(mrt); r.toneMapping = tone; this.mesh.visible = true;
  }
  dispose(): void { this.rt.dispose(); this.mesh.geometry.dispose(); }
}
