// Five gold cats on a money changer's counter. One of them is a cat. The sheet is not fooled.
import * as THREE from 'three';
import { Pool } from '../street.js';
import { HEAD, PROBE } from '../shaders.js';
let app; const REAL = 0, X = 6.13, Y = 1.0, Z0 = -60.62, STEP = .60, YAW = -1.10, T = 1.3, TILL = [6.02, 1.0, -59, -Math.PI / 2]; const zOf = s => Z0 + s * STEP;
// what each of them is: mesh, quarter it faces, size, how far its middle is off the ground, how tall it stands
const KIND = [['lucky', 0, 1.06, 0, .6], ['carton', .35, 1, 0, .4], ['stool', .2, .92, .216, .43], ['bottle', 0, 1.35, .2, .41], ['saltfish', .25, .98, 0, .52]];
const FAKE = { carton: 'A cardboard box. It was very good, though.', stool: 'That was a stool. No refunds.', bottle: 'An empty bottle, doing an impression.', saltfish: 'It was the fish. Next door sends its regards.' };
const clamp = x => Math.min(1, Math.max(0, x)), ease = x => { x = clamp(x); return x * x * (3 - 2 * x); }, over = x => { x = clamp(x) - 1; return 1 + 2.4 * x * x * x + 1.4 * x * x; };

