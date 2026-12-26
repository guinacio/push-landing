import * as THREE from 'three';
import { U } from './shaders.js';
import { Street } from './street.js';
import { Post } from './post.js';
import { Ink } from './ink.js';
import { Time, LEAD, loadPhysics } from './time.js';
import { Walk } from './walk.js';
import { Lights } from './lights.js';
import { Cast } from './cast.js';
import { Door } from './door.js';
import { Sheet } from './sheet.js';
import { Deck } from './deck.js';
import { Meter } from './meter.js';
import { flat } from './flat.js';
import { IDS, load } from './stops/index.js';

const $ = id => document.getElementById(id), root = document.documentElement, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const sections = IDS.map($), sheet = new Sheet(IDS), walk = new Walk(sections, still);

const app = {
  sheet, walk, still, stops: [], log: [], done: new Set(), sound: null, ready: false,
  // every act of yours is remembered, with the time in Hong Kong
  note(what, data = {}) { this.log.push({ what, at: new Date(), ...data }); return this.log.at(-1); },
  tick(id) { const i = IDS.indexOf(id); this.done.add(id); sheet.tick(i); },
  say(id, text) { sheet.say(IDS.indexOf(id), text); },
  play(name, o) { this.sound?.play(name, o); },
  // a ring of pressure in the air, seen on the glass of the camera
  wave(x, y, z, s = 1) { const p = tmp.set(x, y, z).project(walk.cam), w = this.post.waves.reduce((a, b) => b.w < a.w ? b : a); if (p.z < 1) w.set(p.x * .5 + .5, p.y * .5 + .5, .02, s); if (!still) walk.shake = Math.max(walk.shake || 0, s * .7); },
};
const tmp = new THREE.Vector3();
app.clock = d => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Hong_Kong', hour: '2-digit', minute: '2-digit', second: '2-digit' }).format(d);

// ------------------------------------------------------------------ the sheet works before anything else does
sheet.show(0); addEventListener('scroll', () => { if (!app.ready) { walk.read(); sheet.show(walk.bound); } }, { passive: true });
document.querySelectorAll('.act').forEach(b => {
  const id = b.closest('.words').dataset.stop, name = b.dataset.act || b.id, stop = () => app.stops[IDS.indexOf(id)];
  b.addEventListener('click', () => stop()?.act?.(name, b));
  const hold = d => stop()?.hold?.(name, d); b.addEventListener('pointerdown', e => { hold(true); b.setPointerCapture?.(e.pointerId); }); for (const e of ['pointerup', 'pointercancel', 'blur']) b.addEventListener(e, () => hold(false)); b.addEventListener('keydown', e => { if (!e.repeat && (e.key === ' ' || e.key === 'Enter')) hold(true); }); b.addEventListener('keyup', () => hold(false)); b.addEventListener('contextmenu', e => e.preventDefault());
  for (const e of ['pointerenter', 'focus']) b.addEventListener(e, () => stop()?.consider?.(name)); for (const e of ['pointerleave', 'blur']) b.addEventListener(e, () => stop()?.consider?.(null));
});
sheet.links.forEach((a, i) => a.addEventListener('click', e => { e.preventDefault(); walk.goto(i + 1, clamp(Math.abs(walk.k - i - 1) * .9, 1.2, 4)); }));

const deck = app.deck = new Deck(app, IDS);

function tier() {
  const small = matchMedia('(max-width: 860px), (pointer: coarse)').matches, weak = (navigator.hardwareConcurrency || 8) <= 4 || (navigator.deviceMemory || 8) <= 3;
  return { small, pixels: small ? 1.1e6 : 2.1e6, mirror: small ? .42 : .55, msaa: small || weak ? 2 : 4, dpr: Math.min(devicePixelRatio || 1, small ? 1.75 : 1.5) };
}

const listen = () => import('./sound.js').then(m => { app.sound = new m.Sound({ base: 'assets/audio/', rate: tier().small ? 32000 : 0 }); deck.paint(); }).catch(e => console.warn('sound', e.message));

