// The switchboard. Every sign has a number; some have a bad transformer; all of them can go out.
import { U } from './shaders.js';
const N = 48, rand = s => { const x = Math.sin(s * 91.7 + 17.3) * 43758.5453; return x - Math.floor(x); };
const BAD = { 17: .7, 28: 1, 35: .5, 20: .35 };                    // sign number: how bad
export class Lights {
  constructor(meta) { this.z = new Float32Array(N).fill(-50); for (const [s, p] of meta.signs) this.z[s] = p[2]; for (const [s, p] of meta.shops) if (this.z[s] === -50) this.z[s] = p[2]; this.sick = new Float32Array(N); this.on = new Float32Array(24).fill(1); this.wave = null; this.beat = 0; this.still = false; }
  level(s, t) {                                   // brightness of one sign at one moment
    let v = 1; const bad = Math.max(BAD[s] || 0, this.sick[s]); if (bad && !this.still) { const c = Math.floor(t * 17), g = rand(c + s * 13), slow = Math.sin(t * .9 + s) * .5 + .5; if (g < bad * .42 * slow) v = .12 + .3 * rand(c * 3 + s); }
    if (this.sick[s] > .9) v *= .04 + .25 * (rand(Math.floor(t * 23) + s) > .8); return v;
  }
  power(z, t) {                                   // the wave that puts the street out, or brings it back
    const w = this.wave; if (!w) return 1; const far = (z + 101) / 101, a = (t - w.t) / w.d; const k = Math.min(1, Math.max(0, (a * 1.25 - (w.up ? 1 - far : far)) * 5)); return w.up ? k : 1 - k;
  }
  out(t, d = 5) { this.wave = { t, d, up: false }; } back(t, d = 4) { this.wave = { t, d, up: true }; }
  // what the sheet needs to know: which signs will have changed by then. 2 means red.
  ahead(t0, t1) { this.pose(t0); const S = U.uSign.value, was = Array.from(S, v => v > .3); this.pose(t1); if (this.wave) for (let s = 1; s < N; s++) if (s !== 31 && was[s] !== S[s] > .3) S[s] = 2; }
  pose(t) {
    const S = U.uSign.value, O = U.uOn.value; U.uBeat.value = this.beat;
    for (let i = 0; i < 24; i++) O[i] = this.power(-(i * 5 - 5), t); for (let s = 0; s < N; s++) S[s] = this.level(s, t) * (.86 + .14 * Math.sin(t * 50 + s) * 0 + this.beat * .5) * (s === 31 ? 1 : this.power(this.z[s], t - rand(s) * .5)); S[0] = 1; S[30] = .35 + .65 * this.power(-60, t); }
}
