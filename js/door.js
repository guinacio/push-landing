// The cafe door: two leaves, one word, one decision.
import * as THREE from 'three';
import { Pool } from './street.js';
import * as S from './shaders.js';
import { Steam, strokes } from './steam.js';

const GX0 = .09, GW = .92, GY0 = .20, GH = 2.12, W = 920, H = 1060;       // glass inside a leaf, and its share of the canvas
export class Door {
  constructor(street, post) {
    this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = true; this.open = [0, 0]; this.want = [0, 0]; this.v = [0, 0];
    this.pool = new Pool(street.packs.door, 2, S.propVert, S.propFrag, { uGloss: { value: .5 } }); this.scene.add(this.pool.mesh);
    this.steam = new Steam(W, H, { tA: { value: post.mips[0].texture }, tB: { value: post.mips[2].texture }, tC: { value: post.mips[3].texture }, uRes: post.u.uRes, uT: S.U.uT, uInk: S.U.uInk });
    const quad = (x0, y0, w, h, z = 0) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([x0, y0, z, x0 + w, y0, z, x0 + w, y0 + h, z, x0, y0 + h, z]), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; };
    // both panes are mapped as seen from inside, so the writing reads
    this.panes = [0, 1].map(i => { const m = new THREE.Mesh(quad(i ? -GX0 - GW : GX0, GY0, GW, GH), this.steam.material([i * .5, 0, .5, 1], false)); m.frustumCulled = false; this.scene.add(m); return m; });
    const plate = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { ...S.U }, vertexShader: `precision highp float; uniform mat4 projectionMatrix, viewMatrix, modelMatrix; in vec3 position; in vec2 uv; out vec2 vUv; out vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `precision highp float; precision highp sampler2DArray; uniform sampler2DArray uTex; uniform float uInk; uniform vec3 uCam; in vec2 vUv; in vec3 vW; layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; void main(){ vec3 t = texture(uTex, vec3(mix(661./1024., 839./1024., vUv.x), 1. - mix(359./1024., 1./1024., vUv.y), 11.)).rgb; if (uInk > .5) { o0 = vec4(.5,.5,1.,.77); o1 = vec4(distance(vW, uCam), dot(t, vec3(.3,.6,.1)) > .22 ? 1. : 0., 0., 0.); return; } float g = .55 + .45 * smoothstep(.0, 1., vUv.y); o0 = vec4(t * vec3(1., .93, .82) * g * .62, 1.); o1 = vec4(0.); }` });
    this.plates = [0, 1].map(i => { const m = new THREE.Mesh(quad(i ? -1.0 : .82, .98, .18, .36, .085), plate); m.frustumCulled = false; this.scene.add(m); return m; });
    // gold and red vinyl on the inside of the glass, lit from behind by whatever goes past
    const vinyl = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, premultipliedAlpha: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...S.U, tC: { value: post.mips[2].texture }, uRes: post.u.uRes }, vertexShader: plate.vertexShader,
      fragmentShader: `precision highp float; precision highp sampler2DArray; uniform sampler2DArray uTex; uniform sampler2D tC; uniform vec2 uRes; uniform float uInk; in vec2 vUv; in vec3 vW; layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; void main(){ if (uInk > .5) discard; vec3 q = vec3(mix(642./1024., 1022./1024., vUv.x), 1. - mix(624./1024., 412./1024., vUv.y), 11.), t = texture(uTex, q).rgb, w = textureLod(uTex, q, 2.6).rgb;
        float m = max(t.r, max(t.g, t.b)), a = smoothstep(.12, .45, m), e = smoothstep(.02, .30, max(w.r, max(w.g, w.b))) * .62;               // e: the glue shows a little past every letter, as a dark edge
        vec3 b = texture(tC, gl_FragCoord.xy / uRes).rgb, c = t / max(m, .2); float l = dot(b, vec3(.3, .5, .2)); c *= t.g > .3 ? l * 1.15 + .16 : l * .6 + .08; o0 = vec4(c * a, max(a * .96, e)); o1 = vec4(0.); }` });
    this.vinyl = new THREE.Mesh(quad(-.77, 1.05, .62, .345, .006), vinyl); this.vinyl.frustumCulled = false; this.vinyl.renderOrder = 3; this.scene.add(this.vinyl);
    this.write();
  }
  write() {
    const s = this.steam; s.write([...strokes('推', 92, 92, 250), ...strokes('PUSH', 60, 388, 88, .86)], 17, 1900, .35);
    s.x.save(); this.later = () => { s.x.fillStyle = '#fff'; s.text('gently', 575, 285, 140); s.weep(2); }; s.x.restore();
  }
  // pointer ray -> canvas position on the glass, or null
  hit(ray) {
    if (Math.max(...this.open) > .25) return null; const t = (.12 - ray.origin.z) / ray.direction.z; if (t < 0) return null; const x = ray.origin.x + ray.direction.x * t, y = ray.origin.y + ray.direction.y * t;
    const side = x < 0 ? 0 : 1, lx = side ? 1.11 - x : x + 1.11; if (lx < 0 || lx > 1.11 || y < 0 || y > 2.42) return null;
    const u = side ? 1 - (lx - GX0) / GW : (lx - GX0) / GW, v = (y - GY0) / GH; return { side, glass: u > 0 && u < 1 && v > 0 && v < 1, x: (side + u) * W / 2, y: (1 - v) * H };
  }
  // where a leaf is on screen, for the paper and for the hint
  pose(a, red, past) {
    this.pool.begin();
    for (const i of [0, 1]) { const yaw = i ? Math.PI - a[i] : a[i], hx = i ? 1.11 : -1.11; this.pool.put(hx, .0, .12, 1, 0, Math.sin(yaw / 2), 0, Math.cos(yaw / 2), .20, .50, .34, 1, red?.[i] ? 1 : 0, past ? 1 : 0);
      for (const m of i ? [this.panes[i], this.plates[i], this.vinyl] : [this.panes[i], this.plates[i]]) { m.position.set(hx, 0, .12); m.rotation.y = i ? -a[i] : a[i]; } }
    this.pool.end();
  }
  tick(dt) { for (const i of [0, 1]) { const f = (this.want[i] - this.open[i]) * 9 - this.v[i] * 4.2; this.v[i] += f * dt; this.open[i] = Math.max(0, this.open[i] + this.v[i] * dt); } this.steam.tick(dt); if (this.later && !this.steam.writing.length) { this.later(); this.later = null; } }
}
