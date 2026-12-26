// Everything you hear: the score on one clock, the weather, the things in the shops, and your own ears.
//
//   score voices ─ grid ─┐ (reel: the same music on a tape you are dragging)
//   your own tape ───────┴─ music ─ analyser ─ glass ────────────┐
//   rain, nylon ─────────────────────────────┐                   │
//   city, shops, things in the street ─ cloth ┴─ outside ─ glass ┼─ ears ─ compressor ─ ceiling ─ master
//   things in your hands, one hum ───────────────────────────────┘
//
// Loop files are periodic and longer than one period, so they close whatever an mp3 decoder adds in front; the score also
// carries a pip that is never played and says where bar 1 is. Both are made, and explained, in tools/audio/master.py.

const BEAT = 60 / 78, BAR = 4 * BEAT, HEAD = .1, PIP = .03, PRE = .4;

// bars per loop; null = played once
const SCORE = { street: 32, run: 16, hush: 24, on: 32, out: null };
// seconds per loop, from tools/audio/report.json
const BEDS = { rain: 22, city: 24, nylon: 19, clocks: 23.7, mahjong: 21, kitchen: 18.5, karaoke: 22.15, sewing: 22.3, laundry: 21, shriek: 5.5, pen: 12.556917, squeak: 8.255854 };
// what the ear should make of each, relative to a street seen from the pavement
const TRIM = { street: .8, run: .84, hush: .84, out: 1.5, on: .8, rain: .85, city: .75, nylon: .8,
  clocks: .95, mahjong: 1.2, kitchen: 1.05, karaoke: .75, sewing: .62, laundry: .8, ticker: .22, neon: .05 };
// no two alike: [pitch, loudness]
const VARY = { box1: [.12, .3], boxes: [.05, .15], stool: [.1, .3], glass: [.09, .25], glassbig: [.04, .1], pen1: [.12, .3], pen2: [.12, .3], pen3: [.12, .3],
  paper: [.08, .2], coins: [.06, .15], push: [.04, .08], pushsoft: [.08, .2], umbrella: [.07, .2], steam: [.05, .15], cat: [.07, .15], neonon: [.05, .15], neonoff: [.14, .4] };

const DOOR = ['push', 'dooropen', 'doorbell'], FIRST = ['rain', 'city', 'street', 'pushsoft'];
const LATER = ['pen1', 'pen2', 'pen3', 'paper', 'clocks', 'tram', 'bell', 'pen', 'squeak', 'run', 'boxes', 'box1', 'stool', 'mahjong', 'thought', 'crowd',
  'kitchen', 'umbrella', 'nylon', 'hush', 'coins', 'cat', 'karaoke', 'shriek', 'glass', 'glassbig', 'sewing', 'steam', 'laundry', 'neonoff', 'neonon', 'out', 'on'];

// Things that make a noise whether or not you are there. x < 0 is the left pavement.
const STREET = [['clocks', -6, 1.6, -9], ['mahjong', 6, 8, -29], ['kitchen', -6, 1.5, -39], ['ticker', 2.8, 1.2, -3], ['karaoke', -7, 1.5, -69],
  ['sewing', -6.5, 1.3, -79], ['laundry', 6.5, 1.5, -89], ['neon', -5, 7.6, -13], ['neon', 5, 7.2, -23], ['neon', -5, 8.6, -73], ['neon', 0, 11, -26]];
const NEAR = 4, REACH = 25;                              // full until 4 m, gone by 25
const TICK = { red: .9, blink: .3, green: .1 };          // seconds between ticks at a Hong Kong crossing

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), num = (x, d) => Number.isFinite(x) ? x : d, mod = (a, n) => ((a % n) + n) % n, vol = (x, d = 1) => clamp(num(x, d), 0, 4);
const between = (a, b, k) => a * (b / a) ** k;           // for frequencies
const point = p => { if (!p) return null; const q = Array.from(p.isVector3 ? [p.x, p.y, p.z] : p); return q.length > 2 && q.every(Number.isFinite) ? q : null; };

// A parameter that drifts to a value from wherever it is. t = time to get (95%) there.
function glide(p, v, t, at) { p.cancelScheduledValues(at); p.setTargetAtTime(v, at, Math.max(.001, t / 3)); }

// A gain that knows its own value at any time, so an equal-power fade can be redirected half way without a step.
class Fade {
  constructor(param, v = 0) { this.p = param; param.value = v; this.a = this.b = v; this.t0 = this.t1 = 0; }
  at(t) { const { a, b, t0, t1 } = this, x = t >= t1 ? 1 : t <= t0 ? 0 : (t - t0) / (t1 - t0); return b > a ? a + (b - a) * Math.sin(x * Math.PI / 2) : b + (a - b) * Math.cos(x * Math.PI / 2); }
  to(v, dur, at) {
    const from = this.at(at), n = dur > .1 ? 20 : 5; this.p.cancelScheduledValues(at); this.p.linearRampToValueAtTime(from, at);
    this.a = from; this.b = v; this.t0 = at; this.t1 = at + Math.max(.004, dur);
    for (let i = 1; i <= n; i++) { const t = at + (this.t1 - at) * i / n; this.p.linearRampToValueAtTime(i === n ? v : this.at(t), t); }
  }
  gone(t) { return this.b === 0 && t > this.t1 + .05; }
}

