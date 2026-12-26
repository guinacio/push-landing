// The door. Two leaves: one lets the street in with its noise, one lets it in without.
let app; const HX = 1.11;
export default {
  setup(a) { app = a; },
  // before you have done anything at all, a tram goes by outside. The sheet mentions it first.
  enter() { if (!this.gone && !this.tram && !app.still) { this.tram = true; setTimeout(() => { if (app.here === 0 && !this.gone) app.stops[1]?.send?.(7.4); }, 1800); } },
  open(loud, asked = true) {
    const d = app.door; if (asked) { app.unasked = false; if (this.gone) { if (!app.log.some(e => e.what === 'door')) app.note('door', { loud, side: loud ? 'left' : 'right' }); this.loud = loud; app.walk.leaf = loud ? -1 : 1; app.deck.set(loud); if (loud) app.play('push', { pos: [-.4, 1.2, 0] }); return; } } else app.unasked = true; this.gone = true; d.want = loud ? [1.5, .06] : [.05, 1.5]; app.walk.leaf = loud ? -1 : 1; app.cast.stopped = app.t; this.loud = loud; app.note('door', { loud, side: loud ? 'left' : 'right' }); app.tick('door');
    if (asked) app.deck.set(loud); else app.deck.mood(); if (loud) { app.play('push', { pos: [-.4, 1.2, 0] }); app.play('dooropen', { pos: [-1, 1.2, 0] }); app.play('doorbell', { pos: [0, 2.3, .2], delay: .12 }); app.wave(-.5, 1.3, 0, .8); }
  },
  // You did come in, and nothing can be done about that. What a finger left on the glass goes, and whoever pushes it again is written down again.
  forget() { app.door.steam.clear(); app.door.write(); },
  act(n) { this.open(n === 'push'); app.walk.goto(1, 3.6); },
  consider(n) { if (this.gone) return; app.door.want = n === 'push' ? [.09, 0] : n === 'gently' ? [0, .05] : [0, 0]; },
  aim(ray) { const h = ray && app.door.hit(ray); if (!this.gone) app.door.want = h ? [h.side ? 0 : .07, h.side ? .05 : 0] : [0, 0]; document.getElementById('view').style.cursor = h ? 'pointer' : ''; if (h?.glass && this.down) { const s = app.door.steam, l = this.last || [h.x, h.y]; s.wipe(l[0], l[1], h.x, h.y, 21); if (Math.hypot(h.x - l[0], h.y - l[1]) > 26) app.play('squeak', { gain: .25 }); this.last = [h.x, h.y]; } else this.last = null; },
  press(ray) { this.down = true; this.last = null; }, release() { this.down = false; this.last = null; },
  tap(ray) { const h = app.door.hit(ray); if (h) this.act(h.side ? 'gently' : 'push'); },
  tick(dt, t, here) {
    const d = app.door, k = app.walk.k; if (!this.gone && app.walk.raw > .16 && app.walk.tween?.i !== 0) this.open(false, false);
    if (k > 2.4) app.cast.stopped = undefined; else if (this.gone) app.cast.stopped ??= app.t; if (this.gone && k > 1.4) { d.want = [0, 0]; d.open = [0, 0]; this.shut = true; } if (this.shut && k < .5 && app.walk.raw > .12) d.want = this.loud ? [1.5, .06] : [.05, 1.5]; app.sound?.door(app.walk.cam.position.z > 0 ? Math.min(1, Math.max(...d.open) * .8) : 1);
  },
  // you, in four seconds
  pose(t, paper) { if (!paper || app.walk.bound !== 0) return; const c = app.cast; c.person.put(.12, 0, -1.7, Math.PI, 1.1, 0, 1, 1, .1, .1, .1, 1, 1); },
  notes(s, at, t) { const x = app.cast.taxi(t + 4), w = x && at(x[0], 1.7, x[1]); if (w && w[0] > 0 && w[0] < s.w) s.write('taxi', w[0] - 20, w[1] - 6, 30); const b = app.cast.tram.pose3(t + 4), q = b && at(b[0], 4.7, b[1]); if (q && Math.abs(b[0]) < 9 && b[1] > -14) s.write('tram', Math.max(10, q[0] - 24), Math.max(34, q[1] - 6), 32); const p = at(.12, 1.9, -1.7); if (p) { s.write('you', p[0] + 22, p[1] - 6, 30); s.path([[p[0] + 20, p[1] - 8], [p[0] + 8, p[1] + 2]], undefined, false); } },
};
