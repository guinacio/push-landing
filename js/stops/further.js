// Four seconds is comfortable. This is the rest.
let app; const W = () => app.sheet.words[10], B = () => W().querySelector('.act');
export default {
  setup(a) { app = a; this.far = 0; },
  set(n) { this.far = n; W().dataset.far = n; const b = B(); b.firstChild.textContent = n === 1 ? 'Push' : 'Look further'; b.hidden = n === 2; app.sheet.rings(); },
  act() {
    const S = app.sound; if (this.far === 0) { this.set(1); app.lights.out(app.t + 4, 7); S?.music?.('out', 5); S?.chill?.(1); this.off = app.t + 4; this.k = 0; app.note('further'); }
    else if (this.far === 1) { this.set(2); app.lights.back(app.t + .25, 3.6); S?.music?.('on', .4); S?.chill?.(0); app.play('push', {}); app.play('neonon', { pos: [0, 8, -80], delay: .4 }); app.wave(0, 3, -80, 1); this.off = 0; }
  },
  tick(dt, t) { if (this.off && t > this.off && this.k < 7) { if (t > this.off + this.k * .85) { app.play('neonoff', { pos: [this.k % 2 ? 5 : -5, 7, -12 - this.k * 13], gain: .8 }); this.k++; } } if (this.far === 1 && app.walk.k < 8.4) { this.set(0); app.lights.back(t, 1.5); app.sound?.music?.('street', 3); app.sound?.chill?.(0); this.off = 0; } },
  leave() { if (this.far === 1 && app.walk.k > 10) this.act(); },
  notes(s) { if (this.far === 0) s.write('further than this?', 14, s.h - 16, 30); if (this.far === 1) s.write(app.t < this.off ? 'watch' : 'all of it', 14, s.h - 16, 32); },
};
