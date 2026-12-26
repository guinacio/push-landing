// Where you are standing. Each stop has a place to stand and something to look at, and between two stops you look where you are going.
import * as THREE from 'three';
import { Scroll } from './scroll.js';

const D = 180 / Math.PI, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
// position, point looked at, field of view for the part of the screen the sheet leaves free
const PLACES = [
  [[0, 1.55, 1.95], [0, 1.52, -8], 56],
  [[2.55, 1.60, -3.9], [-4.6, 2.65, -10.2], 52],
  [[-2.6, 1.55, -14.8], [4.6, 1.55, -19.6], 50],
  [[2.95, 1.50, -22.9], [-5.2, 3.85, -29.4], 62],
  [[-2.4, 1.60, -34.6], [4.9, 2.0, -39.6], 54],
  [[2.0, 1.60, -45.0], [-5.6, 2.0, -49.6], 50],
  [[1.9, 1.52, -56.9], [5.4, 1.25, -59.3], 46],
  [[1.7, 1.55, -65.2], [-5.6, 2.05, -69.6], 52],
  [[1.9, 1.55, -74.6], [-5.8, 1.50, -79.3], 48],
  [[-2.4, 1.60, -84.8], [4.8, 2.1, -89.6], 54],
  [[-.9, 1.62, -101.5], [.5, 4.4, -80], 62],
  [[-1.5, 9.5, -107], [0, 9.2, -70], 60],
].map(([p, l, f]) => ({ p: new THREE.Vector3(...p), l: new THREE.Vector3(...l), f }));

const a = new THREE.Vector3(), b = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
export class Walk extends Scroll {
  constructor(sections, still) {
    super(sections, still); this.cam = new THREE.PerspectiveCamera(50, 1, .06, 420); this.eye = new THREE.PerspectiveCamera(50, 1.5, .06, 420);
    this.look = new THREE.Vector2(); this.t = 0; this.free = [1, 1, 1, 1]; this.leaf = 1;         // leaf: which half of the door you leave by, -1 left, 1 right
  }
  // W, H: the window. free: the rectangle the sheet does not cover.
  layout(W, H, free) { this.W = W; this.H = H; this.free = free; this.measure(); }
  // tram, tram4: where the nearest tram is now, and where it will be when the drawing comes true
  tick(dt, pointer) {
    this.t += dt; this.step(dt);
    if (!this.still) { this.look.x += ((pointer?.x ?? 0) - this.look.x) * (1 - Math.exp(-dt * 3)); this.look.y += ((pointer?.y ?? 0) - this.look.y) * (1 - Math.exp(-dt * 3)); }
    this.place(this.cam, this.k, this.W / this.H, this.free, 1);
  }
  place(cam, k, aspect, free, alive = 0) {
    const n = PLACES.length - 1, i = Math.min(n, Math.floor(k)), j = Math.min(n, i + 1), f = k - i, A = PLACES[i], B = PLACES[j];
    cam.position.lerpVectors(A.p, B.p, f); a.copy(A.l).sub(A.p).normalize(); b.copy(B.l).sub(B.p).normalize(); a.lerp(b, f);
    const mid = Math.sin(Math.PI * f), ahead = i >= 9 ? 0 : mid; if (i === 9) { a.x += mid * .9; } a.addScaledVector(b.set(0, .05, -1), ahead * .9).normalize();
    if (k < 1) { const x = this.leaf * .56; cam.position.x = A.p.x + (x - A.p.x) * smooth(0, .20, f) + (B.p.x - x) * smooth(.46, 1, f); }      // out through the leaf that opened, not through the wall
    const tram = alive ? this.tram : this.tram4; if (tram) { const [tx, tz] = tram, d = Math.hypot(Math.max(0, Math.abs(cam.position.z - tz) - 4.3), 0), near = 1 - smooth(0, 3.5, d), x = cam.position.x - tx * (Math.abs(tz) < 8 ? 1 : 0); if (near > 0 && Math.abs(x) < 1.8) cam.position.x += ((x < 0 ? -1.8 : 1.8) - x) * near; }      // mind the tram
    if (alive && !this.still) { const s = this.t, m = mid; cam.position.x += this.look.x * .16 + Math.sin(s * .43) * .018; cam.position.y += -this.look.y * .07 + Math.sin(s * .61) * .012 + Math.abs(Math.sin(k * 21)) * .035 * m; a.x += Math.sin(s * .37) * .0025; a.y += Math.sin(s * .53) * .002; }
    cam.up.copy(up); b.copy(cam.position).add(a); cam.lookAt(b);
    // field of view belongs to the free part of the screen; the rest of the picture carries on underneath the sheet
    const fov = A.f + (B.f - A.f) * f; let v = Math.tan(fov / 2 / D); const W = this.W, H = this.H;
    if (free) { const [x0, y0, x1, y1] = free, fw = x1 - x0, fh = y1 - y0, asp = fw / fh; if (asp < 1.05) v *= Math.min(1.42, 1.05 / asp); this.v = v; this.vAsp = asp; cam.fov = 2 * Math.atan(v * H / fh) * D; cam.aspect = W / H; cam.setViewOffset(W, H, W / 2 - (x0 + x1) / 2, H / 2 - (y0 + y1) / 2, W, H); }
    else { cam.fov = 2 * Math.atan((this.v || v) * Math.max(clamp(1 - (aspect - 1.9) * .32, .66), Math.min(1.25, (this.vAsp || aspect) / aspect)) * .94) * D; cam.aspect = aspect; }
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(); return cam;
  }
}
