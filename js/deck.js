// The line of sound on the sheet: loud, silent, or your own tape. And, at the very end, the film's real score,
// from its composer's own channel, which is not contacted until you ask for it.
import { ring } from './sheet.js';
const LIST = 'PLUVlJC04bRVc_mHJELCIArM5d4qkDXn5a';
const MOOD = { movers: 'run', bleeders: 'run', shadows: 'hush', sniffs: 'hush', wipers: 'hush' };
const el = (t, a, ...k) => { const e = document.createElement(t); for (const n in a) n in e && n !== 'list' ? e[n] = a[n] : e.setAttribute(n, a[n]); e.append(...k); return e; };

export class Deck {
  constructor(app, ids) {
    this.app = app; this.ids = ids; this.row = document.getElementById('sound'); this.file = el('input', { type: 'file', accept: 'audio/*,.mp3,.m4a,.ogg,.opus,.flac,.wav', hidden: true, tabIndex: -1 }); this.file.setAttribute('aria-hidden', 'true');
    this.b = { loud: el('button', { type: 'button', textContent: 'Loud', onclick: () => this.set(true) }), silent: el('button', { type: 'button', textContent: 'Silent', onclick: () => this.set(false) }), tape: el('button', { type: 'button', textContent: 'Tape', title: 'Play your own music over the street', onclick: () => this.tape ? this.eject() : this.file.click() }) };
    this.row.append(this.b.loud, this.b.silent, this.b.tape, this.file); this.file.onchange = () => { const f = this.file.files[0]; this.file.value = ''; if (f) this.insert(f); };
    addEventListener('dragover', e => { if ([...e.dataTransfer?.types || []].includes('Files')) { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; document.documentElement.classList.add('drop'); } }); addEventListener('dragleave', e => { if (!e.relatedTarget) document.documentElement.classList.remove('drop'); });
    addEventListener('drop', e => { document.documentElement.classList.remove('drop'); const f = e.dataTransfer?.files?.[0]; if (f) { e.preventDefault(); this.insert(f); } });
    const L = document.getElementById('listen'); this.play = el('button', { type: 'button', className: 'act', textContent: 'Hear the film’s score', onclick: () => this.open() }); this.mine = el('button', { type: 'button', className: 'act quiet', textContent: 'Your own tape', onclick: () => this.tape ? this.eject() : this.file.click() }); L.append(this.play, this.mine);
    this.paint();
  }
  get sound() { return this.app.sound; }
  paint() { const on = this.sound && !this.sound.muted; for (const [k, v] of [['loud', on], ['silent', !on], ['tape', !!this.tape]]) { const b = this.b[k]; b.setAttribute('aria-pressed', v); ring(b, b.offsetWidth || 50, b.offsetHeight || 30); } this.b.tape.setAttribute('aria-label', this.tape ? `Take out the tape: ${this.tape}` : 'Play your own tape'); this.mine.firstChild.textContent = this.tape ? 'Take the tape out' : 'Your own tape'; }
  set(on) { if (!this.sound) return; if (on && this.player) this.close(false); this.sound.setMuted(!on); this.mood(); this.paint(); }
  mood() { const s = this.sound; if (!s) return; const id = this.ids[this.app.here]; if (id === 'further') return; if (id === 'credits') { s.music('on', 2); return; } s.music(MOOD[id] || 'street', 3); }
  async insert(f) {
    if (!this.sound) return; const app = this.app; try { const t = await this.sound.insertTape(f); this.tape = t.name.replace(/\.[^.]+$/, '').slice(0, 34); if (this.sound.muted) this.set(true); app.play('coins', { gain: .3 }); this.told = ''; }
    catch (e) { this.told = e.message; this.toldAt = app.t; } this.paint(); app.sheet.rings();
  }
  eject() { this.sound?.ejectTape(); this.tape = null; this.paint(); this.app.sheet.rings(); }
  open() {
    if (this.player) return this.close(true); this.was = this.sound && !this.sound.muted; this.sound?.setMuted(true); const F = el('iframe', { title: 'Push (Soundtrack), Neil Davidge, on YouTube', src: `https://www.youtube-nocookie.com/embed/videoseries?list=${LIST}&autoplay=1&playsinline=1`, allow: 'autoplay; encrypted-media; picture-in-picture', referrerPolicy: 'strict-origin-when-cross-origin' }); F.setAttribute('allowfullscreen', '');
    this.player = el('div', { className: 'player' }, F); this.app.sheet.el.append(this.player); this.play.firstChild.textContent = 'Back to the street'; this.app.sheet.rings(); this.paint();
  }
  close(back = true) { this.player?.remove(); this.player = null; this.play.firstChild.textContent = 'Hear the film’s score'; if (back && this.was) this.sound?.setMuted(false); this.app.sheet.rings(); this.paint(); }
  // written on the drawing, bottom left, in blue
  note(sheet) { if (this.tape) sheet.write(`playing: ${this.tape}`, 12, 24, 23, '#1c3590'); else if (this.told && this.app.t - this.toldAt < 6) sheet.write(this.told, 12, 24, 23); }
  // the street listens to whatever is on
  react(dt) { const a = this.app, l = this.sound?.level; if (!l) return; const k = this.tape ? 1 : .35; a.lights.beat = a.still ? 0 : l.beat * k; a.gust = (a.gust || 0) + ((this.tape ? l.high : 0) - (a.gust || 0)) * Math.min(1, dt * 4); if (a.post) a.post.u.uBloom.value = .085 * (1 + (a.still ? 0 : l.bass * k * .6)); }
}
