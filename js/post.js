// Bloom, exposure and grade. Small on purpose.
import * as THREE from 'three';

const VERT = `in vec3 position; out vec2 vUv; void main(){ vUv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }`;
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const cam = new THREE.Camera();

export class Screen {
  constructor(frag, uniforms, o = {}) { this.m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, ...o }); this.q = new THREE.Mesh(tri, this.m); this.q.frustumCulled = false; this.sc = new THREE.Scene(); this.sc.add(this.q); }
  render(r) { r.render(this.sc, cam); }
}

const DOWN = `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D t; uniform vec2 px; uniform float first;
vec3 s(vec2 d){ vec3 c = texture(t, vUv + d * px).rgb; if (first > .5) { c = clamp(c, 0., 24.); if (!(c.r + c.g + c.b >= 0.)) c = vec3(0.); c *= 1. / (1. + max(c.r, max(c.g, c.b)) * .06); } return c; }
void main(){ vec3 a = s(vec2(-1,-1)) + s(vec2(1,-1)) + s(vec2(-1,1)) + s(vec2(1,1)); vec3 b = s(vec2(-2,-2)) + s(vec2(2,-2)) + s(vec2(-2,2)) + s(vec2(2,2)); vec3 c = s(vec2(0,-2)) + s(vec2(0,2)) + s(vec2(-2,0)) + s(vec2(2,0)); o = vec4(a * .125 + b * .03125 + c * .0625 + s(vec2(0)) * .125, 1.); }`;
const UP = `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D t; uniform vec2 px; uniform float k;
void main(){ vec3 c = vec3(0.); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) c += texture(t, vUv + vec2(x, y) * px).rgb * float((2 - abs(x)) * (2 - abs(y))); o = vec4(c / 16. * k, 1.); }`;
const FINAL = `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D t, b; uniform vec2 uRes; uniform float uCon, uSat, uT, uExp, uBloom, uShake, uDark, uSoft; uniform vec4 uWave[4]; uniform vec3 uTint;
vec3 agx(vec3 v){ const mat3 A = mat3(.842479062253094, .0423282422610123, .0423756549057051, .0784335999999992, .878468636469772, .0784336, .0792237451477643, .0791661274605434, .879142973793104);
  v = A * max(v, 1e-6); v = clamp(log2(v), -12.47393, 4.026069); v = (v + 12.47393) / 16.5; vec3 x2 = v * v, x4 = x2 * x2;
  return 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + .4298 * x2 + .1191 * v - .00232; }
vec3 agxOut(vec3 v){ const mat3 B = mat3(1.19687900512017, -.0528968517574562, -.0529716355144438, -.0980208811401368, 1.15190312990417, -.0980434501171241, -.0990297440797205, -.0989611768448433, 1.15107367264116); return B * v; }
float h(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main(){ vec2 u = vUv, asp = vec2(uRes.x / uRes.y, 1.); float ca = .0006;
  for (int i = 0; i < 4; i++) { vec4 w = uWave[i]; if (w.w <= 0.) continue; vec2 d = (u - w.xy) * asp; float l = length(d), r = (l - w.z) / .10; float f = exp(-r * r) * w.w; u -= normalize(d + 1e-5) / asp * f * .055; ca += f * .004; }
  u += (vec2(h(vec2(uT, 1.)), h(vec2(uT, 2.))) - .5) * uShake * .012;
  vec2 c = u - .5; vec2 o2 = c * dot(c, c) * (ca * 6. + uShake * .03) + c * ca; vec3 s = vec3(texture(t, u + o2).r, texture(t, u).g, texture(t, u - o2).b); vec3 g = texture(b, u).rgb;
  s = mix(s, g, uSoft) + g * uBloom; s *= uExp * uTint; s *= 1. - .55 * pow(length(c * vec2(1., 1.1)) * 1.28, 2.6);
  s = agx(s); float l = dot(s, vec3(.2126, .7152, .0722)); s = pow(max(s, 0.), vec3(uCon)); l = pow(max(l, 0.), uCon); s = l + uSat * (s - l); s = agxOut(s);
  s = max(s, 0.) * (1. - uDark); s += (h(gl_FragCoord.xy + fract(uT) * 91.) - .5) * .030 * (1. - uDark); o = vec4(s, 1.); }`;

export class Post {
  constructor(r, q) {
    this.r = r; this.q = q; const H = THREE.HalfFloatType;
    this.scene = new THREE.WebGLRenderTarget(8, 8, { type: H, samples: q.msaa, depthBuffer: true });
    this.mips = Array.from({ length: q.small ? 4 : 6 }, () => new THREE.WebGLRenderTarget(4, 4, { type: H, depthBuffer: false }));
    this.d = { t: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 } }; this.down = new Screen(DOWN, this.d);
    this.p = { t: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } }; this.up = new Screen(UP, this.p, { blending: THREE.CustomBlending, blendSrc: 201, blendDst: 201, transparent: true });
    this.waves = Array.from({ length: 4 }, () => new THREE.Vector4(0, 0, 0, 0));
    this.u = { t: { value: this.scene.texture }, b: { value: this.mips[0].texture }, uRes: { value: new THREE.Vector2(1, 1) }, uCon: { value: 1.42 }, uSat: { value: 1.38 }, uT: { value: 0 }, uExp: { value: 1.0 }, uBloom: { value: .085 }, uShake: { value: 0 }, uDark: { value: 1 }, uSoft: { value: 0 }, uWave: { value: this.waves }, uTint: { value: new THREE.Vector3(1, 1, 1) } };
    this.final = new Screen(FINAL, this.u);
  }
  size(w, h) { this.w = w; this.h = h; this.scene.setSize(w, h); let a = w, b = h; for (const m of this.mips) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); m.setSize(a, b); } this.u.uRes.value.set(w, h); }
  bloom() {
    const r = this.r; let src = this.scene; r.autoClear = false;
    this.mips.forEach((m, i) => { this.d.t.value = src.texture; this.d.px.value.set(1 / src.width, 1 / src.height); this.d.first.value = i ? 0 : 1; r.setRenderTarget(m); this.down.render(r); src = m; });
    for (let i = this.mips.length - 1; i > 0; i--) { const a = this.mips[i], b = this.mips[i - 1]; this.p.t.value = a.texture; this.p.px.value.set(1 / a.width, 1 / a.height); this.p.k.value = .92; r.setRenderTarget(b); this.up.render(r); }
  }
  present() { this.bloom(); this.r.setRenderTarget(null); this.r.setViewport(0, 0, this.w / this.r.getPixelRatio(), this.h / this.r.getPixelRatio()); this.final.render(this.r); }
}
