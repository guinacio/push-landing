// Bodies for whoever crowd.js, the tram or a stop says is there. One skeleton, eight sets of clothes, six heads.
// Everything about a pose follows from numbers that are functions of time (how far they have walked, how fast, what is on
// their mind), so the paper gets the same person in the same attitude four seconds early.
import * as THREE from 'three';
import * as S from './shaders.js';
import { stride } from './paths.js';
import { HAS } from './wardrobe.js';
const B = S.BONE, TAU = Math.PI * 2, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t, ease = x => { x = clamp(x); return x * x * (3 - 2 * x); }, sin = Math.sin, cos = Math.cos;
const FLOATS = 44, SLOTS = ['iP', 'iA', 'iB', 'iF', 'jL', 'jR', 'jT', 'jH', 'jA', 'jB', 'jC'];
const NEAR = 15, NEAR_INK = 7;                             // metres; beyond this they are cut from simpler cloth

// ------------------------------------------------------------------ meshes: a body and a head sewn together, corners shared
function sew(...packs) {
  const seen = new Map(), P = [], N = [], C = [], I = [];
  for (const p of packs) {
    const a = p.attributes, at = new Uint32Array(p.n), X = a.position.array, n = a.nor.array, w = a.uv.array, c = a.col.array, k = a.ks.array, u = p.uvBox;
    for (let i = 0; i < p.n; i++) {
      const w1 = Math.round((u.x + w[i * 2] / 65535 * u.z) * 127), w2 = Math.round((u.y + w[i * 2 + 1] / 65535 * u.w) * 127), v = [Math.round(X[i * 3] * 5e3), Math.round(X[i * 3 + 1] * 5e3), Math.round(X[i * 3 + 2] * 5e3), k[i * 2 + 1], n[i * 2] >> 2, n[i * 2 + 1] >> 2, c[i * 4 + 3], c[i * 4] >> 3, c[i * 4 + 2] >> 3].join();
      let j = seen.get(v); if (j === undefined) { j = P.length / 4; seen.set(v, j); P.push(X[i * 3], X[i * 3 + 1], X[i * 3 + 2], k[i * 2 + 1]); N.push(n[i * 2], n[i * 2 + 1], w1, w2); C.push(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3]); } at[i] = j;
    }
    const x = p.index.array; for (let i = 0; i < x.length; i += 3) { const q = at[x[i]], r = at[x[i + 1]], s = at[x[i + 2]]; if (q !== r && r !== s && s !== q) I.push(q, r, s); }
  }
  return { aP: new THREE.BufferAttribute(new Float32Array(P), 4), aN: new THREE.BufferAttribute(new Int8Array(N), 4, true), aC: new THREE.BufferAttribute(new Uint8Array(C), 4, true), index: new THREE.BufferAttribute(new Uint16Array(I), 1) };
}

