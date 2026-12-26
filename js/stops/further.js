// Four seconds is comfortable. This is the rest: the paper runs on to 2022, taking the signs down one by one, and the street follows it.
let app; const LONG = 7.5, W = () => app.sheet.words[10], B = () => W().querySelector('.act');
export default {
  setup(a) { app = a; this.far = 0; this.show = 0; },
  // which paragraph, and which word there is to press; none while it is happening
  set(n) { this.far = n; W().dataset.far = n; const b = B(); b.firstChild.textContent = n === 1 ? 'Push' : 'Look further'; b.hidden = n > 0; app.sheet.rings(); },
  act() {
    const S = app.sound, t = app.t; if (this.far === 1) return this.push(); if (this.far === 2 && B().hidden) return;
    this.set(1); app.lights.out(t + 4, LONG); S?.music?.('out', 5); S?.chill?.(1); this.off = t + 4; this.k = 0; this.show = this.off + LONG + 1; app.note('further');
  },
  push() { if (B().hidden) return; const S = app.sound; this.set(2); app.lights.back(app.t + .25, 3.6); S?.music?.('on', .4); S?.chill?.(0); app.play('push', {}); app.play('neonon', { pos: [0, 8, -80], delay: .4 }); app.wave(0, 3, -80, 1); this.off = 0; this.show = app.t + 9; },
  tap() { this.act(); },
  tick(dt, t, here) {
    if (this.off && t > this.off && this.k < 7 && t > this.off + this.k * .95) { app.play('neonoff', { pos: [this.k % 2 ? 5 : -5, 7, -98 + this.k * 14], gain: .8 }); this.k++; }
    if (this.show && t > this.show) { this.show = 0; B().hidden = false; app.sheet.rings(); }
    if (this.far && !here && Math.abs(app.walk.k - 10) > .6) { if (this.far === 1) { app.lights.back(t, 1.5); app.sound?.chill?.(0); app.deck.mood(); } this.off = this.show = 0; this.set(0); }      // walk away and it was only a drawing
  },
  notes(s, at, t) {
    if (this.far === 0) { s.write('further than this?', 14, s.h - 16, 30); return; } const w = app.lights.wave; if (!w) return;
    if (this.far === 1) { for (const [, p, , size] of app.lights.struck(t + 4)) { const q = at(...p), e = q && at(p[0], p[1] + size * .22, p[2]); if (!q || q[0] < 0 || q[0] > s.w) continue; const r = Math.max(5, Math.min(40, Math.abs(q[1] - e[1]))); for (const k of [-1, 1]) s.path([[q[0] - r, q[1] - r * k], [q[0] + r, q[1] + r * k]], undefined, false, false); } s.write(String(2009 + Math.round(13 * Math.min(1, Math.max(0, (t + 4 - w.t) / w.d)))), s.w - 122, s.h - 16, 50); }
    else if (t < w.t + 6) s.write('2009', s.w - 122, s.h - 16, 50);
  },
};