async function boot() {
  const canvas = $('view'), q = app.q = tier(); let r;
  r = app.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, stencil: false, powerPreference: 'high-performance' });
  r.autoClear = false; r.setPixelRatio(1); r.info.autoReset = false;
  const street = app.street = new Street(r, q); await street.load();
  U.uMirror.value = street.mirror.texture; const post = app.post = new Post(r, q), lights = app.lights = new Lights(street.meta);
  await loadPhysics('vendor/rapier.wasm.gz'); app.time = new Time(); app.stops = await load();
  const cast = app.cast = new Cast(app), door = app.door = new Door(street, post); for (const s of app.stops) s.setup?.(app); app.time.start(); app.ink = new Ink(r, 8, 8);
  let scale = 1; const size = () => {
    const W = innerWidth, H = $('street').clientHeight, b = sheet.el.getBoundingClientRect(), side = b.width < W * .75 && b.left > W * .3, k = Math.min(q.dpr, Math.sqrt(q.pixels / (W * H))) * scale;
    walk.layout(W, H, side ? [0, 0, b.left + 6, H] : [0, 0, W, b.top + 8]); const w = Math.round(W * k), h = Math.round(H * k); r.setSize(w, h, false); post.size(w, h); street.size(w, h);
    const [iw, ih] = sheet.size(), f = Math.min(1, w / iw, h / ih); app.ink.resize(Math.floor(iw * f), Math.floor(ih * f)); app.drawn = 0;
  }; size(); app.resize = size; let to = 0; addEventListener('resize', () => { clearTimeout(to); to = setTimeout(size, 120); }); document.fonts?.ready.then(size);
  street.painted.then(() => { app.painted = true; }); setInterval(() => { if (!app.painted) street.touch(); }, 400);
  listen();
  input(canvas); app.ready = true;

  // ---------------------------------------------------------------- every frame
  let meter = new Meter(r.getContext()), last = performance.now(), here = -1, slow = 16, n60 = 0, t60 = 0, seen = -1, redrawn = -1, drawnAt = 0, frames = 0; app.stats = { fps: 0, ms: 0, scale: 1 };
  function loop() { requestAnimationFrame(loop); if (document.hidden) { last = performance.now(); return; } const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); const ms = now - last; last = now; slow += (Math.min(60, ms) - slow) * .05; if (ms < 120) { n60++; t60 += ms; } if (app.painted) meter.begin(); frame(dt, now); if (app.painted) roomy(meter.end()); }
  // a strong card is given a sharper street and a better mirror, a weak one fewer pixels
  function roomy(ms) {
    if (!ms) return; app.stats.gpu = ms; n60 = t60 = 0;
    if (ms < 5 && scale === 1) { if (q.rich) return; q.rich = true; q.pixels *= 1.9; q.dpr = Math.min(devicePixelRatio || 1, 2); q.mirror = q.small ? .6 : .85; return size(); }
    const s = clamp(scale * Math.sqrt(14 / ms), .55); if (Math.abs(s - scale) > .04) { scale = s; size(); }
  }
  function frame(dt, now) {
    r.info.reset(); walk.tram = walk.k > .8 ? app.cast.tram.pose3(app.t || 0) : null; walk.tick(dt, app.pointer); const time = app.time; time.tick(dt); const t = app.t = time.t + time.acc, k = walk.k;
    const at = walk.at; if (at !== here) { app.stops[here]?.leave?.(); if (here === 0 && scale < 1) meter = new Meter(r.getContext()); here = app.here = at; app.stops[here]?.enter?.(); deck.mood(); } sheet.show(walk.bound);
    app.stops.forEach((s, i) => s.tick?.(dt, t, i === here)); for (const [i, v] of time.hits) app.hit?.(i, v);
    walk.shake = Math.max(0, (walk.shake || 0) - dt * 1.6); post.u.uShake.value = still ? 0 : walk.shake ** 2; for (const w of post.waves) if (w.w > 0) { w.z += dt * 1.5; w.w = Math.max(0, w.w - dt * 1.15); }
    U.uT.value = t; post.u.uT.value = now / 1000 % 100; const cam = walk.cam; U.uCam.value.copy(cam.position);
    app.sound?.listener(cam.position.x, cam.position.y, cam.position.z, ...dir(cam)); app.sound?.tick(dt); deck.react(dt);

    // the sheet: the same street, four seconds on, about twelve times a second
    const paper = app.drawn === 0 || now - drawnAt > (still ? 240 : 82);
    if (paper) {
      const v = app.stops[walk.bound]?.view?.(t) || {}, pk = v.k ?? walk.bound, key = pk + (v.past ? 'p' : '') + (v.key || ''); if (key !== seen) { seen = key; app.reveal = 0; app.red = 0; } if (time.redrawn !== redrawn) { redrawn = time.redrawn; app.red = 0; }
      const step = Math.min(.25, (now - drawnAt) / 1000); drawnAt = now; app.reveal = still ? 1 : Math.min(1, (app.reveal || 0) + step / .8); if (!time.busy || v.past) app.red = still ? 1 : Math.min(1, (app.red || 0) + step / .45);
      const iu = app.ink.u; iu.uReveal.value = app.reveal; iu.uRed.value = v.past ? app.reveal : app.red; if (!still) iu.uSeed.value = Math.floor(now / 190) % 7 * 3.7; const t2 = v.t ?? t + LEAD;
      const pc = walk.place(walk.eye, pk, sheet.w / sheet.h, null); v.cam?.(pc); U.uCam.value.copy(pc.position); lights.ahead(t, t2); iu.uPast.value = v.past ? 1 : 0; for (const s of app.stops) s.before?.(t2, v); cast.pose(t2, true, v); door.pose(v.door || (pk < .5 ? [1.35, 1.35] : door.open), pk < .5 && !v.door ? [1, 1] : null); street.scene.add(door.pool.mesh); door.pool.mesh.visible = pk < 1.5;
      app.ink.draw(street, pc, sheet.ctx); door.scene.add(door.pool.mesh); door.pool.mesh.visible = true; U.uCam.value.copy(cam.position);
      const pt = (x, y, z) => { tmp.set(x, y, z).project(pc); return tmp.z > 1 || tmp.z < -1 ? null : [(tmp.x * .5 + .5) * sheet.w, (.5 - tmp.y * .5) * sheet.h]; };
      if (app.reveal > .55) app.stops[walk.bound]?.notes?.(sheet, pt, t, pc); deck.note(sheet); app.drawn = 1;
    }

    lights.pose(t); cast.pose(t, false); r.setClearColor(0x000000, 1); street.see(cam); street.weather.tick(cam, t, post.h);
    // the reflection keeps the matrix it was made with, so it can sit out the frames in which the sheet is drawn, and most frames behind a steamed door
    if (frames < 2 || !(paper || (k < .04 && Math.max(...door.open) < .02 && frames % 4))) street.reflect(cam);
    r.setRenderTarget(post.scene); r.clear(); r.render(street.scene, cam); if (cam.position.z > -2.4) { door.tick(dt); door.pose(door.open); post.bloom(); r.setRenderTarget(post.scene); r.render(door.scene, cam); } if (app.overlay) { post.bloom(); r.setRenderTarget(post.scene); r.render(app.overlay, cam); }
    post.present(); post.u.uDark.value = Math.max(0, post.u.uDark.value - dt * 1.4);
    if (frames++ === 2) root.classList.add('live');
    // keep the frame rate, give up pixels
app.stats.ms = slow; app.stats.scale = scale; if (t60 > 2500) { const avg = t60 / n60; n60 = t60 = 0; if (app.painted && avg > 21) { if (scale > .55) scale = Math.max(.55, scale * .86); else q.mirror = Math.max(.25, q.mirror * .8); size(); } }
  }
  loop();
}
const f3 = new THREE.Vector3(); const dir = cam => { cam.getWorldDirection(f3); return [f3.x, f3.y, f3.z]; };