// Two low-passes in a row: a pane of glass, a layer of cloth, two hands over the ears.
class Muffle {
  constructor(ctx) {
    const top = Math.min(20000, ctx.sampleRate * .45); this.a = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: top, Q: .5 }); this.b = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: top, Q: .6 });
    this.gain = new GainNode(ctx); this.a.connect(this.b).connect(this.gain); this.in = this.a; this.out = this.gain;
  }
  set(f, g, t, at) { f = Math.min(f, this.a.context.sampleRate * .45); glide(this.a.frequency, f, t, at); glide(this.b.frequency, f, t, at); glide(this.gain.gain, g, t, at); }
  then(f, t, at) { for (const x of [this.a, this.b]) x.frequency.setTargetAtTime(Math.min(f, x.context.sampleRate * .45), at, t / 3); }
}

export class Sound {
  #base; #rate; #ctx = null; #n = {}; #dead = false; #warned = false;
  #muted = true; #hidden = false; #sleep = 0; #bootAt = 0;
  #bytes = new Map(); #jobs = new Map(); #buf = new Map();
  #want; #fade = 3; #playing = null; #voices = new Set(); #t0 = 0; #reel = null; #bend = 0;
  #loops = new Set(); #live = new Map(); #count = 0; #ear = [0, 1.6, 3, 0, 0, -1]; #heard = '';
  #k = { door: 1, shelter: 0, chill: 0 }; #signal = null; #signalled = '';
  #tape = null; #asked = 0; #level = { bass: 0, mid: 0, high: 0, beat: 0 }; #bins = null; #slow = 0; #last = 0;

  constructor({ base = 'assets/audio/', rate = 0 } = {}) {      // rate: a lower sample rate for phones, where a decoded score is a lot of memory
    this.#base = base; this.#rate = rate;
    for (const [name, ...pos] of STREET) this.#loops.add({ name, pos, gain: 1, rate: 1, shop: true, reach: REACH });
    for (const n of DOOR) this.#fetch(n);                // 60 KB: the door has to answer the hand that pushes it
  }

