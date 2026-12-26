// Rain: what falls, what drips off the canopies, where both of them land, and the lights that make any of it visible.
// Water in the dark is black. A drop shows when a lamp, a sign or a headlight is near it, most of all when the light is behind it.
import * as THREE from 'three';
import * as S from './shaders.js';

const U = S.U, V4 = THREE.Vector4, NL = 16, STILL = matchMedia('(prefers-reduced-motion: reduce)').matches;
const TUBE = { 1: [.8, 1, .95], 2: [.75, 1, .8], 3: [1, .95, .5], 4: [1, .7, .35], 5: [1, .75, .4], 6: [.7, 1, .9], 7: [1, .15, .8], 8: [1, .8, .5], 9: [.85, .97, 1], 12: [1, .8, .5], 13: [.9, 1, 1] };      // over each shop
const LAMPS = [[-1, 14.2], [1, 34.3], [-1, 54.2], [1, 74.4], [-1, 95.0]];                                       // as in tools/blender/street.py
const CARS = { tram: [1.0, 4.5, 34], taxi: [.72, 2.3, 24], minibus: [.80, 3.3, 24] };                           // height of the headlamps, how far forward, how bright

export class Rain {
  constructor(street) {
    this.street = street; this.cars = [];
    // a light: one end, how soft; the way to the other end, whether it only shines down; colour, number on the switchboard
    this.lights = street.meta.signs.filter(s => s[0] !== 25).map(([id, p, c, s]) => { const over = Math.abs(p[0]) < 3; return this.#light(p[0] - (over ? s * .3 : 0), p[1] - (over ? 0 : s * .25), p[2], 1.6, over ? s * .6 : 0, over ? 0 : s * .5, 0, 0, c.map(v => v * 5), id); });
    for (const [id, p] of street.meta.shops) if (TUBE[id]) this.lights.push(this.#light(Math.sign(p[0]) * 5.88, 3.06, p[2] - 2.95, .35, 0, 0, 5.9, 0, TUBE[id].map(v => v * 2.6), id));
    for (const [s, y] of LAMPS) this.lights.push(this.#light(s * 1.85, 9.66, -y, 1.0, 0, 0, 0, 1, [34, 23, 12], 31));
    for (let i = 0; i < 12; i++) this.cars.push(this.#light(0, 0, 0, .25, 0, 0, 0, 0, [0, 0, 0], 0));
    for (let i = 0; i < NL; i++) { U.uLa.value.push(new V4()); U.uLb.value.push(new V4()); U.uLc.value.push(new V4()); }
    this.dry = new V4(); this.u = { uDry: { value: this.dry }, uTram: { value: new V4(1e3, 0, 0, 1) }, uPx: { value: 1 / 800 } };

    // drops anywhere, then drops that have a place on the edge of a canopy
    const small = street.q.small, n = Math.round((small ? 2600 : 6500) * (STILL ? .45 : 1)), R = [], D = [];
    for (let i = 0; i < n; i++) { R.push(Math.random(), Math.random(), Math.random(), Math.random()); D.push(0, 0); }
    for (const [side, slots] of [[-1, 72], [1, 72], [2, 26]]) for (let i = 0; i < slots; i++) for (let k = 0; k < 2; k++) { R.push(Math.random(), Math.random(), Math.random(), k / 2); D.push(side, i); }
    const g = new THREE.InstancedBufferGeometry(), at = (name, a, k) => g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(a), k));
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); at('iR', R, 4); at('iD', D, 2); g.instanceCount = D.length / 2;
    this.mesh = this.#mesh(g, S.rainVert); this.wet = [];
  }
  #light(x, y, z, soft, bx, by, bz, down, c, id) { return { x, y, z, soft, bx, by, bz, down, c, id, d: 0 }; }
  #mesh(g, vert) { const m = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: vert, fragmentShader: S.rainFrag, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, premultipliedAlpha: true, side: THREE.DoubleSide, uniforms: { ...U, ...this.u } })); m.frustumCulled = false; m.renderOrder = 6; return m; }

  // Drops that land on something: n places on whatever part of a thing faces the sky above y, found on the thing itself.
  // They ride on the instances of its pool, so they are wherever it is.
  on(name, n, y) {
    const pool = this.street.pools[name]; if (!pool) return; const { position: P, nor: N } = pool.g.attributes, tri = []; let sum = 0;
    for (let q = 0; q < P.count; q += 4) { const e = 1 - Math.abs(N.getX(q)) - Math.abs(N.getY(q)); const ny = N.getY(q) / Math.hypot(N.getX(q), N.getY(q), e); if (e < -1 || Math.min(P.getY(q), P.getY(q + 1), P.getY(q + 2)) < y || ny < .45) continue;
      const v = k => [P.getX(q + k), P.getY(q + k), P.getZ(q + k)], a = v(0), b = v(1), c = v(2), d = v(3), w = Math.abs((b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0])) + 1e-6; sum += w; tri.push([sum, a, b, c, d]); }
    const pos = [], R = []; for (let i = 0; i < n && tri.length; i++) { const h = Math.random() * sum, [, a, b, c, d] = tri.find(t => t[0] >= h) || tri.at(-1), u = Math.random(), v = Math.random(), r = [Math.random(), Math.random(), Math.random()];
      const p = [0, 1, 2].map(k => (a[k] * (1 - u) + b[k] * u) * (1 - v) + (d[k] * (1 - u) + c[k] * u) * v); for (let k = 0; k < 4; k++) { pos.push(...p); R.push(...r, k); } }
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('iR', new THREE.BufferAttribute(new Float32Array(R), 4)); for (const k of ['iP', 'iQ', 'iC', 'iF']) g.setAttribute(k, pool.g.attributes[k]);
    const idx = []; for (let i = 0; i < pos.length / 12; i++) idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3); g.setIndex(idx); g.instanceCount = 0; const m = this.#mesh(g, name === 'person' ? S.wetHeadVert : S.wetVert); this.mesh.add(m); this.wet.push([g, pool]);
  }

