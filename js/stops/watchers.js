// They see it first. The tram is on the paper four seconds before it is in the street; so is the second hand.
import { onWall, hand } from './reach.js';
let app; const AT = [-4.35, 3.42, -12.6];
export default {
  setup(a) { app = a; for (const n of ['clock', 'hourhand', 'minhand', 'sechand']) a.street.pool(n, 2, .3); this.last = -99; this.saw = 0; this.due = 0; this.noise = app.sheet.words[1].querySelector('[data-act=noise]'); },
  // a tram, in front of the shop in d seconds, and never close behind another one
  send(d) { const t = app.time.t; d = Math.max(d, this.due - t + 3.4); this.due = t + d; app.cast.tram.call(t, d); app.time.disturbed(); app.play('tram', { pos: [0, 1.5, -9], delay: Math.max(0, d - 4) }); app.play('bell', { pos: [-2, 2, -4], delay: Math.max(0, d - 5) }); return this.due; },
  call(d = 6.4) { this.last = app.t; this.arrives = this.send(d); },
  // the first time you stand here you are shown, whatever has gone by before; after that you may ask
  enter() { if (app.still || this.arrives || (this.met && app.t - this.last < 24)) return; setTimeout(() => { if (app.here !== 1 || this.arrives) return; this.call(this.met ? 6.4 : 5.2); this.met = true; }, 700); },
  act(n) { if (n === 'noise') { app.deck.set(true); return; } if (this.arrives) { app.say('watchers', 'It is already coming. Look at the sheet.'); return; } this.call(); app.note('tram'); app.say('watchers', ''); },
  aim(ray) { this.over = !!ray; hand(ray && !this.arrives && (onWall(ray, -5.9, -14.5, -3.5, 0, 4.6) || ray.direction.y < -.12)); }, tap() { this.act(); }, leave() { hand(); },
  tick(dt, t, here) {
    if (this.arrives && t > this.arrives + .6) { this.arrives = 0; if (here) { app.tick('watchers'); app.say('watchers', this.saw++ ? 'Same tram, twice. Both on time.' : 'The sheet had it four seconds ago.'); } }
    const hush = !(app.unasked && (!app.sound || app.sound.muted)); if (this.noise.hidden !== hush) { this.noise.hidden = hush; app.sheet.rings(); }      // you walked in without saying whether you wanted to hear it
  },
  forget() { this.saw = 0; this.met = false; },
  pose(t, paper, o) {
    const P = app.street.pools, s = (Date.now() / 1000 + 8 * 3600 + (paper && !o.past ? 4 : 0)) % 86400, r = paper && !o.past && app.walk.bound === 1 ? 1 : 0; P.clock.put(...AT, 1, 0, 0, 0, 1);
    for (const [n, a] of [['hourhand', s / 43200], ['minhand', s / 3600], ['sechand', (Math.floor(s) + Math.min(1, (s % 1) * 6)) / 60]]) { const w = -a * Math.PI * 2 / 2; P[n].put(...AT, 1, 0, 0, Math.sin(w), Math.cos(w), 1, 1, 1, 1, n === 'sechand' ? r : 0); }
  },
  notes(s, at, t) {
    const T = this.arrives - t; if (T > -.5 && T < 6.5) { const p = app.cast.tram.pose3(t + 4), q = p && at(p[0], 4.6, p[1]); if (q && q[0] > -60 && q[0] < s.w + 60) s.write('tram', q[0] - 20, Math.max(30, q[1] - 10), 32); if (T > 0) s.write(`in ${Math.ceil(T)}`, s.w - 74, s.h - 14, 38); }
    else { const c = at(AT[0], AT[1] + .7, AT[2]); if (c) { s.write('+4 s', c[0] + 24, c[1] + 6, 25); } }
  },
};
