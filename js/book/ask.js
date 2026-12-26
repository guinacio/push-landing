// Asking the service for a page. Reads what comes back again before any of it is believed.
import { Reader } from './hand.js';
/** on.mark(mark, line) for each; resolves to { end, cut } | { gentle } | { error, wait } */
export async function ask(base, body, names, on, stop, patience = 110_000) {
  let quiet; const heard = () => { clearTimeout(quiet); quiet = setTimeout(() => stop.abort(), patience); }, signal = stop.signal; heard(); try { return await go(); } finally { clearTimeout(quiet); }      // a line that has gone quiet is a line that is gone
  async function go() {
  let r; try { r = await fetch(`${base}/draw`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), signal }); } catch { return { error: 'lost' }; }
  if (!/ndjson/.test(r.headers.get('content-type') || '')) { const j = await r.json().catch(() => ({})); if (typeof j.gentle?.text === 'string') return { gentle: { text: j.gentle.text, links: (j.gentle.links || []).filter(l => /^https:\/\//.test(l.url)) } }; return { error: typeof j.error === 'string' ? j.error : 'lost', wait: j.wait }; }
  const reader = new Reader({ before: names }), dec = new TextDecoder(), from = r.body.getReader(); let rest = '', end = { end: true, cut: true };
  try { for (;;) { const { done, value } = await from.read(); heard(); if (done) break; rest += dec.decode(value, { stream: true }); let i; while ((i = rest.indexOf('\n')) >= 0) { let j; try { j = JSON.parse(rest.slice(0, i)); } catch { j = {}; } rest = rest.slice(i + 1); if (j.end) end = { end: true, cut: !!j.cut }; else if (typeof j.l === 'string') for (const m of reader.push(j.l + '\n')) on.mark(m, j.l); } } } catch { end.cut = true; }
  return end;
  }
}