// ------------------------------------------------------------------ joints
const Q = (x, y, z) => { const a = sin(x / 2), b = cos(x / 2), c = sin(y / 2), d = cos(y / 2), e = sin(z / 2), f = cos(z / 2); return [a * d * f + b * c * e, b * c * f + a * d * e, b * d * e - a * c * f, b * d * f - a * c * e]; };      // nod, then tilt, then turn
const spin = (q, v) => { const [x, y, z, w] = q, a = y * v[2] - z * v[1] + w * v[0], b = z * v[0] - x * v[2] + w * v[1], c = x * v[1] - y * v[0] + w * v[2]; return [v[0] + 2 * (y * c - z * b), v[1] + 2 * (z * a - x * c), v[2] + 2 * (x * b - y * a)]; };
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = a => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const L1 = B.up, L2 = B.fore + B.grip, OX = sin(B.out), OY = -cos(B.out);
// Turn a shoulder and bend an elbow so that the hand is at T and the elbow points toward `pole`.
function reach(x, T, pole, out, o) {
  const S0 = B.sho, v = [T[0] - x * S0[0], T[1] - S0[1], T[2]], d = clamp(Math.hypot(...v), .13, .572), bend = Math.PI - Math.acos(clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1));
  const k = L1 + L2 * cos(bend), W = [x * OX * k, OY * k, L2 * sin(bend)], f0 = unit(W), E = [x * OX * L1, OY * L1, 0], e = dot(E, f0), h0 = unit([E[0] - f0[0] * e, E[1] - f0[1] * e, E[2] - f0[2] * e]), g0 = cross(f0, h0);
  const f1 = unit(v), p = dot(pole, f1), h1 = unit([pole[0] - f1[0] * p, pole[1] - f1[1] * p, pole[2] - f1[2] * p]), g1 = cross(f1, h1), m = (i, j) => f1[i] * f0[j] + h1[i] * h0[j] + g1[i] * g0[j];
  const a = m(0, 0), b = m(1, 1), c = m(2, 2), t = a + b + c; let q; if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(m(2, 1) - m(1, 2)) / s, (m(0, 2) - m(2, 0)) / s, (m(1, 0) - m(0, 1)) / s, s / 4]; } else if (a > b && a > c) { const s = Math.sqrt(1 + a - b - c) * 2; q = [s / 4, (m(0, 1) + m(1, 0)) / s, (m(0, 2) + m(2, 0)) / s, (m(2, 1) - m(1, 2)) / s]; } else if (b > c) { const s = Math.sqrt(1 + b - a - c) * 2; q = [(m(0, 1) + m(1, 0)) / s, s / 4, (m(1, 2) + m(2, 1)) / s, (m(0, 2) - m(2, 0)) / s]; } else { const s = Math.sqrt(1 + c - a - b) * 2; q = [(m(0, 2) + m(2, 0)) / s, (m(1, 2) + m(2, 1)) / s, s / 4, (m(1, 0) - m(0, 1)) / s]; }
  if (q[3] < 0) q = q.map(n => -n); for (let i = 0; i < 4; i++) out[o + i] = q[i]; return bend;
}
// Where an ankle is, and how the foot is tilted, `f` of the way through two steps of length C. On the ground it moves back
// exactly as fast as the body moves on, so it stays where it was put: heel first, then flat, then over the toes.
const HEEL = [-.055, -.085], BALL = [.105, -.070];
function ankle(f, C, run, out) {
  const b = mix(.62, .40, run), len = b * C, a = len * mix(.42, .36, run), k = clamp(C / 1.15, .3, 1), th0 = .30 * k * (1 - run), th1 = -1.08 * k;
  const stand = u => { const z = a - len * u; let th, p, y; if (u < .15) { th = th0 * (1 - u / .15); p = HEEL; y = 0; } else if (u < .52) { th = 0; p = BALL; y = .015; } else { th = th1 * ((u - .52) / .48) ** 1.6; p = BALL; y = .015; } const c = cos(th), s = sin(th); return [z + p[0] - (p[0] * c - p[1] * s), y - (p[0] * s + p[1] * c), th]; };
  if (f < b) { const r = stand(f / b); out.z = r[0]; out.y = r[1]; out.th = r[2]; out.air = 0; return; }
  const s = (f - b) / (1 - b), A = stand(1), Z = stand(0), m = -C * (1 - b) * .55, s2 = s * s, s3 = s2 * s; out.z = A[0] * (2 * s3 - 3 * s2 + 1) + m * (s3 - 2 * s2 + s) + Z[0] * (3 * s2 - 2 * s3) + m * (s3 - s2);
  out.y = mix(A[1], Z[1], ease(s)) + sin(Math.PI * s) * mix(.028 * k, .20, run) * (1 - .3 * s); out.th = mix(A[2], Z[2], ease(s * 1.15)); out.air = sin(Math.PI * s);
}
const T1 = B.hip - B.knee, T2 = B.knee - B.ankle, REACH = (T1 + T2) * .994, fr = {}, fl = {};
function leg(h, z, y, th, J, o) { const v = h - y, d = clamp(Math.hypot(z, v), .3, T1 + T2 - 1e-4), k = Math.PI - Math.acos(clamp((T1 * T1 + T2 * T2 - d * d) / (2 * T1 * T2), -1, 1)), a = Math.atan2(z, v) + Math.acos(clamp((T1 * T1 + d * d - T2 * T2) / (2 * T1 * d), -1, 1)); J[o] = a; J[o + 1] = k; J[o + 2] = th - a + k; }

