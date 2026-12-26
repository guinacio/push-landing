// The street, live. Physics, lights and people, and the sheet drawn from four seconds further on.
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
import { Meter } from './meter.js';
import { load } from './stops/index.js';

const $ = id => document.getElementById(id), root = document.documentElement, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), tmp = new THREE.Vector3();

function tier(small) {
  const weak = (navigator.hardwareConcurrency || 8) <= 4 || (navigator.deviceMemory || 8) <= 3;
  return { small, pixels: small ? 1.1e6 : 2.1e6, mirror: small ? .42 : .55, msaa: small || weak ? 2 : 4, dpr: Math.min(devicePixelRatio || 1, small ? 1.75 : 1.5) };
}

export async function boot(app, gl, ready) {
  let gone = false; const canvas = $('view'), early = e => { e.preventDefault(); gone = true; }, q = app.q = tier(app.small), { sheet, still, deck } = app, physics = loadPhysics('vendor/rapier.wasm.gz'); physics.catch(() => {});       // asked for first: it is the longest wait
  canvas.addEventListener('webglcontextlost', early); const r = app.renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: false, alpha: true, stencil: false }); r.autoClear = false; r.setPixelRatio(1); r.info.autoReset = false; r.debug.checkShaderErrors = !!window.app;       // asking for the errors makes everybody wait, so only under ?debug
  const street = app.street = new Street(r, q); await street.load();
  U.uMirror.value = street.mirror.texture; const post = app.post = new Post(r, q), lights = app.lights = new Lights(street.meta);
  // a ring of pressure in the air, seen on the glass of the camera
  app.wave = (x, y, z, s = 1) => { if (still) return; const p = tmp.set(x, y, z).project(app.walk.cam), w = post.waves.reduce((a, b) => b.w < a.w ? b : a); if (p.z < 1) w.set(p.x * .5 + .5, p.y * .5 + .5, .02, s); app.walk.shake = Math.max(app.walk.shake || 0, s * .7); };
  lights.still = still; await physics; street.paint(); app.time = new Time(); const stops = await load();
  const was = app.walk, walk = new Walk(app.sections, still); was.dispose(); Object.assign(walk, { tween: was.tween, heading: was.heading, moved: was.moved, k: was.k, arrived: was.arrived }); app.walk = walk; app.stops = stops;
  const cast = app.cast = new Cast(app), door = app.door = new Door(street, post); for (const s of app.stops) s.setup?.(app); app.time.start(); app.t = app.time.t; app.ink = new Ink(r, 8, 8);
  let scale = 1, stale = false; const size = () => {
    stale = false; const W = innerWidth, H = $('street').clientHeight, b = sheet.el.getBoundingClientRect(), side = b.width < W * .75 && b.left > W * .3, k = Math.min(q.dpr, Math.sqrt(q.pixels / (W * H))) * scale;
    walk.layout(W, H, side ? [0, 0, b.left + 6, H] : [0, 0, W, b.top + 8]); const w = Math.round(W * k), h = Math.round(H * k); r.setSize(w, h, false); post.size(w, h); street.size(w, h);
    const [iw, ih] = sheet.size(), f = Math.min(1, w / iw, h / ih), a = Math.floor(iw * f), c = Math.floor(ih * f); if (a !== app.ink.w || c !== app.ink.h) { app.ink.resize(a, c); app.drawn = 0; }
  }; size();       // changing the size empties the canvas, so it only ever happens at the start of a frame that will fill it again
  const resize = app.resize = () => { stale = true; }; let to = 0; addEventListener('resize', () => { clearTimeout(to); to = setTimeout(resize, 120); }); document.fonts?.ready.then(resize);
  // let the shaders be built in the background while the pictures are still up
  for (const [s, c] of [[street.scene, walk.cam], [door.scene, walk.cam], ...[post.down, post.up, post.final, app.ink.s].map(x => [x.sc, walk.cam])]) await r.compileAsync(s, c);

  street.painted.then(() => { app.painted = true; }); setInterval(() => { if (!app.painted) street.touch(); }, 400);
  // the chip was taken away while all this was being built: what it held is made again, or there is no street
  for (let i = 0; i < 50 && gl.isContextLost(); i++) await new Promise(f => setTimeout(f, 100)); canvas.removeEventListener('webglcontextlost', early); if (gl.isContextLost()) throw new Error('the graphics chip went away'); if (gone) street.revive();
  input(app, canvas);

  // ---------------------------------------------------------------- every frame
  let meter = new Meter(gl), last = performance.now(), here = -1, slow = 16, n60 = 0, t60 = 0, asked = 0, first = null, capped = false, lost = false, seen = -1, redrawn = -1, drawnAt = 0, frames = 0; app.stats = { fps: 0, ms: 0, scale: 1 };
  function loop() { if (app.pictures.only) return; requestAnimationFrame(loop); if (document.hidden || lost) { last = performance.now(); return; } const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); const ms = now - last; last = now; slow += (Math.min(60, ms) - slow) * .05; if (ms < 120) { n60++; t60 += ms; } if (stale) size(); if (app.painted) meter.begin(); frame(dt, now); if (app.painted) roomy(meter.end()); }
  // A strong card is given a sharper street and a better mirror, a weak one fewer pixels, and the pixels back when it has room again.
  function roomy(ms) {
    if (!ms) return; app.stats.gpu = ms; n60 = t60 = 0;
    if (ms < 5 && scale === 1) { if (q.rich) return; q.rich = true; q.pixels *= 1.9; q.dpr = Math.min(devicePixelRatio || 1, 2); q.mirror = q.small ? .6 : .85; return resize(); }
    const s = clamp(scale * Math.sqrt(14 / ms), .55); if (s < scale - .04 && slow > 19 && !capped) { first ||= slow; scale = s; resize(); } else if (s > scale + .1 || (s === 1 && scale < 1)) { scale = s; resize(); }
  }
  // Too few frames is not always the chip's fault: a phone saving its battery shows thirty and is bored. If far fewer pixels bought no more frames, that is what it was, and the pixels come back for good.
  function pace(avg, now) {
    if (avg <= 21) { if (scale < 1 && meter.e && now - asked > 20000) { asked = now; meter.again(); } return; }
    if (capped) return; if (first && scale < .85 && avg > first * .93) { capped = true; scale = 1; return resize(); }
    if (scale <= .55) { if (q.mirror > .3) { q.mirror *= .8; resize(); } } else if (meter.e) meter.again(); else { first ||= avg; scale = Math.max(.55, scale * .8); resize(); }
  }
  function frame(dt, now) {
    r.info.reset(); walk.tram = walk.k > .8 ? app.cast.tram.pose3(app.t || 0) : null; walk.tick(dt, app.pointer); const time = app.time; time.tick(dt); const t = app.t = time.t + time.acc, k = walk.k;
    const at = walk.at; if (at !== here) { app.stops[here]?.leave?.(); if (here === 0 && scale < 1) meter.again(); here = app.here = at; app.stops[here]?.enter?.(); if (app.over?.i === here) app.stops[here]?.consider?.(app.over.name); deck.mood(); } sheet.show(walk.bound);
    const w = app.next; if (w) { if (at === w.i && Math.abs(k - w.i) < .03 && frames > 4) { app.next = null; w.b.classList.remove('sure'); app.stops[w.i].act?.(w.name, w.b); } else if (!walk.tween && walk.bound !== w.i) { app.next = null; w.b.classList.remove('sure'); } }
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
      walk.tram4 = pk > .8 && !v.past ? cast.tram.pose3(t2) : null; const pc = walk.place(walk.eye, pk, sheet.w / sheet.h, null); v.cam?.(pc); U.uCam.value.copy(pc.position); lights.ahead(t, t2); iu.uPast.value = v.past ? 1 : 0; for (const s of app.stops) s.before?.(t2, v); cast.pose(t2, true, v); door.pose(v.door || (pk < .5 ? [1.35, 1.35] : door.open), pk < .5 && !v.door ? [1, 1] : null); street.scene.add(door.pool.mesh); door.pool.mesh.visible = pk < 1.5;
      app.ink.draw(street, pc, sheet.ctx); door.scene.add(door.pool.mesh); door.pool.mesh.visible = true; U.uCam.value.copy(cam.position);
      const pt = (x, y, z) => { tmp.set(x, y, z).project(pc); return tmp.z > 1 || tmp.z < -1 ? null : [(tmp.x * .5 + .5) * sheet.w, (.5 - tmp.y * .5) * sheet.h]; };
      if (app.reveal > .55) app.stops[walk.bound]?.notes?.(sheet, pt, t, pc); deck.note(sheet); app.drawn = 1;
    }

    lights.pose(t); cast.pose(t, false); r.setClearColor(0x000000, 1); street.see(cam); street.weather.tick(cam, t, post.h);
    // the reflection keeps the matrix it was made with, so it can sit out the frames in which the sheet is drawn, and most frames behind a steamed door
    if (frames < 2 || !(paper || (k < .04 && Math.max(...door.open) < .02 && frames % 4))) street.reflect(cam);
    r.setRenderTarget(post.scene); r.clear(); r.render(street.scene, cam); if (cam.position.z > -2.4) { door.tick(dt); door.pose(door.open); post.bloom(); r.setRenderTarget(post.scene); r.render(door.scene, cam); } if (app.overlay) { post.bloom(); r.setRenderTarget(post.scene); r.render(app.overlay, cam); }
    post.present(); post.u.uDark.value = Math.max(0, post.u.uDark.value - dt * 1.4);
    if (frames++ === 2) { root.classList.add('live'); ready(); }
    app.stats.ms = slow; app.stats.scale = scale; if (t60 > 2500) { const avg = t60 / n60; n60 = t60 = 0; if (app.painted) pace(avg, now); }
  }
  loop();
  // the chip can be taken away, on a phone above all. The pictures step in; if it is not given back, they stay.
  let wait = 0; canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; root.classList.remove('live'); app.pictures.back(false); wait = setTimeout(() => app.pictures.back(true), 5000); });
  canvas.addEventListener('webglcontextrestored', () => { clearTimeout(wait); if (app.pictures.only) return; street.revive(); meter = new Meter(gl); app.time.disturbed(); app.drawn = 0; stale = true; frames = 0; lost = false; });
}
const f3 = new THREE.Vector3(); const dir = cam => { cam.getWorldDirection(f3); return [f3.x, f3.y, f3.z]; };