// These are drawn with their own shader, because polished gold is only as good as what it reflects: it knows where the
// tube, the red digits, the shop and the street are. iC = gold left on it (0..1), twist, squeeze, stretch. iF.w = swing of the arm.
const vert = HEAD + PROBE + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; uniform vec4 uUv; uniform float uTall;
in vec3 position; in vec2 nor, uv, ks; in vec4 col, iP, iQ, iC, iF; out vec3 vW, vN, vL; out vec2 vUv; out vec4 vC, vF; flat out float vK, vId, vM; out float vG;
vec3 oct(vec2 e){ vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); return normalize(n); }
void main(){ vec3 l = position, n = oct(nor); vM = floor(ks.y + .5);
  if (vM > 1.5 && vM < 3.5) { vec3 o = vec3(.123, .255, .012); float c = cos(iF.w), s = sin(iF.w), k = smoothstep(-.05, .07, l.y - o.y); vec3 q = l - o; q = vec3(q.x, q.y * c - q.z * s, q.y * s + q.z * c); l = mix(l, q + o, k); n = mix(n, vec3(n.x, n.y * c - n.z * s, n.y * s + n.z * c), k); }
  float h = clamp(l.y * iP.w / uTall + (uTall > .42 || uTall < .405 ? 0. : .5), 0., 1.), a = iC.y * (h - .15), c = cos(a), s = sin(a); vG = h;
  l.xz *= mix(1., .16 + .55 * pow(abs(h * 2. - 1.), 2.), iC.z) / sqrt(iC.w); l.y *= iC.w; l.xz = mat2(c, s, -s, c) * l.xz; n.xz = mat2(c, s, -s, c) * n.xz;
  vec3 p = rot(iQ, l * iP.w) + iP.xyz; vW = p; vN = rot(iQ, normalize(n)); vL = probe(p, normalize(vN)); vUv = uUv.xy + uv * uUv.zw; vC = col; vF = iF; vK = ks.x; vId = fract(float(gl_InstanceID) * .37 + float(gl_VertexID > 0) * .0 + iP.z * .31); vG = iC.x * 1.3 - vG;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`;
const frag = HEAD + /* glsl */`uniform sampler2DArray uTex; uniform vec4 uCats[5]; in vec3 vW, vN, vL; in vec2 vUv; in vec4 vC, vF; flat in float vK, vId, vM; in float vG;
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
const vec3 TUBE = vec3(.62, 1., .84);
// what is over there, seen from the counter
vec3 around(vec3 w, vec3 r, float lod, float soft){ float on = max(uSign[6], 0.), st = lit(w.z); vec3 c;
  if (r.x > .02) { vec3 p = w + r * ((7.5 - w.x) / r.x); vec2 q = vec2((p.z + 62.05) / 6.1, (p.y - .14) / 3.33); vec2 e = smoothstep(vec2(-.10), vec2(.04), q) * smoothstep(vec2(1.10), vec2(.96), q); c = textureLod(uTex, vec3(q, 17.), lod).rgb * e.x * e.y * 1.5 * on + vec3(.02, .035, .03) * on;
    p = w + r * ((6.49 - w.x) / r.x); q = vec2((p.z + 59.78) / 1.56, (p.y - 1.92) / 1.01); e = smoothstep(vec2(-.03), vec2(.03), q) * smoothstep(vec2(1.03), vec2(.97), q); c = mix(c, textureLod(uTex, vec3(q.x * .625, .3945 + q.y * .41, 11.), max(0., lod - 1.)).rgb * 3.4 * on, e.x * e.y); }
  else { float y = r.y / max(.12, -r.x), z = w.z * .09 + r.z / max(.2, -r.x); vec3 a = mix(vec3(1., .10, .05), vec3(.08, .9, .35), smoothstep(.45, .55, noise(vec2(z * 2.1, 3.)))); a = mix(a, vec3(1., .45, .12), smoothstep(.55, .62, noise(vec2(z * 2.7 + 5., 9.)))); a = mix(a, vec3(1., .10, .5), smoothstep(.62, .68, noise(vec2(z * 1.7 + 11., 1.))));
    float s = smoothstep(.42, .75, noise(vec2(z * 5.3, y * 2.2 + 4.))); c = a * s * 1.9 * smoothstep(-.05, .22, y) * smoothstep(2.6, 1.1, y) + a * .22 * smoothstep(.0, -.35, y) * noise(vec2(z * 6., y * 1.3)) + vec3(.030, .024, .034); c *= st; }
  // the tube along the lintel, and the pale canopy that it lights
  vec2 d = vec2(5.88, 3.06) - w.xy, f = r.xy / max(1e-3, length(r.xy)); float t = dot(d, f), m = abs(d.x * f.y - d.y * f.x) / max(.2, t), z = w.z + r.z / max(1e-3, length(r.xy)) * t; if (t > 0.) c += TUBE * on * smoothstep(1.2, .0, abs(z + 59.) - 2.95) * (5.5 * .03 / (.03 + soft * soft * 2.) * smoothstep(.02 + soft, .0, m) + .55 * smoothstep(.55, .0, m));
  return mix(c, vec3(.05, .045, .035) * (on + st), smoothstep(-.25, -.8, r.y)); }
// the row of gold things, seen in the steel in front of them: five soft pillars
float row5(vec3 w, vec3 r, float soft){ float a = 0.; for (int i = 0; i < 5; i++) { vec3 o = uCats[i].xyz - w; float t = dot(o.xz, r.xz) / max(1e-4, dot(r.xz, r.xz)), y = r.y * t, d = length(o.xz - r.xz * t); if (t > 0.) a = max(a, uCats[i].w * smoothstep(.17 + soft * y, .10 - soft * y * .3, d) * smoothstep(.62 + soft, .40, y)); } return a; }
void main(){ vec3 tex = vK > .5 ? texture(uTex, vec3(vUv, vK)).rgb : vec3(1.), alb = vC.rgb * tex, n = normalize(vN), V = normalize(uCam - vW); float gild = smoothstep(-.02, .06, vG);
  if (uInk > .5) { o0 = vec4(n * .5 + .5, vId); o1 = vec4(distance(vW, uCam), dot(alb, vec3(.2126, .7152, .0722)), vF.x, vF.y); return; }
  float gold = vM == 1. || vM == 3. ? 1. : gild, steel = vM == 4. ? 1. - gild : 0., glass = vM == 5. ? 1. : 0., ao = clamp(max(alb.r, max(alb.g, alb.b)) * (gold > .5 && gild < .5 ? 1. : 0.) + (gold > .5 && gild < .5 ? 0. : 1.), 0., 1.); alb = mix(alb, vec3(1., .60, .135) * (.35 + .65 * dot(vC.rgb, vec3(.4))), gild);
  float ndv = clamp(dot(n, V), 0., 1.), fr = pow(1. - ndv, 5.), on = max(uSign[6], 0.); vec3 r = reflect(-V, n);
  // light that arrives: the baked street, the tube overhead, the shop behind, red from the digits
  vec3 t = vec3(5.88, 3.06, vW.z) - vW; float D = length(t); vec3 L = vL * 1.2 + TUBE * on * (.55 * clamp(dot(n, t / D) * .85 + .15, 0., 1.) / D + .06) + on * vec3(.30, .24, .16) * clamp(n.x * .6 + .4, 0., 1.) * .5 + on * vec3(.8, .05, .02) * .16 * clamp(dot(n, normalize(vec3(.4, 1.1, clamp(-59. - vW.z, -1., 1.)))), 0., 1.);
  float lod = mix(mix(4.5, 3.2, gold), 5.4, steel); vec3 e = around(vW, r, lod, mix(mix(.03, .016, gold), .10, steel));
  if (steel > .5 && vW.x < 5.545) e = mix(vL * .5 + TUBE * on * .30, e, smoothstep(.85, .97, n.y));      // the rolled edge is a pixel wide: no sparkle
  vec3 F = mix(vec3(.045 + .75 * fr), mix(alb, vec3(1.), fr * .8), max(gold, steel)); float body = mix(mix(1., .34, gold), .22, steel);
  vec3 c = alb * L * body + e * F * mix(1., ao, .85) * mix(mix(.55, 1.15, gold), .62, steel); if (glass > .5) c = alb * L * .85 + e * (.05 + .95 * fr);
  if (vM == 6. && gild < .5) c = alb * L * .30 + (alb + .02) * 2.6 * around(vW, normalize(refract(-V, n, .72)), 3., .03) + e * (.06 + .94 * fr);
  if (vM > 3.5 && n.y > .5) c = mix(c, vec3(1., .52, .12) * on * .34, row5(vW, r, mix(.25, .06, glass)) * mix(.55, .4 + fr, glass));
  c += alb * vC.a * 8. * on; float k = 1. - exp(-distance(vW, uCam) * .0085); o0 = vec4(mix(c, uFog * (.35 + .65 * lit(vW.z)), k * .8), 1.); o1 = vec4(0.); }`;

export default {
  setup(a) { app = a; this.row = Array.from({ length: 5 }, () => new THREE.Vector4()); const P = a.street.pools, own = (n, mesh, cap, tall) => { P[n] = new Pool(a.street.packs[mesh], cap, vert, frag, { uTall: { value: tall }, uCats: { value: this.row } }); a.street.scene.add(P[n].mesh); }; for (const [n, , , , h] of KIND) own('$' + n, n, 12, h); own('$till', 'till', 1, 9); this.start = [1, 3, REAL, 4, 2]; this.swaps = []; this.t0 = -99; this.shown = {}; this.back = {}; this.sold = 0; this.glad = -99; },
  // which thing stands where at time t: replay the shuffle up to that moment
  layout(t) { const o = this.start.map((id, s) => ({ id, z: zOf(s), x: X })); const at = [...this.start.keys()]; for (const [k, [a, b]] of this.swaps.entries()) { const u = (t - this.t0) / .30 - k; if (u <= 0) break; const e = Math.min(1, u), f = e * e * (3 - 2 * e), A = o[at[a]], B = o[at[b]]; A.z = zOf(a) + (zOf(b) - zOf(a)) * f; B.z = zOf(b) + (zOf(a) - zOf(b)) * f; const w = Math.sin(Math.PI * f) * .24; A.x = X - w; B.x = X + w * .4; if (u >= 1) [at[a], at[b]] = [at[b], at[a]]; } return o; },
  settle() { const o = this.layout(1e9); this.start = o.sort((a, b) => a.z - b.z).map(p => p.id); this.swaps = []; },
  act(n, b) { if (n === 'shuffle') { this.drop(); this.settle(); this.back = {}; for (const id in this.shown) this.back[id] = app.t; const some = Object.keys(this.shown).length; this.shown = {}; this.t0 = app.t + (some ? .5 : 0); let p = -1; this.swaps = Array.from({ length: 8 }, () => { let a, b; do { a = Math.floor(Math.random() * 5); b = Math.floor(Math.random() * 5); } while (a === b || a * 5 + b === p || b * 5 + a === p); p = a * 5 + b; return [a, b]; }); if (app.still) { this.settle(); this.t0 = -99; } app.play('cat', { pos: [X, 1.2, -59] }); app.say('shifters', ''); app.time.redrawn++; } else this.buy(() => this.layout(app.t).sort((a, b) => a.z - b.z)[0].id, b); },
  // Asked for while they are still changing places, it is yours as soon as they stop: that cat, or whichever is on the left by then.
  buy(which, b) { if (app.t - this.t0 < 2.5) { this.drop(); this.wait = [which, b]; b?.classList.add('sure'); return; } const id = which(); app.tick('shifters'); app.play('coins', { pos: [X, 1.1, -59] }); if (id === REAL) { this.glad = app.t; app.play('cat', { pos: [X, 1.2, -59], delay: .35 }); app.say('shifters', this.sold++ ? 'Real again. You are reading ahead.' : 'Real, and yours for eighty-eight dollars. You read ahead.'); app.note('cat', { real: true }); } else { if (this.shown[id]) { app.say('shifters', 'You have already bought that.'); return; } this.shown[id] = app.t; app.play('pushsoft', { pos: [X, 1.1, -59], gain: .6 }); app.say('shifters', FAKE[KIND[id][0]]); app.note('cat', { real: false, was: KIND[id][0] }); } },
  drop() { this.wait?.[1]?.classList.remove('sure'); this.wait = null; },
  tick() { if (this.wait && app.t - this.t0 >= 2.5) { const [f, b] = this.wait; this.drop(); this.buy(f, b); } },
  forget() { this.drop(); this.left = false; this.settle(); this.shown = {}; this.back = {}; this.sold = 0; this.t0 = this.glad = -99; },
  hit(ray) { let b = null, e = .30; for (const p of this.layout(app.t)) { const x = p.x - ray.origin.x, y = Y + .28 - ray.origin.y, z = p.z - ray.origin.z, D = ray.direction, l = x * D.x + y * D.y + z * D.z, d = Math.hypot(x - D.x * l, y - D.y * l, z - D.z * l); if (d < e) { e = d; b = p; } } return b; },
  aim(ray) { this.hot = ray && this.hit(ray)?.id; document.getElementById('view').style.cursor = this.hot != null ? 'pointer' : ''; }, tap(ray) { const h = this.hit(ray); if (h) this.buy(() => h.id); },
  consider(n) { this.left = n === 'buy'; }, leave() { document.getElementById('view').style.cursor = ''; this.hot = null; this.left = false; this.drop(); },
  // as: which mesh. gold, twist, squeeze, stretch: what is being done to it
  one(as, p, y, yaw, gold, twist, squeeze, stretch, red = 0, wave = 0) { const [m, w, k, h] = KIND[as]; app.street.pools['$' + m].put(p.x, Y + y + h * k * stretch, p.z, k, 0, Math.sin((yaw + w) / 2), 0, Math.cos((yaw + w) / 2), gold, twist, squeeze, stretch, red, 0, 0, wave); },
  // Wrung out like a cloth: down, up into a twist of gold, for a moment the wrong thing, then what it was all along, and the gold runs off it.
  turn(p, u, y, yaw, wave) {
    if (u <= 0) return this.one(0, p, y, yaw, 0, 0, 0, 1, 0, wave); if (u >= 1) return this.one(p.id, p, 0, YAW, 0, 0, 0, 1);
    const wrong = 1 + (p.id + 1) % 4, a = ease(u / .13), b = ease((u - .13) / .25), c = ease((u - .40) / .10) - ease((u - .50) / .08), d = over((u - .56) / .26);
    if (u < .38) return this.one(0, p, .10 * b, yaw, 0, b * 9, b, 1 - .22 * a * (1 - b) + .22 * b, 0, wave * (1 - a) - .5 * a);
    if (u < .56) return this.one(wrong, p, .10, yaw + 9 + (u - .38) * 14, 1, 9 * (1 - c), 1 - c * .85, 1.12);
    return this.one(p.id, p, .10 * (1 - ease((u - .60) / .2)), YAW + (1 - d) * 5, 1 - ease((u - .72) / .28), 9 * (1 - d), clamp(1 - d), 1 + .10 * Math.sin(Math.min(1, (u - .56) / .4) * Math.PI) * (1 - u));
  },
  pose(t, paper, o) {
    app.street.pools.$till.put(...TILL.slice(0, 3), 1, 0, Math.sin(TILL[3] / 2), 0, Math.cos(TILL[3] / 2), 0, 0, 0, 1);
    if ((o.past && o.k !== undefined) || Math.abs((paper ? app.walk.bound : app.walk.k) - 6) > .95) return;      // from the shops either side you are looking the other way
    for (const p of this.layout(t)) {
      const sh = this.shown[p.id], bk = this.back[p.id], u = sh !== undefined ? app.still ? 1 : clamp((t - sh) / T) : bk !== undefined && !app.still ? 1 - clamp((t - bk) / .5) : 0, i = p.id, hot = !paper && this.hot === i, g = i === REAL ? t - this.glad : 9, joy = !app.still && g < 1.6 ? 1 - g / 1.6 : 0;
      app.cast.shadow.put(p.x, Y + .003, p.z, .60); if (!paper) this.row[i].set(p.x, Y, p.z, 1 - u);
      if (paper) { const wave = i === REAL && !app.still ? Math.sin(t * 3) * .3 : 0; this.one(i, p, 0, YAW, 0, 0, 0, 1, t - this.t0 < 6.4 ? 1 : 0, wave); continue; }
      // every arm keeps its own time
      const beat = 2.1 + (i * 7 % 5) * .23, wave = app.still ? -.25 + (i * 3 % 5) * .13 : -.10 + .38 * Math.sin(t * (beat + joy * 9) + i * 2.4); this.turn(p, u, (hot && !u ? .03 : 0) + joy * Math.abs(Math.sin(g * 9)) * .09, YAW + (hot ? -.12 : 0) + joy * Math.sin(g * 9) * .25, wave);
    }
  },
  notes(s, at, t) { const L = this.layout(t + 4), c = L.find(p => p.id === REAL), q = at(c.x, Y + .28, c.z), w = this.left ? L.slice().sort((a, b) => a.z - b.z)[0] : this.hot != null ? L.find(p => p.id === this.hot) : null; if (q) { s.write('cat', q[0] - 12, q[1] - 42, 30); } if (w) { const p = at(w.x, Y + .25, w.z); if (p) s.ringAt(p[0], p[1], 27, 32); } },
};
