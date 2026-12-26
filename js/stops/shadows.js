// What a Shadow stands over cannot be drawn. An umbrella waits for you in a tin by the door; the sheet only draws the tin.
import * as THREE from 'three';
const TIN = [4.92, .145, -38.40], HOME = new THREE.Vector3(TIN[0] + .03, .78, TIN[2]), Zup = new THREE.Vector3(0, 0, 1), Side = new THREE.Vector3(1, 0, 0), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), RED = [.50, .030, .022]; let app; const at = HOME.clone(), to = HOME.clone();
const smooth = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
export default {
  setup(a) { app = a; this.o = 0; this.open = false; this.lift = 0; a.street.pool('brollystand', 1, .5); },
  act() { this.set(!this.open); },
  set(b) { this.open = b; if (b) to.set(3.2, 2.3, -38.2); app.play('umbrella', { pos: [at.x, at.y, at.z] }); const w = app.sheet.words[4].querySelector('.act'); w.firstChild.textContent = b ? 'Close it' : 'Open an umbrella'; app.sheet.rings(); if (b) { app.tick('shadows'); app.note('umbrella'); app.say('shadows', 'Blank. The sheet has no idea, and neither have we.'); } else app.say('shadows', 'There it all is again.'); },
  aim(ray, e) { const v = document.getElementById('view'); if (!ray) { this.hot = false; v.style.cursor = ''; return; } if (!this.open) { const c = HOME.clone().setY(.95); this.hot = ray.distanceSqToPoint(c) < .30; v.style.cursor = this.hot ? 'pointer' : ''; return; } const l = 5.3; to.copy(ray.direction).multiplyScalar(l).add(ray.origin); to.x = Math.min(5.4, to.x); to.y = Math.max(1.45, Math.min(3.0, to.y + .25)); },
  consider(n) { this.maybe = !!n; },
  tap(ray) { this.set(!this.open); if (this.open) this.aim(ray); },
  leave() { this.gone = true; this.hot = this.maybe = false; document.getElementById('view').style.cursor = ''; if (this.open) this.set(false); app.say('shadows', ''); },
  tick(dt, t, here) {
    this.o += ((this.open ? 1 : 0) - this.o) * (1 - Math.exp(-dt * (this.open ? 8 : 11))); if (this.open && !app.pointer && !app.still) to.set(3.2 + Math.sin(t * .4) * .3, 2.3, -38.2 + Math.sin(t * .3) * .8);
    // it lifts its head when you think of it, and now and then on its own account
    const nod = app.still || !here ? 0 : Math.max(0, Math.sin(t * 1.15)) ** 24 * .35; this.lift += ((this.open ? 0 : this.hot || this.maybe ? 1 : nod) - this.lift) * (1 - Math.exp(-dt * 9)); if (!this.open) to.copy(HOME).y += this.lift * .16;
    at.lerp(to, 1 - Math.exp(-dt * 7)); const D = app.street.dry; D.set(at.x, at.z, this.open ? .95 * this.o : 0, at.y); if (here || this.o > .01) app.sound?.shelter?.(this.o * .85);
  },
  pose(t, paper) {
    app.street.pools.brollystand.put(...TIN, 1.2, 0, Math.sin(-.42), 0, Math.cos(-.42)); app.cast.shadow.put(TIN[0], TIN[1] + .012, TIN[2], .7); if (paper) return;
    // in the tin it stands on its head, so it turns over on the way to your hand
    const e = smooth(this.o * 1.1), up = smooth((.45 - Math.hypot(at.x - HOME.x, at.z - HOME.z)) / .45) * (1 - e), sw = app.still ? .03 : Math.sin(t * 1.3) * .05 * e; q.setFromAxisAngle(Zup, (Math.PI + .13) * up + (.06 + sw * .5) * (1 - up)); q.multiply(q2.setFromAxisAngle(Side, sw * 2 + .10 * up));
    app.cast.umbrella.put(at.x, at.y, at.z, 1.46 + .24 * e, q.x, q.y, q.z, q.w, ...RED, .15 + .85 * this.o + .04 * this.lift);
  },
  before(t2, v) { this.on = app.walk.bound === 4 && this.o > .05 && !v.past; if (!this.on) app.ink.u.uHole.value.z = 0; },
  notes(s, pt, t, cam) {
    if (!this.on) { if (this.maybe || this.hot) { const p = pt(TIN[0], .75, TIN[2]); if (p) s.ringAt(p[0], p[1], 20, 30); } return; }
    const a = pt(at.x, at.y - .35, at.z), b = pt(at.x, at.y + .55, at.z); if (!a) return; this.r = Math.max(.12, Math.abs(a[1] - b[1]) / s.h * .95) * this.o; app.ink.u.uHole.value.set(a[0] / s.w, 1 - a[1] / s.h, this.r); s.write('?', a[0] - 7, a[1] + 14, 48);
  },
};
