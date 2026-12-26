// The pencil. A mark becomes pulls of a hand (points with pressure); a pull is laid down a bit at a time on the tooth of the paper:
// the grain belongs to the page, not to the stroke, so two strokes over each other fill it the way wax does.
import { written, width } from './letters.js';
import { PAGE } from './hand.js';

export const INK = { black: [38, 35, 40], grey: [128, 126, 130], red: [201, 40, 44], orange: [232, 120, 36], yellow: [240, 196, 40], green: [58, 134, 74], blue: [44, 74, 160], sky: [96, 164, 210], purple: [112, 66, 146], pink: [226, 122, 150], brown: [126, 80, 50] };
export const random = seed => { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

// ---- the tooth: one tile of hills, the same for every page and every pencil
const T = 320; let hills;
function tooth() {
  if (hills) return hills; const r = random(77), h = new Float32Array(T * T);
  for (const [cell, amp] of [[1.25, .5], [2, .62], [3.4, .42], [9, .16], [36, .12]]) { const n = Math.round(T / cell), g = Float32Array.from({ length: n * n }, () => r()), s = t => t * t * (3 - 2 * t); for (let y = 0; y < T; y++) { const v = y / T * n, y0 = Math.floor(v), fy = s(v - y0), a = y0 % n * n, b = (y0 + 1) % n * n; for (let x = 0; x < T; x++) { const u = x / T * n, x0 = Math.floor(u) % n, x1 = (x0 + 1) % n, fx = s(u - Math.floor(u)); h[y * T + x] += amp * ((g[a + x0] * (1 - fx) + g[a + x1] * fx) * (1 - fy) + (g[b + x0] * (1 - fx) + g[b + x1] * fx) * fy); } } }
  const o = Float32Array.from(h).sort(); for (let i = 0; i < h.length; i++) { let a = 0, b = o.length; while (a < b) { const m = a + b >> 1; if (o[m] < h[i]) a = m + 1; else b = m; } h[i] = a / o.length; }      // evened out: a height is also the share of the paper below it
  return hills = h;
}
const LEVELS = 9;
/** What a pencil leaves at a given pressure (0..1), as something a canvas can stroke with. */
class Wax {
  constructor(ctx) { this.ctx = ctx; this.made = new Map(); }
  of(c, p) {
    const l = Math.max(0, Math.min(LEVELS - 1, Math.round(p * (LEVELS - 1)))), key = c + l; let w = this.made.get(key); if (w) return w;
    const h = tooth(), [r, g, b] = INK[c], im = new ImageData(T, T), q = l / (LEVELS - 1), reach = .34 + q * .74, soft = .62 - q * .2, deep = .46 + q * .46, film = .05 + q * .2;
    for (let i = 0; i < h.length; i++) { const u = Math.max(0, Math.min(1, (h[i] - (1 - reach)) / soft)), t = film + (1 - film) * u * u * (3 - 2 * u); im.data[i * 4] = r; im.data[i * 4 + 1] = g; im.data[i * 4 + 2] = b; im.data[i * 4 + 3] = 255 * t * deep; }
    const k = Object.assign(document.createElement('canvas'), { width: T, height: T }); k.getContext('2d').putImageData(im, 0, 0); w = this.ctx.createPattern(k, 'repeat'); this.made.set(key, w); return w;
  }
}

// ---- from a mark to the pulls of a hand
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
/** A line through the points: round where the hand would swing, sharp where it would stop and turn. */
function through(pts, step = 5) {
  const out = [], n = pts.length, bend = (a, b, c) => { const d = Math.abs(Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0])); return d > Math.PI ? 2 * Math.PI - d : d; };
  const shut = n > 3 && dist(pts[0], pts[n - 1]) < 3, corner = i => i === 0 || i === n - 1 ? !shut || bend(pts[n - 2], pts[0], pts[1]) > 1.15 : bend(pts[i - 1], pts[i], pts[i + 1]) > 1.15;
  for (let i = 0; i < n - 1; i++) { const p1 = pts[i], p2 = pts[i + 1], p0 = corner(i) ? p1 : pts[i - 1] || pts[n - 2], p3 = corner(i + 1) ? p2 : pts[i + 2] || pts[1], k = Math.max(1, Math.round(dist(p1, p2) / step)); for (let j = 0; j < k; j++) { const t = j / k, a = t * t, b = a * t, f = d => .5 * (2 * p1[d] + (p2[d] - p0[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * a + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * b); out.push([f(0), f(1)]); } }
  out.push(pts[n - 1].slice()); return out;
}
/** Nobody draws a straight line: a slow drift, and a tremor. */
function shaky(pts, r, much = 1) { const a = r() * 9, b = r() * 9, f = .012 + r() * .01; let s = 0; return pts.map((p, i) => { if (i) s += dist(p, pts[i - 1]); const w = (Math.sin(s * f + a) * 1.9 + Math.sin(s * .071 + b) * .7 + (r() - .5) * .8) * much, v = (Math.cos(s * f * .9 + b) * 1.9 + Math.sin(s * .083 + a) * .7 + (r() - .5) * .8) * much; return [p[0] + w, p[1] + v]; }); }
const WIDE = [0, 2.6, 3.2, 4, 5, 6.4], HARD = [0, .2, .36, .54, .74, .95];
/** Pressure along a pull: lands, leans, lifts. */
const lean = (pts, p, r, lift = .3) => { const n = pts.length - 1 || 1, a = r() * 6; return pts.map(([x, y], i) => [x, y, HARD[p] * (1 - lift * Math.max(0, 1 - i / Math.min(4, n / 3 + .01)) - lift * 1.3 * Math.max(0, 1 - (n - i) / Math.min(6, n / 3 + .01)) + Math.sin(i * .21 + a) * .09 + (r() - .5) * .08)]); };

function scribble(m, r) {
  const a = (m.a + (r() - .5) * 8) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), to = ([x, y]) => [x * c + y * s, -x * s + y * c], back = ([x, y]) => [x * c - y * s, x * s + y * c];
  const q = m.pts.map(to), lo = Math.min(...q.map(p => p[1])), hi = Math.max(...q.map(p => p[1])), gap = [0, 10.5, 8.4, 6.6, 5.4, 4.6][m.p], pulls = []; let run = [], side = 0, last = null;
  const close = () => { if (run.length > 1) pulls.push(run); run = []; last = null; };
  for (let y = lo + gap * .5; y < hi; y += gap * (.72 + r() * .56)) {
    const xs = []; q.forEach((p, i) => { const n = q[(i + 1) % q.length]; if (p[1] <= y !== n[1] <= y) xs.push(p[0] + (y - p[1]) / (n[1] - p[1]) * (n[0] - p[0])); }); xs.sort((u, v) => u - v);
    let best = null; for (let i = 0; i + 1 < xs.length; i += 2) { const w = [xs[i], xs[i + 1]]; if (w[1] - w[0] < 3) continue; if (!last || Math.min(w[1], last[1]) - Math.max(w[0], last[0]) > 0) { best ||= w; if (best !== w) (m.rest ||= []).push([y, w]); } else (m.rest ||= []).push([y, w]); }
    if (!best) { close(); continue; }
    const over = () => (r() - .35) * gap * 1.1, l = best[0] - over(), e = best[1] + over(), tilt = gap * .4 * (r() - .5); if (side) run.push([e, y + tilt], [l, y + gap * .3]); else run.push([l, y + tilt], [e, y + gap * .3]); side ^= 1; last = best;
    if (run.length > 26 + r() * 30) { const keep = last; close(); last = keep; }       // the hand lifts, and starts again
  }
  close(); for (const [y, w] of m.rest || []) pulls.push([[w[0], y], [w[1], y + gap * .3]]); delete m.rest;
  return pulls.map(p => p.map(back));
}

