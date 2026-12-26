// Everything on the street that is not nailed down: people, tram, traffic, boxes, cats.
// `pose(t, paper)` puts all of it where it will be at time t. Called once for the street, once for the sheet.
import { Crowd, Tram, TRAMS, loiter } from './crowd.js';
import { People } from './people.js';
//            x, y, z, facing
const CAT = [null, [-3.75, .145, -13.4, 1.1], [5.55, .145, -16.3, -.9], [-5.3, .145, -32.6, .9], [5.25, .145, -36.2, -.7], [-3.95, .145, -50.6, -1.9], [5.75, .925, -57.75, -1.0, .95], [-4.35, .145, -71.6, .9], [-4.6, .145, -81.3, 1.2], [4.0, .145, -91.6, .1], [.95, .0, -94.6, -2.9], null];
export class Cast {
  constructor(app) {
    const { street, time, q } = app; this.app = app; this.street = street; this.crowd = new Crowd(q.small ? 24 : 40, q.small ? 9 : 14); this.tram = new Tram(); this.fixed = []; this.actors = [];
    this.person = street.pools.person = new People(street); this.cart = street.pool('cart', 6, .2); street.pool('stool', 26, .12); this.umbrella = street.pool('umbrella', 72, .5); this.trams = street.pool('tram', TRAMS, .45); this.shadow = street.blobs(160);
    for (let i = 0; i < TRAMS; i++) time.addMover(this.tram.mover(i));
    const L = Math.PI / 2, R = -L, K = .145, set = (...a) => this.set(...a);
    set('taxi', [-2.42, 0, -40.4], Math.PI, 1, .5, 3.1); set('taxi', [2.42, 0, -30.6], 0, 1, .5, 3.1); set('minibus', [-2.32, 0, -58.8], Math.PI, 1, .45, 4.2); set('taxi', [2.42, 0, -92.4], 0, 1, .5, 3.1);
    set('steamers', [-5.55, K, -41.2], L, 1.1, .1, .6); set('steamers', [-5.55, K, -41.75], L + .4, 1, .1, .6); set('gasbottles', [-5.80, K, -43.8], L, 1, .4, .9); set('menuboard', [-4.35, K, -36.7], .9, 1, .1, .7);
    set('shrine', [-5.92, K, -17.4], L, 1, .2, .6); set('shrine', [5.92, K, -70.9], R, 1, .2, .6); set('fishtank', [-5.45, K, -53.1], L, 1, .4, 1.4); set('fishtank', [5.45, K, -83.4], R, 1, .4, 1.4);
    set('handcart', [-4.75, K, -21.0], .25, 1, .15, 1.2); set('bincart', [-4.45, K, -62.6], L + .2, 1, .15, 1.3); set('bincart', [4.65, K, -78.3], R - .3, 1, .15, 1.3); set('handcart', [4.6, K, -48.2], 2.8, 1, .15, 1.2);
    street.pool('straycat', 1, .1);
  }
  // something that stands still: mesh name, position, turn, scale, shine, width of its shadow
  set(name, p, yaw = 0, s = 1, gloss = .2, shade = 0) { if (!this.app.street.packs[name]) return; this.street.pool(name, 6, gloss); this.fixed.push([name, p, yaw, s, [1, 1, 1], shade]); }
  // A taxi crosses the end of the street now and then, unless a tram or you are in the way.
  taxi(t) { const T = 15, k = Math.floor((t - 6) / T), t0 = 6 + k * T, x = -23 + (t - t0) * 9.5; if (k < 0 || x > 23 || this.tram.runs.some(r => Math.abs(t0 + 2.4 - r.t - 1.4) < 5.5) || (this.stopped !== undefined && t0 > this.stopped - 1)) return null; return k % 2 ? [x, -2.9, Math.PI / 2] : [-x, -1.5, -Math.PI / 2]; }
  // The cat on the poster. It is at every stop, and it is the one thing the sheet never draws.
  cat() { const k = this.app.here ?? 0, c = CAT[k]; if (!c) return; this.street.pools.straycat?.put(c[0], c[1], c[2], c[4] || 1.05, 0, Math.sin(c[3] / 2), 0, Math.cos(c[3] / 2)); this.shadow.put(c[0], c[1] + .012, c[2], .42); }
  pose(t, paper, opt = {}) {
    const { street, time, stops } = this.app, P = street.pools; for (const n in P) P[n].begin(); this.shadow.begin(); this.person.from(paper ? this.app.walk.eye : this.app.walk.cam, paper);
    this.crowd.pose(t, this.person, this.umbrella, this.shadow, paper && !opt.past, this.cart); loiter(t, this.person, P.stool, this.shadow);
    const tp = this.tram.draw(t, this.trams, paper && !opt.past, this.person); for (const p of tp) for (const d of [-2.6, 0, 2.6]) this.shadow.put(p[0] - Math.sin(p[2]) * d, .02, p[1] - Math.cos(p[2]) * d, 3.6);
    for (const [n, p, yaw, s, c, sh] of this.fixed) { P[n].put(p[0], p[1], p[2], s, 0, Math.sin(yaw / 2), 0, Math.cos(yaw / 2), ...c); if (sh) this.shadow.put(p[0], p[1] + .015, p[2], sh); }
    if (!paper) this.cat(); const x = street.pools.taxi && !opt.past ? this.taxi(t) : null; if (x) { P.taxi.put(x[0], 0, x[1], 1, 0, Math.sin(x[2] / 2), 0, Math.cos(x[2] / 2), 1, 1, 1, 1, paper ? 1 : 0); this.shadow.put(x[0], .02, x[1], 3.1); }
    this.things(paper, opt); for (const s of stops) s.pose?.(t, paper, opt);
    for (const n in P) P[n].end(); this.shadow.end();
  }
  things(paper, { past, state } = {}) {
    const { time, street } = this.app; if (!time.ready) { for (const o of time.things) this.#thing(o, o.pos, o.rot || [0, 0, 0, 1]); return; } const o = this.buf ||= new Float32Array(7);
    time.things.forEach((d, i) => { let b = o; if (state) b = state.subarray(i * 7, i * 7 + 7); else if (paper) b = time.next.subarray(i * 7, i * 7 + 7); else time.lerp(i, o); this.#thing(d, b, b.subarray(3), paper && !past && time.moved(i) ? 1 : 0, past ? 1 : 0); });
  }
  #thing(d, p, q, red = 0, past = 0) { this.street.pools[d.mesh]?.put(p[0], p[1], p[2], d.scale || 1, q[0], q[1], q[2], q[3], ...(d.tint || [1, 1, 1]), 1, red, past); const g = Math.abs(p[0]) > 3.4 ? .15 : .012, h = p[1] - g; if (h < .9) this.shadow.put(p[0], g, p[2], (d.shade || .7) * (1 - h * .35)); }
}
