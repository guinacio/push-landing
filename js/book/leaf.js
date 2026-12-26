// One leaf: the paper, and everything on it. Draws a finished page at once, or a page that is still arriving at the speed of a hand.
import { Pencil, pulls, struck, bounds, random, PAGE } from './pencil.js';
import { readAll, wax, LIMIT } from './hand.js';

const seed = id => [...id].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0, 2166136261);
/** the marks of a page by the thing they belong to. Names are whatever the model liked, `constructor` too: no prototype */
export const groups = marks => { const by = Object.create(null); let cur; for (const m of marks) if (m.k === 'group') cur = m.name; else if ((m.of || cur) && !['strike', 'alt'].includes(m.k)) (by[m.of || cur] ||= []).push(m); return by; };
/** a thing from an earlier page, where `again` puts it: ordinary marks, f times as thick, still of the thing they were */
export function moved(old, m) {
  const b = old && bounds(old); if (!b) return []; const s = m.by / 100, X = x => b[0] + (x - b[0]) * s + m.dx, Y = y => b[1] + (y - b[1]) * s + m.dy;
  return old.map(o => ({ ...o, of: m.name, f: (o.f || 1) * Math.max(.7, s), ...(o.pts ? { pts: o.pts.map(([x, y]) => [X(x), Y(y)]) } : { x: X(o.x), y: Y(o.y), s: o.s * s }) }));
}
/** Everything on a page as ordinary marks. A thing that came back from the page before may itself have come from the one before that. */
export function marksOf(page, find, seen = new Set()) {
  if (seen.has(page.id)) return []; seen.add(page.id); const before = page.before && find(page.before), old = before ? groups(marksOf(before, find, seen)) : Object.create(null), out = []; let n = 0;
  for (const m of readAll(page.lines.join('\n'), { before: Object.keys(old) })) for (const o of m.k === 'again' ? moved(old[m.name], m) : [m]) { n += wax(o); if (n <= LIMIT.wax && out.length < 700) out.push(o); } return out;
}
function paper(c, w, h, r) {
  c.globalCompositeOperation = 'source-over'; c.fillStyle = '#efeadc'; c.fillRect(0, 0, w, h); const g = c.createLinearGradient(0, 0, w, 0); g.addColorStop(0, 'rgba(70,55,35,.26)'); g.addColorStop(.05, 'rgba(90,72,48,.07)'); g.addColorStop(.3, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(110,88,55,.10)'); c.fillStyle = g; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 5; i++) { const x = r() * w, y = r() * h, q = (.05 + r() * .16) * w, s = c.createRadialGradient(x, y, q * .2, x, y, q); s.addColorStop(0, 'rgba(140,110,60,.05)'); s.addColorStop(.86, 'rgba(140,110,60,.06)'); s.addColorStop(1, 'rgba(140,110,60,0)'); c.fillStyle = s; c.fillRect(x - q, y - q, 2 * q, 2 * q); }
  c.strokeStyle = 'rgba(90,70,40,.10)'; c.lineWidth = w / 700; for (let i = 0; i < 3; i++) { let x = r() * w, y = r() < .5 ? 0 : h; const d = y ? -1 : 1; c.beginPath(); c.moveTo(x, y); for (let k = 0; k < 5; k++) c.lineTo(x += (r() - .5) * w * .05, y += d * r() * h * .05); c.stroke(); }      // creases from the edge
}
export class Leaf {
  constructor(canvas) { this.canvas = canvas; this.ctx = canvas.getContext('2d'); this.queue = []; }
  size(cssWidth) { const w = Math.round(Math.min(1500, cssWidth * Math.min(2, devicePixelRatio || 1))); this.canvas.width = w; this.canvas.height = Math.round(w * PAGE.h / PAGE.w); this.pencil = new Pencil(this.ctx, w / PAGE.w); }
  /** a page with nothing on it yet; old: the things of the page it answers */
  begin(page, old = {}) { this.stop(); this.old = old; this.r = random(seed(page.id)); paper(this.ctx, this.canvas.width, this.canvas.height, this.r); }
  #pulls(m) { const l = pulls(m, this.r); return m.f ? l.map(u => ({ ...u, w: u.w * m.f })) : l; }
  /** all of it, now; gone: names of the things a later page has crossed out */
  show(page, marks, gone = []) { this.begin(page); const by = groups(marks); for (const m of marks) for (const u of this.#pulls(m)) this.pencil.lay(u); for (const n of gone) this.cross(by[n], true); }
  cross(marks, now) { const b = marks && bounds(marks); if (!b) return; for (const u of struck(b, this.r)) now ? this.pencil.lay(u) : this.queue.push(u); if (!now) this.#run(); }
  add(m) { for (const o of m.k === 'again' ? moved(this.old[m.name], m) : [m]) this.queue.push(...this.#pulls(o)); this.#run(); }
  get idle() { return !this.queue.length; }
  stop() { cancelAnimationFrame(this.raf); this.raf = 0; this.queue = []; this.at = 0; }
  #run() {
    if (this.raf) return; let last = performance.now(); const step = t => {
      const dt = Math.min(.05, (t - last) / 1000); last = t; let left = dt * 620 * (1 + Math.max(0, this.queue.length - 14) / 16);          // units of paper; a hand that has fallen behind hurries
      while (left > 0 && this.queue.length) { const u = this.queue[0], from = this.at; let i = from; while (i < u.pts.length - 1 && left > 0) { left -= Math.hypot(u.pts[i + 1][0] - u.pts[i][0], u.pts[i + 1][1] - u.pts[i][1]) / (u.fast || 1); i++; } this.pencil.lay(u, from, i); this.tip = u.pts[i]; if (i >= u.pts.length - 1) { this.queue.shift(); this.at = 0; left -= 12; } else this.at = i; }
      if (this.queue.length) this.raf = requestAnimationFrame(step); else { this.raf = 0; this.rest?.(); }
    }; this.raf = requestAnimationFrame(step);
  }
}