  // Once a frame, when everything has been put where it is: which lights matter from here.
  tick(cam, t, h) {
    if (!this.wet.length) { this.on('umbrella', 22, .02); this.on('person', 12, 1.36); this.on('tram', 90, 4.0); this.on('taxi', 70, .86); this.on('minibus', 60, 1.9); }
    for (const [g, pool] of this.wet) g.instanceCount = pool.n;
    U.uFall.value = STILL ? 41.3 : t; this.u.uPx.value = 1 / h; const o = cam.position, e = cam.matrixWorld.elements, r = Math.hypot(e[8], e[10]) || 1, fx = o.x - e[8] / r * 7, fz = o.z - e[10] / r * 7, S1 = U.uSign.value; let nc = 0, near = 60; const T = this.u.uTram.value.set(1e3, 0, 0, 1);
    for (const name in CARS) { const p = this.street.pools[name]; if (!p) continue; const [y, f, k] = CARS[name], { iP, iQ } = p.a; for (let i = 0; i < p.n && nc < this.cars.length; i++) { const j = i * 4, s = 2 * iQ[j + 1] * iQ[j + 3], c = 1 - 2 * iQ[j + 1] * iQ[j + 1], x = iP[j], z = iP[j + 2], a = this.cars[nc++]; a.x = x + s * f; a.y = y; a.z = z + c * f; a.bx = s * 6; a.by = -.3; a.bz = c * 6; a.c[0] = k * .1; a.c[1] = k * .082; a.c[2] = k * .055;
      if (name === 'tram' && Math.abs(z - o.z) < near) { near = Math.abs(z - o.z); T.set(x, z, s, c); } } }
    const L = this.near ||= []; L.length = 0; for (const l of this.lights) L.push(l); for (let i = 0; i < nc; i++) L.push(this.cars[i]);
    for (const l of L) l.d = Math.hypot(l.x + l.bx * .5 - fx, l.z + l.bz * .5 - fz); L.sort((a, b) => a.d - b.d);
    for (let i = 0; i < NL; i++) { const l = L[i], k = Math.min(1, Math.max(0, (21 - l.d) / 6)) * (l.id ? Math.max(0, S1[l.id]) : 1); U.uLa.value[i].set(l.x, l.y, l.z, k > 0 ? l.soft : 0); U.uLb.value[i].set(l.bx, l.by, l.bz, l.down); U.uLc.value[i].set(l.c[0] * k, l.c[1] * k, l.c[2] * k, 0); }
  }
}
