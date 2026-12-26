// Where you are on the street, read from the scroll bar. Knows nothing of cameras, so it works before the street does.
// Between two stops there is nowhere to stand: let go halfway and the walk finishes itself, in the direction you were going.
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const TURN = .05, REST = 380;                      // the sheet turns over at 5 % of the way, and the feet follow; how long a pause is a stop, in ms

export class Scroll {
  constructor(sections, still) {
    this.sections = sections; this.still = still; this.k = 0; this.want = 0; this.raw = 0; this.y = -1; this.heading = 0; this.tween = null; this.touching = false; this.moved = 0; this.off = new AbortController();
    const on = (n, f) => addEventListener(n, f, { passive: true, signal: this.off.signal }), touch = () => { this.moved = performance.now(); };
    on('wheel', e => { touch(); const w = this.tween; if (w && Math.sign(e.deltaY) === Math.sign(w.y1 - w.y0)) w.d = Math.max(w.t + .25, w.t + (w.d - w.t) * .72); else this.halt(); });     // another notch the same way means hurry up
    on('touchstart', () => { this.touching = true; this.halt(); }); for (const n of ['touchend', 'touchcancel']) on(n, e => { this.touching = e.touches.length > 0; touch(); });
    on('keydown', e => { if (/^(Arrow(Up|Down)|Page|Home|End| )/.test(e.key) && !e.target.closest?.('input,button')) { touch(); this.halt(); } }); on('pointerdown', touch); on('scroll', () => { if (!this.tween) touch(); }); on('resize', () => this.measure());
    this.measure();
  }
  dispose() { this.off.abort(); }
  // The street is as long as the window is high. Turn the phone and every shop is somewhere else on the scroll bar, so you are put back
  // where you stood, before anything reads the old number against the new street.
  measure() {
    const was = this.tops, T = this.tops = this.sections.map(s => s.offsetTop); if (was && T.some((y, i) => Math.abs(y - was[i]) > .5)) { const w = this.tween, y = this.top(this.raw); if (w) { w.y0 = this.top(w.r0); w.y1 = T[w.i]; } if (Math.abs(y - scrollY) > .5) scrollTo({ top: y, behavior: 'instant' }); } this.read(true);
  }
  top(r) { const T = this.tops, i = Math.min(T.length - 1, Math.floor(r)), a = T[i]; return a + ((T[i + 1] ?? a) - a) * (r - i); }
  read(force) {
    const y = scrollY; if (y === this.y && !force) return; const T = this.tops; let i = 0; while (i < T.length - 1 && y >= T[i + 1] - .5) i++;
    const f = i < T.length - 1 ? clamp((y - T[i]) / (T[i + 1] - T[i])) : 0; if (this.y >= 0 && y !== this.y) this.heading = Math.sign(y - this.y); this.y = y; this.raw = i + f; this.want = i + smooth(TURN, .86, f); if (force || this.still) this.k = this.want;
  }
  get at() { return Math.round(this.k); }
  // the paper has already arrived
  get bound() { const r = this.raw, n = Math.floor(r), f = r - n; if (this.tween) return this.tween.i; return f < TURN + .01 ? n : f > .95 ? n + 1 : this.heading >= 0 ? n + 1 : n; }
  goto(i, sec) { this.measure(); const y1 = this.tops[i], far = Math.abs(this.raw - i); if (this.still) { scrollTo(0, y1); this.read(true); this.arrived?.(i); return; } this.tween = { i, r0: this.raw, y0: scrollY, y1, t: 0, d: sec ?? clamp(.45 + far * 1.5, .5, 4) }; }
  halt() { this.tween = null; }
  // nobody stays between two shops
  settle(now) {
    if (this.tween || this.touching || now - this.moved < REST) return; const n = Math.floor(this.raw), f = this.raw - n; if (f < .004 || f > .996) return;
    this.goto(this.heading < 0 ? (f > .97 ? n + 1 : n) : (f < .03 ? n : n + 1));
  }
  step(dt) {
    const w = this.tween; if (w) { w.t += dt; const u = clamp(w.t / w.d), e = u < .5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u); scrollTo(0, w.y0 + (w.y1 - w.y0) * e); if (u >= 1) { this.halt(); this.read(); this.arrived?.(w.i); } } else this.settle(performance.now());
    this.read(); this.k += (this.want - this.k) * (1 - Math.exp(-dt * 9)); if (Math.abs(this.want - this.k) < 1e-4) this.k = this.want;
  }
}
