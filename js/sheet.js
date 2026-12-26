// The sheet of paper: words, map, sound line, and the pen notes on top of the drawing.
const NS = 'http://www.w3.org/2000/svg';
const wob = (r, a) => r + (Math.random() - .5) * a;
export function ring(el, w, h) {                  // a hand-drawn ring, never the same twice
  const s = document.createElementNS(NS, 'svg'), p = document.createElementNS(NS, 'path'), X = (u, a) => (wob(u, a) * w / 100).toFixed(1), Y = (v, a) => (wob(v, a) * h / 40).toFixed(1);
  s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.setAttribute('aria-hidden', 'true'); p.setAttribute('pathLength', '1');
  p.setAttribute('d', `M${X(14, 6)} ${Y(5, 3)} C${X(40, 8)} ${Y(-1, 3)} ${X(97, 4)} ${Y(-1, 4)} ${X(98.5, 2)} ${Y(20, 4)} C${X(99, 2)} ${Y(41, 4)} ${X(56, 8)} ${Y(40, 3)} ${X(34, 6)} ${Y(39, 2)} C${X(8, 5)} ${Y(38, 3)} ${X(0, 3)} ${Y(31, 4)} ${X(1.5, 2)} ${Y(19, 4)} C${X(4, 3)} ${Y(6, 3)} ${X(24, 6)} ${Y(1, 2)} ${X(48, 9)} ${Y(2, 3)}`);
  s.append(p); el.querySelector('svg')?.remove(); el.append(s);
}

export class Sheet {
  constructor(stops) {
    document.querySelector('main').setAttribute('role', 'presentation'); this.where = document.getElementById('where');
    this.el = document.getElementById('sheet'); this.canvas = document.getElementById('drawing'); this.ctx = this.canvas.getContext('2d'); this.text = document.getElementById('text');
    this.words = stops.map(id => { const w = document.querySelector(`#${id} .words`); this.text.append(w); w.dataset.stop = id; return w; });
    this.map = document.getElementById('map'); this.names = this.words.map(w => w.querySelector('.name').textContent); this.drawn = stops.map(id => document.getElementById(id).dataset.drawn);
    this.links = stops.slice(1).map((id, i) => { const a = document.createElement('a'), s = document.getElementById(id); a.href = '#' + id; a.title = this.names[i + 1]; if (i < 9) { a.lang = 'zh-HK'; a.textContent = s.dataset.verb; a.setAttribute('aria-label', a.title); } else { a.className = 'late'; a.textContent = a.title; } this.map.append(a); return a; });
    this.notes = []; this.on = -1;
  }
  show(i) { if (i === this.on) return; this.on = i; this.words.forEach((w, k) => w.classList.toggle('on', k === i)); this.links.forEach((a, k) => k === i - 1 ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')); this.canvas.setAttribute('aria-label', this.drawn[i]); this.rings(); clearTimeout(this.to); this.to = setTimeout(() => { if (this.words[i].contains(document.activeElement)) return; this.tell(this.names[i]); }, 900); }
  tell(t) { this.where.textContent = t; }
  focus(i) { const h = this.words[i].querySelector('h1,h2'); h.tabIndex = -1; h.focus({ preventScroll: true }); }
  rings() { for (const b of this.words[this.on]?.querySelectorAll('.act') || []) if (b.offsetWidth) ring(b, b.offsetWidth + 4, b.offsetHeight + 7); }
  tick(i, b = true) { this.links[i - 1]?.classList.toggle('done', b); }
  say(i, t) { const p = this.words[i].querySelector('.say'); if (p && p.textContent !== t) p.textContent = t; }
  // true to its own size only: a sharper or blunter street behind it is no reason to start the drawing again
  size() { const r = 2, w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (w === this.w && h === this.h) return [this.canvas.width, this.canvas.height]; this.rings(); this.canvas.width = Math.round(w * r); this.canvas.height = Math.round(h * r); this.k = r; this.w = w; this.h = h; return [this.canvas.width, this.canvas.height]; }

  // ---- pen notes, in css pixels of the drawing
  pen(color = '#c3152a', w = 1.7) { const c = this.ctx; c.setTransform(this.k, 0, 0, this.k, 0, 0); c.strokeStyle = c.fillStyle = color; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; return c; }
  write(t, x, y, size = 27, color) { size *= this.w < 380 ? .95 : 1.12; const c = this.pen(color); c.font = `${size}px Pen, PenZh`; x = Math.max(4, Math.min(this.w - c.measureText(t).width - 4, x)); y = Math.max(size * .8, Math.min(this.h - 6, y)); c.save(); c.translate(x, y); c.rotate(-.035); c.globalCompositeOperation = 'destination-out'; c.globalAlpha = .82; c.lineWidth = size * .42; c.strokeText(t, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';      // the pen skips the drawing under a word
    c.lineWidth = size * .034; c.fillText(t, 0, 0); c.strokeText(t, 0, 0); c.restore(); }
  path(pts, color, dash = true, arrow = true) {                   // motion: dashes that end in an arrow
    if (pts.length < 2) return; let L = 0; for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); if (L < 14 && arrow) return;
    const c = this.pen(color, 1.5); c.setLineDash(dash ? [6, 4.5] : []); c.beginPath(); c.moveTo(...pts[0]); for (let i = 1; i < pts.length; i++) c.lineTo(...pts[i]); c.stroke(); c.setLineDash([]); if (!arrow) return;
    const e = pts.at(-1); let k = pts.length - 2; while (k > 0 && Math.hypot(e[0] - pts[k][0], e[1] - pts[k][1]) < 7) k--; const a = Math.atan2(e[1] - pts[k][1], e[0] - pts[k][0]); c.beginPath(); for (const s of [-1, 1]) { c.moveTo(e[0] - Math.cos(a + s * .5) * 8, e[1] - Math.sin(a + s * .5) * 8); c.lineTo(...e); } c.stroke();
  }
  ringAt(x, y, rx, ry, color) { const c = this.pen(color, 1.8); c.beginPath(); for (let i = 0; i <= 26; i++) { const a = -2 + i / 24 * 6.6, w = 1 + Math.sin(i * 1.7) * .03; c.lineTo(x + Math.cos(a) * rx * w, y + Math.sin(a) * ry * w); } c.stroke(); }
}