// ------------------------------------------------------------------ attitudes: where the hands are, and what the head does
// L and R: a place for that hand and the way its elbow points. nod is down, turn is to their left, has is what appears in the hand.
export const POSES = {
  phone: { R: [[-.050, 1.200, .275], [-.7, -1, -.25]], nod: .46, turn: -.06, has: HAS.held }, ear: { R: [[-.108, 1.565, .035], [-1, -.7, .15]], turn: .10, tilt: .07 },
  folded: { L: [[-.110, 1.160, .175], [1, -.8, .05]], R: [[.105, 1.200, .215], [-1, -.8, .05]] }, hip: { R: [[-.185, 1.030, -.010], [-1, .1, -.55]], tilt: -.04 }, neck: { R: [[-.055, 1.485, -.075], [-1, .5, .25]], nod: .16, tilt: .10 },
  straps: { L: [[.112, 1.250, .150], [.8, -1, -.2]], R: [[-.112, 1.250, .150], [-.8, -1, -.2]] }, back: { L: [[.055, 1.000, -.165], [1, -.2, -.5]], R: [[-.015, .980, -.180], [-1, -.2, -.5]], lean: .05 }, pull: { R: [[-.225, .905, -.200], [-.5, -.2, -1]] },
  strap: { R: [[-.150, 1.850, .120], [-1, -.2, .3]] }, lap: { L: [[.060, 1.060, .300], [.9, -.6, -.6]], R: [[-.040, 1.050, .310], [-.9, -.6, -.6]] }, child: { L: [[.270, 1.090, .040], [.8, -.4, -.6]] }, mother: { R: [[-.225, .815, .030], [-.4, -.2, -1]] }, chin: { R: [[-.030, 1.425, .148], [-.8, -1, 0]], nod: .10 }, brow: { R: [[-.065, 1.640, .130], [-1, .1, .2]], nod: .12 }, smoke: { R: [[-.235, .960, .150], [-.7, -.6, -.6]], has: HAS.held },
};
const SMOKE = [-.040, 1.470, .155];
const o3 = [0, 0, 0], TL = [0, 0, 0], TR = [0, 0, 0], PL = [0, 0, 0], PR = [0, 0, 0], to = (A, P, w) => { for (let i = 0; i < 3; i++) A[i] += (P[i] - A[i]) * w; };

class Look {                                              // one body with one head, in one of two qualities
  constructor(geo, material, cap = 40) { const g = this.g = new THREE.InstancedBufferGeometry(); for (const k of ['aP', 'aN', 'aC']) g.setAttribute(k, geo[k]); g.setIndex(geo.index); this.b = new THREE.InstancedInterleavedBuffer(new Float32Array(cap * FLOATS), FLOATS, 1); this.b.setUsage(THREE.DynamicDrawUsage); SLOTS.forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(this.b, 4, i * 4))); this.n = 0; this.cap = cap; this.mesh = new THREE.Mesh(g, material); this.mesh.frustumCulled = false; this.mesh.visible = false; }
  end() { this.g.instanceCount = this.n; this.mesh.visible = this.n > 0; if (this.n) { this.b.clearUpdateRanges(); this.b.addUpdateRange(0, this.n * FLOATS); this.b.needsUpdate = true; } }
}

