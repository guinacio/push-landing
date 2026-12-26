// A pane of glass whose every piece is a pure function of how long ago it broke and how far it has been mended.
// Run the age forwards and it falls; pull the thread and each piece flies its own fall backwards, one after another.
//   uAge   seconds since it was struck, 0 while it stands     uMend  0 broken .. 1 whole      uScar  how much the glass remembers
import * as THREE from 'three';
import { U, HEAD, PROBE, LIGHTS } from './shaders.js';
const rand = s => { const x = Math.sin(s * 127.1 + 74.7) * 43758.5453; return x - Math.floor(x); };
const dice = seed => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

// ---------------------------------------------------------------- how it cracks
// points are [z, y, m]: m belongs to the edge that starts there. -1 the frame, 0 a crack, above 0 a crack that will show for ever.
const mid = P => { let a = 0, x = 0, y = 0; P.forEach((p, i) => { const q = P[(i + 1) % P.length], c = p[0] * q[1] - q[0] * p[1]; a += c; x += (p[0] + q[0]) * c; y += (p[1] + q[1]) * c; }); return Math.abs(a) < 1e-7 ? [P[0][0], P[0][1], 0] : [x / a / 3, y / a / 3, Math.abs(a) / 2]; };
const mix = (a, b, t, m = 0) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, m], far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
function cut(P, k, at, s) { const o = []; P.forEach((p, i) => { const q = P[(i + 1) % P.length], a = (p[k] - at) * s, b = (q[k] - at) * s; if (a >= 0) o.push(p); if (a >= 0 !== b >= 0) o.push(mix(p, q, a / (a - b), a >= 0 ? -1 : p[2])); }); return o; }

