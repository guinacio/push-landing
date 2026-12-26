// Hold, and it comes apart, glass first. `app.thread` is how far the tailor has put it all back.
import { burst, Pane } from '../glass.js';
let app; const B = []; for (let k = 0; k < 3; k++) for (let i = 0; i < 6; i++) B.push([-4.72 - (k % 2) * .20 - (i % 2) * .16, .14 + .29, -67.35 - k * .72 - Math.floor(i / 2) * .19]);
for (let i = 0; i < 7; i++) B.push([-5.72, .14, -70.0 - i * .24]); const TINT = [[.10, .30, .08], [.30, .14, .03], [.10, .30, .08], [.42, .46, .44]], LONG = 1.7;
export default {
  setup(a) { app = a; a.street.pool('bottle', 60, .8); a.street.pool('shard', 420, 1); a.street.pool('crate', 12, .1); this.bt = B.map(() => null); this.at = B.map((_, i) => .12 + .85 * ((i * .618) % 1)); this.c = 0; app.thread = 0; this.p = new Pane({ X: -6.02, z0: -71.98, z1: -66.02, y0: .2, y1: 3.0, hit: [-68.7, 1.7], side: 1, nx: 21, ny: 11 }); a.street.scene.add(this.p.mesh); this.crash = null; },
  // seconds since the window went, or 0 while it stands
  age(t) { let a = this.crash === null ? 0 : Math.max(0, t - this.crash); if (a > 0 && app.thread > 0) a = Math.min(a, Math.pow(1 - app.thread, 1.15) * 2.3); return a; },
  before(t2, v) { let a = v.past ? 0 : this.age(t2), r = 0; if (!v.past && this.crash === null && (this.maybe || this.on)) { a = Math.max(0, t2 - (app.t + (1 - this.c) * LONG)); r = a > 0 ? 1 : 0; } else if (this.crash !== null && app.t - this.crash < 2) r = 1; this.p.u.uAge.value = a; this.p.u.uRedder.value = r; },
  hold(n, d) { if (d === !!this.on) return; if (d) { if (this.bt.every(b => b !== null) && app.thread < .5) { app.say('bleeders', 'Nothing left to break. There is a tailor next door.'); return; } if (app.thread >= .5) { this.bt.fill(null); this.crash = null; } app.thread = 0; this.on = true; this.c = 0; this.cry = app.sound?.loop('shriek', { pos: [-1, 1.5, -66], gain: .05, rate: .7 }); this.cry?.set({ gain: .9, rate: 1 }, LONG); app.say('bleeders', ''); this.w = 0; } else this.end(); },
  end() { if (!this.on) return; this.on = false; const n = this.bt.filter(b => b !== null).length; this.cry?.stop(.15); this.cry = null; app.sound?.deafen?.(1.5 + this.c * 4); app.tick('bleeders'); app.note('scream', { n }); this.next = [app.t + 1.8, n < 4 ? 'More of a cough. Hold it longer.' : `${n} bottles${this.c >= 1 ? ', one window' : ''}, no complaints.`]; },
  consider(n) { this.maybe = !!n; if (n) app.time.redrawn++; }, leave() { this.end(); },
  tick(dt, t) {
    if (this.on) { this.c = Math.min(1, this.c + dt / LONG); this.w -= dt; if (this.w < 0) { this.w = .34; app.wave(-1.6, 1.4, -67.6, .5 + this.c * .5); } B.forEach((p, i) => { if (this.bt[i] === null && this.c > this.at[i]) { this.bt[i] = t; app.play('glass', { pos: p, rate: .8 + Math.random() * .5, gain: .55 }); } }); app.lights.sick[7] = this.c; app.lights.sick[20] = this.c * .9; if (this.c >= 1) { this.crash = t; app.wave(-5, 1.6, -68.7, 1); app.play('glassbig', { pos: [-5.6, 1.6, -68.7] }); app.play('neonoff', { pos: [-5.2, 8.6, -73.6] }); this.end(); app.lights.sick[7] = 1; } }
    else if (app.lights.sick[7] && app.thread > 0) app.lights.sick[7] = app.lights.sick[20] = Math.min(app.lights.sick[7], 1 - app.thread); if (this.next && t > this.next[0]) { app.say('bleeders', this.next[1]); this.next = null; }
  },
  pose(t, paper, o) {
    if (!paper) this.p.u.uAge.value = this.age(t); const P = app.street.pools; for (let k = 0; k < 3; k++) P.crate?.put(-4.82, .14 + .14, -67.54 - k * .72, 1, 0, .7071, 0, .7071);
    B.forEach((p, i) => { let b = this.bt[i], red = 0; if (paper && !o.past && b === null && (this.maybe || this.on)) { b = t - 4 + Math.max(0, this.at[i] - this.c) * LONG; } let age = b === null ? 0 : Math.max(0, t - b); if (this.bt[i] !== null && app.thread > 0) age = Math.min(age, (1 - app.thread) * 1.6); if (paper && !o.past && age > 0 && (this.bt[i] === null || t - 4 - b < 2)) red = 1;
      const T = TINT[i % 4]; if (age <= 0) P.bottle.put(p[0], p[1], p[2], 1, 0, 0, 0, 1, ...T); else burst(P.shard, p[0], p[1], p[2], i + 1, age, T.map(v => v * 2.2), red, 11); });
  },
  notes(s) { if (this.maybe || this.on) s.write(this.on ? 'aaaaaaaaaaaa'.slice(0, 2 + this.c * 10) : 'oh no', s.w * .44, 44, 32); },
};
