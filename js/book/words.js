// What you asked, written out by the same pencil on the page across from the drawing. While the drawing is on its way, this is what there is to watch.
import { Pencil, pulls, random } from './pencil.js';
import { width } from './letters.js';
export class Words {
  constructor(canvas) { this.canvas = canvas; this.ctx = canvas.getContext('2d'); }
  /** slow: letter by letter; otherwise all there */
  write(text, slow) {
    cancelAnimationFrame(this.raf); const W = this.canvas.clientWidth || 280, H = this.canvas.clientHeight || 200, k = Math.min(2, devicePixelRatio || 1); this.canvas.width = W * k; this.canvas.height = H * k; const pencil = new Pencil(this.ctx, k), r = random(text.length * 7919 + (text.charCodeAt(0) || 1));
    let h = 30, lines; for (; h > 12; h -= 1.5) { lines = []; let l = ''; for (const w of text.split(' ')) { const n = l ? `${l} ${w}` : w; if (l && width(n) * h > W - 14) { lines.push(l); l = w; } else l = n; } lines.push(l); if (lines.length * h * 1.55 < H - 8 && lines.every(x => width(x) * h < W)) break; }
    const all = lines.flatMap((t, i) => pulls({ k: 'write', c: 'black', p: 4, s: h, x: 4, y: h * 1.3 + i * h * 1.55, text: t }, r).map(u => ({ ...u, w: 2.3 }))); if (!slow) return all.forEach(u => pencil.lay(u));
    let i = 0, at = 0, last = performance.now(); const pace = Math.max(130, all.length * 3.4); const step = t => { let left = Math.min(.05, (t - last) / 1000) * pace; last = t; while (left > 0 && i < all.length) { const u = all[i], n = Math.min(u.pts.length - 1, at + Math.max(1, Math.round(left / 3))); for (let q = at; q < n; q++) left -= Math.hypot(u.pts[q + 1][0] - u.pts[q][0], u.pts[q + 1][1] - u.pts[q][1]); pencil.lay(u, at, n); if (n >= u.pts.length - 1) { i++; at = 0; left -= 4; } else at = n; } if (i < all.length) this.raf = requestAnimationFrame(step); }; this.raf = requestAnimationFrame(step);
  }
  stop() { cancelAnimationFrame(this.raf); }
}
