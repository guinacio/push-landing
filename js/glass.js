// A pane of glass whose every piece is a pure function of how long ago it broke.
// Run the age forwards and it falls; run it backwards and it goes home.
import * as THREE from 'three';
import { U, HEAD, PROBE } from './shaders.js';
const rand = s => { const x = Math.sin(s * 127.1 + 74.7) * 43758.5453; return x - Math.floor(x); };

const VERT = HEAD + PROBE + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; uniform float uAge, uSide, uX; uniform vec2 uHit; in vec3 position; in vec2 c; in vec4 s; out vec3 vW, vN, vB, vL; flat out float vId; flat out float vMove;
mat3 turn(vec3 a, float r){ float k = cos(r), n = sin(r), m = 1. - k; return mat3(m*a.x*a.x+k, m*a.x*a.y+a.z*n, m*a.x*a.z-a.y*n, m*a.x*a.y-a.z*n, m*a.y*a.y+k, m*a.y*a.z+a.x*n, m*a.x*a.z+a.y*n, m*a.y*a.z-a.x*n, m*a.z*a.z+k); }
void main(){ vec2 d = c - uHit; float r = length(d); float a = max(0., uAge - r * .035 - s.w * .05);     // position: z, y, corner
  vec3 l = vec3(0., position.y - c.y, position.x - c.x); vec3 C = vec3(uX, c.y, c.x);
  float near = exp(-r * .8); vec3 v = vec3(uSide * (.5 + 3.4 * near * (.4 + s.x)), (.3 + 2.2 * s.y) * near + d.y * .4, d.x * (.5 + near) + (s.z - .5) * .7);
  float h = C.y - .155, hit = (v.y + sqrt(v.y * v.y + 19.62 * h)) / 9.81, q = min(a, hit); vec3 p = C + v * q; p.y -= 4.905 * q * q; float e = max(0., a - hit); p.xz += v.xz * .20 * (1. - exp(-5. * e)); p.y = max(p.y, .155) + s.w * .006;
  vec3 ax = normalize(s.xyz - .5 + 1e-3); mat3 R = turn(ax, (4. + 9. * s.w) * q); vec3 n = R * vec3(uSide, 0., 0.); l = R * l; vec3 fl = vec3(position.y - c.y, 0., position.x - c.x); float k = smoothstep(-.06, .10, a - hit); float L0 = length(l); l = mix(l, fl, k); n = mix(n, vec3(0., 1., 0.), k);
  vW = p + l; vN = n; vB = position.z < .5 ? vec3(1, 0, 0) : position.z < 1.5 ? vec3(0, 1, 0) : vec3(0, 0, 1); vL = probe(vW, normalize(n + vec3(uSide * .3, .2, 0.))); vId = s.w; vMove = a > 0. ? 1. : 0.; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`;
const FRAG = HEAD + /* glsl */`layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1; uniform float uAge, uRedder; in vec3 vW, vN, vB, vL; flat in float vId; flat in float vMove;
void main(){ vec3 n = normalize(vN), V = normalize(uCam - vW); if (!gl_FrontFacing) n = -n; float e = min(vB.x, min(vB.y, vB.z)), w = fwidth(e) * 1.4 + .012; float edge = (1. - smoothstep(0., w, e)) * exp(-max(0., distance(vW, uCam) - 9.) * .09);
  if (uInk > .5) { if (vMove < .5) discard; o0 = vec4(n * .5 + .5, .3 + vId * .6); o1 = vec4(distance(vW, uCam), .95, uRedder, 0.); return; }
  float f = .05 + .95 * pow(clamp(1. - abs(dot(n, V)), 0., 1.), 4.); vec3 r = reflect(-V, n); float sky = smoothstep(.2, .9, noise(r.zy * 5. + r.x * 3.)); vec3 c = vL * (f * 1.6 * sky + f * .4) + vL * edge * 1.5 * (.05 + .95 * vMove) + vL * pow(clamp(1. - abs(dot(n, V)), 0., 1.), 1.5) * .15;
  float a = clamp(.05 + f * .35 + edge * .25 * vMove, 0., 1.); o0 = vec4(c, a); o1 = vec4(0.); }`;

export class Pane {
  // on the plane x = X, from z0 to z1 and y0 to y1; hit is where it was struck; side is which way the street is
  constructor({ X, z0, z1, y0, y1, hit, side, nx = 17, ny = 11 }) {
    const P = [], pt = (i, j) => { const w = (k, n, a, b, h) => { const u = a + (b - a) * k / n, d = (u - h) / (b - a); if (k === 0 || k === n) return u; const m = d < 0 ? (h - a) / (b - a) : (b - h) / (b - a); return h + Math.sign(d) * Math.pow(Math.abs(d) / m, 1.35) * m * (b - a); };
      const e = i > 0 && i < nx, f = j > 0 && j < ny, z = w(i, nx, z0, z1, hit[0]), y = w(j, ny, y0, y1, hit[1]); return [z + (e ? (rand(i * 31 + j * 7) - .5) * (z1 - z0) / nx * .75 : 0), y + (f ? (rand(i * 17 + j * 43) - .5) * (y1 - y0) / ny * .75 : 0)]; };
    const pos = [], c = [], s = []; let id = 0; for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const a = pt(i, j), b = pt(i + 1, j), d = pt(i + 1, j + 1), e = pt(i, j + 1); for (const T of rand(i + j * 57) > .5 ? [[a, b, d], [a, d, e]] : [[a, b, e], [b, d, e]]) { id++; const m = [(T[0][0] + T[1][0] + T[2][0]) / 3, (T[0][1] + T[1][1] + T[2][1]) / 3], r = [1, 2, 3, 4].map(k => rand(id * 3.1 + k * 91)); T.forEach((q, k) => { pos.push(q[0], q[1], k); c.push(...m); s.push(...r); }); P.push([m, r]); } }
    const g = new THREE.BufferGeometry(), at = (n, a, k) => g.setAttribute(n, new THREE.BufferAttribute(new Float32Array(a), k)); at('position', pos, 3); at('c', c, 2); at('s', s, 4);
    this.u = { uAge: { value: 0 }, uSide: { value: side }, uX: { value: X }, uHit: { value: new THREE.Vector2(...hit) }, uRedder: { value: 0 } };
    this.mesh = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...U, ...this.u }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: 201, blendDst: 205 })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 4; this.mesh.userData.glass = true;
  }
}

// one small thing breaking: pieces of a bottle, posed on the CPU into a pool
export function burst(pool, x, y, z, seed, age, tint, red = 0, n = 8) {
  for (let i = 0; i < n; i++) { const r = k => rand(seed * 13.7 + i * 3.3 + k), a = r(1) * 6.283, v = .5 + r(2) * 1.9, vy = .4 + r(3) * 2.6, h = y - (Math.abs(x) > 3.4 ? .15 : .01) + r(4) * .22, hit = (vy + Math.sqrt(vy * vy + 19.62 * h)) / 9.81, q = Math.min(age, hit), e = Math.max(0, age - hit), k = q + .22 * (1 - Math.exp(-5 * e));
    let px = x + Math.cos(a) * v * k; const pz = z + Math.sin(a) * v * k, py = Math.max(y + r(4) * .22 + vy * q - 4.905 * q * q, y - h + .008); const w = (3 + r(5) * 8) * q, f = Math.min(1, e * 9), sx = (r(6) - .5) * 2 * (1 - f), sz = (r(7) - .5) * 2 * (1 - f), L = Math.hypot(sx, 1, sz), sn = Math.sin(w / 2) / L; if (Math.abs(px) > 6.1) px = Math.sign(px) * 6.1;
    pool.put(px, py, pz, .7 + r(8) * 1.0, sx * sn, sn, sz * sn, Math.cos(w / 2), ...tint, 1, red); }
}