// ------------------------------------------------------------------ hands
function input(app, el) {
  const R = new THREE.Raycaster(), n = new THREE.Vector2(); let down = null;
  const walk = app.walk, cast = e => { n.set(e.clientX / walk.W * 2 - 1, 1 - e.clientY / walk.H * 2); R.setFromCamera(n, walk.cam); return R.ray; };
  el.addEventListener('pointermove', e => { app.pointer = { x: e.clientX / walk.W * 2 - 1, y: e.clientY / walk.H * 2 - 1, type: e.pointerType }; const g = cast(e), s = app.stops[walk.at]; s?.aim?.(g, e); if (down) s?.drag?.(g, e); });
  el.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; const g = cast(e), s = app.stops[walk.at]; s?.aim?.(g, e); s?.press?.(g, e); });
  addEventListener('pointerup', e => { if (!down) return; const d = Math.hypot(e.clientX - down[0], e.clientY - down[1]); down = null; const s = app.stops[walk.at]; s?.release?.(e); if (d < 9 && e.target === el) s?.tap?.(cast(e), e); if (e.pointerType !== 'mouse') s?.aim?.(null); });
  addEventListener('pointercancel', () => { down = null; const s = app.stops[walk.at]; s?.release?.(); s?.aim?.(null); });
  el.addEventListener('pointerleave', () => { app.stops[walk.at]?.aim?.(null); });
}