/** A word too long for the page starts further left, and then is written smaller. */
export function fitted(m) { const w = width(m.text), room = PAGE.w - 36, s = Math.min(m.s, room / w); return { s, x: Math.max(18, Math.min(m.x, PAGE.w - 18 - w * s)), w: w * s }; }

/** Every pull of a mark, in the order the hand makes them: { c, w, pts: [[x, y, pressure]...], fast }. */
export function pulls(m, r) {
  const own = (pts, p = m.p, w = WIDE[p], lift) => ({ c: m.c, w, pts: lean(pts, p, r, lift) });
  switch (m.k) {
    case 'line': { const p = through(m.pts), out = [own(shaky(p, r))]; if (m.p >= 4 && m.pts.length < 24) { const o = [(r() - .5) * 4.5, (r() - .5) * 4.5], cut = Math.floor(r() * p.length * .12); out.push(own(shaky(p.slice(cut, p.length - Math.floor(r() * p.length * .1)).map(([x, y]) => [x + o[0], y + o[1]]), r, 1.3), m.p - 1)); } return out; }      // pressed hard is gone over twice
    case 'fill': return scribble(m, r).map(p => ({ ...own(shaky(through(p, 9), r, .8), m.p, WIDE[m.p] * 1.25, .15), fast: 2.6 }));
    case 'dot': return m.pts.map(([x, y]) => { const n = 7 + m.p * 2, R = 1.2 + m.p * .75; return own(Array.from({ length: n }, (_, i) => { const a = i * 1.35, q = R * (i / n) * (.7 + r() * .6); return [x + Math.cos(a) * q, y + Math.sin(a) * q]; }), m.p, WIDE[m.p], .05); });
    case 'write': { const f = fitted(m); return written(m.text, f.x, m.y, f.s, r).map(p => own(shaky(through(p, 3), r, Math.min(.5, f.s / 90)), m.p, Math.min(WIDE[m.p], 1.7 + f.s * .055), .12)); }
  }
  return [];
}
/** Something on the page is over: gone across, back and forth, but it can still be read. */
export function struck([x0, y0, x1, y1], r, c = 'red') { const w = x1 - x0, h = y1 - y0, n = Math.max(2, Math.min(4, Math.round((w + h) / 160))), p = []; for (let i = 0; i <= n; i++) p.push([(i & 1 ? x1 : x0) + (r() - .5) * 24, y0 + h * (.12 + .76 * i / n) + (r() - .5) * 18]); return [{ c, w: 8, pts: lean(shaky(through(p, 7), r, 1.6), 5, r, .1), fast: 1.5 }, { c, w: 7, pts: lean(shaky(through([[x0 - 8, y1 - h * .1], [x1 + 10, y0 + h * .08]], 7), r, 1.6), 5, r, .15), fast: 1.5 }]; }
export function bounds(marks) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; const put = (x, y) => { a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y); }; for (const m of marks) if (m.pts) m.pts.forEach(p => put(...p)); else if (m.k === 'write') { const f = fitted(m); put(f.x, m.y - f.s); put(f.x + f.w, m.y); } return a > c ? null : [a, b, c, d]; }

