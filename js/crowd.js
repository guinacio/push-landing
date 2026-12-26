// Pedestrians and the tram. Both are pure functions of time and of the ideas they have been given,
// which is why the paper can ask where they will be in four seconds and get a true answer.
const TAU = Math.PI * 2, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const rand = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const COATS = [[.05, .05, .07], [.16, .17, .20], [.30, .26, .20], [.08, .12, .24], [.25, .055, .05], [.06, .11, .09], [.36, .34, .31], [.14, .07, .11]];
const BROLLY = [[.03, .03, .04], [.55, .04, .05], [.05, .10, .32], [.05, .24, .16], [.70, .52, .06], [.42, .10, .30], [.55, .55, .58], [.10, .10, .12], [.62, .22, .05]];

export class Crowd {
  constructor(n, stage) {
    this.ideas = [];                              // { t, kind }
    this.people = Array.from({ length: n }, (_, i) => {
      const local = i < stage, side = local ? -1 : (i % 2 ? 1 : -1), a = rand(i + 1), b = rand(i + 51), c = rand(i + 91);
      return { i, local, side, x: side * (3.85 + a * 1.35), dir: b < .5 ? 1 : -1, v: .75 + c * .5, z0: rand(i + 7) * 200, h: .93 + rand(i + 13) * .13,
        from: local ? -16.5 : side < 0 ? -5.5 : i % 4 === 1 ? -5.5 : -64, len: local ? 26 : side < 0 ? 96 : i % 4 === 1 ? 48 : 39, coat: COATS[i % COATS.length], bro: BROLLY[(i * 5) % BROLLY.length], lag: .2 + rand(i + 23) * 2.6, up: rand(i + 3) > .12, bag: [0, 1, 0, 2, 0, 3, 1][i % 7], q: 0 };
    });
    this.people.filter(p => p.local).sort((a, b) => a.lag - b.lag).forEach((p, k) => p.q = k);
  }
  think(kind, t) { this.ideas = this.ideas.filter(e => t - e.t < 40).concat({ t, kind }); }
  calm(t) { const e = this.ideas.at(-1); return !e || t - e.t > 15; }

  where(p, t, out) {
    let tau = t, w = 0, s0 = 0, open = p.up ? 1 : 0, run = 1, face = 0, hurry = 0;
    if (p.local) for (const e of this.maybe ? [...this.ideas, this.maybe] : this.ideas) {
      const s = t - e.t - p.lag; if (s <= 0) continue;
      if (e.kind === 'dry') { const back = 13 + p.lag * 1.6; open *= 1 - ease(s / .35) * (1 - ease((s - back) / .5)); }
      if (e.kind === 'stove') {                      // stop, think, run home, slow down, wonder why
        const a = clamp(s, 0, .7), b = clamp(s - .7, 0, 4.4), c = clamp(s - 5.1, 0, 1.4); tau += -a - b * (1 + 2.6 / p.v) - c; hurry = s > .7 && s < 5.1 ? 1 : 0; run = s < .7 || (s > 5.1 && s < 6.5) ? 0 : 1; if (hurry) face = Math.PI;
      }
      if (e.kind === 'queue') { const stay = 15; s0 = s; tau -= Math.min(s, stay + 2.2); w = ease(s / 2.2) * (1 - ease((s - stay) / 2.2)); run = s < 2.2 || s > stay ? 1 : 0; }
    }
    const d = p.z0 + p.dir * p.v * tau, u = ((d % p.len) + p.len) % p.len; let z = p.from - u, x = p.x;
    const edge = Math.min(u, p.len - u); if (p.local && edge < 1.6) x += p.side * (1.6 - edge) * 1.6;      // they come out of doorways and go into them
    x += Math.sin(d * .35 + p.i) * .16; if (p.side > 0 && !p.local) x -= 1.75 * (ease((-15 - z) / 1.6) * (1 - ease((-22 - z) / 1.6)));      // round the boxes
    let yaw = p.dir > 0 ? Math.PI : 0;                                  // the model faces +Z
    yaw += face; if (w > 0) { const qx = -4.35 + Math.sin(p.q * 2.1) * .05, qz = -25.2 - p.q * .60, back = s0 > 15 ? -1 : 1; if (run === 0) yaw = 0; else if (w < 1) yaw = (qz - z) * back > 0 ? 0 : Math.PI; x += (qx - x) * w; z += (qz - z) * w; }
    out.x = x; out.z = z; out.yaw = yaw; out.open = open; out.amp = run * (hurry ? 1.5 : 1); out.ph = (Math.abs(d) * 4.2 + p.i) * (w > .02 && w < .98 ? 1 : 1) + (hurry ? t * 9 : 0) + (w > .02 && w < .98 ? t * 7 : 0); return out;
  }