// ------------------------------------------------------------------ hands
function input(el) {
  const R = new THREE.Raycaster(), n = new THREE.Vector2(); let down = null;
  const cast = e => { n.set(e.clientX / walk.W * 2 - 1, 1 - e.clientY / walk.H * 2); R.setFromCamera(n, walk.cam); return R.ray; };
  el.addEventListener('pointermove', e => { app.pointer = { x: e.clientX / walk.W * 2 - 1, y: e.clientY / walk.H * 2 - 1, type: e.pointerType }; const g = cast(e), s = app.stops[walk.at]; s?.aim?.(g, e); if (down) s?.drag?.(g, e); });
  el.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; const g = cast(e), s = app.stops[walk.at]; s?.aim?.(g, e); s?.press?.(g, e); });
  addEventListener('pointerup', e => { if (!down) return; const d = Math.hypot(e.clientX - down[0], e.clientY - down[1]); down = null; const s = app.stops[walk.at]; s?.release?.(e); if (d < 9 && e.target === el) s?.tap?.(cast(e), e); if (e.pointerType !== 'mouse') s?.aim?.(null); });
  addEventListener('pointercancel', () => { down = null; const s = app.stops[walk.at]; s?.release?.(); s?.aim?.(null); });
  el.addEventListener('pointerleave', () => { app.stops[walk.at]?.aim?.(null); });
}

const ask = new URLSearchParams(location.search); if (ask.has('debug')) window.app = app;
// no WebGL, no physics, or simply asked for: the same street in pictures
const pictures = why => { console.info('pictures:', why); flat(app, IDS, walk, sheet, deck); listen(); };
const able = () => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } };
if (ask.has('pictures') || !able()) pictures(ask.has('pictures') ? 'asked for' : 'no WebGL 2'); else boot().catch(e => { console.warn(e); pictures(e.message); });