export class People {
  constructor(street) {
    this.street = street; this.looks = {}; this.f = new Float32Array(FLOATS); this.total = 0; this.eye = null; this.hand = [0, 0, 0]; this.pull = [0, 0, 0];
    this.material = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: S.personVert, fragmentShader: S.personFrag, uniforms: { ...S.U } });
  }
  #look(body, head, far) { const k = body + head + far; return this.looks[k] ||= (() => { const p = this.street.packs, f = far ? 'f-' : '', l = new Look(sew(p[`${f}b-${body}`], p[`${f}h-${head}`]), this.material); this.street.scene.add(l.mesh); return l; })(); }
  // cam: whoever is looking. People behind them, or off to the side, are not drawn.
  from(cam, ink) { this.eye = cam; this.near = ink ? NEAR_INK : NEAR; }
  sees(x, z, r = 1.3) { const c = this.eye; if (!c) return true; const V = c.matrixWorldInverse.elements, P = c.projectionMatrix.elements, y = .9, vx = V[0] * x + V[4] * y + V[8] * z + V[12], vz = V[2] * x + V[6] * y + V[10] * z + V[14], w = -vz, cx = P[0] * vx + P[8] * vz, m = r * Math.hypot(P[0], 1); return w > -r && Math.abs(cx) < Math.max(0, w) + m; }
  begin() { for (const k in this.looks) this.looks[k].n = 0; this.total = 0; }
  end() { for (const k in this.looks) this.looks[k].end(); }

  /* Somebody. `who` is how they look: { b, h, A, B, skin, hair, acc, pat, has, size, head, gait }. The rest is this moment:
     x y z yaw, ph (in pairs of steps), v (metres a second), pose and how far they are into it, umbrella 0..1 or undefined,
     t for whatever they do while standing about, sit (y is then the seat), lamp, red. Returns false if nobody is looking that way. */
  add(who, s) {
    const seen = this.sees(s.x, s.z), d = this.eye ? Math.hypot(this.eye.position.x - s.x, this.eye.position.z - s.z) : 0; if (!seen) return false;
    const L = this.#look(who.b, who.h, d > this.near ? 1 : 0); if (L.n >= L.cap) return false; const F = this.f, h = who.size || 1, i = s.i || 0, t = s.t || 0, v = s.v || 0, g = who.gait || {}, walk = ease(v / .55), run = ease((v - 1.6) / .9), ph = s.ph || 0, P = POSES[s.pose], w = P ? s.w ?? 1 : 0, still = 1 - walk, a = i * 1.7, slow = sin(t * .53 + a) * .6 + sin(t * .31 + a * 2.3) * .4;
    // legs
    const C = stride(v), f = ph - Math.floor(ph); ankle(f, C, run, fr); ankle((f + .5) % 1, C, run, fl); const bent = i % 2 ? 1 : -1, hang = still * (1 - (s.sit || 0)); let lz = mix(bent > 0 ? .085 : -.030, fl.z, walk), rz = mix(bent > 0 ? -.030 : .085, fr.z, walk), ly = mix(.085, fl.y, walk), ry = mix(.085, fr.y, walk), lt = fl.th * walk, rt = fr.th * walk;
    const top = (z, y, air) => y + Math.sqrt(Math.max(.01, REACH * REACH - z * z)) + air * .16, soft = 55, hip = -Math.log(Math.exp(-soft * top(lz, ly, fl.air * walk)) + Math.exp(-soft * top(rz, ry, fr.air * walk)) + Math.exp(-soft * (.897 - .035 * run - (g.crouch || 0)))) / soft + .006; const J = F;
    if (s.sit) { const k = s.sit; leg(hip, rz, ry, rt, J, 32); leg(hip, lz, ly, lt, J, 36); J[32] = mix(J[32], 1.50, k); J[33] = mix(J[33], 1.45 + .1 * sin(a), k); J[34] = mix(J[34], 0, k); J[36] = mix(J[36], 1.50, k); J[37] = mix(J[37], 1.40 - .1 * sin(a), k); J[38] = mix(J[38], 0, k); } else { leg(hip, rz, ry, rt, J, 32); leg(hip, lz, ly, lt, J, 36); }
    // trunk and head
    const step = sin(TAU * ph), lean = (g.lean || 0) + .02 * walk + .20 * run + (P?.lean || 0) * w + (s.lean || 0), twist = -.075 * step * walk * (1 + run) + (s.turn || 0) * .35 + slow * .05 * hang, roll = .018 * cos(TAU * ph) * walk + (s.tip || 0) + hang * (bent * .030 + .012 * slow), qT = Q(lean, twist, roll); F.set(qT, 24);
    const nod = (P?.nod || 0) * w - lean * .75 + (g.nod || 0) + (s.nod || 0) + .03 * hang * sin(t * .7 + a) + .012 * cos(TAU * 2 * ph) * walk, look = (P?.turn || 0) * w + (s.turn || 0) * .75 - twist * .6 + hang * (1 - .7 * w) * .42 * ease(Math.abs(sin(t * .23 + a * 3.1)) * 3 - 1.7) * Math.sign(sin(t * .23 + a * 3.1)), tilt = (P?.tilt || 0) * w - roll * .7; F.set(Q(nod, look, tilt), 28);
    // hands: swinging, unless they have something to do
    const swing = (.20 + .20 * Math.min(v, 1.5)) * walk * (g.arms ?? 1), far = mix(.555, .40, run), al = swing * (1 + 1.1 * run) * step + .06 + .35 * run, ar = -swing * (1 + 1.1 * run) * step + .06 + .35 * run, wide = .045 + (g.wide || 0), up = s.umbrella; const bag = who.has & HAS.bagR ? .45 : 1, ar2 = .06 + (ar - .06) * bag;
    TL[0] = B.sho[0] + wide; TL[1] = B.sho[1] - cos(al) * far; TL[2] = sin(al) * far; TR[0] = -B.sho[0] - wide; TR[1] = B.sho[1] - cos(ar2) * far; TR[2] = sin(ar2) * far; PL[0] = .35; PL[1] = -.1 - .5 * run; PL[2] = -1; PR[0] = -.35; PR[1] = PL[1]; PR[2] = -1;
    if (P?.L && w) { to(TL, P.L[0], w); to(PL, P.L[1], w); } if (P?.R && w) { to(TR, P.R[0], w); to(PR, P.R[1], w); if (s.pose === 'smoke') { const u = (t * .115 + a) % 1, k = ease(u * 12) * (1 - ease((u - .30) * 9)); to(TR, SMOKE, k * w); to(PR, [-.8, -1, 0], k * w); } }
    if (up !== undefined) { const u = up, sway = .012 * slow; to(TL, [.150 + sway, 1.150 + .02 * sin(a * 5) + .010 * cos(TAU * 2 * ph) * walk, .225], u); to(PL, [.55, -1, -.45], u); to(TL, [.205, .930, .100], 1 - u); }
    F[35] = reach(1, TL, PL, F, 16); F[39] = reach(-1, TR, PR, F, 20);
    // where the hands ended up, for whatever they hold
    const c = cos(s.yaw), n = sin(s.yaw), y = s.sit ? s.y - (B.hip - .10) * h : s.y + (hip - B.hip) * h; F[0] = s.x; F[1] = y; F[2] = s.z; F[3] = s.yaw;
    const out = (H, X) => { o3[0] = H[0]; o3[1] = H[1] - B.spine; o3[2] = H[2]; const p = spin(qT, o3); p[1] += B.spine; X[0] = s.x + (p[0] * c + p[2] * n) * h; X[1] = y + p[1] * h; X[2] = s.z + (p[2] * c - p[0] * n) * h; }; if (up !== undefined) out(TL, this.hand); if (who.cart) out(s.pose === 'pull' ? TR : POSES.pull.R[0], this.pull);
    F.set(who.A, 4); F[7] = h; F.set(who.B, 8); F[11] = who.skin ?? .3; F[12] = s.red || 0; F[13] = s.lamp || 0; F[14] = i; F[15] = ((who.has || 0) & ~(P?.has ? 0 : HAS.held) & ~(up !== undefined ? HAS.bagL : 0) | (w > .5 ? P?.has || 0 : 0)) + ((who.hair || 0) << 4) + ((who.acc || 0) << 6); F[40] = who.head || 1; F[41] = .02 * slow; F[42] = -.10 * step * walk * v; F[43] = who.pat || 0;
    L.b.array.set(F, L.n++ * FLOATS); this.total++; return true;
  }
  // the way stops ask for somebody: place, heading, stride phase, umbrella, height, how much of a stride, colour
  put(x, y, z, yaw, phase = 0, open = 0, h = 1, amp = 0, r = .1, g = .1, b = .1, _ = 1, red = 0, past = 0) { return this.add({ b: 'tee', h: 'crop', A: [r, g, b], B: [r * .6, g * .6, b * .7], acc: 0, size: h }, { x, y, z, yaw, ph: phase / TAU, v: amp * 1.2, red: past ? -1 : red, i: 99, umbrella: open || undefined }); }
}
