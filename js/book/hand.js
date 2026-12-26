// The stroke language, version 1: what a drawing is made of, one mark to a line. Shared by the service (which reads what the
// model writes, and sends on only what it could read) and by the page (which reads it again). No dependencies, runs anywhere.
//
//   alt: a sentence                      what the page shows, for whoever cannot see it
//   # name                               the marks that follow belong to this thing
//   red 4: 120 340, 130 330, 150 320     a line through points; pencil, pressure 1-5
//   fill red 2 40: 10 10, 90 10, 50 80   an area scribbled back and forth, at an angle in degrees
//   dot black 5: 200 210, 230 212        the point pressed in and turned
//   write black 3 34 120 400: not yet    letters by hand: height, then where the first one stands
//   again name 40 -20 80                 the same thing as on the page before, moved, at so many per cent
//   strike name                          the thing on the page before is crossed out, there
//
// Anything else is not a mark, and is dropped without a word.
export const VERSION = 1;
export const PAGE = { w: 750, h: 1000 };
export const PENCILS = ['black', 'grey', 'red', 'orange', 'yellow', 'green', 'blue', 'sky', 'purple', 'pink', 'brown'];
export const LIMIT = { marks: 170, points: 2800, inLine: 60, line: 1400, words: 9, letters: 40, groups: 14, alt: 220, again: 3, strike: 3, wax: 260000 };

