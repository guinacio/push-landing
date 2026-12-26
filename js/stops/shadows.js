// What a Shadow stands over cannot be drawn. The umbrella is on the street; on the sheet there is only a gap.
import * as THREE from 'three';
let app; const at = new THREE.Vector3(3.2, 2.35, -38.2), to = at.clone();
export default {
  setup(a) { app = a; this.o = 0; this.open = false; },
  act() { this.set(!this.open); },
  set(b) { this.open = b; app.play('umbrella', { pos: [at.x, at.y, at.z] }); const w = app.sheet.words[4].querySelector('.act'); w.firstChild.textContent = b ? 'Close it' : 'Open an umbrella'; app.sheet.rings(); if (b) { app.tick('shadows'); app.note('umbrella'); app.say('shadows', 'Blank. The sheet has no idea, and neither have we.'); } else app.say('shadows', 'There it all is again.'); },
  aim(ray, e) { if (!ray) { return; } const l = 5.3; to.copy(ray.direction).multiplyScalar(l).add(ray.origin); to.x = Math.min(5.4, to.x); to.y = Math.max(1.45, Math.min(3.0, to.y + .25)); },
  tap() { this.set(!this.open); },
  leave() { this.gone = true; if (this.open) this.set(false); app.say('shadows', ''); },
  tick(dt, t, here) { this.o += ((this.open ? 1 : 0) - this.o) * (1 - Math.exp(-dt * 11)); if (this.open && !app.pointer) to.set(3.2 + Math.sin(t * .4) * .3, 2.3, -38.2 + Math.sin(t * .3) * .8); at.lerp(to, 1 - Math.exp(-dt * 7)); const D = app.street.dry; D.set(at.x, at.z, this.open ? .95 * this.o : 0, at.y); if (here || this.o > .01) app.sound?.shelter?.(this.o * .85); },
  pose(t, paper) { if (paper || (this.o < .02 && app.here !== 4)) return; const sw = Math.sin(t * 1.3) * .05; app.cast.umbrella.put(at.x, at.y, at.z, 1.7, sw, 0, .06 + sw * .5, 1, .035, .035, .045, .08 + .92 * this.o); },
  before(t2, v) { this.on = app.walk.bound === 4 && this.o > .05 && !v.past; if (!this.on) app.ink.u.uHole.value.z = 0; },
  notes(s, pt, t, cam) { if (!this.on) return; const a = pt(at.x, at.y - .35, at.z), b = pt(at.x, at.y + .55, at.z); if (!a) return; this.r = Math.max(.12, Math.abs(a[1] - b[1]) / s.h * .95) * this.o; app.ink.u.uHole.value.set(a[0] / s.w, 1 - a[1] / s.h, this.r); s.write('?', a[0] - 7, a[1] + 14, 48); },
};
