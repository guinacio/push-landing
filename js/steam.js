// Condensation you can write in. A canvas holds what has been wiped; the shader does the rest.
// Used twice: on the cafe door, and on the dry cleaner's window at the end of the night.
// Red in the canvas is what a finger has wiped, green on its own is where a drop has run. The drops themselves are not in it: they are a list, so they can move without a new picture.
import * as THREE from 'three';
const STILL = matchMedia('(prefers-reduced-motion: reduce)').matches, DROPS = 10, any = (a, b) => a + (b - a) * Math.random();

// single-stroke letters, the way a finger makes them: [x, y] in a unit box, y down
const G = {
  P: [[[.12, 1], [.10, .02]], [[.10, .06], [.50, .00], [.78, .16], [.74, .42], [.44, .54], [.12, .52]]],
  U: [[[.10, .02], [.10, .64], [.26, .96], [.56, .97], [.78, .72], [.80, .00]]],
  S: [[[.78, .12], [.52, .00], [.20, .08], [.13, .30], [.34, .46], [.66, .55], [.80, .76], [.62, .97], [.28, 1.0], [.08, .84]]],
  H: [[[.12, .00], [.10, 1]], [[.80, .02], [.78, .99]], [[.10, .52], [.80, .47]]],
  推: [[[.02, .27], [.40, .22]], [[.22, .02], [.23, .84], [.18, .96], [.06, .88]], [[.02, .62], [.40, .44]],
    [[.60, .02], [.55, .18], [.42, .40]], [[.52, .24], [.52, .99]], [[.72, .03], [.79, .15]], [[.52, .26], [.95, .22]], [[.53, .47], [.92, .44]], [[.53, .69], [.92, .66]], [[.74, .24], [.74, .91]], [[.52, .94], [.99, .90]]],
};
export function strokes(text, x, y, h, adv = .92) { const out = []; let cx = x; for (const ch of text) { const g = G[ch]; if (g) for (const s of g) out.push(s.map(([a, b]) => [cx + a * h * .86, y + b * h])); cx += h * adv; } return out; }

const VERT = /* glsl */`precision highp float; uniform mat4 projectionMatrix, viewMatrix, modelMatrix; uniform float uScreen; in vec3 position; in vec2 uv; out vec2 vUv;
void main(){ vUv = uv; gl_Position = uScreen > .5 ? vec4(position.xy, 0., 1.) : projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.); }`;
const FRAG = /* glsl */`precision highp float; in vec2 vUv; layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
uniform sampler2D tMask, tA, tB, tC; uniform vec2 uRes, uTexel; uniform float uT, uFog, uInk; uniform vec4 uRect; uniform vec3 uDrop[10];
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
void main(){ if (uInk > .5) discard; vec2 m = uRect.xy + vUv * uRect.zw; vec2 s = gl_FragCoord.xy / uRes;
  vec2 km = texture(tMask, m).rg; float k = km.r, run = smoothstep(.12, .75, km.g - km.r); vec2 g = vec2(texture(tMask, m + vec2(uTexel.x * 3., 0.)).r - texture(tMask, m - vec2(uTexel.x * 3., 0.)).r, texture(tMask, m + vec2(0., uTexel.y * 3.)).r - texture(tMask, m - vec2(0., uTexel.y * 3.)).r);
  vec2 q = vUv * uRect.zw * vec2(1., 1.15) * 900.; float bead = ns(q * .55) * .6 + ns(q * 1.4) * .4; float clear = smoothstep(.30, .62, k + (bead - .5) * .30);
  vec2 j = (vec2(h1(q), h1(q + 7.)) - .5) * .012 + (vec2(ns(q * .2), ns(q * .2 + 9.)) - .5) * .006;
  vec3 b = texture(tB, s + j * .8 + g * .01).rgb * .45 + texture(tC, s + j * 2.6).rgb * .55; vec3 amb = texture(tC, vec2(s.x, .62)).rgb;
  b = max(vec3(0.), mix(vec3(dot(b, vec3(.3, .55, .15))), b, 1.7)) * vec3(1.06, .80, 1.42); vec3 fog = b * (.52 + .24 * bead) + (amb * .05 + vec3(.007, .008, .012)) * (.80 + .4 * bead);
  // water pushed aside by the finger stands up along the edge of the stroke and bends the street
  float rim = clamp(length(g) * 1.5, 0., 1.); vec3 lens = texture(tA, s - g * .045).rgb; vec3 c = mix(fog, lens * 1.12 + .004, rim * .75);
  vec2 slope = vec2(dFdx(run), dFdy(run)); c = mix(c, texture(tA, s - slope * .02).rgb * 1.1 + amb * .05 * clamp(slope.x - slope.y, 0., 1.), run * .8);
  float a = max(max(1. - clear, rim * .55) * (1. - run * .8), min(1., length(slope)) * .5);
  // a drop is a lens: the street stands on its head in it, so the lamps are at the bottom and the top is dark
  vec2 at = vec2(m.x, 1. - m.y) / uTexel; for (int i = 0; i < 10; i++) { if (uDrop[i].z <= 0.) break; vec2 d = at - uDrop[i].xy; if (abs(d.x) > 12.) continue; d.y *= d.y < 0. ? .50 : 1.; d /= uDrop[i].z; float l = length(d); if (l > 1.15) continue;
    float in1 = smoothstep(1.1, .82, l); vec3 b1 = texture(tA, s + vec2(-d.x, d.y) * .05 * (.4 + l)).rgb, b2 = texture(tB, vec2(s.x - d.x * .1, .70)).rgb; vec3 w = b1 * (.55 + .5 * d.y) + b2 * smoothstep(.1, .8, d.y) * smoothstep(1., .75, l) * .55; w *= 1. - .55 * smoothstep(.70, 1., l) * step(d.y, .3); w += (amb + .04) * smoothstep(.34, .0, length(d - vec2(-.32, -.35))) * .9;
    c = mix(c * a, w, in1) ; a = mix(a, 1., in1); c /= max(a, 1e-3); }
  a *= uFog; o0 = vec4(c * a, a); o1 = vec4(0.); }`;