  // ---------------------------------------------------------------- on, off
  // called from the very gesture that asked for sound, when the street is not here yet to make any
  unlock() { if (!this.#ctx && !this.#dead) try { this.#build(); } catch (e) { this.#dead = true; this.#warn(e); } }
  async start(on) { this.#muted = !on; if (on) await this.#boot(); }
  get muted() { return this.#muted; }
  setMuted(b) { b = !!b; if (b === this.#muted && (b || this.#ctx)) return; this.#muted = b; if (b) this.#power(); else this.#boot(); }

  #boot() {
    if (!this.#ctx && !this.#dead) try { this.#build(); } catch (e) { this.#dead = true; this.#warn(e); }
    if (this.#dead) return Promise.resolve();
    this.#power(); if (this.#want === undefined) this.#want = 'street'; this.#score();
    const first = [...DOOR, ...FIRST].map(n => this.#load(n));
    if (!this.#bootAt) { this.#bootAt = performance.now(); Promise.all(first).then(() => this.#rest()); }
    return Promise.all(first).then(() => {});
  }
  // Two at a time, in the order the street needs them. The ending is fetched but not unpacked: it is long, and a while off.
  #rest() { const q = [...LATER], next = () => { const n = q.shift(); if (n) (n === 'out' || n === 'on' ? this.#fetch(n) : this.#load(n)).then(next); }; next(); next(); }

  // Audible only when wanted and in front of you; otherwise the whole graph sleeps, and the beat waits with it.
  #power() {
    const c = this.#ctx; if (!c) return; const awake = !this.#muted && !this.#hidden; clearTimeout(this.#sleep); if (navigator.audioSession) navigator.audioSession.type = awake ? 'playback' : 'auto';      // an iPhone with its ringer off would otherwise stay silent
    if (awake) { this.#resume(); this.#n.master.to(1, this.#bootAt ? .35 : .004, c.currentTime); this.#tape?.el.play().catch(() => {}); return; }
    this.#n.master.to(0, .22, c.currentTime + .005);
    this.#sleep = setTimeout(() => { this.#tape?.el.pause(); c.suspend().catch(() => {}); }, 300);
  }
  #resume() { if (this.#ctx && this.#ctx.state !== 'running') this.#ctx.resume().catch(() => {}); }
  #warn(e) { if (!this.#warned) { this.#warned = true; console.warn('sound:', e?.message || e); } }

  #build() {
    const c = this.#ctx = new AudioContext({ latencyHint: 'interactive', ...(this.#rate ? { sampleRate: this.#rate } : {}) }), n = this.#n, gain = v => new GainNode(c, { gain: v ?? 1 });
    // Out: a gentle compressor, then a ceiling no sample can pass, whatever is thrown at it.
    const comp = new DynamicsCompressorNode(c, { threshold: -15, knee: 12, ratio: 3, attack: .006, release: .22 }), shape = new WaveShaperNode(c), curve = new Float32Array(4097);
    for (let i = 0; i < 4097; i++) { const x = (i / 2048 - 1) * 4, a = Math.abs(x); curve[i] = Math.sign(x) * (a < .68 ? a : .68 + .24 * Math.tanh((a - .68) / .24)); }
    shape.curve = curve; const master = gain(0); n.sum = gain(.74); n.sum.connect(comp).connect(new GainNode(c, { gain: .25 })).connect(shape).connect(master).connect(c.destination); n.master = new Fade(master.gain, 0);
    n.ears = new Muffle(c); n.ears.out.connect(n.sum);
    n.near = gain(); n.near.connect(n.ears.in);
    n.glass = new Muffle(c); n.glass.out.connect(n.ears.in); n.outside = gain(); n.outside.connect(n.glass.in);
    n.cloth = new Muffle(c); n.cloth.out.connect(n.outside);
    n.things = gain(); n.things.connect(n.cloth.in); n.shops = gain(); n.shops.connect(n.cloth.in);
    n.pane = new Muffle(c); n.pane.out.connect(n.ears.in); n.music = gain(); n.music.connect(n.pane.in);
    n.scan = new AnalyserNode(c, { fftSize: 2048, smoothingTimeConstant: 0, minDecibels: -80, maxDecibels: -22 }); n.music.connect(n.scan); this.#bins = new Uint8Array(n.scan.frequencyBinCount);
    n.scoreGain = gain(); n.score = new Fade(n.scoreGain.gain, 1); n.scoreGain.connect(n.music);
    n.gridGain = gain(); n.grid = new Fade(n.gridGain.gain, 1); n.gridGain.connect(n.scoreGain);
    for (const [k, bus] of [['rain', n.outside], ['nylon', n.outside], ['city', n.cloth.in]]) { n[k] = gain(0); n[k].connect(bus); this.#loops.add({ name: k, gain: 1, rate: 1, into: n[k] }); }
    n.hum = gain(0); n.hum.connect(n.near); this.#loops.add({ name: 'neon', gain: 1, rate: 1, into: n.hum });
    this.#buf.set('ticker', this.#ticker()); this.#buf.set('neon', this.#neon()); this.#mix(0); this.#heard = ''; this.listener(...this.#ear);
    for (const h of this.#loops) this.#wire(h); if (this.#tape) this.#thread(this.#tape);

    this.#hidden = document.hidden; document.addEventListener('visibilitychange', () => { this.#hidden = document.hidden; this.#power(); });
    // A browser that did not count the first gesture, or a phone call that took the sound away: the next touch brings it back.
    for (const e of ['pointerdown', 'keydown']) addEventListener(e, () => { if (!this.#muted && !this.#hidden) this.#resume(); }, { passive: true });
  }

  // ---------------------------------------------------------------- loading
  #fetch(name) {
    if (!this.#bytes.has(name)) this.#bytes.set(name, fetch(this.#base + name + '.mp3').then(r => { if (!r.ok) throw new Error(r.status + ' ' + name); return r.arrayBuffer(); })
      .catch(e => { this.#warn(e); setTimeout(() => { this.#bytes.delete(name); this.#jobs.delete(name); }, 15000); return null; }));   // may be asked again later
    return this.#bytes.get(name);
  }
  // Resolves to a playable sound or null; never rejects.
  #load(name) {
    if (this.#buf.has(name)) return Promise.resolve(this.#buf.get(name));
    if (!this.#jobs.has(name)) this.#jobs.set(name, this.#fetch(name).then(async b => {
      if (!b) return null; const s = this.#read(name, await this.#ctx.decodeAudioData(b)); this.#bytes.delete(name); this.#buf.set(name, s);
      for (const h of this.#loops) if (h.name === name) this.#wire(h); if (name === this.#want) this.#score(); return s;
    }).catch(e => { this.#warn(e); return null; }));
    return this.#jobs.get(name);
  }
  // Where the sound really starts in this browser's decoding of it, and where it may be closed into a loop.
  #read(name, buffer) {
    const r = buffer.sampleRate, x = buffer.getChannelData(0), len = SCORE[name] ? SCORE[name] * BAR : BEDS[name];
    if (!len) { let i = 0; while (i < x.length && Math.abs(x[i]) < .003) i++; return { buffer, from: Math.max(0, i / r - .001), len: 0, bar1: 0 }; }
    let pip = 0; if (SCORE[name]) { for (let i = 0; i < .09 * r; i++) if (Math.abs(x[i]) > Math.abs(x[pip])) pip = i; pip = Math.abs(x[pip]) > .15 ? pip / r - PIP : 0; }
    const bar1 = pip + HEAD + PRE, y = buffer.getChannelData(buffer.numberOfChannels - 1), m = Math.round(len * r); let j = Math.round(bar1 * r), best = 9;
    for (let i = j - Math.round(.3 * r), e = j; i < e; i++) { const d = Math.abs(x[i] - x[i + m]) + Math.abs(y[i] - y[i + m]) + Math.abs(x[i + 1] - x[i + 1 + m]) + Math.abs(y[i + 1] - y[i + 1 + m]); if (d < best) { best = d; j = i + 1; } }
    return { buffer, from: j / r, len, bar1 };
  }
  // Pedestrian crossing: one wooden tock in a buffer; how much silence is looped with it is the signal.
  #ticker() {
    const r = this.#ctx.sampleRate, buffer = this.#ctx.createBuffer(1, r, r), x = buffer.getChannelData(0);
    for (let i = 0; i < .06 * r; i++) { const t = i / r; x[i] = (Math.sin(6.2832 * 1130 * t) * Math.exp(-t * 95) * .7 + Math.sin(6.2832 * 2710 * t) * Math.exp(-t * 170) * .4 + (Math.random() - .5) * Math.exp(-t * 900) * .6) * Math.min(1, t * 4000); }
    return { buffer, from: 0, len: TICK.red, bar1: 0 };
  }
  // Neon on 50 Hz mains: it hums at 100, and the gas fizzes twice a cycle.
  #neon() {
    const r = this.#ctx.sampleRate, m = 3 * r, buffer = this.#ctx.createBuffer(1, m, r), x = buffer.getChannelData(0), cyc = new Float32Array(Math.round(r / 50)), amp = [.5, 1, .34, .5, .2, .24, .1, .13, .05, .07]; let lo = 0, hi = 0;
    for (let i = 0; i < cyc.length; i++) for (let h = 0; h < 10; h++) cyc[i] += amp[h] * Math.sin(12.5664 * (h + 1) * i / cyc.length + h * h * .7);
    for (let i = 0; i < m; i++) { const w = Math.random() - .5; hi += (w - hi) * .55; lo += (hi - lo) * .22; x[i] = cyc[i % cyc.length] * .2 + (hi - lo) * Math.abs(Math.sin(6.2832 * i / cyc.length)) ** 3 * .16; }
    return { buffer, from: 0, len: 3, bar1: 0 };
  }

  // ---------------------------------------------------------------- score
  music(name, fade = 3) {
    if (name === undefined || (name && !(name in SCORE))) return; name ||= null; if (name === this.#want) return;
    this.#want = name; this.#fade = clamp(num(fade, 3), .02, 30); if (this.#ctx) this.#score();
  }
  #beat(t) { return this.#t0 + Math.ceil((t - this.#t0) / BEAT - 1e-6) * BEAT; }
  #onGrid(now) { for (const v of this.#voices) if (v.s.len && v.fade.at(now) > .02) return true; return false; }

  #score() {
    const name = this.#want, c = this.#ctx; if (name === undefined || name === this.#playing) return;
    if (name === 'out') this.#load('on');                 // the lights will have to come back at once
    if (name && !this.#buf.has(name)) { this.#load(name); return; }      // keep playing; #load calls back
    const now = c.currentTime + .03, grid = this.#onGrid(now), at = grid ? this.#beat(now) : now, dur = grid && this.#fade > BEAT / 2 ? Math.round(this.#fade / BEAT) * BEAT : this.#fade;
    const old = [...this.#voices].find(v => v.name === name && v.s.len && name !== 'on' && !v.fade.gone(now)); this.#playing = name;
    for (const v of this.#voices) if (v !== old) v.fade.to(0, dur, at);
    if (!name) return; if (old) { this.#t0 = old.t0; return old.fade.to(1, dur, at); }
    if (!grid || !SCORE[name] || name === 'on') this.#t0 = at;      // nothing to be in time with, or something that brings its own bar 1
    this.#enter(name, at, SCORE[name] && name !== 'on' ? dur : .008);     // the two endings are not faded in: they arrive
  }
  #enter(name, at, dur) {
    const c = this.#ctx, s = this.#buf.get(name), src = new AudioBufferSourceNode(c, { buffer: s.buffer }), trim = new GainNode(c, { gain: TRIM[name] }), g = new GainNode(c, { gain: 0 });
    src.connect(trim).connect(g).connect(this.#n.gridGain); const v = { name, s, src, g, t0: this.#t0, fade: new Fade(g.gain) }; this.#voices.add(v);
    // The place in the loop is a function of the clock alone, so street, run and hush are always in the same bar.
    this.#cue(src, s, at, mod(at - this.#t0, s.len || 1e9)); if (name === 'on') { v.fade.to(.5, dur, at); v.fade.to(1, 2 * BAR, at + dur); } else v.fade.to(1, dur, at);      // the lights hit at once, the street opens up over two bars
    src.onended = () => { this.#voices.delete(v); g.disconnect(); };
  }
  #cue(src, s, at, pos) {
    if (!s.len) return src.start(at, s.from + pos); src.loop = true; src.loopStart = s.from; src.loopEnd = s.from + s.len;
    let o = s.bar1 + pos; if (o >= s.from + s.len) o -= s.len; src.start(at, o);
  }

  // Rewinding: the music goes on in time where you cannot hear it, and a copy of it runs on a reel you hold. Let go and,
  // on a beat, you are back in the bar you would have been in.
  bend(k) { this.#bend = clamp(num(k, 0), -1, 1); if (Math.abs(this.#bend) < .01) this.#bend = 0; if (this.#ctx) this.#drag(); }
  #drag() {
    const c = this.#ctx, now = c.currentTime, k = this.#bend, el = this.#tape?.el; let r = this.#reel;
    if (el) { const v = k < 0 ? 1 + k * .75 : 1 + k * .5; if (Math.abs(el.playbackRate - v) > .005) el.playbackRate = v; }
    if (!r) {
      const v = [...this.#voices].find(v => v.name === this.#playing); if (!k || !v || el) return;
      const g = new GainNode(c, { gain: 0 }); g.connect(this.#n.scoreGain); r = this.#reel = { v, g, fade: new Fade(g.gain), len: v.s.len || v.s.buffer.duration - v.s.from, pos: mod(now - v.t0, v.s.len || 1e9), rate: 1, goal: 1, t: now, dir: 0, src: null, home: 0 };
      this.#spool(r, 1, now); r.fade.to(1, .06, now); this.#n.grid.to(0, .06, now);
    }
    // where the tape is by now: its speed follows the hand with a little weight
    const w = .07, dt = Math.max(0, now - r.t), e = Math.exp(-dt / w); r.pos += r.goal * dt + (r.rate - r.goal) * w * (1 - e); r.rate = r.goal + (r.rate - r.goal) * e; r.t = now;
    if (k && r.home) { r.home = 0; r.fade.to(1, .05, now); this.#n.grid.to(0, .05, now); }
    if (!k && !r.home) { const loose = now + .3; r.home = this.#onGrid(now) || r.v.s.len ? this.#beat(loose) : loose; r.fade.to(0, .07, r.home - .06); this.#n.grid.to(1, .07, r.home - .07); }
    if (r.home && now > r.home + .05) { r.src.stop(); r.g.disconnect(); this.#reel = null; return; }
    const want = k < 0 ? 1 + 2 * k : 1 + k * .5, dir = want < 0 ? -1 : 1;
    if (dir !== r.dir && Math.abs(r.rate) < .12) this.#spool(r, dir, now);
    const goal = dir === r.dir ? want : 0; if (goal !== r.goal) { r.goal = goal; r.src.playbackRate.cancelScheduledValues(now); r.src.playbackRate.setTargetAtTime(Math.abs(goal), now, w); }
    const loud = clamp(Math.abs(r.rate) * 3.5); if (Math.abs(loud - r.loud) > .01) { r.loud = loud; glide(r.vol.gain, loud * TRIM[r.v.name], .05, now); }
  }
  // Browsers do not play buffers backwards, so four bars are copied out in reverse when the reel turns round.
  #spool(r, dir, now) {
    const c = this.#ctx, { s } = r.v, old = r.src; if (old) { glide(r.vol.gain, 0, .03, now); old.stop(now + .05); }
    const src = r.src = new AudioBufferSourceNode(c, { playbackRate: r.dir ? .01 : 1 }); r.vol = new GainNode(c, { gain: r.dir ? 0 : TRIM[r.v.name] }); r.loud = r.dir ? 0 : 1; r.dir = dir; src.connect(r.vol).connect(r.g);
    if (dir > 0) { src.buffer = s.buffer; this.#cue(src, s, now, s.len ? mod(r.pos, s.len) : clamp(r.pos, 0, r.len - .1)); return; }
    const b = s.buffer, sr = b.sampleRate, m = Math.round(4 * BAR * sr), L = Math.round(r.len * sr), a = Math.round((s.len ? s.bar1 : s.from) * sr), p = Math.round(r.pos * sr), out = c.createBuffer(b.numberOfChannels, m, sr), f = .01 * sr;
    for (let h = 0; h < b.numberOfChannels; h++) { const x = b.getChannelData(h), y = out.getChannelData(h); for (let i = 0; i < m; i++) { const q = s.len ? mod(p - i, L) : p - i; y[i] = q < 0 ? 0 : x[a + q] * Math.min(1, i / f, (m - i) / f); } }
    src.buffer = out; src.loop = true; src.start(now);
  }

  // ---------------------------------------------------------------- one-shots and loops
  play(name, { pos = null, gain = 1, rate = 1, pan = 0, delay = 0 } = {}) {
    if (this.#muted || this.#hidden || !this.#ctx) return; const s = this.#buf.get(name);
    if (!s) {                                             // the door is pushed in the same breath as start(): those three may be a moment late
      const t = performance.now(); if (t - this.#bootAt < 1500 && DOOR.includes(name)) this.#load(name).then(s => { const d = (performance.now() - t) / 1000; if (s && d < 1.2) this.play(name, { pos, gain, rate, pan, delay: Math.max(0, delay - d) }); });
      return;
    }
    const c = this.#ctx, now = c.currentTime, l = this.#live.get(name) || { n: 0, t: -1 }; this.#live.set(name, l);
    if (now - l.t < .035 && delay < .001 || l.n >= 6 || this.#count >= 30) return; l.t = now;        // a pile of boxes is not a drum roll
    const [vr, vg] = VARY[name] || [0, 0], src = new AudioBufferSourceNode(c, { buffer: s.buffer, playbackRate: clamp(num(rate, 1) * (1 + (Math.random() * 2 - 1) * vr), .25, 4) });
    const g = new GainNode(c, { gain: vol(gain) * (1 - Math.random() * vg) }), at = now + clamp(num(delay, 0), 0, 60); let end = g; src.connect(g); pos = point(pos);
    if (pos) { end = this.#panner(pos, .7); g.connect(end); } else if (pan) { end = new StereoPannerNode(c, { pan: clamp(num(pan, 0), -1, 1) }); g.connect(end); }
    end.connect(this.#side(pos)); l.n++; this.#count++; src.onended = () => { l.n--; this.#count--; end.disconnect(); };
    if (!s.len) return src.start(at, s.from);
    const long = .3 + Math.random() * .25, v = g.gain.value;           // a loop asked for once: a short stroke of it
    g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(v, at + .02); g.gain.setValueAtTime(v, at + long - .12); g.gain.linearRampToValueAtTime(0, at + long); src.start(at, s.from + Math.random() * (s.len - .6), long * 2); src.stop(at + long);
  }
  #side(pos) { return pos && pos[2] < -.5 ? this.#n.things : this.#n.near; }      // the door and your hands are on this side of the glass
  #panner(pos, rolloff) {                                 // HRTF needs a moment to load its ears; the first sounds do without
    return new PannerNode(this.#ctx, { panningModel: this.#ctx.currentTime > .7 && this.#count < 14 ? 'HRTF' : 'equalpower', distanceModel: 'inverse', refDistance: NEAR, rolloffFactor: rolloff, positionX: pos[0], positionY: pos[1], positionZ: pos[2] });
  }

  loop(name, { pos = null, gain = 1, rate = 1 } = {}) {
    const h = { name, pos: point(pos), gain: vol(gain), rate: clamp(num(rate, 1), .05, 8), reach: 60 }; this.#loops.add(h); if (this.#ctx) this.#wire(h);
    return {
      set: ({ gain, rate, pos } = {}, t = .1) => {
        if (h.dead) return; t = clamp(num(t, .1), .01, 30); const now = this.#ctx?.currentTime; if (gain !== undefined) h.gain = vol(gain, h.gain); if (rate !== undefined) h.rate = clamp(num(rate, h.rate), .05, 8); if (pos) h.pos = point(pos) || h.pos;
        if (!h.src) return; if (gain !== undefined) glide(h.vol.gain, h.gain * (TRIM[name] || 1), t, now); if (rate !== undefined) glide(h.src.playbackRate, h.rate, t, now);
        if (pos && h.pan) { const p = h.pan; for (const [a, v] of [[p.positionX, h.pos[0]], [p.positionY, h.pos[1]], [p.positionZ, h.pos[2]]]) glide(a, v, .05, now); this.#far(h, .1); }
      },
      stop: (t = .3) => {
        if (h.dead) return; h.dead = true; this.#loops.delete(h); if (!h.src) return; t = clamp(num(t, .3), .02, 30); const now = this.#ctx.currentTime;
        glide(h.vol.gain, 0, t, now); h.src.onended = () => h.end.disconnect(); h.src.stop(now + t * 1.8 + .05);
      },
    };
  }
  #wire(h) {
    const s = this.#buf.get(h.name), c = this.#ctx; if (h.src || h.dead) return; if (!s) { if (!h.shop && !h.into) this.#load(h.name); return; }
    const src = h.src = new AudioBufferSourceNode(c, { buffer: s.buffer, playbackRate: h.rate, loop: true, loopStart: s.from, loopEnd: s.from + (s.len || s.buffer.duration - s.from) });
    h.vol = new GainNode(c, { gain: 0 }); h.dist = new GainNode(c); src.connect(h.vol).connect(h.dist); h.end = h.dist;
    if (h.pos) { h.end = h.pan = new PannerNode(c, { panningModel: 'HRTF', rolloffFactor: 0, positionX: h.pos[0], positionY: h.pos[1], positionZ: h.pos[2] }); h.dist.connect(h.pan); }
    h.bus = h.into || (h.shop ? this.#n.shops : this.#side(h.pos)); h.on = false; h.d = -1; if (h.pos) this.#far(h, 0); else { h.end.connect(h.bus); h.on = true; }
    glide(h.vol.gain, h.gain * (TRIM[h.name] || 1), h.shop || h.into ? 1.2 : .06, c.currentTime);
    src.start(0, s.from + (h.shop || h.into ? Math.random() * (s.len || 0) : 0));
  }
  // Full nearby, squared to nothing at its reach; past that it is unplugged and costs nothing.
  #far(h, t) {
    const [x, y, z] = this.#ear, d = Math.hypot(h.pos[0] - x, h.pos[1] - y, h.pos[2] - z), g = clamp(1 - (d - NEAR) / (h.reach - NEAR)) ** 2, on = g > 0;
    if (on !== h.on) { h.on = on; if (on) h.end.connect(h.bus); else h.end.disconnect(); } if (Math.abs(g - h.d) > .004) { h.d = g; if (t) glide(h.dist.gain, g, t, this.#ctx.currentTime); else h.dist.gain.value = g; }
  }

  // ---------------------------------------------------------------- where you are, what is over your head
  listener(...v) {
    if (v.length < 6 || !v.every(Number.isFinite)) return; this.#ear = v; if (!this.#ctx) return; const key = v.map(x => x.toFixed(3)).join(); if (key === this.#heard) return; this.#heard = key;
    const l = this.#ctx.listener; if (l.positionX) ['positionX', 'positionY', 'positionZ', 'forwardX', 'forwardY', 'forwardZ'].forEach((p, i) => { l[p].value = v[i]; }); else { l.setPosition(v[0], v[1], v[2]); l.setOrientation(v[3], v[4], v[5], 0, 1, 0); }
    for (const h of this.#loops) if (h.src && h.pan) this.#far(h, .12);
  }
  shelter(k) { this.#state('shelter', k); }
  door(k) { this.#state('door', k); }
  chill(k) { this.#state('chill', k); }
  #state(name, k) { k = clamp(num(k, 0)); if (Math.abs(k - this.#k[name]) < .002 && !(k !== this.#k[name] && (k === 0 || k === 1))) return; this.#k[name] = k; if (this.#ctx) this.#mix(.14); }
  #mix(t) {
    const n = this.#n, { door, shelter: s, chill: c } = this.#k, at = this.#ctx.currentTime; t ||= .001;
    glide(n.rain.gain, TRIM.rain * Math.cos(s * 1.5) * (1 - .08 * c), t, at); glide(n.nylon.gain, TRIM.nylon * Math.sin(s * Math.PI / 2), t, at);
    glide(n.city.gain, TRIM.city * (1 - c), t, at); glide(n.shops.gain, 1 - c, t, at); glide(n.hum.gain, 1.1 * c, t, at);
    n.cloth.set(between(20000, 1300, s), 1 - .4 * s, t, at);
    n.glass.set(between(340, 20000, door), .4 + .6 * door, t, at); n.pane.set(between(420, 20000, door) * (1 - .45 * s), (.42 + .58 * door) * (1 - .15 * s), t, at);
  }
  // The crossing runs its own lights unless told what the real ones show.
  crossing(state = null) { this.#signal = state in TICK ? state : null; }

  // After a scream: hands over the ears, then the street comes back from the bottom up.
  deafen(seconds = 3) {
    if (!this.#ctx || this.#muted) return; const c = this.#ctx, n = this.#n, now = c.currentTime, s = clamp(num(seconds, 3), .3, 20), e = n.ears;
    e.set(260, .085, .06, now); [[.28, 700], [.45, 1900], [.64, 5200], [.85, 20000]].forEach(([k, f]) => e.then(f, s * .3, now + k * s)); e.gain.gain.setTargetAtTime(1, now + .28 * s, s * .24);
    const g = new GainNode(c, { gain: 0 }); g.connect(n.sum); g.gain.setTargetAtTime(.004, now, .09); g.gain.setTargetAtTime(0, now + s * .35, s * .24);
    const tones = [[5870, 1], [5893, .8], [3010, .35]].map(([f, a]) => { const o = new OscillatorNode(c, { frequency: f }); o.connect(new GainNode(c, { gain: a })).connect(g); o.start(now); o.stop(now + s * 1.7); return o; }); tones[0].onended = () => g.disconnect();
  }

  // ---------------------------------------------------------------- every frame
  tick(dt) {
    const c = this.#ctx; dt = clamp(num(dt, .016), 0, .25); if (!c) return; const now = c.currentTime, l = this.#level;
    for (const v of this.#voices) if (v.fade.gone(now)) { v.src.stop(); this.#voices.delete(v); }
    if (this.#reel) this.#drag();
    const p = now % 36, state = this.#signal || (p < 22 ? 'red' : p < 30 ? 'green' : 'blink'); if (state !== this.#signalled) for (const h of this.#loops) if (h.name === 'ticker' && h.src) { h.src.loopEnd = TICK[state]; this.#signalled = state; }

    if (this.#muted || c.state !== 'running') { for (const k in l) l[k] = l[k] < .004 ? 0 : l[k] * Math.exp(-dt * 12); return; }
    const x = this.#bins; this.#n.scan.getByteFrequencyData(x); const w = c.sampleRate / 2048, band = (a, b) => { let s = 0; a = Math.max(1, Math.round(a / w)); b = Math.round(b / w); for (let i = a; i <= b; i++) s += x[i]; return s / (b - a + 1) / 255; };
    const low = band(35, 130), hit = low * .7 + band(1500, 5000) * .6, ease = (o, v) => o + (v - o) * (1 - Math.exp(-dt * (v > o ? 28 : 7)));
    l.bass = ease(l.bass, low); l.mid = ease(l.mid, clamp(band(200, 1800) * 1.8)); l.high = ease(l.high, clamp(band(2500, 9000) * 2.6));
    l.beat *= Math.exp(-dt * 6.5); if (hit - this.#slow > .085 && now - this.#last > .21) { this.#last = now; l.beat = clamp(.55 + (hit - this.#slow) * 2.2); } this.#slow += (hit - this.#slow) * (1 - Math.exp(-dt * 11));
  }
  get level() { return this.#level; }

  // ---------------------------------------------------------------- your own tape
  get tape() { const t = this.#tape; return t ? { name: t.name, duration: t.duration, time: t.el.currentTime, paused: t.el.paused } : null; }
  // The file never leaves the page: an <audio> element plays it from memory, through the same street.
  async insertTape(file) {
    if (!(file instanceof Blob) || !file.size) throw new Error('That is not a file I can play.');
    if (file.type && !/^(audio|video)\/|ogg/.test(file.type)) throw new Error('That is not an audio file.');
    const el = new Audio(), t = { el, url: URL.createObjectURL(file), name: file.name || 'tape', duration: 0 }, id = ++this.#asked; el.preload = 'auto'; el.loop = true; el.preservesPitch = false;
    try {
      await new Promise((ok, no) => {
        const late = setTimeout(() => no(new Error('This tape will not load.')), 12000); el.oncanplay = () => { clearTimeout(late); ok(); }; el.onerror = () => { clearTimeout(late); no(new Error('This browser cannot play that file.')); }; el.src = t.url; el.load();
      });
      if (id !== this.#asked) throw new Error('Another tape went in first.');
    } catch (e) { this.#shred(t); throw e; }
    el.oncanplay = el.onerror = null; t.duration = Number.isFinite(el.duration) ? el.duration : 0; if (this.#tape) this.#shred(this.#tape); this.#tape = t; if (this.#ctx) this.#thread(t);
    return { name: t.name, duration: t.duration };
  }
  #thread(t) {
    const c = this.#ctx, now = c.currentTime + .01, g = new GainNode(c, { gain: 0 }); t.src = c.createMediaElementSource(t.el); t.src.connect(g).connect(this.#n.music); t.fade = new Fade(g.gain);
    t.fade.to(.42, .8, now); this.#n.score.to(0, .8, now); if (!this.#muted && !this.#hidden) t.el.play().catch(() => {});       // most records are 9 dB louder than this street
  }
  #shred(t) { t.el.pause(); t.el.removeAttribute('src'); t.el.load(); t.src?.disconnect(); URL.revokeObjectURL(t.url); }
  ejectTape() {
    this.#asked++; const t = this.#tape; if (!t) return; this.#tape = null; if (!this.#ctx) return this.#shred(t);
    const now = this.#ctx.currentTime + .01; if (t.fade) t.fade.to(0, .25, now); setTimeout(() => this.#shred(t), t.fade ? 320 : 0); this.#n.score.to(1, 1.2, now);
  }
}
