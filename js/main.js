// First the words, then the sound, then the street. Nothing here needs the 3D code, so the sheet answers from the first second;
// the street itself (live.js) arrives behind it, and until then, or instead of it, there are the pictures.
import { IDS } from './stops/index.js';
import { Sheet } from './sheet.js';
import { Deck } from './deck.js';
import { Scroll } from './scroll.js';
import { Pictures } from './pictures.js';
import { again } from './get.js';

const $ = id => document.getElementById(id), root = document.documentElement, ask = new URLSearchParams(location.search);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches, sections = IDS.map($), sheet = new Sheet(IDS);

const app = {
  sheet, sections, still, walk: new Scroll(sections, still), here: 0, stops: [], log: [], done: new Set(), sound: null, next: null, over: null,        // over: the ringed word under the pointer or the focus, even if its shop is not reached yet
  small: matchMedia('(max-width: 860px), (pointer: coarse)').matches,
  // every act of yours is remembered, with the time in Hong Kong
  note(what, data = {}) { this.log.push({ what, at: new Date(), ...data }); return this.log.at(-1); },
  clock: d => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Hong_Kong', hour: '2-digit', minute: '2-digit', second: '2-digit' }).format(d),
  tick(id) { this.done.add(id); sheet.tick(IDS.indexOf(id)); },
  say(id, text) { sheet.say(IDS.indexOf(id), text); },
  play(name, o) { this.sound?.play(name, o); },
  // A word belongs to a place. Pressed from somewhere else, or before the street has arrived, it is kept, and done when you get there.
  do(i, name, b) {
    const s = this.stops[i]; if (s && (i === 0 || this.here === i)) return s.act?.(name, b);
    this.next?.b.classList.remove('sure'); this.next = { i, name, b }; b.classList.add('sure'); if (s) this.walk.goto(i); else { sheet.tell('The street is still arriving. This will happen as soon as it does.'); if (name === 'push') this.sound?.unlock(); }
  },
};
if (ask.has('debug')) window.app = app;

sheet.show(app.walk.bound); const deck = app.deck = new Deck(app, IDS);
document.querySelectorAll('.words .act[data-act], #push, #gently').forEach(b => {
  const i = IDS.indexOf(b.closest('.words').dataset.stop), name = b.dataset.act || b.id, stop = () => app.here === i ? app.stops[i] : null, hold = d => stop()?.hold?.(name, d);
  b.addEventListener('click', e => { app.follow = e.detail === 0; app.do(i, name, b); });
  b.addEventListener('pointerdown', e => { hold(true); b.setPointerCapture?.(e.pointerId); }); for (const e of ['pointerup', 'pointercancel', 'blur']) b.addEventListener(e, () => hold(false)); b.addEventListener('keydown', e => { if (!e.repeat && (e.key === ' ' || e.key === 'Enter')) hold(true); }); b.addEventListener('keyup', () => hold(false)); b.addEventListener('contextmenu', e => e.preventDefault());
  for (const e of ['pointerenter', 'focus']) b.addEventListener(e, () => { if (e === 'focus' && !b.matches(':focus-visible')) return; app.over = { i, name }; stop()?.consider?.(name); });      // a window that is given back its focus is not a thought
  for (const e of ['pointerleave', 'blur']) b.addEventListener(e, () => { if (app.over?.i === i && app.over.name === name) app.over = null; stop()?.consider?.(null); });
});
sheet.links.forEach((a, i) => a.addEventListener('click', e => { e.preventDefault(); app.follow = e.detail === 0; app.walk.goto(i + 1); }));
app.walk.arrived = i => { if (app.follow) { sheet.show(i); sheet.focus(i); } app.follow = false; };       // whoever came by keyboard is put down at the heading

// The notebook in the watch shop needs neither the street nor its place in it: it opens in the picture edition too.
let book; $('book').addEventListener('click', async e => { const b = e.currentTarget; try { book ||= again(async () => { if (!document.querySelector('[href="css/book.css"]')) document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: 'css/book.css' })); return (await import('./book/book.js')).load({ still }); }); const k = await book; k.closed = () => b.focus({ preventScroll: true }); k.open(); } catch (x) { book = null; console.warn('notebook', x.message); app.say('watchers', 'The notebook is stuck shut. Try it once more.'); } });

const pictures = app.pictures = new Pictures(app);
// after the first paint: the ear, then the street. A context that a processor would have to fake is worse than the pictures.
requestAnimationFrame(() => setTimeout(async () => {
  again(() => import('./sound.js')).then(m => { app.sound = new m.Sound({ base: 'assets/audio/', rate: app.small ? 32000 : 0 }); if (app.next?.name === 'push') app.sound.unlock(); deck.arrive(); }).catch(e => { console.warn('sound', e.message); deck.lost(); });
  if (ask.has('pictures')) return pictures.stay('asked for');
  try {
    const gl = $('view').getContext('webgl2', { alpha: true, depth: true, stencil: false, antialias: false, premultipliedAlpha: true, preserveDrawingBuffer: false, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: true }); if (!gl) throw new Error('no WebGL 2');
    for (const f of ['../vendor/three.js', '../vendor/rapier.js', 'street', 'shaders', 'pack', 'post', 'ink', 'time', 'walk', 'lights', 'cast', 'crowd', 'people', 'paths', 'wardrobe', 'door', 'steam', 'glass', 'rain', 'meter']) { const l = document.createElement('link'); l.rel = 'modulepreload'; l.href = f.endsWith('.js') ? `js/${f}` : `js/${f}.js`; document.head.append(l); }
    await (await again(() => import('./live.js'), 1)).boot(app, gl, () => pictures.leave());
  } catch (e) { console.warn(e.message); pictures.stay(e.message); }
}));