// ---- laying it down
export class Pencil {
  /** ctx: a canvas whose page is PAGE.w wide at `scale` pixels to a unit */
  constructor(ctx, scale) { this.ctx = ctx; this.k = scale; this.wax = new Wax(ctx); }
  /** the part of a pull between points i and j */
  lay(pull, i = 0, j = pull.pts.length - 1) {
    const c = this.ctx, k = this.k, P = pull.pts; c.save(); c.globalCompositeOperation = 'multiply';
    for (let n = Math.max(0, i); n < j; n++) {
      const a = P[n], b = P[n + 1], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, ex = dx / l * .35, ey = dy / l * .35, p = Math.max(.02, (a[2] + b[2]) / 2);
      for (const [wide, less] of [[1, .52], [.56, 1]]) { const w = pull.w * wide * (.78 + p * .34) / 2, nx = -dy / l * w, ny = dx / l * w; c.fillStyle = this.wax.of(pull.c, p * less); c.beginPath(); c.moveTo((a[0] - ex + nx) * k, (a[1] - ey + ny) * k); c.lineTo((b[0] + ex + nx) * k, (b[1] + ey + ny) * k); c.lineTo((b[0] + ex - nx) * k, (b[1] + ey - ny) * k); c.lineTo((a[0] - ex - nx) * k, (a[1] - ey - ny) * k); c.fill(); }
    }
    c.restore();
  }
}
export { PAGE };