const NAME = /^[a-z0-9][a-z0-9 -]{0,23}$/, NUM = /^-?\d{1,4}(\.\d{1,2})?$/;
/** printed quotes, dashes and dots as a hand writes them */
export const byHand = s => s.normalize('NFC').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/[\u2013\u2014]/g, '-').replace(/\u2026/g, '...');
// what the hand has letters for; everything else is left out
const plain = (s, n) => byHand(s).replace(/[^\p{Script=Latin}0-9 .,!?'":;()+\-/=%&*]/gu, '').replace(/\s+/g, ' ').trim().slice(0, n);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const num = s => NUM.test(s) ? Number(s) : NaN;
function points(s, least, most) {
  const out = []; for (const pair of s.split(',')) { const t = pair.trim(); if (!t) continue; const [x, y, more] = t.split(/\s+/); const a = num(x ?? ''), b = num(y ?? ''); if (more !== undefined || Number.isNaN(a) || Number.isNaN(b)) return null; out.push([Math.round(clamp(a, -30, PAGE.w + 30)), Math.round(clamp(b, -30, PAGE.h + 30))]); if (out.length > most) return null; }
  return out.length >= least ? out : null;
}
const pressure = s => { const p = num(s ?? ''); return p >= 1 && p <= 5 ? Math.round(p) : NaN; };

/** One line to one mark, or null. */
export function read(raw) {
  const s = raw.trim(); if (!s || s.length > LIMIT.line) return null;
  if (s[0] === '#') { const name = s.slice(1).trim().toLowerCase(); return NAME.test(name) ? { k: 'group', name } : null; }
  const colon = s.indexOf(':'), head = (colon < 0 ? s : s.slice(0, colon)).trim().split(/\s+/), tail = colon < 0 ? '' : s.slice(colon + 1), w = head[0].toLowerCase();
  if (w === 'alt' && colon > 0) { const text = plain(tail, LIMIT.alt); return text ? { k: 'alt', text } : null; }
  if (w === 'strike' && colon < 0) { const name = head.slice(1).join(' ').toLowerCase(); return NAME.test(name) ? { k: 'strike', name } : null; }
  if (w === 'again' && colon < 0 && head.length >= 5) { const [dx, dy, by] = head.slice(-3).map(num), name = head.slice(1, -3).join(' ').toLowerCase(); return NAME.test(name) && ![dx, dy, by].some(Number.isNaN) ? { k: 'again', name, dx: Math.round(clamp(dx, -750, 750)), dy: Math.round(clamp(dy, -1000, 1000)), by: Math.round(clamp(by, 20, 300)) } : null; }
  if (colon < 0) return null;
  if (PENCILS.includes(w) && head.length === 2) { const p = pressure(head[1]), pts = points(tail, 2, LIMIT.inLine); return p && pts ? { k: 'line', c: w, p, pts } : null; }
  const c = head[1]?.toLowerCase(), p = pressure(head[2]); if (!PENCILS.includes(c) || !p) return null;
  if (w === 'dot' && head.length === 3) { const pts = points(tail, 1, 24); return pts && { k: 'dot', c, p, pts }; }
  if (w === 'fill' && head.length === 4) { const a = num(head[3]), pts = points(tail, 3, 30); return !Number.isNaN(a) && pts ? { k: 'fill', c, p, a: Math.round(((a % 180) + 180) % 180), pts } : null; }
  if (w === 'write' && head.length === 6) { const [h, x, y] = head.slice(3).map(num), text = plain(tail, LIMIT.letters); return ![h, x, y].some(Number.isNaN) && text ? { k: 'write', c, p, s: Math.round(clamp(h, 14, 150)), x: Math.round(clamp(x, 0, PAGE.w)), y: Math.round(clamp(y, 10, PAGE.h)), text } : null; }
  return null;
}

/** One mark to its line: what is sent on is always written by us, never passed through. */
export function line(m) {
  const pts = () => m.pts.map(p => p.join(' ')).join(', ');
  switch (m.k) {
    case 'alt': return `alt: ${m.text}`;
    case 'group': return `# ${m.name}`;
    case 'line': return `${m.c} ${m.p}: ${pts()}`;
    case 'fill': return `fill ${m.c} ${m.p} ${m.a}: ${pts()}`;
    case 'dot': return `dot ${m.c} ${m.p}: ${pts()}`;
    case 'write': return `write ${m.c} ${m.p} ${m.s} ${m.x} ${m.y}: ${m.text}`;
    case 'again': return `again ${m.name} ${m.dx} ${m.dy} ${m.by}`;
    case 'strike': return `strike ${m.name}`;
  }
}

/** How far the pencil travels for a mark, more or less: a whole page is about 750 000 square units, a line across it 750. Twice the fullest real page is the limit. */
export function wax(m) {
  if (!m.pts) return m.k === 'write' ? m.text.length * m.s * 3 : 0; if (m.k === 'dot') return m.pts.length * 40; let l = 0; for (let i = 1; i < m.pts.length; i++) l += Math.hypot(m.pts[i][0] - m.pts[i - 1][0], m.pts[i][1] - m.pts[i - 1][1]); if (m.k === 'line') return l;
  const x = m.pts.map(p => p[0]), y = m.pts.map(p => p[1]); return l + (Math.max(...x) - Math.min(...x)) * (Math.max(...y) - Math.min(...y)) / [0, 10.5, 8.4, 6.6, 5.4, 4.6][m.p];
}

/** Reads a stream of text as it comes, whatever the pieces are, and keeps count: a page has room for so much. */
export class Reader {
  constructor({ before = [] } = {}) { this.before = new Set(before); this.rest = ''; this.n = { marks: 0, points: 0, words: 0, groups: 0, again: 0, strike: 0, alt: 0, wax: 0 }; this.dropped = 0; this.full = false; }
  push(text) { this.rest += text; const out = []; let i; while ((i = this.rest.indexOf('\n')) >= 0) { const m = this.take(this.rest.slice(0, i)); this.rest = this.rest.slice(i + 1); if (m) out.push(m); } if (this.rest.length > LIMIT.line * 2) { this.rest = this.rest.slice(-LIMIT.line - 1); } return out; }
  end() { const m = this.take(this.rest); this.rest = ''; return m ? [m] : []; }
  take(s) {
    if (!s.trim()) return null; const m = read(s), n = this.n; if (!m || this.full) { this.dropped++; return null; }
    const over = m.k === 'alt' ? n.alt >= 1 : m.k === 'group' ? n.groups >= LIMIT.groups : m.k === 'write' ? n.words >= LIMIT.words : m.k === 'again' ? n.again >= LIMIT.again || !this.before.has(m.name) : m.k === 'strike' ? n.strike >= LIMIT.strike || !this.before.has(m.name) : false;
    if (over) { this.dropped++; return null; }
    const w = wax(m); if (m.pts && n.points + m.pts.length > LIMIT.points || n.marks >= LIMIT.marks || n.wax + w > LIMIT.wax) { this.full = true; this.dropped++; return null; }
    if (m.k === 'alt') n.alt++; else if (m.k === 'group') n.groups++; else { n.marks++; n.points += m.pts?.length || 0; n.wax += w; if (m.k === 'write') n.words++; if (m.k === 'again') n.again++; if (m.k === 'strike') n.strike++; }
    return m;
  }
}
export const readAll = (text, o) => { const r = new Reader(o); return [...r.push(text), ...r.end()]; };
