// The thread runs time backwards, but only for glass.
import { Pane } from '../glass.js';
let app, R; const FAR = 2.3;
export default {
  setup(a) { app = a; this.p = new Pane({ X: -6.07, z0: -80.70 + .03, z1: -76.04 - .03, y0: .38, y1: 2.96, hit: [-78.1, 1.9], side: 1 }); a.street.scene.add(this.p.mesh); this.v = this.w = 0; R = document.getElementById('thread'); R.addEventListener('input', () => { this.w = R.value / 100; app.play('pen1', { gain: .2, rate: .7 + this.w }); }); this.dv = 0; },
  age: v => Math.pow(1 - v, 1.15) * FAR,
  tick(dt, t, here) {
    const d = (this.w - this.v) * (1 - Math.exp(-dt * 6)); this.v += d; if (Math.abs(this.w - this.v) < .002) this.v = this.w; this.dv += (d / Math.max(dt, .001) - this.dv) * .2; app.sound?.bend?.(here ? -Math.min(1, Math.abs(this.dv) * 1.5) : 0); if (here || this.v > 0) app.thread = Math.max(app.thread, this.v);
    if (this.v > .985 && !this.done) { this.done = true; this.w = 1; app.tick('stitches'); app.note('mend'); app.play('steam', { pos: [-5, 1.2, -79], gain: .6 }); app.play('neonon', { pos: [-5.2, 8.6, -73.6] }); app.say('stitches', 'Good as new. It will always know where the crack was.'); } if (this.done && this.v < .7) { this.done = false; app.say('stitches', 'And again. Same crack.'); app.play('glassbig', { pos: [-6, 1.6, -78.4], gain: .5 }); }
  },
  before(t2, v) { const n = Math.min(1, Math.max(0, this.w + (this.dv > .02 ? .35 : this.dv < -.02 ? -.35 : 0))); this.p.u.uAge.value = v.past ? 0 : this.age(n); this.p.u.uRedder.value = app.walk.bound === 8 && Math.abs(this.dv) > .02 ? 1 : 0; },
  pose(t, paper) { if (!paper) this.p.u.uAge.value = this.v > .996 ? 0 : this.age(this.v); },
  notes(s, at) { if (this.v > .98) { const q = at(-6, 1.9, -78.1); if (q) s.write('here, once', q[0] - 34, q[1], 28); return; } if (this.v < .02) for (const [a, b] of [[[-3.6, .16, -77.6], [-6, 1.9, -78]], [[-4.4, .16, -79.6], [-6, 1.5, -79.4]], [[-4.0, .16, -78.6], [-6, 2.4, -78.7]]]) { const p = at(...a), q = at(...b); if (p && q) s.path([p, [(p[0] + q[0]) / 2 - 12, Math.min(p[1], q[1]) - 6], q]); } },
};
