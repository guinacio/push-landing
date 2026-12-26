// The same street in pictures. They are what you see first, what the live street then replaces, and what stays if it never comes.
// While you wait, the sheet does what it does about everything: it says when.
const root = document.documentElement, NEED = 4.2e6;      // roughly what has to arrive before the street can move, in bytes on the wire

export class Pictures {
  constructor(app) {
    this.app = app; this.img = document.getElementById('poster'); this.tall = matchMedia('(max-aspect-ratio: 1/1)'); this.k = 0; this.n = 99; this.only = false; this.on = true; this.born = this.heard = performance.now(); this.told = this.got = 0;
    this.load(app.walk.at); this.run();
  }
  run() {
    const { app } = this; this.off = new AbortController(); addEventListener('resize', () => this.load(this.k), { signal: this.off.signal });
    let last = performance.now(); const loop = now => { if (!this.on) return; requestAnimationFrame(loop); if (now - last > 1000) this.heard = now;      // nobody was looking, so nobody was waiting
      app.walk.step(Math.min(.05, (now - last) / 1000)); last = now; this.look(); if (!this.only) this.wait(now); }; requestAnimationFrame(loop);
  }
  look() { const { walk, sheet, deck } = this.app; sheet.show(walk.bound); const k = this.app.here = walk.at; if (k === this.k) return; this.k = k; deck.mood(); clearTimeout(this.to); this.to = setTimeout(() => this.load(k), 140); }
  load(k) {
    if (k || this.only || this.moved) { this.moved = true; this.img.closest('picture').querySelector('source')?.remove(); this.img.src = `assets/img/see-${k}${this.tall.matches ? '-tall' : ''}.webp`; }
    const i = new Image(); i.onload = () => { if (this.on && this.k === k) { this.ink = i; this.draw(); } }; i.src = `assets/img/ink-${k}.webp`;
  }
  draw(note) {
    const s = this.app.sheet, c = s.canvas; if (!this.ink) return; const w = c.clientWidth, h = c.clientHeight; if (s.w !== w || s.h !== h) s.size(); s.ctx.setTransform(1, 0, 0, 1, 0, 0); s.ctx.clearRect(0, 0, c.width, c.height); s.ctx.drawImage(this.ink, 0, 0, c.width, c.height);
    if (note && document.fonts.check('30px Pen')) s.write(note, 14, s.h - 14, 30);
  }
  // when the street will be here, judged by how fast it has been coming so far; it never changes its mind upwards
  wait(now) {
    if (now - this.born < 2200 || now - this.told < 1000) return; this.told = now; const L = performance.getEntriesByType('resource'), got = L.reduce((a, e) => a + (e.encodedBodySize || 0), 0), s = now / 1000; if (got > this.got) { this.got = got; this.heard = now; }
    this.n = Math.max(0, Math.min(this.n - 1, Math.ceil((NEED - got) / Math.max(2e4, got / s)))); this.draw(this.n < 2 ? 'any second now' : `${this.app.next ? 'door opens' : 'street'} in ${this.n}`);
    if (now - this.heard > 6e4) this.stay('the street stopped arriving');
  }
  // this is all there will be: no WebGL, no physics, a broken wire, or simply asked for
  stay(why) {
    if (this.only || !this.on) return; console.info('pictures:', why); const { deck, walk } = this.app; this.only = true; root.classList.add('flat'); document.querySelector('.pics').hidden = false; this.load(this.k);
    this.app.stops = [{ act: n => { deck.set(n === 'push'); if (n === 'push') { this.app.play('push'); this.app.play('dooropen'); } walk.goto(1); } }]; const w = this.app.next; this.app.next = null; if (w) { w.b.classList.remove('sure'); this.app.stops[w.i]?.act(w.name); }
  }
  // the street was here and is gone, for a moment or for good
  back(ever) { if (!this.on) { this.on = true; this.k = -1; this.born = Infinity; this.run(); } if (ever) this.stay('the graphics chip went away'); }
  leave() { this.on = false; this.off.abort(); clearTimeout(this.to); root.classList.remove('flat'); document.querySelector('.pics').hidden = true; }
}