  pose(t, people, brolly, shadow, red = false) {
    const o = {}, busy = red && [...this.ideas, ...(this.maybe ? [this.maybe] : [])].some(e => t - e.t > .1 && t - e.t < 17);
    for (const p of this.people) {
      const s = this.where(p, t, o), y = Math.abs(s.x) > 3.4 ? .14 : 0, h = p.h, c = Math.cos(s.yaw), n = Math.sin(s.yaw), r = busy && p.local ? 1 : 0;
      people.put(s.x, y, s.z, s.yaw, s.ph, s.open, h, s.amp, ...p.coat, 1, r, 0, 0, p.bag);
      // the fist holds the handle; open, the umbrella stands on it, shut, it hangs from it with its point down
      const f = 1 - s.open, a = f * 3.0 + .09, up = Math.cos(a) * .60, fw = Math.sin(a) * .60, lx = .20 * h, lz = (.225 - .183 * f) * h + fw, ly = (1.235 - .129 * f) * h + up, k = .055 * Math.sin(p.i * 3.3) * s.open, sa = Math.sin(a / 2);
      brolly.put(s.x + lx * c + lz * n, y + ly, s.z - lx * n + lz * c, .98, sa * c + k, 0, -sa * n + k, Math.cos(a / 2), ...p.bro, .1 + .9 * s.open, r);
      shadow?.put(s.x, y + .012, s.z, .62);
    }
  }
}

// ------------------------------------------------------------------ the tram
export const TRAMS = 4; const V = 5.6, R = 5.5, ARC = R * Math.PI / 2;
export class Tram {
  constructor() { this.runs = []; this.n = 0; this.half = [.96, 2.1, 4.25]; }      // runs: { t: when it set off, slot: which of the four trams }
  call(t, until = 6.2, z = -9) { this.runs = this.runs.filter(r => t - r.t < 34); this.runs.push({ t: t + until - this.#s(z) / V, slot: this.n++ % TRAMS }); }      // timed to be in front of you in `until` seconds
  #s(z) { return 14 + ARC + (-z - (2 + R)); }
  // comes out of the side street by the cafe, down the middle, off to the right at the hotel
  at(s) {
    if (s < 0) return null; if (s < 14) return [-R - 14 + s, -2, -Math.PI / 2]; s -= 14;
    if (s < ARC) { const a = s / R; return [-R + Math.sin(a) * R, -2 - R + Math.cos(a) * R, -Math.PI / 2 + a]; } s -= ARC;
    const L = 109 - R - (2 + R); if (s < L) return [0, -(2 + R) - s, 0]; s -= L;
    if (s < ARC) { const a = s / R; return [R - Math.cos(a) * R, -(109 - R) - Math.sin(a) * R, -a]; } s -= ARC;
    return s < 16 ? [R + s, -109, -Math.PI / 2] : null;
  }
  // the newest one that is on the street
  pose3(t) { for (let i = this.runs.length - 1; i >= 0; i--) { const p = this.at((t - this.runs[i].t) * V); if (p) return p; } return null; }
  all(t) { return this.runs.map(r => this.at((t - r.t) * V)).filter(Boolean); }
  mover(slot) { return { half: this.half, pose: t => { for (const r of this.runs) if (r.slot === slot) { const p = this.at((t - r.t) * V); if (p) return [p[0], 2.14, p[1], p[2]]; } return null; } }; }
  draw(t, pool, red) { const A = this.all(t); for (const p of A) pool.put(p[0], .0, p[1], 1, 0, Math.cos(p[2] / 2), 0, -Math.sin(p[2] / 2), 1, 1, 1, 1, red ? 1 : 0); return A; }      // the model looks the other way, hence the half turn
}
