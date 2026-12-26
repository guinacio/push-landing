// node tools/crowd-test.mjs      Does anybody jump, and does the drawing come true?
// Presses every order of the three ideas at several gaps, sixty frames a second, and measures
//   step   the furthest anybody who can be seen moves in one frame (running is about .05 m)
//   drawn  the furthest anybody is, at t, from where the paper put them when it was drawn at t - 4 with the same ideas known
//   turn   the furthest anybody turns in one frame, in radians
//   hand   how much of an attitude anybody drops from one frame to the next, 1 being a hand that jumps from chin to side
//   solid  how often anybody is inside a thing that stands on the pavement (a clipped corner now and then is let pass)
//   hover  the same for the last drawing made while an idea was only being hovered over, just before it was pressed
import { Crowd } from '../js/crowd.js';
import { blocked } from '../js/paths.js';
const KINDS = ['dry', 'queue', 'stove'], GAPS = [.5, 5, 45], N = [[40, 14], [24, 9]];
const seen = o => { const a = Math.abs(o.x); return a < 6.25 || (o.z > -4 || o.z < -104 ? a < 20 : a < 8.8); };      // in front of a wall, on the bottom of a staircase, or in a side street
const grab = (c, t) => c.all(t).map(o => [o.x, o.y, o.z, seen(o), o.open, o.ph]), far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const full = (c, t) => { const [S, B] = c.all(t, 2); return S.map((o, i) => { const p = c.people[i], m = c.mind(p, { ...o, v: 0 }, t, {}); return [o.x, o.y, o.z, seen(o), o.open, o.ph, c.heading(p, o, B[i], t), m.pose, m.pose ? m.w : 0, o.k]; }); }, turn = a => Math.abs(a - 2 * Math.PI * Math.round(a / 2 / Math.PI));
const orders = [[]]; for (let k = 0; k < 4; k++) for (const o of [...orders]) if (o.length === k) for (const d of KINDS) orders.push([...o, d]);
const worst = { step: [0], turn: [0], hand: [0], drawn: [0], hover: [0], open: [0] }, count = { step: 0, turn: 0, hand: 0, drawn: 0, hover: 0, open: 0 }, solid = {}, note = (k, v, ...w) => { count[k]++; if (v > worst[k][0]) worst[k] = [v, ...w]; }; let runs = 0; const every = +process.argv[2] || 1; let all = 0;
for (const [n, stage] of N) for (const gap of [...GAPS, 'mixed']) for (const order of orders) {
  if (!order.length && gap !== .5) continue; if (order.length === 4 && gap === 'mixed' && n < 40) continue; if (all++ % every) continue; runs++;
  const c = new Crowd(n, stage), name = `${order.join(', ') || 'nothing'} every ${gap} s, ${n} people`, T0 = 7 + (runs % 11) * 3.1; let when = T0 + 4; const list = order.map((k, i) => { const e = [when, k]; when += gap === 'mixed' ? GAPS[(i + runs) % 3] : gap; return e; }), end = when + 26, paper = []; let prev = null, changed = -9;
  for (let f = 0; T0 + f / 60 < end; f++) {
    const t = T0 + f / 60; 
    while (list.length && list[0][0] <= t) { const [, kind] = list.shift(); let hover; c.maybe = { kind, t }; hover = grab(c, t + 4); c.maybe = null; c.think(kind, t); changed = t; paper.push([t + 4, t, hover, 'hover']); }
    const now = full(c, t); now.forEach((a, i) => { if (a[3] && blocked(a[0], a[2])) { const k = `${Math.round(a[0] * 2) / 2} ${Math.round(a[2])}`; solid[k] = (solid[k] || 0) + 1; } }); if (prev) now.forEach((a, i) => { if (a[3] && prev[i][3]) { note('turn', turn(a[6] - prev[i][6]), name, `person ${i} at ${t.toFixed(2)}, run ${runs}`); note('hand', a[7] === prev[i][7] ? Math.abs(a[8] - prev[i][8]) : a[8] + prev[i][8], name, `person ${i} at ${t.toFixed(2)}, run ${runs}, ${prev[i][7]} to ${a[7]}`); note('step', far(a, prev[i]), name, `person ${i} at ${t.toFixed(2)}`); note('open', Math.abs(a[4] - prev[i][4]), name); } }); prev = now;
    if (f % 5 === 0) paper.push([t + 4, t, grab(c, t + 4)]); paper.sort((a, b) => a[0] - b[0]); while (paper.length && paper[0][0] <= t + 1e-6) { const [, made, was, how = 'drawn'] = paper.shift(); if (made >= changed) { const real = grab(c, t); was.forEach((a, i) => { if (a[3]) note(how, far(a, real[i]), name); }); } }
  }
}
console.log(runs, 'visits'); for (const [k, [v, ...w]] of Object.entries(worst)) console.log(k.padEnd(6), String(count[k]).padStart(10), 'compared, worst', v.toExponential(2), 'open turn hand'.includes(k) ? '' : `= ${v.toFixed(4)} m`, w.join('; ')); const through = Object.values(solid).reduce((a, b) => a + b, 0); console.log('solid ', String(through).padStart(10), 'times inside something', JSON.stringify(solid)); if (through > count.step / 1e5 || worst.turn[0] > .3 || worst.hand[0] > .25 || worst.step[0] > .12 || worst.drawn[0] > .001 || worst.hover[0] > .001) { console.log('FAIL'); process.exit(1); } console.log('ok');
