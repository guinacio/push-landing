// Hold, and it comes apart, glass first. `app.thread` is how far the tailor has put it all back; a new scream undoes the tailor.
import { burst, Pane, stump } from '../glass.js';
let app; const B = []; for (let k = 0; k < 3; k++) for (let i = 0; i < 6; i++) B.push([-4.72 - (k % 2) * .20 - (i % 2) * .16, .14 + .29, -67.35 - k * .72 - Math.floor(i / 2) * .19]);
for (let i = 0; i < 7; i++) B.push([-5.72, .345, -70.0 - i * .24]); const TINT = [[.10, .30, .08], [.30, .14, .03], [.10, .30, .08], [.42, .46, .44]], LONG = 1.7, NECK = [.168, .154, .186, .178], clock = () => performance.now();
export default {
  setup(a) {
    app = a; a.street.pool('bottle', 60, .8); a.street.pool('shard', 560, 1); a.street.pool('crate', 12, .1); NECK.forEach((h, i) => { a.street.packs['stump' + i] = stump(h, i + 3); a.street.pool('stump' + i, 12, .8); });
    this.bt = B.map(() => null); this.at = B.map((_, i) => .12 + .85 * ((i * .618) % 1)); this.home = B.map((_, i) => .8 * ((i * .618 + .3) % 1)); this.c = 0; this.up = this.down = 0; this.crash = null; this.scar = 0;
    this.p = new Pane({ X: -6.02, z0: -71.98, z1: -66.02, y0: .2, y1: 3.0, hit: [-68.7, 1.7], side: 1, post: a.post, seed: 5 }); a.street.scene.add(this.p.mesh);
  },
  // Half mended or better, a scream starts from whole glass again. So that is what is drawn while you think about one.
  again() { return !!this.maybe && app.thread >= .5; },
  before(t2, v) { const whole = this.crash === null || !v.past && this.again(); let a = v.past || whole ? 0 : Math.max(0, t2 - this.crash), r = 0; if (!v.past && whole && (this.maybe || this.on)) { a = Math.max(0, t2 - (app.t + (1 - this.c) * LONG)); r = a > 0 ? 1 : 0; } else if (this.crash !== null && app.t - this.crash < 2) r = 1; this.p.set(a, whole ? 0 : app.thread, r); },
  hold(n, d) {
    if (d) { this.down = clock(); if (!this.on) this.start(); return; } if (!this.down) return; const was = clock() - this.down; this.down = 0; this.up = clock();
    if (was < 250) this.auto = this.on; else if (!this.auto) this.end();                 // too short to be a hold: a click, by hand or by a machine, screams by itself
  },
  // a click with no press at all, from a screen reader, a voice or a switch, does the same. A held button ends in a click too, and that one is not a wish.
  act() { if (this.on || this.down || clock() - this.up < 400) return; this.start(); this.auto = this.on; },
  start() {
    if (app.thread >= .5) this.heal(); else if (this.spent()) { app.say('bleeders', 'Nothing left to break. There is a tailor next door.'); return; }
    app.stops[8].tear?.(.5); this.on = true; this.auto = false; this.next = null; this.c = 0; this.cry = app.sound?.loop('shriek', { pos: [-1, 1.5, -66], gain: .05, rate: .7 }); this.cry?.set({ gain: .9, rate: 1 }, LONG); app.say('bleeders', ''); this.w = 0;
  },
  heal() { this.bt.fill(null); this.crash = null; }, spent() { return this.crash !== null && this.bt.every(b => b !== null); },
  hush() { this.on = this.auto = false; this.cry?.stop(.15); this.cry = null; },
  end() { if (!this.on) return; this.hush(); const n = this.bt.filter(b => b !== null).length; app.sound?.deafen?.(1.5 + this.c * 4); app.tick('bleeders'); app.note('scream', { n }); this.next = [app.t + 1.8, n < 4 ? 'More of a cough. Hold it longer.' : `${n} bottles${this.c >= 1 ? ', one window' : ''}, no complaints.`]; },
  // whole again, and it never happened
  forget() { this.hush(); this.heal(); this.next = null; this.maybe = false; this.c = this.scar = 0; app.lights.sick[7] = app.lights.sick[20] = 0; app.say('bleeders', ''); },
  consider(n) { this.maybe = !!n; if (!n) return; if (app.thread > .985) this.heal(); app.time.redrawn++; }, leave() { this.end(); this.maybe = false; },
  tick(dt, t) {
    if (this.on) { this.c = Math.min(1, this.c + dt / LONG); this.w -= dt; if (this.w < 0) { this.w = .34; app.wave(-1.6, 1.4, -67.6, .5 + this.c * .5); } B.forEach((p, i) => { if (this.bt[i] === null && this.c > this.at[i]) { this.bt[i] = t; app.play('glass', { pos: p, rate: .8 + Math.random() * .5, gain: .55 }); } }); app.lights.sick[7] = this.c; app.lights.sick[20] = this.c * .9; if (this.c >= 1) { this.crash = t; app.wave(-5, 1.6, -68.7, 1); app.play('glassbig', { pos: [-5.6, 1.6, -68.7] }); app.play('neonoff', { pos: [-5.2, 8.6, -73.6] }); this.end(); app.lights.sick[7] = 1; } }
    else if (app.lights.sick[7] && app.thread > 0) app.lights.sick[7] = app.lights.sick[20] = Math.min(app.lights.sick[7], 1 - app.thread); if (this.next && t > this.next[0]) { app.say('bleeders', this.next[1]); this.next = null; } if (app.thread > .5 && this.spent() && !this.next) app.say('bleeders', ''); if (this.crash !== null) this.scar = Math.max(this.scar, (app.thread - .94) / .06);
  },
  pose(t, paper, o) {
    if (!paper) this.p.set(this.crash === null || app.thread >= 1 ? 0 : Math.max(0, t - this.crash), this.crash === null ? 0 : app.thread, 0, this.scar); const P = app.street.pools; for (let k = 0; k < 3; k++) P.crate?.put(-4.82, .14 + .14, -67.54 - k * .72, 1, 0, .7071, 0, .7071);
    const again = paper && !o.past && this.again(); B.forEach((p, i) => { const was = again ? null : this.bt[i]; let b = was, red = 0; if (paper && !o.past && b === null && (this.maybe || this.on)) { b = t - 4 + Math.max(0, this.at[i] - this.c) * LONG; } let age = b === null ? 0 : Math.max(0, t - b); if (was !== null && app.thread > 0) age = Math.min(age, 1.5 * (1 - Math.min(1, Math.max(0, (app.thread - this.home[i]) / .2)))); if (paper && !o.past && age > 0 && (was === null || t - 4 - b < 2)) red = 1;
      const T = TINT[i % 4], w = i * 2.4; if (age <= 0) { P.bottle.put(p[0], p[1], p[2], 1, 0, 0, 0, 1, ...T); return; } P['stump' + i * 7 % 4].put(p[0], p[1], p[2], 1, 0, Math.sin(w), 0, Math.cos(w), ...T.map(v => Math.min(v, .22)), 1, red); burst(P.shard, p[0], p[1], p[2], i + 1, age, T.map(v => v * 1.5), red, 22); });
  },
  notes(s) { if (this.on || this.maybe && (this.again() || !this.spent())) s.write(this.on ? 'aaaaaaaaaaaa'.slice(0, 2 + this.c * 10) : 'oh no', s.w * .44, 44, 32); },
};