function shatter(z0, z1, y0, y1, hit, r) {
  const N = 19, RING = [0, .06, .13, .24, .42, .72, 1.15, 1.8, 2.7, 4.2, 7], plates = [], teeth = [], step = 6.2832 / N;
  const rays = Array.from({ length: N }, (_, i) => ({ a: (i + (r() - .5) * .7) * step, bow: (r() - .5) * .10, main: [0, 4, 8, 11, 15].includes(i) ? 1 : 0, p: [] })), forks = rays.map((_, i) => ({ from: r() < .75 ? 4 + Math.floor(r() * 4) : 99, t: .25 + r() * .5, bow: (r() - .5) * .08, p: [] }));
  const spot = (a, d, m) => [hit[0] + Math.cos(a) * d, hit[1] + Math.sin(a) * d, m];
  RING.forEach((d, j) => rays.forEach((q, i) => { q.p.push(spot(q.a + q.bow * d + (r() - .5) * .05, d * (1 + (r() - .5) * .34), 0)); }));
  RING.forEach((d, j) => rays.forEach((q, i) => { const n = rays[(i + 1) % N], b = n.a + (i === N - 1 ? 6.2832 : 0), f = forks[i]; f.p.push(spot(q.a + (b - q.a) * f.t + f.bow * d, d * (1 + (r() - .5) * .3), 0)); }));
  const cell = P => {                               // clip to the frame, leave teeth in it, keep the rest
    for (const c of [[0, z0, 1], [0, z1, -1], [1, y0, 1], [1, y1, -1]]) { P = cut(P, ...c); if (P.length < 3) return; } const g = mid(P); if (g[2] < 2e-5) return; const out = [];
    P.forEach((p, i) => { out.push(p); if (p[2] !== -1) return; const q = P[(i + 1) % P.length], L = far(p, q), n = Math.max(1, Math.round(L / (.16 + r() * .26))), nx = -(q[1] - p[1]) / L, ny = (q[0] - p[0]) / L, s = Math.sign(nx * (g[0] - p[0]) + ny * (g[1] - p[1])) || 1, d = Math.abs(nx * (g[0] - p[0]) + ny * (g[1] - p[1]));
      const most = Math.min(d * .62, Math.abs(ny) < .5 ? .26 : p[1] < hit[1] ? .40 : .15); let a = p; p[2] = 0; for (let k = 1; k <= n; k++) { const b = k === n ? q : mix(p, q, (k + (r() - .5) * .6) / n), h = r() < .3 ? .012 : Math.max(.02, most * r() ** 1.4), t = mix(a, b, .15 + r() * .7); t[0] += nx * s * h; t[1] += ny * s * h; teeth.push([[a[0], a[1], -1], [b[0], b[1], 0], t]); out.push(t); if (k < n) out.push([b[0], b[1], 0]); a = b; } });
    plates.push(out);
  };
  const strip = (A, B, j0, j1, ma, mb, open) => {      // the cells between two radial cracks; further out, not every ring crack gets this far
    for (let j = j0; j < j1;) { const k = Math.min(j1, j + (j >= 4 && r() < .55 ? 2 : 1)), P = []; for (let i = j; i <= k; i++) P.push([B[i][0], B[i][1], i < k ? mb : 0]); if (k === j1 && open) P.push([open[k][0], open[k][1], 0]); for (let i = k; i > j; i--) P.push([A[i][0], A[i][1], ma]); if (j) P.push([A[j][0], A[j][1], 0]); cell(P); j = k; }
  };
  rays.forEach((q, i) => { const n = rays[(i + 1) % N], f = forks[i], J = RING.length - 1; if (f.from > J) strip(q.p, n.p, 0, J, q.main, n.main); else { strip(q.p, n.p, 0, f.from, q.main, n.main, f.p); strip(q.p, f.p, f.from, J, q.main, 0); strip(f.p, n.p, f.from, J, 0, n.main); } });
  return { plates, teeth };
}
// a plate breaks once more when it meets the pavement: pieces of it, with m = -2 on the edges that are not there yet
function crumble(P, r) {
  const g = mid(P); if (g[2] < .02) return [P]; const Q = [], o = [], c = [g[0] + (r() - .5) * .08, g[1] + (r() - .5) * .08];
  P.forEach((p, i) => { const q = P[(i + 1) % P.length], n = Math.max(1, Math.round(far(p, q) / (.18 + r() * .2))); for (let k = 0; k < n; k++) Q.push(mix(p, q, k / n, p[2])); }); const f = Q.map(() => .3 + r() * .4);
  for (let i = 0; i < Q.length;) { const n = Math.min(Q.length - i, r() < .4 ? 2 : 1), at = k => Q[(i + k) % Q.length], ft = k => f[(i + k) % Q.length], rim = Array.from({ length: n + 1 }, (_, k) => [at(k)[0], at(k)[1], k < n ? at(k)[2] : -2]);
    if (far(c, at(0)) > .22) { const a = mix(c, at(0), ft(0), -2), b = mix(c, at(n), ft(n), -2); o.push([...rim, b, a], [[c[0], c[1], -2], a, b]); } else o.push([...rim, [c[0], c[1], -2]]); i += n; }
  return o;
}

