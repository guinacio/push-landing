// The notebook: opens over the street, keeps your pages in this browser, asks the service for new ones.
// Whose book it is (name, cover, words, first pages) is all in assets/book.json; nothing here knows.
import { Leaf, groups, marksOf } from './leaf.js';
import { ask } from './ask.js';
import { Words } from './words.js';

const KEY = 'push.book.1', MOST = 40, el = (t, o = {}, ...k) => { const e = Object.assign(document.createElement(t), o); e.append(...k); return e; };
const mine = () => { try { const l = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(l) ? l.filter(p => typeof p?.id === 'string' && typeof p.ask === 'string' && Array.isArray(p.lines) && p.lines.every(x => typeof x === 'string')) : []; } catch { return []; } };
const keep = l => { try { localStorage.setItem(KEY, JSON.stringify(l.slice(-MOST))); return true; } catch { return false; } };

export class Book {
  constructor(data, { still = false } = {}) {
    this.data = data; this.still = still; this.own = mine(); const c = data.copy, b = (cls, text, fn, type = 'button') => el('button', { className: cls, type, textContent: text, onclick: fn });
    this.canvas = el('canvas', { className: 'leaf' }); this.canvas.setAttribute('role', 'img'); this.canvas.tabIndex = -1; this.leaf = new Leaf(this.canvas); this.leaf.rest = () => this.#settled();
    this.title = el('p', { className: 'aside' }); const hand = el('canvas', { className: 'asked' }); hand.setAttribute('aria-hidden', 'true'); this.words = new Words(hand); this.note = el('p', { className: 'told' }); this.note.setAttribute('role', 'status'); this.help = el('p', { className: 'help' });
    this.text = el('textarea', { rows: 2, maxLength: 400, id: 'book-ask', required: true }); this.label = el('label', { htmlFor: 'book-ask', textContent: c.ask });
    this.go = b('go', c.go, null, 'submit'); this.change = b('change', c.next, () => this.#answer(true)); this.prev = b('turn', c.back, () => this.turn(-1)); this.next = b('turn', c.forward, () => this.turn(1));
    this.form = el('form', { onsubmit: e => { e.preventDefault(); this.draw(); } }, this.label, this.text, this.go, el('p', { className: 'small', textContent: c.told }));
    this.box = el('dialog', { className: 'book' }, el('div', { className: 'page' }, this.canvas), el('div', { className: 'side' }, this.title, hand, this.note, this.help, this.form, el('p', { className: 'turns' }, this.prev, this.next, this.change), b('shut', c.close, () => this.box.close())));
    this.box.setAttribute('aria-label', data.name); this.box.style.setProperty('--cover', data.cover.colour); this.box.addEventListener('close', () => { this.stop?.abort(); this.leaf.stop(); this.words.stop(); this.#settled(); this.closed?.(); });
    addEventListener('resize', () => { if (this.box.open && !this.busy) this.show(this.i); }); document.body.append(this.box);
  }
  get pages() { return [...this.data.pages, ...this.own]; }
  before(p) { return p.before && this.pages.find(q => q.id === p.before) || null; }
  open() { this.box.showModal(); this.show(this.pages.length - 1); const small = matchMedia('(pointer: coarse), (max-width: 760px)').matches; (small ? this.canvas : this.text).focus({ preventScroll: true }); this.box.scrollTop = 0; }      // on a phone the drawing comes first, not the keyboard
  turn(d) { this.show(Math.max(0, Math.min(this.pages.length - 1, this.i + d))); }
  show(i) {
    this.i = i; const p = this.pages[i], was = this.before(p), gone = this.pages.filter(q => q.before === p.id).flatMap(q => marksOf(q, p).filter(m => m.k === 'strike').map(m => m.name));
    this.leaf.size(this.canvas.clientWidth || 600); this.leaf.show(p, was, gone); this.title.textContent = p.ask; this.words.write(p.ask); this.#say(''); this.canvas.setAttribute('aria-label', marksOf(p, was).find(m => m.k === 'alt')?.text || ''); this.#answer(false); this.#paint();
  }
  #say(t, links = []) { this.note.textContent = t; this.help.replaceChildren(...links.map(l => el('a', { href: l.url, textContent: l.name, target: '_blank', rel: 'noopener' }))); }
  #answer(on) { this.answers = on ? this.pages[this.i] : null; this.label.textContent = on ? this.data.copy.again : this.data.copy.ask; if (on) this.text.focus(); }
  #paint() { this.prev.disabled = this.busy || this.i <= 0; this.next.disabled = this.busy || this.i >= this.pages.length - 1; this.go.disabled = this.change.disabled = !!this.busy; }
  #settled() { if (!this.over) return; const o = this.over; this.over = null; this.busy = false; this.#say(o.cut ? this.data.copy.cut : this.data.copy.done); this.#paint(); }
  async draw() {
    const words = this.text.value.trim(), was = this.answers, c = this.data.copy; if (this.busy) return; if (words.length < 3) return this.#say(c.errors.bad); this.busy = true; this.#paint(); this.#say(c.waiting); this.title.textContent = words; this.words.write(words, !this.still);
    const names = was ? groups(marksOf(was, this.before(was))) : {}, box = l => { const b = [1e4, 1e4, -1e4, -1e4], put = (x, y) => { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }; for (const m of l) m.pts ? m.pts.forEach(q => put(...q)) : m.k === 'write' && (put(m.x, m.y - m.s), put(Math.min(750, m.x + m.text.length * m.s * .7), m.y)); return b[0] > b[2] ? null : b; };
    const things = Object.entries(names).map(([name, l]) => ({ name, at: box(l) })).filter(t => t.at), page = { id: Math.random().toString(36).slice(2, 10), ask: words, lines: [], ...(was && { before: was.id }) }; let begun = false; this.stop = new AbortController(); if (!was) this.leaf.begin(page);        // a new question gets an empty page at once; a changed one keeps the old page in sight until it is answered
    const begin = () => { begun = true; if (was) this.leaf.begin(page, was); this.#say(c.drawing); };
    const r = await ask(this.data.service, { ask: words, ...(was && { before: { ask: was.ask, alt: marksOf(was, this.before(was)).find(m => m.k === 'alt')?.text || '-', things } }) }, Object.keys(names), { mark: (m, l) => { page.lines.push(l); if (m.k === 'strike') { if (!begun) this.leaf.cross(names[m.name]); return; } if (['alt', 'group'].includes(m.k)) return; if (!begun) begin(); if (!this.still) this.leaf.add(m); } }, this.stop.signal);
    if (!begun) { this.busy = false; if (!this.box.open) return; const again = this.answers; this.show(this.i); if (again) this.#answer(true); return r.gentle ? this.#say(r.gentle.text, r.gentle.links) : this.#say(c.errors[r.error] || c.errors.lost); }
    this.own.push(page); keep(this.own); this.i = this.pages.length - 1; this.text.value = ''; this.canvas.setAttribute('aria-label', marksOf(page, was).find(m => m.k === 'alt')?.text || ''); this.answers = null; this.label.textContent = c.ask; this.over = r; if (this.still) this.leaf.show(page, was); if (this.leaf.idle) this.#settled();
  }
}
export async function load(o) { const r = await fetch('assets/book.json'); if (!r.ok) throw new Error('no notebook'); return new Book(await r.json(), o); }
