// They see it first. The tram is on the paper four seconds before it is in the street; so is the second hand.
let app; const AT = [-4.35, 3.42, -12.6], V = 6.8;
export default {
  setup(a) { app = a; for (const n of ['clock', 'hourhand', 'minhand', 'sechand']) a.street.pool(n, 2, .3); this.last = -99; this.saw = 0; },
  enter() { if (app.t - this.last > 24) setTimeout(() => app.here === 1 && app.t - this.last > 24 && this.call(), 900); },
  call(d = 6.4) { this.last = app.t; app.cast.tram.call(app.time.t, d); app.time.disturbed(); app.play('tram', { pos: [0, 1.5, -9], delay: d - 3.2 }); app.play('bell', { pos: [-2, 2, -4], delay: d - 5 }); this.arrives = app.time.t + d; },
  act() { if (app.t < this.last + 6.4) { app.say('watchers', 'It is already coming. Look at the sheet.'); return; } if (app.t < this.last + 14) { app.say('watchers', 'One just left. You saw it twice.'); return; } this.call(); app.note('tram'); app.say('watchers', ''); },
  tick(dt, t, here) { if (this.arrives && t > this.arrives + .6) { this.arrives = 0; if (here) { app.tick('watchers'); app.say('watchers', this.saw++ ? 'Same tram, twice. Both on time.' : 'The sheet had it four seconds ago.'); } } },
  pose(t, paper, o) {
    const P = app.street.pools, s = (Date.now() / 1000 + 8 * 3600 + (paper && !o.past ? 4 : 0)) % 86400, r = paper && !o.past && app.walk.bound === 1 ? 1 : 0; P.clock.put(...AT, 1, 0, 0, 0, 1);
    for (const [n, a] of [['hourhand', s / 43200], ['minhand', s / 3600], ['sechand', (Math.floor(s) + Math.min(1, (s % 1) * 6)) / 60]]) { const w = -a * Math.PI * 2 / 2; P[n].put(...AT, 1, 0, 0, Math.sin(w), Math.cos(w), 1, 1, 1, 1, n === 'sechand' ? r : 0); }
  },
  notes(s, at, t) {
    const T = this.arrives - t; if (T > -.5 && T < 6.5) { const p = app.cast.tram.pose3(t + 4), q = p && at(p[0], 4.6, p[1]); if (q && q[0] > -60 && q[0] < s.w + 60) s.write('tram', q[0] - 20, Math.max(30, q[1] - 10), 32); if (T > 0) s.write(`in ${Math.ceil(T)}`, s.w - 74, s.h - 14, 38); }
    else { const c = at(AT[0], AT[1] + .7, AT[2]); if (c) { s.write('+4 s', c[0] + 24, c[1] + 6, 25); } }
  },
};
