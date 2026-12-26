// The notebook: opens over the street, shows your pages, asks the service for new ones.
// Whose book it is (name, cover, words, first pages) is all in assets/book.json; nothing here knows.
import { Leaf, groups, marksOf } from './leaf.js';
import { bounds } from './pencil.js';
import { ask } from './ask.js';
import { LIMIT } from './hand.js';
import { Words } from './words.js';
import { read, add } from './pages.js';

const el = (t, o = {}, ...k) => { const e = Object.assign(document.createElement(t), o); e.append(...k); return e; };
const altOf = marks => marks.find(m => m.k === 'alt')?.text || '', secure = l => Array.isArray(l) ? l.filter(x => /^https:\/\//.test(x?.url)) : [];

export class Book {
  constructor(data, { still = false } = {}) {
    this.data = data; this.still = still; this.own = read(); this.find = id => this.pages.find(q => q.id === id); const c = data.copy, b = (cls, text, fn, type = 'button') => el('button', { className: cls, type, textContent: text, onclick: fn });
    this.canvas = el('canvas', { className: 'leaf', tabIndex: -1 }); this.canvas.setAttribute('role', 'img'); this.leaf = new Leaf(this.canvas); this.leaf.rest = () => this.#settled();
    this.title = el('p', { className: 'aside title' }); const hand = el('canvas', { className: 'asked' }); hand.setAttribute('aria-hidden', 'true'); this.words = new Words(hand); this.note = el('p', { className: 'told' }); this.note.setAttribute('role', 'status'); this.help = el('p', { className: 'help' });
    this.text = el('textarea', { rows: 2, maxLength: 400, id: 'book-ask', required: true }); this.label = el('label', { htmlFor: 'book-ask', textContent: c.ask });
    this.go = b('go', c.go, null, 'submit'); this.change = b('change', c.next, () => this.#answer(true)); this.prev = b('turn', c.back, () => this.turn(-1)); this.next = b('turn', c.forward, () => this.turn(1));
    this.form = el('form', { onsubmit: e => { e.preventDefault(); this.draw(); } }, this.label, this.text, this.go, el('p', { className: 'small', textContent: c.told }));
    this.side = el('div', { className: 'side' }, this.title, hand, this.note, this.help, this.form, el('p', { className: 'turns' }, this.prev, this.next, this.change, b('shut', c.close, () => this.box.close())));
    this.box = el('dialog', { className: 'book' }, el('div', { className: 'page' }, this.canvas), this.side); this.box.setAttribute('aria-label', data.name); this.box.style.setProperty('--cover', data.cover.colour);
    this.box.addEventListener('close', () => { this.stop?.abort(); this.leaf.stop(); this.words.stop(); this.#settled(); this.closed?.(); }); document.body.append(this.box);
    let soon; new ResizeObserver(() => { clearTimeout(soon); soon = setTimeout(() => this.fit(), 140); }).observe(this.canvas);
  }
  get pages() { return [...this.data.pages, ...this.own]; }
  get small() { return matchMedia('(pointer: coarse), (max-width: 760px)').matches; }
  /** It opens where it was left, with whatever you had begun to write. */
  open() { this.box.showModal(); if (this.i === undefined) this.show(this.pages.length - 1); else this.fit(true); (this.small ? this.canvas : this.text).focus({ preventScroll: true }); this.box.scrollTop = 0; }
  turn(d) { this.show(Math.max(0, Math.min(this.pages.length - 1, this.i + d))); }
  /** Turns to a page: what was said and what was being answered belong to the page before. */
  show(i) { this.i = i; this.asked = this.pages[i].ask; this.#say(''); this.#answer(false); this.fit(true); this.#paint(); }
  /** Draws what is there again at the size it has now, and changes nothing else. */
  fit(anyway) {
    if (!this.box.open || this.i === undefined) return; const w = this.canvas.clientWidth, same = w === this.w; if (same && !anyway) return; if (this.busy) { this.late = true; return; }      // not under a moving pencil: when it rests
    this.w = w; this.late = false; this.leaf.size(w || 600); this.#hand(false); const p = this.pages[this.i];
    try { const gone = this.pages.filter(q => q.before === p.id && q !== p).flatMap(q => marksOf(q, this.find).filter(m => m.k === 'strike').map(m => m.name)), marks = marksOf(p, this.find); this.leaf.show(p, marks, gone); this.canvas.setAttribute('aria-label', altOf(marks)); } catch (e) { console.warn('notebook', e.message); this.leaf.begin(p); this.#say(this.data.copy.errors.torn); }
  }
  #hand(slow) { this.title.textContent = this.asked; const wide = this.side.clientHeight > 0 && this.side.offsetTop < this.canvas.offsetHeight / 2; this.title.classList.toggle('aside', this.words.write(this.asked, slow, wide ? Math.max(80, this.side.clientHeight * .4) : 170)); }      // what this hand cannot write is printed
  #say(t, links = []) { this.note.textContent = t; this.help.replaceChildren(...links.map(l => el('a', { href: l.url, textContent: l.name, target: '_blank', rel: 'noopener' }))); }
  /** Beside every "not now" and "not this": somebody the service did not understand should not be left with only that. */
  #sorry(e) { const c = this.data.copy, h = this.data.help; this.#say(`${c.errors[e] || c.errors.lost} ${h?.text || ''}`.trim(), secure(h?.links)); }
  /** Brings what was said to where you are looking: on a small phone it is under the drawing. */
  #heed() { if (this.box.open) for (const e of [this.help, this.note]) e.scrollIntoView({ block: 'nearest' }); }
  #answer(on) { this.answers = on ? this.pages[this.i] : null; this.label.textContent = on ? this.data.copy.again : this.data.copy.ask; if (on) this.text.focus(); }
  #paint() { this.prev.disabled = this.busy || this.i <= 0; this.next.disabled = this.busy || this.i >= this.pages.length - 1; this.go.disabled = this.change.disabled = !!this.busy; }
  #settled() { if (!this.over) return; const o = this.over, c = this.data.copy; this.over = null; this.busy = false; this.#say([o.cut ? c.cut : c.done, o.kept ? '' : c.unkept].filter(Boolean).join(' ')); this.#paint(); if (this.late || !this.box.open) { this.w = 0; this.fit(true); } }
  async draw() {
    const words = this.text.value.trim(), was = this.answers, c = this.data.copy; if (this.busy) return; if (words.length < 3) return this.#say(c.errors.bad);
    this.busy = true; this.#paint(); this.#say(c.waiting); const shown = this.asked; this.asked = words; this.#hand(!this.still); this.box.scrollTop = 0; this.canvas.setAttribute('aria-label', c.waiting); this.canvas.focus({ preventScroll: true });
    const old = was ? marksOf(was, this.find) : [], names = groups(old), things = Object.entries(names).map(([name, l]) => ({ name, at: bounds(l)?.map(n => Math.max(-1999, Math.min(1999, Math.round(n)))) })).filter(t => t.at).slice(-LIMIT.groups), page = { id: Math.random().toString(36).slice(2, 10), ask: words, lines: [], ...(was && { before: was.id }) }; let begun = false; this.stop = new AbortController();
    if (!was) this.leaf.begin(page);        // a new question gets an empty page at once; a changed one keeps the old page in sight until it is answered
    const mark = (m, l) => { page.lines.push(l); if (m.k === 'strike') { if (!begun) this.leaf.cross(names[m.name], this.still); return; } if (['alt', 'group'].includes(m.k)) return; if (!begun) { begun = true; if (was) this.leaf.begin(page, names); this.#say(c.drawing); } if (!this.still && this.box.open) this.leaf.add(m); };
    const r = await ask(this.data.service, { ask: words, ...(was && { before: { ask: was.ask, alt: altOf(old) || '-', things } }) }, Object.keys(names), { mark }, this.stop);
    if (!begun) { this.busy = false; this.asked = shown; this.#paint(); this.fit(true); if (r.gentle) this.#say(r.gentle.text, r.gentle.links); else if (this.box.open) r.error === 'bad' ? this.#say(c.errors.bad) : this.#sorry(r.error); else this.#say(''); this.#heed(); return; }
    const { pages, kept } = add(this.own, page); this.own = pages; this.i = this.pages.findIndex(p => p.id === page.id); if (this.text.value.trim() === words) this.text.value = ''; this.answers = null; this.label.textContent = c.ask; const marks = marksOf(page, this.find);
    this.canvas.setAttribute('aria-label', altOf(marks)); this.over = { ...r, kept }; if (this.still) this.leaf.show(page, marks); if (this.leaf.idle || !this.box.open) this.#settled();
  }
}
const style = href => new Promise((yes, no) => { const l = el('link', { rel: 'stylesheet', href }); l.onload = yes; l.onerror = () => { l.remove(); no(new Error(`no ${href}`)); }; document.head.append(l); });
let dressed; const dress = () => dressed ||= style('css/book.css').catch(e => { dressed = null; throw e; });
export async function load(o) { const [r] = await Promise.all([fetch('assets/book.json'), dress()]); if (!r.ok) throw new Error('no notebook'); return new Book(await r.json(), o); }
