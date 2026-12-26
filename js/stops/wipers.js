// The glass is steamed up and everything you did tonight is written in it. Then it is not.
import * as THREE from 'three';
import { U } from '../shaders.js';
import { Steam } from '../steam.js';
let app; const W = 1024;
const LINE = { door: e => e.loud ? 'pushed the door' : 'pushed it, gently', tram: () => 'called a tram', shove: e => `moved ${e.n || 'some'} boxes`, thought: e => ({ dry: 'stopped the rain', queue: 'started a queue', stove: 'lit eleven stoves' })[e.n], umbrella: () => 'hid something', cat: e => e.real ? 'bought a gold cat' : ({ carton: 'bought a box', stool: 'bought a stool', bottle: 'bought a bottle', saltfish: 'bought a fish' })[e.was], scream: e => `broke ${e.n} bottles`, mend: () => 'mended a window', sniff: e => ({ box: 'smelled a box', handle: 'smelled a door handle', fish: 'smelled a fish' })[e.n], further: () => 'looked further' };
export default {
  setup(a) { app = a; this.f = 0; this.want = 0; },
  build() { this.s?.tex.dispose(); this.m?.geometry.dispose(); this.m?.material.dispose(); const H = Math.round(W * app.walk.H / app.walk.W), p = app.post; this.H = H; this.s = new Steam(W, H, { tA: { value: p.mips[0].texture }, tB: { value: p.mips[2].texture }, tC: { value: p.mips[3].texture }, uRes: p.u.uRes, uT: U.uT, uInk: U.uInk }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2)); g.setIndex([0, 1, 2, 0, 2, 3]); const m = this.m = new THREE.Mesh(g, this.s.material([0, 0, 1, 1], true)); m.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(m); },
  enter() { this.last = null; if (this.clean) { if (!app.log.length) return; this.clean = false; } this.want = 1; this.steam(); app.play('steam', { gain: .5 }); },
  steam() {
    this.build(); const s = this.s, [x0, y0, x1, y1] = app.walk.free, k = W / app.walk.W, w = (x1 - x0) * k, h = (y1 - y0) * k; let L = this.list(); if (!L.length) L = ['walked past', 'touched nothing', 'saw everything'];
    this.s.x.font = '100px Pen'; const size = Math.min(w / 8.2, w * 80 / Math.max(...L.map(l => this.s.x.measureText(l).width)), h / (L.length + 1.6), 78); L.forEach((l, i) => s.text(l, x0 * k + w * (.07 + .10 * ((i * .618) % 1)), y0 * k + h * .12 + size * (i + .8) * Math.min(1.5, (h * .82) / (L.length * size)), size)); s.weep(6); this.L = L;
  },
  // everything you did tonight, each kind of thing once, so that nothing has to be left off
  list() {
    const G = app.log, cats = G.filter(e => e.what === 'cat'), real = cats.some(e => e.real), last = new Map(); for (const e of G) if (e.what !== 'cat' || cats.length === 1) { const l = LINE[e.what]?.(e); if (l) last.set(e.what === 'thought' ? l : e.what, l); }
    if (cats.length > 1) last.set('cat', `bought ${['', '', 'two', 'three', 'four', 'five'][Math.min(5, cats.length)]} cats, ${real ? 'one' : 'none'} real`); return [...last.values()];
  },
  leave() { this.last = null; if (!this.clean) this.want = 0; },
  aim(ray, e) { if (!e) { this.last = null; return; } if (!this.scene || this.clean) return; const x = e.clientX * W / app.walk.W, y = e.clientY * this.H / app.walk.H; if (this.last && (e.pointerType !== 'mouse' || e.buttons || app.here === 9)) { this.s.wipe(this.last[0], this.last[1], x, y, e.pointerType === 'mouse' ? 46 : 70); if (!this.sq || app.t - this.sq > .5) { this.sq = app.t; app.play('squeak', { gain: .35, rate: .8 + Math.random() * .5 }); } if (this.s.wiped > .62) this.forget(); } this.last = [x, y]; },
  release(e) { if (e?.pointerType !== 'mouse') this.last = null; }, press(r, e) { this.last = null; },
  act() { if (this.clean || this.want === 0) { app.say('wipers', 'You have. Twice, possibly.'); return; } if (!this.scene) this.enter(); this.auto = 0; app.play('squeak', { gain: .5 }); },
  forget() { if (this.clean) return; this.clean = true; this.auto = undefined; this.last = null; this.want = 0; app.log.length = 0; app.done.clear(); for (let i = 1; i < 10; i++) { app.sheet.tick(i, false); app.sheet.say(i, ''); } for (const s of app.stops) if (s !== this) s.forget?.();      // walk back and see: it never happened
    app.play('squeak', { gain: .4, rate: 1.3 }); app.sound?.music?.('hush', 2); app.reveal = 0; app.blank = app.t + 1.6; app.say('wipers', 'Good evening. First time on this street?'); },
  tick(dt, t, here) {
    if (!this.scene) return; if (here && !this.clean && Math.abs(this.H / W * app.walk.W / app.walk.H - 1) > .12) this.steam();      // the window has another shape now, so it steams up again
    if (this.auto !== undefined && !this.clean) { const [x0, y0, x1, y1] = app.walk.free, k = W / app.walk.W, q = this.H / app.walk.H, n = 6, p = u => { u = Math.min(n - .001, u); const r = Math.floor(u), f = u - r; return [(x0 + (x1 - x0) * (r % 2 ? 1 - f : f)) * k, (y0 + (y1 - y0) * (r + f + .1) / n) * q]; }; const a = p(this.auto); this.auto += dt * 5; const b = p(this.auto); this.s.wipe(a[0], a[1], b[0], b[1], (y1 - y0) * q / n * .72); if (this.auto >= n) { this.auto = undefined; this.forget(); } }
    this.f += (this.want - this.f) * (1 - Math.exp(-dt * 2.6)); this.s.fog.value = this.f; this.s.tick(dt); app.overlay = this.f > .01 ? this.scene : null;
  },
  notes(s) { if (this.clean) s.write('hello', s.w * .42, s.h * .5, 44, '#1c3590'); },
};
