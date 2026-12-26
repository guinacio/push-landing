// What you asked, written out by the same pencil on the page across from the drawing. While the drawing is on its way, this is what there is to watch.
import { Pencil, pulls, random } from './pencil.js';
import { width, has } from './letters.js';
import { byHand } from './hand.js';
const LEAST = 14, ROW = 1.55;
export class Words {
  constructor(canvas) { this.canvas = canvas; this.ctx = canvas.getContext('2d'); }
  /** Letters as large as the room allows, or null if this hand cannot write it: a letter it does not have, or too much. */
  #set(text, W, H) {
    if ([...text.normalize('NFD').replace(/\p{M}/gu, '')].some(c => !has(c))) return null;
    for (let h = 30; h >= LEAST; h -= 1) { const lines = []; let l = '', fits = true; for (const w of text.split(' ')) { if (width(w) * h > W - 14) { fits = false; break; } const n = l ? `${l} ${w}` : w; if (l && width(n) * h > W - 14) { lines.push(l); l = w; } else l = n; } lines.push(l); if (fits && lines.length * h * ROW + 10 <= H) return { h, lines }; } return null;
  }
  /** Writes it, letter by letter if slow; says whether it could. */
  write(text, slow, most) {
    this.stop(); const t = byHand(text), W = this.canvas.parentElement.clientWidth - 48, set = W > 60 && this.#set(t, W, most); this.canvas.hidden = !set; if (!set) return false;
    const { h, lines } = set, H = Math.ceil(lines.length * h * ROW + 10), k = Math.min(2, devicePixelRatio || 1); Object.assign(this.canvas.style, { width: `${W}px`, height: `${H}px` }); this.canvas.width = W * k; this.canvas.height = H * k; const pencil = new Pencil(this.ctx, k), r = random(t.length * 7919 + (t.charCodeAt(0) || 1));
    const all = lines.flatMap((x, i) => pulls({ k: 'write', c: 'black', p: 4, s: h, x: 4, y: h * 1.3 + i * h * ROW, text: x }, r, W + 30).map(u => ({ ...u, w: Math.max(1.7, h * .077) }))); if (!slow) { all.forEach(u => pencil.lay(u)); return true; }
    let i = 0, at = 0, last = performance.now(); const pace = Math.max(130, all.length * 3.4); const step = now => { let left = Math.min(.05, (now - last) / 1000) * pace; last = now; while (left > 0 && i < all.length) { const u = all[i], n = Math.min(u.pts.length - 1, at + Math.max(1, Math.round(left / 3))); for (let q = at; q < n; q++) left -= Math.hypot(u.pts[q + 1][0] - u.pts[q][0], u.pts[q + 1][1] - u.pts[q][1]); pencil.lay(u, at, n); if (n >= u.pts.length - 1) { i++; at = 0; left -= 4; } else at = n; } if (i < all.length) this.raf = requestAnimationFrame(step); }; this.raf = requestAnimationFrame(step); return true;
  }
  stop() { cancelAnimationFrame(this.raf); }
}
