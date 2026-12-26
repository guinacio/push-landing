// Pedestrians and the tram. Both are pure functions of time and of the ideas they have been given,
// which is why the paper can ask where they will be in four seconds and get a true answer.
//
// Everybody has a plan: a list of stretches, each of which starts exactly where the one before it left them. An idea
// never changes the past, it cuts the plan off a moment from now and writes a new end. So nobody can jump, whatever
// is thought and however often, and the street and the paper read the same list. A hovered idea is a copy of it.
import { route, at, along, ground, stride, HOMES } from './paths.js';
import { LOOKS, STANDING, RIDERS, BROLLY } from './wardrobe.js';
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const rand = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ------------------------------------------------------------------ plans
const LAG = .1, GO = .4, STAY = 15, HEAD = -25.2, GAP = .60, QX = -4.45;        // seconds to get up to speed; how long a queue lasts; where it starts
const ramp = s => { if (s <= 0) return 0; const x = s / GO; return x >= 1 ? s - GO / 2 : GO * (x * x * x - x * x * x * x / 2); };      // distance covered while speeding up to 1
const side = h => clamp(h * 2.2 + .95 * Math.exp(-h * h * 9), -1, 1);        // which way to give way: by lane, and in the same lane by seniority. No step in it.
const tm2 = {};
/* A stretch is one of
     walk   { t, d, v0, v, ox, ph }        along the route: from d, going from speed v0 to v; ox is how far off the lane it began
     go     { t, pts, L, T, c, ph }        straight to a place in the queue, at speed c, there after T seconds
     stand  { t, x, z, ph, place, until }  in the queue
   and `why` says what is on that person's mind. */
export class Crowd {
  constructor(n, stage) {
    this.ideas = []; this.maybe = null; this.seen = null;                    // { t, kind }; one that is only being hovered over; the plans that go with that
    const L = route(-1, 0, { z: -12.66 }, { z: -42.66 }).len, lap = Array.from({ length: 3 }, (_, k) => Math.max(L, route(-1, k, { z: -12.66 }, { z: -42.66 }).len));
    // Whoever shares a lane shares a pace, and the long way round is three times the short one: neighbours in a lane stay the same neighbours.
    const LANES = [-1, 1].map(s => [0, 1, 2].map(k => ({ v: [1.20, 1.06, .74][k], dir: (k === 1) === (s < 0) ? -1 : 1 })));
    const make = { near: k => route(-1, k, { z: -12.66 }, { z: -42.66 }, lap[k]), long: k => route(-1, k, { z: -3.36 - .09 * k, corner: 1 }, { z: -102.66 }, lap[k] * 3), right: k => route(1, k, { z: -5.33 }, { z: -45.33 }), far: k => route(1, k, { z: -65.33 }, { z: -105.6 - .2 * k, corner: 1 }) };
    const R = Object.fromEntries(Object.entries(make).map(([n, f]) => [n, [0, 1, 2].map(f)])), seats = {};
    this.people = Array.from({ length: n }, (_, i) => {
      const local = i < stage, side = local ? -1 : (i % 2 ? 1 : -1), on = local ? 'near' : side < 0 ? 'long' : i % 4 === 1 ? 'right' : 'far', m = seats[on] = (seats[on] ?? -1) + 1, who = { pat: 0, ...LOOKS[on][m % LOOKS[on].length] };
      return { i, local, side, on, m, who, k: m % 3, lag: .2 + rand(i + 23) * 2.6, h: who.size, bro: BROLLY[who.bro], up: !!who.bro };
    });
    for (const p of this.people) {
      const all = this.people.filter(q => q.on === p.on && q.k === p.k && q.who.with === undefined), j = Math.max(0, all.indexOf(p)), g = LANES[p.side < 0 ? 0 : 1][p.k]; p.route = R[p.on][p.k]; p.dir = g.dir; p.v = g.v; p.home = HOMES[p.k];
      // short and long rounds of one lane take turns in the same row of places
      const near = this.people.filter(q => q.on === 'near' && q.k === p.k && q.who.with === undefined).length, gap = p.on === 'long' ? p.route.len / (near * 3) : p.route.len / all.length, turn = p.on === 'long' ? Math.floor((j + .5) * near * 3 / all.length) + .5 : j; p.d0 = gap * (turn + (rand(p.i + 7) - .5) * .22) + p.k * 2.3;
      p.plan = [{ kind: 'walk', t: 0, d: p.d0, v0: p.dir * p.v, v: p.dir * p.v, ox: 0, ph: rand(p.i + 41) }];
    }
    for (const p of this.people) if (p.who.with !== undefined) { p.mate = this.people.find(q => q.on === p.on && q.m === p.who.with); if (p.mate) Object.assign(p, { route: p.mate.route, dir: p.mate.dir, v: p.mate.v, k: p.mate.k, home: p.mate.home, lag: p.mate.lag }); }
    this.locals = this.people.filter(p => p.local && !p.mate);
  }
  calm(t) { const e = this.ideas.at(-1); return !e || t - e.t > 15; }
  think(kind, t) {
    const next = this.imagine({ kind, t }); this.locals.forEach((p, i) => { p.plan = next[i]; let k = 0; while (k < p.plan.length - 1 && p.plan[k + 1].t < t - 40) k++; p.plan = p.plan.slice(k); });      // what is over is forgotten, but not where it left them
    this.ideas = this.ideas.filter(e => t - e.t < 40).concat({ t, kind }); this.seen = null;
  }

