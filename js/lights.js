// The switchboard. Every sign has a number; some have a bad transformer; all of them can go out, and in the long run come down.
import { U } from './shaders.js';
const N = 48, KEEP = 31, WINDOWS = 30, rand = s => { const x = Math.sin(s * 91.7 + 17.3) * 43758.5453; return x - Math.floor(x); };
const BAD = { 17: .7, 28: 1, 35: .5, 20: .35 };                    // sign number: how bad
const DOWN = 1.2;                                                   // seconds between a sign going dark and the wall being bare
export class Lights {
  constructor(meta) { this.z = new Float32Array(N).fill(-50); this.signs = meta.signs; this.hung = new Set(meta.signs.map(s => s[0])); for (const [s, p] of meta.signs) this.z[s] = p[2]; for (const [s, p] of meta.shops) if (this.z[s] === -50) this.z[s] = p[2]; this.sick = new Float32Array(N); this.wave = null; this.beat = 0; this.still = false; }
  level(s, t) {                                   // brightness of one sign at one moment
    let v = 1; const bad = Math.max(BAD[s] || 0, this.sick[s]); if (this.still) return this.sick[s] > .9 ? .04 : BAD[s] ? .7 : 1; if (bad) { const c = Math.floor(t * 17), g = rand(c + s * 13), slow = Math.sin(t * .9 + s) * .5 + .5; if (g < bad * .42 * slow) v = .12 + .3 * rand(c * 3 + s); }
    if (this.sick[s] > .9) v *= .04 + .25 * (rand(Math.floor(t * 23) + s) > .8); return v;
  }
  // the wave that puts the street out, nearest to you first, or brings it back
  power(z, t) { const w = this.wave; if (!w) return 1; const a = (t - w.t) / w.d, near = (z + 101) / 101, k = Math.min(1, Math.max(0, (a * 1.25 - (w.up ? 1 - near : near)) * 5)); return w.up ? k : 1 - k; }
  dark(s) { const w = this.wave; return w && !w.up ? w.t + w.d * ((this.z[s] + 101) / 101 + .2) / 1.25 + rand(s) * .5 : Infinity; }
  out(t, d) { this.wave = { t, d, up: false }; } back(t, d) { this.wave = { t, d, up: true }; }
  // the signs that are being taken down at time t
  struck(t) { return this.signs.filter(([s]) => { const d = t - this.dark(s); return d > -.3 && d < DOWN; }); }
  // what the sheet needs to know: which signs will have changed by then. 2 means red, -1 means there is nothing left to draw.
  ahead(t0, t1) { this.pose(t0); const S = U.uSign.value, was = Array.from(S, v => v > .3); this.pose(t1); if (this.wave) for (let s = 1; s < N; s++) if (s !== KEEP && S[s] >= 0 && was[s] !== S[s] > .3) S[s] = 2; }
  pose(t) {
    const S = U.uSign.value, O = U.uOn.value; U.uBeat.value = this.beat;
    for (let i = 0; i < 24; i++) O[i] = this.power(-(i * 5 - 5), t); for (let s = 0; s < N; s++) S[s] = this.hung.has(s) && t > this.dark(s) + DOWN ? -1 : (this.level(s, t) * .86 + this.beat * .5) * (s === KEEP ? 1 : this.power(this.z[s], t - rand(s) * .5)); S[0] = 1; S[WINDOWS] = .35 + .65 * this.power(-60, t); }
}
