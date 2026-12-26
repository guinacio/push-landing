// The visitor's own pages, in this browser and nowhere else. What is read back is as untrusted as anything else that comes in.
const KEY = 'push.book.1', MOST = 120, ASK = 400;
const page = p => typeof p?.id === 'string' && p.id && typeof p.ask === 'string' && Array.isArray(p.lines) && p.lines.length < 400 && p.lines.every(x => typeof x === 'string' && x.length < 1500) ? { id: p.id.slice(0, 40), ask: p.ask.slice(0, ASK), lines: p.lines, ...(typeof p.before === 'string' && { before: p.before }) } : null;
export function read() { try { const l = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(l) ? l.map(page).filter(Boolean) : []; } catch { return []; } }
/** Puts a page with those already there, also the ones another tab has added. { pages, kept }: whether it will still be there tomorrow. */
export function add(own, p) {
  const stored = read(), ids = new Set(stored.map(q => q.id)), all = [...stored, ...own.filter(q => !ids.has(q.id) && q.id !== p.id), p];
  while (all.length > MOST) { const i = all.findIndex(q => !all.some(o => o.before === q.id)); all.splice(i < 0 || i === all.length - 1 ? 0 : i, 1); }      // the oldest that nothing answers goes first
  try { localStorage.setItem(KEY, JSON.stringify(all)); return { pages: all, kept: true }; } catch { return { pages: all, kept: false }; }
}
