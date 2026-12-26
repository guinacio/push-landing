// Condensation you can write in. A canvas holds what has been wiped; the shader does the rest.
// Used twice: on the cafe door, and on the dry cleaner's window at the end of the night.
import * as THREE from 'three';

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
uniform sampler2D tMask, tA, tB, tC; uniform vec2 uRes, uTexel; uniform float uT, uFog, uInk; uniform vec4 uRect;
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
void main(){ if (uInk > .5) discard; vec2 m = uRect.xy + vUv * uRect.zw; vec2 s = gl_FragCoord.xy / uRes;
  float k = texture(tMask, m).r; vec2 g = vec2(texture(tMask, m + vec2(uTexel.x * 3., 0.)).r - texture(tMask, m - vec2(uTexel.x * 3., 0.)).r, texture(tMask, m + vec2(0., uTexel.y * 3.)).r - texture(tMask, m - vec2(0., uTexel.y * 3.)).r);
  vec2 q = vUv * uRect.zw * vec2(1., 1.15) * 900.; float bead = ns(q * .55) * .6 + ns(q * 1.4) * .4; float clear = smoothstep(.30, .62, k + (bead - .5) * .30);
  vec2 j = (vec2(h1(q), h1(q + 7.)) - .5) * .012 + (vec2(ns(q * .2), ns(q * .2 + 9.)) - .5) * .006;
  vec3 b = texture(tB, s + j * .8 + g * .01).rgb * .45 + texture(tC, s + j * 2.6).rgb * .55; vec3 amb = texture(tC, vec2(s.x, .62)).rgb;
  b = max(vec3(0.), mix(vec3(dot(b, vec3(.3, .55, .15))), b, 1.7)) * vec3(1.06, .80, 1.42); vec3 fog = b * (.52 + .24 * bead) + (amb * .05 + vec3(.007, .008, .012)) * (.80 + .4 * bead);
  // water pushed aside by the finger stands up along the edge of the stroke and bends the street
  float rim = clamp(length(g) * 1.5, 0., 1.); vec3 lens = texture(tA, s - g * .045).rgb; vec3 c = mix(fog, lens * 1.12 + .004, rim * .75);
  float a = uFog * max(1. - clear, rim * .55); o0 = vec4(c * a, a); o1 = vec4(0.); }`;

export class Steam {
  constructor(w, h, uniforms) {
    this.c = document.createElement('canvas'); this.c.width = w; this.c.height = h; this.x = this.c.getContext('2d'); this.w = w; this.h = h;
    this.x.fillStyle = '#000'; this.x.fillRect(0, 0, w, h); this.x.lineCap = this.x.lineJoin = 'round'; this.x.strokeStyle = '#fff';
    this.tex = new THREE.CanvasTexture(this.c); this.tex.colorSpace = THREE.NoColorSpace; this.tex.generateMipmaps = false; this.tex.minFilter = THREE.LinearFilter;
    this.u = uniforms; this.writing = []; this.runs = []; this.wiped = 0;
  }
  material(rect, screen) {
    return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, depthTest: !screen, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: 201, blendDst: 205, blendSrcAlpha: 201, blendDstAlpha: 205,
      uniforms: { ...this.u, tMask: { value: this.tex }, uTexel: { value: new THREE.Vector2(1 / this.w, 1 / this.h) }, uRect: { value: new THREE.Vector4(...rect) }, uScreen: { value: screen ? 1 : 0 }, uFog: this.fog ||= { value: 1 } } });
  }
  // an unseen finger: strokes are drawn over time, `speed` in px per second
  write(list, width, speed = 900, wait = 0) { for (const s of list) this.writing.push({ s, width, speed, wait, d: 0 }), wait = .06; }
  finish() { for (const w of this.writing) { w.wait = 0; this.#seg(w, 1e9); } this.writing.length = 0; this.tex.needsUpdate = true; }
  text(t, x, y, size, font = 'Pen') { const c = this.x; c.font = `${size}px ${font}`; c.fillStyle = '#fff'; c.lineWidth = size * .07; c.strokeText(t, x, y); c.fillText(t, x, y); this.tex.needsUpdate = true; }
  wipe(x0, y0, x1, y1, r) { const c = this.x; c.lineWidth = r * 2; c.globalAlpha = .9; c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1 + .01); c.stroke(); c.globalAlpha = 1; this.wiped += Math.hypot(x1 - x0, y1 - y0) * r * 2 / (this.w * this.h); if (Math.random() < .10) this.run(x1 + (Math.random() - .5) * r, y1 + r * .8); this.tex.needsUpdate = true; }
  run(x, y, l = 60 + Math.random() * 240) { if (this.runs.length < 14) this.runs.push({ x, y, l, v: 14 + Math.random() * 46, w: 2.5 + Math.random() * 3 }); }
  clear() { this.x.fillStyle = '#000'; this.x.fillRect(0, 0, this.w, this.h); this.wiped = 0; this.runs.length = this.writing.length = 0; this.tex.needsUpdate = true; }
  #seg(w, step) {
    const c = this.x, s = w.s; let a = w.d, b = w.d + step, d = 0; c.lineWidth = w.width; c.beginPath(); let open = false;
    // Catmull-Rom through the stroke, sampled finely enough to look like one movement
    const P = w.p ||= (() => { const o = []; for (let i = 0; i < s.length - 1; i++) { const p0 = s[Math.max(0, i - 1)], p1 = s[i], p2 = s[i + 1], p3 = s[Math.min(s.length - 1, i + 2)]; for (let k = 0; k < 10; k++) { const t = k / 10, t2 = t * t, t3 = t2 * t; o.push([0, 1].map(j => .5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3))); } } o.push(s.at(-1)); return o; })();
    for (let i = 0; i < P.length - 1; i++) { const l = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); if (d + l >= a && d <= b) { if (!open) { c.moveTo(...P[i]); open = true; } c.lineTo(...P[i + 1]); } d += l; }
    c.stroke(); w.d = b; w.tip = P.at(-1); return b >= d;
  }
  tick(dt) {
    let dirty = false; const w = this.writing[0];
    if (w) { if (w.wait > 0) w.wait -= dt; else { dirty = true; if (this.#seg(w, w.speed * dt)) { this.writing.shift(); if (Math.random() < .22) this.run(w.tip[0], w.tip[1] + w.width * .3); } } }
    for (const r of this.runs) { const v = r.v * (.4 + Math.abs(Math.sin(r.y * .05 + r.x))) * dt; this.x.lineWidth = r.w; this.x.globalAlpha = .8; this.x.beginPath(); this.x.moveTo(r.x, r.y); r.x += Math.sin(r.y * .04) * .25; r.y += v; r.l -= v; this.x.lineTo(r.x, r.y); this.x.stroke(); this.x.globalAlpha = 1; dirty = true; }
    this.runs = this.runs.filter(r => r.l > 0 && r.y < this.h);
    if (dirty) this.tex.needsUpdate = true;
  }
}
