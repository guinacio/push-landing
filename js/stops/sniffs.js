// Everything you touched tonight, in brown.
import { onWall, hand } from './reach.js';
let app; const last = w => app.log.findLast(e => e.what === w), hm = d => app.clock(d);
export default {
  setup(a) { app = a; a.street.pool('fish', 30, .3); this.n = null; },
  act(n) {
    this.n = n; this.t0 = app.t; app.tick('sniffs'); app.note('sniff', { n }); app.play('paper', {}); app.play('pen2', { delay: .2 }); let s; const b = last('shove'), d = last('door');
    if (n === 'box') s = b ? `${hm(b.at)}. Pushed from ${b.from} metres by someone who never touched it. That was you.` : 'Nobody has moved it all night. It smells of patience.';
    if (n === 'handle') s = d ? (d.loud ? `Left-hand door, ${hm(d.at)}. Warm palm, no hesitation.` : `Right-hand door, ${hm(d.at)}. Somebody quiet.`) : 'No prints. You came in without touching it.';
    if (n === 'fish') s = 'Tai O, Tuesday, a bad morning. It has not moved since and does not wish to discuss it.';
    app.say('sniffs', s);
  },
  // the fish are right there; for the rest it takes whatever it has not smelled yet
  aim(ray) { hand(onWall(ray, -4.9, -53.4, -45.6, .1, 3)); }, tap(ray) { this.act(onWall(ray, -4.9, -53.4, -45.6, .1, 3) ? 'fish' : this.n === 'box' ? 'handle' : 'box'); },
  leave() { hand(); this.n = null; app.say('sniffs', ''); },
  view(t) {
    if (!this.n) return null; const l = (t - this.t0) % 5.2; if (this.n === 'box') { const c = last('shove')?.clip; return { k: 2, key: 'box', past: true, t: t - 40, state: c?.length ? c[Math.min(c.length - 1, Math.floor(l * 15))] : null }; }
    if (this.n === 'handle') { const d = last('door'), e = Math.min(1, Math.max(0, l - .4) / 1.1), k = e * e * (3 - 2 * e); return { k: 0, key: 'door', past: true, t: t - 60, door: d && !d.loud ? [.1 * k, 1.35 * k] : [1.35 * k, .1 * k] }; } return { past: true, key: 'fish', t };
  },
  pose(t, paper, o) { const P = app.street.pools.fish; if (paper && o.key === 'fish') { const s = Math.sin(app.t * 1.1) * .16; P.put(-4.6, 1.75, -48.9, 3.4, Math.sin(s) * .3, Math.sin(.75), 0, Math.cos(.75), 1, 1, 1, 1, 0, 1); } },
  notes(s, at, t) { const c = '#744319'; if (!this.n) { const q = at(-5.4, 1.2, -49); if (q) s.write('all of it, yesterday', q[0] - 70, q[1] - 34, 26, c); return; } if (this.n === 'fish') { s.write('Tuesday', s.w * .60, 46, 34, c); s.write('and since', s.w * .60, 74, 30, c); } if (this.n === 'box') s.write(last('shove') ? 'you, earlier' : 'nothing to report', 16, s.h - 14, 32, c); if (this.n === 'handle') { const d = last('door'); s.write(d ? hm(d.at) : 'unlocked', 16, s.h - 14, 34, c); } },
};