// ---------------------------------------------------------------- how it flies
const VERT = HEAD + PROBE + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; uniform float uAge, uMend, uScar, uSide, uX; uniform vec2 uHit;
in vec3 position, n; in vec4 c, k, s, e;      // position: z, y, front or back. n: which way a broken edge faces, and the size of the piece. c: middle of the plate, how far it hangs below that, its size
out vec3 vW, vN, vL; out float vE; flat out vec4 vF;   // k: middle of the piece, a random number, 0 plate 1 tooth 2 crumb. s: random. e: distance to the crack, not there yet, for ever, its turn to go home
mat3 turn(vec3 a, float r){ float k = cos(r), n = sin(r), m = 1. - k; return mat3(m*a.x*a.x+k, m*a.x*a.y+a.z*n, m*a.x*a.z-a.y*n, m*a.x*a.y-a.z*n, m*a.y*a.y+k, m*a.y*a.z+a.x*n, m*a.x*a.z+a.y*n, m*a.y*a.z-a.x*n, m*a.z*a.z+k); }
float drop(float v, float h){ return (v + sqrt(v * v + 19.62 * max(h, 0.))) / 9.81; }
void main(){ vec2 d = c.xy - uHit; float r = length(d), size = c.w, near = exp(-r * 1.1), crack = step(r * .010 + 1e-5, uAge) * (1. - smoothstep(.97, 1., uMend)) * (uMend > 0. ? .45 : 1.); bool crumb = k.w > 1.5, wall = dot(n.xy, n.xy) > 0.;
  float a = max(0., uAge - r * .012 - (crumb ? .02 : .02 + s.w * .06 + size * .30 * s.z));
  vec3 v = crumb ? vec3(uSide * (.25 + .7 * s.z + 3.6 * near * s.x), (s.y - .2) * 2.8 * near + .2, d.x * near * 2.2 + (s.w - .5) * 1.5) : vec3(uSide * (.22 + .5 * s.x + 2.4 * near * (.3 + s.x)), (.1 + 1.6 * s.y) * near, d.x * (.12 + .8 * near) + (s.z - .5) * .45) / (1. + size);
  vec3 C = vec3(uX, c.y, c.x); float fl = .152, t1 = drop(v.y, C.y - c.z - fl); if (abs(C.x + v.x * t1) < 3.44) { fl = .012; t1 = drop(v.y, C.y - c.z - fl); }      // the kerb
  float u = clamp((uMend - e.w * .82) / .18, 0., 1.);
  a = k.w == 1. ? 0. : min(a, u < .2 ? t1 + .75 * (1. - u * 5.) : t1 * (1. - u) * 1.25);      // going home: a quick stir on the ground, then the whole flight back
  float q = min(a, t1), b = a - t1; mat3 R = turn(normalize(mix(s.xyz - .5, vec3(.12, .2, s.x - .5), clamp(size * 3., 0., .9)) + 1e-3), (3. + 10. * s.w) / (1. + size * 9.) * q);
  vec3 l = R * vec3(-uSide * .011 * position.z * (e.y > .5 && b <= 0. ? 0. : 1.), position.y - k.y, position.x - k.x), m = R * (wall ? vec3(0., n.y, n.x) : vec3(uSide, 0., 0.)), p = C + v * q + R * vec3(0., k.y - c.y, k.x - c.x); p.y -= 4.905 * q * q;
  if (b > 0.) {                                                   // it has landed and come apart: every piece goes on by itself, then lies down
    vec3 w = vec3(v.x * .8 + uSide * (k.z - .3) * 1.1, v.y - 9.81 * t1, v.z * .8 + (fract(k.z * 7.3) - .5) * 1.5); float t2 = drop(w.y, p.y - fl), q2 = min(b, t2), z = 1. - clamp((b - t2) / .4, 0., 1.), hop = clamp((b - t2) / .17, 0., 1.), f = smoothstep(-.02, .11, b - t2), y = k.z * 6.283, tilt = .03 + .26 * pow(fract(k.z * 5.7), 2.);
    p.xz += w.xz * (q2 + .16 * (1. - z * z * z)); p.y = max(p.y + w.y * q2 - 4.905 * q2 * q2, fl); p.y += .16 * fract(k.z * 3.1) * hop * (1. - hop) + f * (.003 + .010 * s.w + tilt * n.z * .7); if (fl > .1) p.x = -uSide * max(abs(p.x), 3.46);
    vec3 X = vec3(cos(y), 0., sin(y)), Y = vec3(-X.z, 0., X.x), up = vec3(0., 1., 0.); up = normalize(up + X * tilt); X = normalize(X - up * dot(X, up)); vec2 g = position.xy - k.xy; vec3 L = X * g.x + Y * g.y - up * .011 * position.z; float len = length(L); l = mix(l, L, f); l *= mix(1., len / max(length(l), 1e-4), step(1e-4, len)); m = normalize(mix(m, wall ? X * n.x + Y * n.y : up, f) + 1e-4); }
  vW = p + l; vN = m; vL = probe(vW, normalize(m + vec3(uSide * .3, .2, 0.))); vE = e.y > .5 && b <= 0. ? 1. : e.x; bool away = a > 0. || (k.w == 1. && crack > .1);
  vF = vec4(wall ? 1. : 0., e.y > .5 ? (b > 0. ? 1. : 0.) : max(crack, uScar * e.z * .8), away ? 1. : 0., fract(s.w * 7.7 + (b > 0. ? k.z * 3.3 : 0.)));
  gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); if ((crumb && a <= 0.) || (wall && !away)) gl_Position = vec4(2., 2., 2., 1.); if (uInk > .5 && (!away || (crumb && s.w > .25))) gl_Position = vec4(2., 2., 2., 1.); }`;
const FRAG = HEAD + LIGHTS + /* glsl */`layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1; uniform mat4 viewMatrix; uniform float uRedder, uScar, uBend; uniform vec2 uHit; uniform sampler2D uBack; uniform vec2 uRes; in vec3 vW, vN, vL; in float vE; flat in vec4 vF;
// what a facet facing this way would show you of the street: every light near enough, as big as it looks from here
vec3 street(vec3 p, vec3 r){ vec3 s = vec3(0.); float q; for (int i = 0; i < 10; i++) { if (uLa[i].w <= 0.) continue; vec3 d = toLight(i, p, q); s += uLc[i].rgb * pow(max(dot(d, r) / sqrt(q), 0.), clamp(q * 2., 14., 260.)); } return min(s, 9.); }
void main(){ vec3 n = normalize(vN), V = normalize(uCam - vW); float dist = distance(vW, uCam); if (dot(n, V) < 0.) n = -n;
  if (uInk > .5) { o0 = vec4(n * .5 + .5, .3 + vF.w * .6); o1 = vec4(dist, .95, uRedder, 0.); return; }
  float g = clamp(1. - dot(n, V), 0., 1.), f = .05 + .95 * g * g * g * g; vec3 r = reflect(-V, n); vec3 L = max(vL, 0.); float at = max(vE, 0.), line = vF.x > .5 ? 0. : vF.y * (1. - smoothstep(.0008, .0014 + fwidth(vE) * 1.1, at)) * mix(.15 + .85 * smoothstep(.35, .75, noise(vW.zy * 5.)), 1., uScar * .6);
  vec3 c = L * (f * 1.6 * smoothstep(.2, .9, noise(r.zy * 5. + r.x * 3.)) + f * .4 + pow(g, 1.5) * .15); float a = .05 + f * .35;
  if (vF.z > .5) {                                                  // a loose piece has a body: it bends what is behind it, it is green at the edge, and now and then it finds a lamp
    vec3 S = street(vW, r); float rim = vF.x > .5 ? 1. : exp(-at / .010), k = uCam.y > 0. ? .92 : 0.; vec2 bend = (viewMatrix * vec4(n, 0.)).xy * .030 + (vec2(vF.w, fract(vF.w * 7.)) - .5) * .012;
    vec3 back = min(texture(uBack, gl_FragCoord.xy / uRes + bend / (1. + dist * .12)).rgb, 9.); vec3 green = vec3(.55, .95, .76);
    c = back * k * uBend * mix(vec3(.90, .96, .93), green * .8, rim * .7) + S * (f + .02 + .22 * step(.86, vF.w)) * 1.5 + L * (.015 + .30 * f) + L * green * rim * (vF.x > .5 ? .10 + .70 * vF.w * vF.w : .08); a = mix(.08 + .2 * rim, k + .02, uBend); }
  c += (vec3(dot(L, vec3(.33))) * vec3(.85, 1., .93) * .6 + L * .5 + .02) * line * (vF.z > .5 ? .16 : .85); a = min(1., a + line * .25); 
  // the tailor's own work: a stitch across the crack every hand's breadth, in the thread you pulled
  if (uScar > 0. && vF.x < .5 && vF.z < .5) { float q = length(vW.zy - uHit), t = abs(fract(q * 9.) - .5) / 9., w = fwidth(q); float s = uScar * vF.y * (1. - smoothstep(.0025, .0035 + w, t)) * (1. - smoothstep(.014, .016 + w, at)) * smoothstep(.10, .2, q); c = mix(c, vec3(.75, .035, .06) * (.12 + dot(L, vec3(.6))), s); a = max(a, s); }
  o0 = vec4(c, a); o1 = vec4(0.); }`;

// Glass bends the picture behind it, so while it is loose the picture so far is set down where it can be read: only the part of the screen it can reach.
const v3 = new THREE.Vector3();
function lay(post, cam, box) {
  const t = post.scene, gl = post.r.getContext(), p = post.r.properties.get(t), W = t.width, H = t.height; let x0 = 1, y0 = 1, x1 = -1, y1 = -1; if (!p.__webglMultisampledFramebuffer) return;
  for (let i = 0; i < 8; i++) { v3.set(box[i & 1], box[2 + (i >> 1 & 1)], box[4 + (i >> 2)]).applyMatrix4(cam.matrixWorldInverse); if (v3.z > -.2) { x0 = y0 = -1; x1 = y1 = 1; break; } v3.applyMatrix4(cam.projectionMatrix); x0 = Math.min(x0, v3.x); x1 = Math.max(x1, v3.x); y0 = Math.min(y0, v3.y); y1 = Math.max(y1, v3.y); }
  const f = (v, n, up) => Math.min(n, Math.max(0, Math[up ? 'ceil' : 'floor']((v * .5 + .5) * n))), a = f(x0, W), b = f(y0, H), c = f(x1, W, 1), d = f(y1, H, 1); if (c <= a || d <= b) return;
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, p.__webglMultisampledFramebuffer); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, p.__webglFramebuffer); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.NONE]); gl.blitFramebuffer(a, b, c, d, a, b, c, d, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]); gl.bindFramebuffer(gl.FRAMEBUFFER, p.__webglMultisampledFramebuffer);
}

export class Pane {
  // on the plane x = X, from z0 to z1 and y0 to y1; hit is where it was struck; side is which way the street is
  constructor({ X, z0, z1, y0, y1, hit, side, post, seed = 7 }) {
    const r = dice(seed), { plates, teeth } = shatter(z0, z1, y0, y1, hit, r), at = { position: [], n: [], c: [], k: [], s: [], e: [] }, idx = [];
    const piece = (P, c, s, kind, turn) => { const g = mid(P), size = Math.sqrt(g[2]), kr = r(); P.forEach((a, i) => { const b = P[(i + 1) % P.length], L = far(a, b); if (L < 1e-5) return; let nz = (b[1] - a[1]) / L, ny = -(b[0] - a[0]) / L, d = nz * (a[0] - g[0]) + ny * (a[1] - g[1]); if (d < 0) { nz = -nz; ny = -ny; d = -d; }
      const put = (p, x, w, dist) => { idx.push(at.position.length / 3); at.position.push(p[0], p[1], x); at.n.push(w ? nz : 0, w ? ny : 0, size); at.c.push(...c); at.k.push(g[0], g[1], kr, kind); at.s.push(...s); at.e.push(dist, a[2] === -2 ? 1 : 0, a[2] === -1 ? -1 : Math.max(0, a[2]), turn); };
      if (kind === 2) { put(a, 0, 0, 0); if (i === 3) { const j = idx.length; idx.push(idx[j - 4], idx[j - 2]); } return; } put(g, 0, 0, d); put(a, 0, 0, 0); put(b, 0, 0, 0);
      if (size > .03 && a[2] !== -2) { put(a, 0, 1, 0); put(b, 0, 1, 0); put(b, 1, 1, 0); const j = idx.at(-1); idx.push(j - 2, j); put(a, 1, 1, 0); } }); };
    // the order they go home in: a few long splinters that everybody sees, then more or less from the frame inwards, and last a good handful out of the middle
    const all = plates.map(P => { const g = mid(P), R = far(g, hit), long = P.reduce((a, p, i) => a + far(p, P[(i + 1) % P.length]), 0) / Math.sqrt(g[2]); return { P, g, long: g[2] > .012 && g[2] < .07 && g[1] < hit[1] + .5 ? long : 0, key: Math.abs(R - .30) < .16 && g[2] > .006 ? 3 + r() : r() + .5 / (1 + R) + Math.sqrt(g[2]) * .3, w: .02 + Math.sqrt(g[2]) }; });
    [...all].sort((a, b) => b.long - a.long).slice(0, 6).forEach((p, i) => { p.key = i - 9; p.w = .06; }); all.sort((a, b) => a.key - b.key); const sum = all.reduce((a, p) => a + p.w, 0); let run = 0;
    all.forEach((p, i) => { const s = [r(), r(), r(), r()], low = p.g[1] - Math.min(...p.P.map(q => q[1])); for (const Q of crumble(p.P, r)) piece(Q, [p.g[0], p.g[1], low * .85, Math.sqrt(p.g[2])], s, 0, i === all.length - 1 ? 1 : run / sum); run += p.w; });
    for (const P of teeth) { const g = mid(P); piece(P, [g[0], g[1], 0, .05], [r(), r(), r(), r()], 1, 0); }
    // and what no crack accounts for: crumbs, most of them from where it was struck
    for (let i = 0; i < 760; i++) { let x; if (i % 5 < 3) { const a = r() * 6.2832, d = .03 + .65 * r() ** 1.5; x = [hit[0] + Math.cos(a) * d, hit[1] + Math.sin(a) * d]; } else { const P = plates[Math.floor(r() * plates.length)], j = Math.floor(r() * P.length); x = mix(P[j], P[(j + 1) % P.length], r()); }
      const h = .004 + .013 * r() ** 2, a = r() * 6; piece([0, 1, 2, 3].map(q => { const b = a + q * 1.57 + r() * .9, l = h * (.6 + r()); return [x[0] + Math.cos(b) * l, x[1] + Math.sin(b) * l, 0]; }), [x[0], x[1], 0, .01], [r(), r(), r(), r()], 2, r() * .97); }
    const g = new THREE.BufferGeometry(); for (const [n, k] of [['position', 3], ['n', 3], ['c', 4], ['k', 4], ['s', 4], ['e', 4]]) g.setAttribute(n, new THREE.BufferAttribute(new Float32Array(at[n]), k)); g.setIndex(idx); this.pieces = all.length;
    this.u = { uAge: { value: 0 }, uMend: { value: 0 }, uScar: { value: 0 }, uSide: { value: side }, uX: { value: X }, uHit: { value: new THREE.Vector2(...hit) }, uRedder: { value: 0 }, uBend: { value: 1 }, uBack: { value: post.scene.texture }, uRes: post.u.uRes }; const box = [X, X + side * 4, y0 - .3, y1 + .4, z0 - 1, z1 + 1];
    this.mesh = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...U, ...this.u }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: 201, blendDst: 205 })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 4; this.mesh.userData.glass = true;
    this.mesh.onBeforeRender = (r, scene, cam) => { if (this.u.uAge.value > 0 && this.u.uBend.value > 0 && r.getRenderTarget() === post.scene) lay(post, cam, box); };
  }
  set(age, mend = 0, red = 0, scar = this.u.uScar.value) { const u = this.u; u.uAge.value = age; u.uMend.value = mend; u.uRedder.value = red; u.uScar.value = scar; u.uBend.value = Math.max(Math.min(1, mend * 50), Math.min(1, Math.max(0, (3.2 - age) * 1.2)));      // once it all lies still it only has to glint, and the picture need not be set down
    this.mesh.visible = Math.abs(U.uCam.value.z - u.uHit.value.x) < 32; }
}

// what is left standing of a bottle: h = how high it broke. Same outline as bottle_mesh in tools/blender/street.py.
export function stump(h, seed) {
  const r = dice(seed), N = 9, W = [[0, .036], [.02, .038], [.15, .038], [.20, .022], [.27, .014], [.30, .014]], wide = y => { let i = 1; while (i < W.length - 1 && W[i][0] < y) i++; const [a, p] = W[i - 1], [b, q] = W[i]; return p + (q - p) * Math.min(1, Math.max(0, (y - a) / (b - a))); }, open = y => (wide(y) + wide(Math.min(y, .16))) / 2;
  const top = Array.from({ length: N }, () => h + (r() - .5) * .016 + (r() < .25 ? .02 : 0)), pos = [], nor = [], col = [], idx = [], ring = (i, y, k) => { const a = i / N * 6.2832, w = open(y) * k; return [Math.cos(a) * w, y - .15, Math.sin(a) * w]; };
  const quad = (P, n, c) => { const j = pos.length / 3; for (const p of P) { pos.push(...p); const s = Math.abs(n[0]) + Math.abs(n[1]) + Math.abs(n[2]); nor.push(n[0] / s, n[1] / s); col.push(...c, 0); } idx.push(j, j + 1, j + 2, j, j + 2, j + 3); };
  for (let i = 0; i < N; i++) { const j = (i + 1) % N, a = (i + .5) / N * 6.2832, n = [Math.cos(a), .15, Math.sin(a)], lv = [[0, 0], [.05, .05], [.115, .115], [Math.min(.15, top[i]), Math.min(.15, top[j])], [top[i], top[j]]]; for (let q = 0; q < 4; q++) { const [a0, a1] = lv[q], [b0, b1] = lv[q + 1], P = [ring(i, a0, 1), ring(i, b0, 1), ring(j, b1, 1), ring(j, a1, 1)], c = q === 1 ? [.70, .66, .50] : [.05, .32, .14]; quad(P, n, c); if (q > 1) quad([ring(i, a0, .93), ring(j, a1, .93), ring(j, b1, .93), ring(i, b0, .93)], [-n[0], .3, -n[2]], [.03, .18, .08]); } quad([ring(i, top[i], 1), ring(i, top[i], .86), ring(j, top[j], .86), ring(j, top[j], 1)], [0, 1, 0], [.30, 1, .60]); }
  const n = pos.length / 3, f = (a, k) => new THREE.BufferAttribute(new Float32Array(a), k), zero = f(new Array(n * 2).fill(0), 2); return { attributes: { position: f(pos, 3), nor: f(nor, 2), uv: zero, uv1: zero, col: f(col, 4), ks: zero }, index: new THREE.BufferAttribute(new Uint32Array(idx), 1), uvBox: new THREE.Vector4(0, 0, 1, 1), n };
}

// one small thing breaking: pieces of a bottle, posed on the CPU into a pool
export function burst(pool, x, y, z, seed, age, tint, red = 0, n = 8) {
  for (let i = 0; i < n; i++) { const r = k => rand(seed * 13.7 + i * 3.3 + k), a = r(1) * 6.283, v = .5 + r(2) * 1.9, vy = .4 + r(3) * 2.6, h = y - (Math.abs(x) > 3.4 ? .15 : .01) + r(4) * .22, hit = (vy + Math.sqrt(vy * vy + 19.62 * h)) / 9.81, q = Math.min(age, hit), e = Math.max(0, age - hit), k = q + .22 * (1 - Math.exp(-5 * e));
    let px = x + Math.cos(a) * v * k; const pz = z + Math.sin(a) * v * k, py = Math.max(y + r(4) * .22 + vy * q - 4.905 * q * q, y - h + .008); const w = (3 + r(5) * 8) * q, f = Math.min(1, e * 9), sx = (r(6) - .5) * 2 * (1 - f), sz = (r(7) - .5) * 2 * (1 - f), L = Math.hypot(sx, 1, sz), sn = Math.sin(w / 2) / L; if (Math.abs(px) > 6.1) px = Math.sign(px) * 6.1;
    const g = .5 + 2.6 * r(9) ** 4; pool.put(px, py, pz, .16 + .75 * r(8) ** 2, sx * sn, sn, sz * sn, Math.cos(w / 2), tint[0] * g, tint[1] * g, tint[2] * g, 1, red); }
}
