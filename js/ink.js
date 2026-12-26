// Turns the G-buffer into a ballpoint drawing. Blue stays, red is about to happen, brown already did.
import * as THREE from 'three';
import { U } from './shaders.js';
import { Screen } from './post.js';

const FRAG = /* glsl */`precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D tA, tB; uniform vec2 uPx; uniform float uSeed, uReveal, uRed, uFar, uHatch, uPast; uniform vec3 uHole;
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
vec4 G(vec2 u){ return texture(tA, u); } vec4 B(vec2 u){ return texture(tB, u); }
// how much of an edge is here; r carries whether either side of it is about to move
float edge(vec2 u, float w, out float red, out float past, out float dist){
  vec2 d = uPx * w; vec4 a0 = G(u + d), a1 = G(u - d), a2 = G(u + vec2(d.x, -d.y)), a3 = G(u - vec2(d.x, -d.y));
  vec4 b0 = B(u + d), b1 = B(u - d), b2 = B(u + vec2(d.x, -d.y)), b3 = B(u - vec2(d.x, -d.y)); vec4 c = B(u);
  red = max(max(max(b0.z, b1.z), max(b2.z, b3.z)), c.z); past = max(max(max(b0.w, b1.w), max(b2.w, b3.w)), c.w);
  dist = min(min(b0.x, b1.x), min(b2.x, b3.x));
  float n = (1. - dot(a0.xyz*2.-1., a1.xyz*2.-1.)) + (1. - dot(a2.xyz*2.-1., a3.xyz*2.-1.));
  float z = (abs(b0.x + b1.x - 2. * c.x) + abs(b2.x + b3.x - 2. * c.x)) / dist;
  float i = step(.004, abs(a0.w - a1.w)) + step(.004, abs(a2.w - a3.w));
  float t = abs(b0.y - b1.y) + abs(b2.y - b3.y);
  float far = exp(-dist * uFar);
  return smoothstep(.25, .8, n) * .9 * far + smoothstep(.05, .22, z) + i * .55 * far + smoothstep(.22, .62, t) * .75 * far; }
float hatch(vec2 u, float a, float s, float k){ vec2 r = vec2(cos(a), sin(a)); vec2 p = u / uPx; float l = dot(p, r) + 5. * noise(p * .018 + k) ; float g = abs(fract(l / s) - .5) * 2.; float br = noise(vec2(dot(p, vec2(-r.y, r.x)) * .03, floor(l / s) * 7.3)); return smoothstep(.62, .95, g) * smoothstep(.18, .42, br); }
void main(){
  vec2 u = vUv; vec2 q = u / uPx;
  vec2 wob = (vec2(noise(q * .022 + uSeed), noise(q * .022 + 31. + uSeed)) - .5) * 5.5 + (vec2(noise(q * .11 + uSeed * 2.), noise(q * .11 + 57. + uSeed)) - .5) * 1.7;
  vec2 wo2 = (vec2(noise(q * .017 + 9. + uSeed), noise(q * .017 + 77. + uSeed)) - .5) * 7.;
  float r1, p1, d1, r2, p2, d2;
  float e = edge(u + wob * uPx, .85, r1, p1, d1), e2 = edge(u + wo2 * uPx, .6, r2, p2, d2);
  vec4 b = B(u + wob * uPx * .6); float tone = clamp(b.y, 0., 1.), far = exp(-b.x * uFar * 1.2);
  float dark = 1. - tone; float h = hatch(u, .72, 5.5, 0.) * smoothstep(.55, .80, dark) + hatch(u, 2.2, 6.5, 3.) * smoothstep(.76, .93, dark);
  if (b.x > 200.) h = hatch(u, .30, 9., 5.) * .30 * smoothstep(.0, .5, u.y);
  float press = .55 + .45 * noise(q * .05 + 11.);
  float ink = clamp(e, 0., 1.) * press + clamp(e2, 0., 1.) * .38 * press + h * mix(.34, .62, smoothstep(.06, .0, tone)) * max(far, smoothstep(.06, .0, tone) * .8) * uHatch;
  float red = max(r1, r2 * .8), past = max(p1, p2 * .8); if (b.z > .5) { ink += hatch(u, .95, 4.5, 8.) * .40; }
  // it is drawn, not displayed: strokes arrive in the order a hurried hand would make them
  float order = clamp(.55 * (u.x * .55 + (1. - u.y) * .45) + .45 * noise(q * .012 + 3.), 0., 1.); float shown = red > .3 ? uRed : uReveal; ink *= smoothstep(order, order + .06, shown * 1.08);
  if (uHole.z > 0.) { float hd = length((u - uHole.xy) * vec2(uPx.y / uPx.x, 1.)); float k = smoothstep(uHole.z, uHole.z + .02, hd + (noise(q * .06) - .5) * .05); ink *= k; }
  ink *= .82 + .30 * noise(q * .9);                                   // the paper has a tooth
  vec3 blue = vec3(.085, .165, .56), rd = vec3(.80, .075, .11), br = vec3(.44, .26, .10); vec3 c = mix(blue, rd, step(.3, red)); c = mix(c, br, max(uPast, step(.3, past)));
  float a = clamp(ink * (red > .3 ? 1.15 : .92), 0., .96); o = vec4(c * a, a);
}`;

export class Ink {
  constructor(renderer, w, h) {
    this.r = renderer; this.w = w; this.h = h;
    this.rt = new THREE.WebGLRenderTarget(w, h, { count: 2, type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.u = { tA: { value: this.rt.textures[0] }, tB: { value: this.rt.textures[1] }, uPx: { value: new THREE.Vector2(1 / w, 1 / h) }, uSeed: { value: 0 }, uReveal: { value: 0 }, uRed: { value: 0 }, uFar: { value: .035 }, uHatch: { value: 1 }, uHole: { value: new THREE.Vector3() }, uPast: { value: 0 } };
    this.s = new Screen(FRAG, this.u);
  }
  resize(w, h) { this.w = w; this.h = h; this.rt.setSize(w, h); this.u.uPx.value.set(1 / w, 1 / h); }
  // draw `scene` as it is posed right now into the corner of the main canvas and lift it off onto `ctx`
  draw(street, cam, ctx) {
    const r = this.r; U.uInk.value = 1; street.rain.visible = street.halo.visible = false; if (street.shadow) street.shadow.m.visible = false;
    const G = street.scene.children.filter(o => o.userData.glass); for (const o of G) { o.material.blending = THREE.NoBlending; o.material.depthWrite = true; }
    street.see(cam); r.setRenderTarget(this.rt); r.setClearColor(0x000000, 0); r.clear(); r.render(street.scene, cam);
    for (const o of G) { o.material.blending = THREE.CustomBlending; o.material.depthWrite = false; }
    U.uInk.value = 0; street.rain.visible = street.halo.visible = true; if (street.shadow) street.shadow.m.visible = true;
    r.setRenderTarget(null); const pr = r.getPixelRatio(); r.setViewport(0, 0, this.w / pr, this.h / pr); r.setScissor(0, 0, this.w / pr, this.h / pr); r.setScissorTest(true); r.clear(); this.s.render(r); r.setScissorTest(false);
    const c = ctx.canvas, e = r.domElement; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, c.width, c.height); ctx.drawImage(e, 0, e.height - this.h, this.w, this.h, 0, 0, c.width, c.height);
  }
}