export class Steam {
  constructor(w, h, uniforms) {
    this.c = document.createElement('canvas'); this.c.width = w; this.c.height = h; this.x = this.c.getContext('2d'); this.w = w; this.h = h;
    this.x.fillStyle = '#000'; this.x.fillRect(0, 0, w, h); this.x.lineCap = this.x.lineJoin = 'round'; this.x.strokeStyle = '#fff';
    this.tex = new THREE.CanvasTexture(this.c); this.tex.colorSpace = THREE.NoColorSpace; this.tex.generateMipmaps = false; this.tex.minFilter = THREE.LinearFilter;
    this.u = { ...uniforms, uDrop: { value: Array.from({ length: DROPS }, () => new THREE.Vector3()) } }; this.writing = []; this.runs = []; this.wiped = this.due = 0;
  }
  material(rect, screen) {
    return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, depthTest: !screen, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: 201, blendDst: 205, blendSrcAlpha: 201, blendDstAlpha: 205,
      uniforms: { ...this.u, tMask: { value: this.tex }, uTexel: { value: new THREE.Vector2(1 / this.w, 1 / this.h) }, uRect: { value: new THREE.Vector4(...rect) }, uScreen: { value: screen ? 1 : 0 }, uFog: this.fog ||= { value: 1 } } });
  }
  // an unseen finger: strokes are drawn over time, `speed` in px per second
  write(list, width, speed = 900, wait = 0) { for (const s of list) this.writing.push({ s, width, speed, wait, d: 0 }), wait = .06; if (STILL) this.finish(); }
  finish() { for (const w of this.writing) { w.wait = 0; this.#seg(w, 1e9); } this.writing.length = 0; this.tex.needsUpdate = true; }
  text(t, x, y, size, font = 'Pen') { const c = this.x; c.font = `${size}px ${font}`; c.fillStyle = '#fff'; c.lineWidth = size * .07; c.strokeText(t, x, y); c.fillText(t, x, y); this.tex.needsUpdate = true; }
  wipe(x0, y0, x1, y1, r) { const c = this.x; c.lineWidth = r * 2; c.globalAlpha = .9; c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1 + .01); c.stroke(); c.globalAlpha = 1; this.wiped += Math.hypot(x1 - x0, y1 - y0) * r * 2 / (this.w * this.h); if (Math.random() < .08) { const d = any(-.7, .7) * r; this.run(x1 + d, y1 + Math.sqrt(r * r - d * d) - 2); } this.tex.needsUpdate = true; }
  // a drop gathers at (x, y), which has to be the lower edge of something wet, and lets go when it is heavy enough
  run(x, y) { if (this.runs.length >= DROPS) return; const r = { x, y, y0: y, px: x, py: y, tx: x, r: .8, full: any(4.2, 6.2), wait: any(.4, 1.8), v: 0, left: any(50, 220), top: any(40, 150), next: any(10, 50), xs: [] }; this.runs.push(r); if (STILL) for (let i = 0; i < 240; i++) this.#fall(.04); }
  // n drops from the lower edges of whatever is written, looked up in a small copy of the canvas
  weep(n) {
    const k = 300 / this.w, w = 300, h = Math.round(this.h * k), c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(this.c, 0, 0, w, h); const d = x.getImageData(0, 0, w, h).data, wet = (i, j) => d[(j * w + i) * 4] > 120, at = [];
    for (let i = 3; i < w - 3; i++) for (let j = 2; j < h - 6; j++) if (wet(i, j) && !wet(i, j + 1) && !wet(i, j + 4) && !wet(i - 2, j + 1) && !wet(i + 2, j + 1)) at.push([i / k, j / k]);      // lower than its neighbours
    for (let i = 0; i < 200 && n > 0 && at.length; i++) { const [px, py] = at[Math.floor(Math.random() * at.length)]; if (this.runs.every(r => Math.abs(r.x - px) > 40 || Math.abs(r.y - py) > 90)) { this.run(px, py - 1); n--; } }
  }
  clear() { this.x.fillStyle = '#000'; this.x.fillRect(0, 0, this.w, this.h); this.wiped = 0; for (const u of this.u.uDrop.value) u.z = 0; this.runs.length = this.writing.length = 0; this.tex.needsUpdate = true; }
  #seg(w, step) {
    const c = this.x, s = w.s; let a = w.d, b = w.d + step, d = 0; c.lineWidth = w.width; c.beginPath(); let open = false;
    // Catmull-Rom through the stroke, sampled finely enough to look like one movement
    const P = w.p ||= (() => { const o = []; for (let i = 0; i < s.length - 1; i++) { const p0 = s[Math.max(0, i - 1)], p1 = s[i], p2 = s[i + 1], p3 = s[Math.min(s.length - 1, i + 2)]; for (let k = 0; k < 10; k++) { const t = k / 10, t2 = t * t, t3 = t2 * t; o.push([0, 1].map(j => .5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3))); } } o.push(s.at(-1)); return o; })();
    for (let i = 0; i < P.length - 1; i++) { const l = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); if (d + l >= a && d <= b) { if (!open) { c.moveTo(...P[i]); open = true; } c.lineTo(...P[i + 1]); } d += l; }
    c.stroke(); w.d = b; w.tip = P.at(-1); return b >= d;
  }
  tick(dt) {
    let dirty = false; const w = this.writing[0];
    if (w) { if (w.wait > 0) w.wait -= dt; else { dirty = true; if (this.#seg(w, w.speed * dt)) { this.writing.shift(); if (Math.random() < .18) { const low = w.p.reduce((a, p) => p[1] > a[1] ? p : a); this.run(low[0], low[1] + w.width / 2 - 2); } } } }
    this.due += dt; if (!STILL && this.#fall(dt) && this.due > .05) { this.due = 0; dirty = true; }
    if (dirty) this.tex.needsUpdate = true;
  }
  // Water on glass: hangs, lets go, runs almost straight down with a jog here and there, leaves itself behind on the way, stops for breath.
  #fall(dt) {
    const c = this.x, R = this.runs; let wet = false; if (!R.length && !this.u.uDrop.value[0].z) return false; c.globalCompositeOperation = 'lighter'; c.strokeStyle = c.fillStyle = '#0f0';
    for (const r of R) {
      if (r.wait > 0) { r.wait -= dt; r.v = 0; r.r += (r.full - r.r) * Math.min(1, dt * 2.4); continue; }
      r.v += (r.top - r.v) * (1 - Math.exp(-dt * 2.6)); const d = r.v * dt; r.y += d; r.left -= d; r.next -= d; r.full = r.r = Math.max(0, r.r - d * .0044); if (r.next < 0) { r.tx = r.x + any(-1, 1) * any(1, 6); r.next = any(16, 90); } r.x += (r.tx - r.x) * Math.min(1, d * .3);
      for (const o of R) if (o !== r) {                    // into another one: one drop, heavier and faster. Beside the track of one that has passed: into its track.
        if (Math.abs(o.x - r.x) < (o.r + r.r) * .8 && Math.abs(o.y - r.y) < (o.r + r.r) * 1.6) { const a = o.y > r.y ? o : r, b = a === o ? r : o; a.r = a.full = Math.min(7, Math.cbrt(a.r ** 3 + b.r ** 3)); a.wait = 0; a.left = any(120, 300); a.top = any(150, 260); b.gone = true; continue; }
        const x = o.xs[Math.floor(r.y / 6)]; if (o.y > r.y + 12 && x !== undefined && Math.abs(x - r.x) < 7) { r.tx = x; r.top = 240; r.left = Math.max(r.left, 60); } }
      r.xs[Math.floor(r.y / 6)] = r.x; const e = r.y - r.r * .5; if (e > r.py) { wet = true; c.lineWidth = (.7 + 2.0 * Math.min(1, (r.y - r.y0) / 220) + r.r * .10) * (.85 + .35 * Math.sin(r.y * .13 + r.y0) * Math.sin(r.y * .037)); c.beginPath(); c.moveTo(r.px, r.py); c.lineTo(r.x, e); c.stroke(); r.px = r.x; r.py = e; if (Math.random() < d * .022) { c.beginPath(); c.arc(r.x + any(-1, 1), e - 4, any(1.3, 2.6), 0, 7); c.fill(); } }
      if (r.r < 1.9) { r.gone = true; c.beginPath(); c.arc(r.x, r.y, 2, 0, 7); c.fill(); } else if (r.left < 0) { r.wait = any(.3, 2.6); r.left = any(30, 260); r.top = any(30, 90) + 200 * Math.random() ** 3; }
    }
    c.globalCompositeOperation = 'source-over'; c.strokeStyle = '#fff'; this.runs = R.filter(r => !r.gone && r.y < this.h + 12); this.u.uDrop.value.forEach((u, i) => { const r = this.runs[i]; r ? u.set(r.x, r.y - r.r * .3, r.r * 1.25) : u.set(0, 0, 0); }); return wet;
  }
}
