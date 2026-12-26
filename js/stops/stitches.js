// The thread runs time backwards, but only for glass. `app.thread` is how far it has been pulled, and nobody else writes to it.
import { Pane } from '../glass.js';
let app, R; const sew = () => { R.style.setProperty('--sewn', R.value / 100); R.toggleAttribute('data-sewn', R.value > 0); };
export default {
  setup(a) {
    app = a; this.v = this.w = this.dv = this.scar = app.thread = 0; this.fell = -99; this.p = new Pane({ X: -6.07, z0: -80.70 + .03, z1: -76.04 - .03, y0: .38, y1: 2.96, hit: [-78.1, 1.9], side: 1, post: a.post, seed: 11 }); a.street.scene.add(this.p.mesh);
    R = document.getElementById('thread'); R.addEventListener('input', () => { this.w = R.value / 100; sew(); app.play('pen1', { gain: .2, rate: .7 + this.w }); }); sew(); this.w = R.value / 100;      // it may have been pulled before there was a street
  },
  // something has been broken since, so there is mending to do again: this window goes too, `wait` seconds from now
  tear(wait = 0) { if (!this.w && !this.v) return; this.v = this.w = this.dv = app.thread = 0; this.done = false; this.fell = app.t + wait; R.value = 0; sew(); app.done.delete('stitches'); app.sheet.tick(8, false); app.say('stitches', ''); },
  // as it was when you first walked up
  forget() { this.tear(-99); this.scar = 0; app.say('stitches', ''); },
  tick(dt, t, here) {
    const d = (this.w - this.v) * (1 - Math.exp(-dt * 6)); this.v += d; if (Math.abs(this.w - this.v) < .002) this.v = this.w; this.dv += (d / Math.max(dt, .001) - this.dv) * .2; app.sound?.bend?.(here ? -Math.min(1, Math.abs(this.dv) * 1.5) : 0); app.thread = this.v; this.scar = Math.max(this.scar, (this.v - .94) / .06);
    if (this.v > .985 && !this.done) { this.done = true; this.w = 1; R.value = 100; sew(); app.tick('stitches'); app.note('mend'); app.play('steam', { pos: [-5, 1.2, -79], gain: .6 }); app.play('neonon', { pos: [-5.2, 8.6, -73.6] }); app.say('stitches', 'Good as new. It will always know where the crack was.'); } if (this.done && this.v < .7) { this.done = false; app.say('stitches', 'And again. Same crack.'); app.play('glassbig', { pos: [-6, 1.6, -78.4], gain: .5 }); }
  },
  age(t) { return Math.max(0, t - this.fell); },
  before(t2, v) { const n = Math.min(1, Math.max(0, this.w + (this.dv > .02 ? .20 : this.dv < -.02 ? -.20 : 0))); this.p.set(v.past || n >= 1 ? 0 : this.age(t2), n, app.walk.bound === 8 && Math.abs(this.dv) > .02 ? 1 : 0); },
  pose(t, paper) { if (!paper) this.p.set(this.v >= 1 ? 0 : this.age(t), this.v, 0, this.scar); },
  notes(s, at) { if (this.v > .98) { const q = at(-6, 1.9, -78.1); if (q) s.write('here, once', q[0] - 34, q[1], 28); return; } if (this.v < .02) for (const [a, b] of [[[-3.6, .16, -77.6], [-6, 1.9, -78]], [[-4.4, .16, -79.6], [-6, 1.5, -79.4]], [[-4.0, .16, -78.6], [-6, 2.4, -78.7]]]) { const p = at(...a), q = at(...b); if (p && q) s.path([p, [(p[0] + q[0]) / 2 - 12, Math.min(p[1], q[1]) - 6], q]); } },
};
