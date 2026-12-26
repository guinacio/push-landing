// Push without touching. Aim, and the sheet draws where everything will end up; let go of the thought and it is unmade.
let app, load; const Z = -19.3, A = ['boxA', .56, .40, .42, 70], B = ['boxB', .40, .32, .36, 60], C = ['boxC', .74, .54, .50, 90];
export default {
  setup(a) {
    app = a; const T = a.time, S = a.street; for (const n of ['boxA', 'boxB', 'boxC', 'bag', 'stool']) S.pool(n, 26, .12);
    const col = (x, z, list, tw = 0) => { let y = .145; list.forEach(([m, w, h, d, den], k) => { const r = tw + (k * 2.399 % 1 - .5) * .22; T.add({ mesh: m, tag: 'load', shape: ['box', w, h, d], pos: [x + (k * .618 % 1 - .5) * .05, y + h / 2 + .002, z + (k * .414 % 1 - .5) * .05], rot: [0, Math.sin(r / 2), 0, Math.cos(r / 2)], density: den, tint: [.74 + .1 * (k % 2), .84 + .06 * (k % 2), 1.0], shade: w * 1.5 }); y += h + .003; }); };
    col(4.55, Z + 1.30, [C, A, B], 1.57); col(4.42, Z + .55, [A, A, A, A, B], .1); col(4.70, Z - .20, [C, C, A, B], 1.5); col(4.40, Z - 1.0, [C, A, A], .2); col(5.35, Z + .9, [C, C, A], 1.57); col(5.40, Z - .6, [A, C, C], 0);
    T.add({ mesh: 'bag', tag: 'load', shape: ['box', .60, .46, .34], pos: [4.1, .38, Z - 2.0], rot: [0, .5, 0, .866], density: 30, friction: .8 }); T.add({ mesh: 'bag', tag: 'load', shape: ['box', .60, .46, .34], pos: [4.75, .38, Z - 2.2], rot: [0, .2, 0, .98], density: 30, friction: .8 }); T.add({ mesh: 'bag', tag: 'load', shape: ['box', .60, .46, .34], pos: [4.4, .84, Z - 2.1], rot: [0, .1, 0, .995], density: 30, friction: .8 });
    for (let k = 0; k < 3; k++) T.add({ mesh: 'stool', tag: 'load', shape: ['cyl', .47, .19], pos: [4.05 + k * .02, .38 + k * .48, Z + 2.15], density: 40 });
    load = T.things.flatMap((o, i) => o.tag === 'load' ? [i] : []); this.home = load.map(i => ({ ...T.things[i] }));
    a.hit = (i, v) => { const n = performance.now(); if (n - (this.hitAt || 0) < 45) return; this.hitAt = n; const k = i * 7, c = a.time.cur, m = a.time.things[i].mesh; a.play(m === 'stool' ? 'stool' : 'box1', { pos: [c[k], c[k + 1], c[k + 2]], gain: Math.min(1, v / 6), rate: .85 + Math.random() * .35 }); };
  },
  pick(ray) { let best = null, e = 1e9; const c = app.time.cur; for (const i of load) { const k = i * 7, x = c[k] - ray.origin.x, y = c[k + 1] - ray.origin.y, z = c[k + 2] - ray.origin.z, D = ray.direction, l = x * D.x + y * D.y + z * D.z; if (l < 0) continue; const ox = x - D.x * l, oy = y - D.y * l, oz = z - D.z * l, d = Math.hypot(ox, oy, oz); if (d < .42 && l + d * 2 < e) { e = l + d * 2; best = { i, off: [ox, oy, oz], l, d: [D.x, D.y, D.z] }; } } return best; },
  // away from you, and away from the side you caught it on
  shove({ i, off, d }) { return w => { const p = w.at(i), dx = d[0] * .75 + off[0] * 1.5, dz = d[2] * .75 + off[2] * 2.6 - .15, L = Math.hypot(dx, dz) || 1; for (const j of w.ids('load')) { const q = w.at(j), r = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]), f = j === i ? 1 : Math.max(0, 1 - r / 2.2) * .8; if (f > .02) { w.push(j, dx / L * 6.4 * f, 2.6 * f + off[1] * 3 * f, dz / L * 6.4 * f); w.spin(j, dz * 5 * f, off[2] * 6 * f, -dx * 5 * f); } } }; },
  heave: w => { for (const j of w.ids('load')) { const q = w.at(j), h = .35 + q[1] * .42; w.push(j, -4.6 * h - (j % 3) * .3, 1.5 * h, (-19.3 - q[2]) * -.55 + ((j * 7) % 5 - 2) * .22); w.spin(j, (j % 3 - 1) * 2, (j % 5 - 2) * 1.2, 3.2 * h); } },
  // The sheet has to have drawn it before you may do it: a thought younger than this is kept until it is old enough.
  decide(f) { const old = app.t - (this.since ?? app.t); if (this.wait) return; if (old > .95) return f(); this.wait = [app.t + .95 - old, f]; app.say('movers', ''); },
  aim(ray, e) { if (this.wait || (this.hot && e?.type === 'pointerdown')) return; const v = document.getElementById('view'); const h = ray && this.pick(ray); v.style.cursor = h ? 'pointer' : ''; if (!h) { this.hot = null; if (!this.word) app.time.forget(); return; } if (this.hot?.i !== h.i) this.since = app.t; this.hot = h; app.time.consider(`${h.i}:${Math.round(h.off[0] * 5)}:${Math.round(h.off[1] * 5)}:${Math.round(h.off[2] * 5)}`, this.shove(h)); },
  tap(ray) { if (!this.hot) this.aim(ray); const h = this.hot; if (h) this.decide(() => this.go(app.time.thought || this.shove(h), h.i)); },      // exactly what was drawn, not what the hand is over by now
  consider(n) { if (this.wait) return; if (n && n !== this.word) this.since = app.t; this.word = n; if (n === 'shove') app.time.consider('heave', this.heave); else if (n === 'stack') app.time.consider('stack', this.restack()); else app.time.forget(); },
  act(n) { if (n === 'shove') { if (this.word !== n) { this.consider(n); this.since = app.t; } this.decide(() => { this.word = null; this.go(this.heave, load[4]); }); } else { app.time.commit(this.restack()); app.play('boxes', { pos: [4.6, .8, Z], gain: .5, rate: 1.25 }); app.say('movers', 'As it was. More or less.'); } },
  restack() { const H = this.home; return w => load.forEach((i, k) => w.place(i, [H[k].pos[0], H[k].pos[1] + .01, H[k].pos[2]], H[k].rot || [0, 0, 0, 1])); },
  go(act, i) { this.since = app.t; const c = app.time.cur, k = i * 7; app.time.commit(act); this.hot = null;      // done is done: the next push is of what is under the pointer by then, and it is drawn first
    app.play('push', { pos: [c[k], c[k + 1], c[k + 2]] }); app.play('boxes', { pos: [c[k], .6, c[k + 2]], delay: .28 }); app.wave(c[k], c[k + 1], c[k + 2], 1); app.tick('movers'); this.count = 0; this.said = app.t + 2.6; this.mine = app.note('shove', { clip: this.clip = [], from: Math.round(Math.hypot(c[k] - app.walk.cam.position.x, c[k + 2] - app.walk.cam.position.z)) }); this.clipT = 0; },
  forget() { this.said = 0; this.clip = this.wait = null; app.time.commit(this.restack()); },
  leave() { this.wait = null; app.time.forget(); this.hot = this.word = null; document.getElementById('view').style.cursor = ''; },
  tick(dt, t) {
    if (this.wait && t > this.wait[0]) { const f = this.wait[1]; this.wait = null; f(); }
    if (this.clip && (this.clipT += dt) >= this.clip.length / 15) { this.clip.push(app.time.cur.slice()); if (this.clip.length > 66) this.clip = null; }
    if (this.said && t > this.said) { this.said = 0; const c = app.time.cur, n = load.filter((i, k) => Math.hypot(c[i * 7] - this.home[k].pos[0], c[i * 7 + 1] - this.home[k].pos[1], c[i * 7 + 2] - this.home[k].pos[2]) > .25).length, r = load.filter(i => Math.abs(c[i * 7]) < 1.1).length; this.mine.n = n; app.say('movers', r ? `${n} moved. ${r} on the tram line. That is the tram’s problem.` : n ? `${n} moved. Drawn first, done second.` : 'Nothing moved. You blinked.'); }
  },
  notes(s, at) {
    const T = app.time; if (T.busy) return; const m = load.map(i => [i, Math.hypot(T.next[i * 7] - T.cur[i * 7], T.next[i * 7 + 1] - T.cur[i * 7 + 1], T.next[i * 7 + 2] - T.cur[i * 7 + 2])]).filter(a => a[1] > .5).sort((a, b) => b[1] - a[1]).slice(0, 4);
    for (const [i] of m) { const p = []; for (let k = 0; k <= 30; k += 2) { const o = i * 93 + k * 3, q = at(T.trail[o], T.trail[o + 1], T.trail[o + 2]); if (q) p.push(q); } s.path(p); } if (!m.length && !app.done.has('movers')) { const q = at(4.42, 2.5, Z + .55); if (q) { s.write('this one', q[0] - 78, q[1] - 20, 29); s.path([[q[0] - 20, q[1] - 16], [q[0], q[1] + 12]], undefined, false); } }
  },
};