  // the plans of everybody within earshot, if this idea were had
  imagine(e) {
    const now = this.locals.map(p => ({ p, s: e.t + p.lag, plan: p.plan })); if (e.kind === 'dry') return now.map(n => n.plan);
    for (const n of now) { n.k = n.plan.length - 1; while (n.k > 0 && n.plan[n.k].t > n.s) n.k--; n.cut = n.plan[n.k]; n.kept = n.plan.slice(0, n.k + 1); n.o = { ...this.on(n.p, n.cut, n.s, {}) }; }
    if (e.kind === 'stove') return now.map(n => { const { p, s } = n, V = p.dir * p.v; this.walk(n, s, 0, 'think'); this.walk(n, s + .7, -p.dir * 2.6, 'home'); this.walk(n, s + 5.1, 0, 'wonder'); this.walk(n, s + 6.5, V); return n.kept; });
    // a queue: whoever is in one stays in it for longer, the rest go to the end of it, nearest first, so that nobody has to push past
    const inIt = n => n.cut.place !== undefined, taken = new Set(now.filter(inIt).map(n => n.cut.place)), free = []; for (let q = 0; free.length < now.length; q++) if (!taken.has(q)) free.push(q);
    const rest = now.filter(n => !inIt(n)), order = [...rest].sort((a, b) => b.o.z - a.o.z); order.forEach((n, i) => n.place = free[i]);
    return now.map(n => {
      const { p, s } = n, until = s + STAY; let stand;
      if (inIt(n)) { const c = n.cut; if (c.kind === 'go') { const o = this.on(p, c, c.t + c.T, {}); stand = { kind: 'stand', t: c.t + c.T, x: o.x, z: o.z, ph: o.ph, place: c.place, why: 'queue' }; n.kept.push(stand); } else stand = c; }
      else {
        const o = n.o, x = QX + Math.sin(n.place * 2.1) * .05, z = HEAD - n.place * GAP, pts = [[o.x, o.z]]; if (Math.abs(o.x) > 5.9) pts.push([-5.6, o.z]); pts.push([x, z]);
        let L = 0; for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); const c = clamp(L / 2.7, 1.1, 3.1), T = L > c * GO ? L / c + GO : 2 * Math.sqrt(L * GO / c) || .01;
        n.kept.push({ kind: 'go', t: s, pts, L, T, c: L > c * GO ? c : c * T / (2 * GO), ph: o.ph, q: o.q, place: n.place, why: 'join' }); stand = { kind: 'stand', t: s + T, x, z, ph: o.ph + L / stride(c) / p.h, place: n.place, why: 'queue' }; n.kept.push(stand);
      }
      this.walk(n, Math.max(until, stand.t + 1), p.dir * p.v); return n.kept;
    });
  }
  // continue along the route from wherever this person will be at time t
  walk(n, t, v, why) {
    const { p, kept } = n, last = kept.at(-1), o = this.on(p, last, t, {}), d = o.d ?? along(p.route, o.z), r = at(p.route, d, tm2); kept.push({ kind: 'walk', t, d, v0: last.kind === 'walk' ? o.v : 0, v, ox: o.x - r.x, oz: o.z - r.z, ph: o.ph, q: o.q, why });
  }
  on(p, g, t, out) {                                       // one stretch, at time t
    const s = t - g.t; out.why = g.why; out.s = s; out.place = g.place; out.d = undefined; out.q = g.q || 0;                // q: how much of a queuer this is
    if (g.kind === 'walk') {
      const q = ramp(s), m = s < 0 ? g.v0 * s : g.v0 * (s - q) + g.v * q, e = 1 - ease(s / 1.6), k = Math.max(Math.abs(g.v), Math.abs(g.v0)); out.d = g.d + m; at(p.route, out.d, out); out.x += g.ox * e; out.z += (g.oz || 0) * e; out.v = g.v0 + (g.v - g.v0) * ease(s / GO); out.ph = g.ph + Math.abs(m) / stride(k) / p.h; out.q *= e; return out;
    }
    if (g.kind === 'stand') { out.x = g.x; out.z = g.z; out.v = 0; out.ph = g.ph; out.q = 1; return out; }
    const q = clamp(s, 0, g.T), a = g.c / GO, D = Math.min(GO, g.T / 2), top = a * D; out.q += (1 - out.q) * ease(s / g.T); let l = q < D ? a * q * q / 2 : q < g.T - D ? a * D * D / 2 + top * (q - D) : g.L - a * (g.T - q) ** 2 / 2; l = clamp(l, 0, g.L); out.ph = g.ph + l / stride(g.c) / p.h; out.v = q < D ? a * q : q > g.T - D ? a * (g.T - q) : top;
    for (let i = 1; i < g.pts.length; i++) { const [x0, z0] = g.pts[i - 1], [x1, z1] = g.pts[i], w = Math.hypot(x1 - x0, z1 - z0); if (l <= w || i === g.pts.length - 1) { const f = w ? clamp(l / w) : 1; out.x = x0 + (x1 - x0) * f; out.z = z0 + (z1 - z0) * f; break; } l -= w; } return out;
  }
  // where a person is; `maybe` counts, if there is one
  where(p, t, out = {}) {
    if (p.mate) { this.where(p.mate, t, out); out.x += p.side * .40; out.z += .06; out.ph = out.ph * p.mate.h / p.h + .2; return out; }        // a hand is being held
    let plan = p.plan; const m = this.maybe; if (m && p.local) { if (!this.seen || this.seen.kind !== m.kind || this.seen.t !== m.t) this.seen = { ...m, plans: this.imagine(m) }; plan = this.seen.plans[this.locals.indexOf(p)]; }
    let k = plan.length - 1; while (k > 0 && plan[k].t > t) k--; this.on(p, plan[k], t, out); out.open = p.up ? 1 : 0;
    if (p.local) for (const e of m ? [...this.ideas, m] : this.ideas) if (e.kind === 'dry') { const s = t - e.t - p.lag; if (s > 0) out.open *= 1 - ease(s / .35) * (1 - ease((s - 13 - p.lag * 1.6) / .5)); }
    return out;
  }
  // Making room for whoever they are passing: a sum over neighbours, so it is still a function of time.
  #push(t, S) {
    const P = this.people, n = P.length; for (let i = 0; i < n; i++) { const p = P[i], o = this.where(p, t, S[i]); o.a = Math.abs(o.x); o.home = p.home + (Math.abs(QX) - p.home) * o.q; o.free = (1 - o.q) * (1 - ease((o.a - 4.9) / 1.2)) + 1e-4; o.push = 0; }
    for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) {
      const a = S[i], b = S[j]; if (P[i].side !== P[j].side || P[i].mate || P[j].mate) continue; const dz = Math.abs(a.z - b.z); if (dz > 2) continue; const gap = Math.abs(a.a - b.a) / .66; if (gap >= 1) continue;
      const w = .56 * (1 - ease(gap)) * (1 - ease(dz / 2)) * side(a.home - b.home), f = a.free + b.free, m = Math.min(1, f); a.push += w * m * a.free / f; b.push -= w * m * b.free / f;
    }
    for (let i = 0; i < n; i++) if (P[i].mate) S[i].push = S[P[i].mate.i].push; return S;
  }
  // Everybody, at `steps` moments LAG apart, newest first. Nobody dodges at once: the room they make is a mean of the last three.
  all(t, steps = 1) {
    const B = this.buf ||= Array.from({ length: 5 }, () => this.people.map(() => ({}))), out = []; for (let k = 0; k < steps + 2; k++) this.#push(t - k * LAG, B[k]);
    for (let k = 0; k < steps; k++) { const S = B[k]; S.forEach((o, i) => { const g = (o.push + B[k + 1][i].push + B[k + 2][i].push) / 3; o.x = this.people[i].side * Math.min(Math.max(o.a, 5.8), o.a + .5 * Math.tanh(g / .5)); o.y = ground(o.x, o.z); }); out.push(S); } return steps === 1 ? out[0] : out;
  }

  // What a person is doing with themselves at the moment: an attitude and how far into it they are.
  mind(p, s, t, m) {
    const w = p.who; m.pose = w.walk || w.pose; m.w = 1; m.tip = m.turn = m.nod = m.lean = 0;
    if (s.place !== undefined && s.why === 'queue') {              // waiting. Every so often somebody leans out to see whether it is moving.
      const k = ease(s.s / .7), u = (t * .13 + rand(p.i + 60)) % 1, peek = k * ease(u * 9) * (1 - ease((u - (w.wait === 'lean' ? .62 : .24)) * 9)); if (w.wait !== w.walk) { m.pose = w.wait === 'lean' ? undefined : w.wait; m.w = k; } m.tip = -.17 * peek * (p.i % 3 ? 1 : -1); m.turn = .45 * peek * (p.i % 3 ? -1 : 1); m.lean = .05 * peek; if (peek > .02 && w.wait === 'phone') m.w = k; }
    else if (s.why === 'think') { m.pose = 'chin'; m.w = ease(s.s / .25); } else if (s.why === 'home') m.w = 1 - ease(s.s / .2); else if (s.why === 'wonder') { m.pose = 'neck'; m.w = ease(s.s / .4) * (1 - ease((s.s - 1.1) / .3)); m.turn = .5 * Math.sin(s.s * 4); }
    if (s.v > 1.8) m.w *= 1 - ease((s.v - 1.8) * 3) * (w.walk === 'mother' || w.walk === 'child' ? 0 : 1);
    return m;
  }
  pose(t, people, brolly, shadow, red = false, cart = null) {
    const busy = red && [...this.ideas, ...(this.maybe ? [this.maybe] : [])].some(e => t - e.t > .1 && t - e.t < 17), [S, B] = this.all(t, 2), m = this.now ||= {};
    this.people.forEach((p, i) => {
      const s = S[i], b = B[i], r = busy && p.local ? 1 : 0, vx = (s.x - b.x) / LAG, vz = (s.z - b.z) / LAG, v = Math.hypot(vx, vz), real = v < 9, front = s.q > .5 ? 0 : p.dir > 0 ? Math.PI : 0, go = Math.atan2(vx, vz), e = ease((v - .12) / .5); shadow?.put(s.x, s.y + .012, s.z, .62 * p.h);
      if (!people.sees(s.x, s.z)) return; let da = go - front; da = Math.atan2(Math.sin(da), Math.cos(da)); m.x = s.x; m.y = s.y; m.z = s.z; m.yaw = real ? front + da * e + (s.q > .5 ? (1 - e) * .35 * Math.sin(p.i * 2.7) : 0) : front; m.v = real ? v : p.v; m.ph = s.ph; m.i = p.i; m.t = t; m.red = r; m.umbrella = p.up ? s.open : undefined; this.mind(p, s, t, m);
      if (!people.add(p.who, m)) return; if (p.who.cart && cart) { const [x, y, z] = people.pull, a = Math.asin(clamp((y - s.y - .078) / .762, -.99, .99)) - 1.1659, q = m.yaw / 2; cart.put(x, y, z, 1, Math.sin(-a / 2) * Math.cos(q), Math.cos(a / 2) * Math.sin(q), -Math.sin(-a / 2) * Math.sin(q), Math.cos(a / 2) * Math.cos(q), 1, 1, 1, 1, r); }
      if (p.up) this.umbrella(p, s, m, t, people.hand, brolly, r);
    });
  }
  // The fist holds the handle. Open, the umbrella stands on it and leans in over its owner; shut, it hangs from it with its point down.
  umbrella(p, s, m, t, H, brolly, r) {
    const f = 1 - s.open, L = .53, gust = .035 * Math.sin(t * .9 + p.i * 2.1) + .02 * Math.sin(t * 2.3 + p.i), a = f * 2.96 + (.10 + .10 * clamp(m.v - 1.4)) * s.open * (p.i % 4 === 1 ? -1.6 : 1) + gust * .5 * s.open, b = s.open * (.13 + .06 * Math.sin(p.i * 3.3) + gust * .6);        // forward, and across
    const sa = Math.sin(a / 2), ca = Math.cos(a / 2), sb = Math.sin(b / 2), cb = Math.cos(b / 2), sy = Math.sin(m.yaw / 2), cy = Math.cos(m.yaw / 2), x = sa * cb, y = sa * sb * -1, z = ca * sb, w = ca * cb;      // nod and lean, then turn with the body
    const X = x * cy + z * sy, Y = y * cy + w * sy, Z = z * cy - x * sy, W = w * cy - y * sy, ux = 2 * (X * Y - W * Z), uy = 1 - 2 * (X * X + Z * Z), uz = 2 * (Y * Z + W * X); brolly.put(H[0] + ux * L, H[1] + uy * L, H[2] + uz * L, p.h < .85 ? .8 : .94 + .07 * Math.sin(p.i * 5.1), X, Y, Z, W, ...p.bro, .1 + .9 * s.open, r);
  }
}
const at0 = {};
// People who are not going anywhere.
export function loiter(t, people, stool, shadow) { STANDING.forEach((o, i) => { const [x, y, z] = o.at, h = o.who.size; shadow?.put(x, y + .012, z, .62); if (o.stool) stool?.put(x, y + .235, z, 1, 0, 0, 0, 1); Object.assign(at0, { x, y: o.stool ? y + .47 : y, z, yaw: o.yaw, ph: 0, v: 0, i: 200 + i, t, pose: o.pose, w: 1, sit: o.stool ? 1 : 0, lamp: 0, red: 0, umbrella: undefined, turn: 0, tip: 0, nod: 0, lean: 0 }); people.add(o.who, at0); }); }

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
  draw(t, pool, red, people) { const A = this.all(t); for (const p of A) { if (people) this.riders(p, t, people, red); pool.put(p[0], .0, p[1], 1, 0, Math.cos(p[2] / 2), 0, -Math.sin(p[2] / 2), 1, 1, 1, 1, red ? 1 : 0); } return A; }      // the model looks the other way, hence the half turn
  riders(p, t, people, red) {
    const a = Math.PI + p[2], c = Math.cos(a), n = Math.sin(a); if (!people.sees(p[0], p[1], 5)) return; const rock = Math.sin(t * 2.1) * .012 + Math.sin(t * 5.3) * .005;
    RIDERS.forEach((o, i) => { const [x, z, y] = o.at; people.add(o.who, { x: p[0] + x * c + z * n, y, z: p[1] + z * c - x * n, yaw: a + o.yaw, sit: 1, lamp: 1, pose: o.pose, w: 1, turn: o.turn || 0, tip: (o.tip || 0) + rock, nod: (o.nod || 0) + rock, i: 300 + i, t, v: 0, ph: 0, red: red ? 1 : 0 }); });
  }
}
