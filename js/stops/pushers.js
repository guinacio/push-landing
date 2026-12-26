// A thought, and a street that believes it had it first.
import * as THREE from 'three';
import { U, HEAD } from '../shaders.js';
import { onWall, hand } from './reach.js';
let app; const BILL = {
  idle: ['諗吓先', 'Think about it.', '#f4c81c', '#141414'], dry: ['雨停咗喇', 'It has stopped raining.', '#dfe9ee', '#12395e'], queue: ['有人排緊隊', 'There is a queue.', '#c3152a', '#fff3df'], stove: ['你熄咗爐未？', 'Did you turn the stove off?', '#ef7d1a', '#1b0d05'],
};
const SAY = { dry: ['Umbrellas down. They are soaked and perfectly happy.', 'dry'], queue: ['Nobody knows what it is for. It is getting longer.', 'queue'], stove: ['All of them have gas. None of them had it on.', 'stove'] };
export default {
  setup(a) {
    app = a; const c = this.c = document.createElement('canvas'); c.width = 1024; c.height = 434; const t = this.tex = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    const p = a.street.billPack, g = new THREE.BufferGeometry(); for (const k of ['position', 'uv']) g.setAttribute(k, p.attributes[k]); g.setIndex(p.index);
    const m = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, t: { value: t }, box: { value: p.uvBox } }, vertexShader: HEAD + `uniform mat4 projectionMatrix, viewMatrix; uniform vec4 box; in vec3 position; in vec2 uv; out vec2 q; out vec3 w; void main(){ q = box.xy + uv * box.zw; w = position; gl_Position = uSign[3] < -.5 ? vec4(2., 2., 2., 1.) : projectionMatrix * viewMatrix * vec4(position, 1.); }`,
      fragmentShader: HEAD + `layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; uniform sampler2D t; in vec2 q; in vec3 w; void main(){ vec3 c = texture(t, q).rgb; if (uInk > .5) { o0 = vec4(1., .5, .5, .93); o1 = vec4(distance(w, uCam), dot(c, vec3(.3, .6, .1)) > .26 ? .95 : .5, 0., 0.); return; } float s = .86 + .14 * noise(vec2(q.x * 90., q.y * 5. - uT * .15)); o0 = vec4(c * c * (.55 + .75 * smoothstep(1.2, .1, q.y)) * uSign[3] * s * .78, 1.); o1 = vec4(0.); }` })); m.frustumCulled = false; a.street.scene.add(m);
    document.fonts?.load('900 40px Sung', '諗').then(() => this.show('idle')); this.show('idle'); this.used = [];
  },
  show(k) {
    const [zh, en, bg, fg] = BILL[k], x = this.c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, 1024, 434); x.fillStyle = fg; x.textBaseline = 'alphabetic'; let s = 236; x.font = `900 ${s}px Sung, serif`; const w = x.measureText(zh).width; if (w > 900) { s *= 900 / w; x.font = `900 ${s}px Sung, serif`; } x.fillText(zh, 52, 60 + s * .88); x.font = '700 58px Besley, serif'; x.fillText(en, 60, 366); x.fillRect(60, 392, 904, 5); this.tex.needsUpdate = true;
  },
  // anyone in the street will do: they get the next thought you have not had yet
  aim(ray) { hand(onWall(ray, -5, -34.5, -24, .2, 8.5)); }, tap(ray) { if (onWall(ray, -5, -36, -23, 0, 9)) { const n = Object.keys(SAY).find(k => !this.used.includes(k)) || Object.keys(SAY)[this.used.length % 3]; this.act(n); } }, leave() { hand(); this.maybe = null; },
  forget() { this.used = []; this.until = this.all = 0; this.next = this.maybe = null; app.cast.crowd.forget(); this.show('idle'); },
  consider(n) { this.maybe = n; if (n) app.time.redrawn++; },
  before(t2, v) { app.cast.crowd.maybe = this.maybe && !v.past && app.walk.bound === 3 ? { t: t2 - 4, kind: this.maybe } : null; }, tick() { app.cast.crowd.maybe = null; if (this.until && app.t > this.until) { this.until = 0; this.show('idle'); } if (this.next && app.t > this.next[0]) { app.say('pushers', this.next[1]); this.next = this.all === 1 ? [app.t + 5, 'All three. We thought you might. It is why there were three.'] : null; if (this.all) this.all = 2; } },
  act(n) {
    app.cast.crowd.think(n, app.t); this.maybe = null; this.show(n); this.until = app.t + 16; app.play('thought', { pos: [-5, 5, -29] }); app.play('pushsoft', { pos: [-4.5, 1.6, -29], delay: .3 }); app.play('crowd', { pos: [-4.5, 1.6, -29], delay: 1.4, gain: .7 }); if (n === 'dry') app.play('umbrella', { pos: [-4.4, 1.8, -28], delay: 1 }); app.wave(-5, 6.4, -29, .5); app.note('thought', { n });
    this.used.push(n); const all = new Set(this.used).size; this.next = [app.t + 3.4, SAY[n][0]]; app.say('pushers', ''); if (all === 3 && !this.all) this.all = 1; app.tick('pushers');
  },
  notes(s, at, t) { if (this.maybe) { s.write('you will press this', 14, s.h - 14, 30); return; } if (!app.cast.crowd.calm(t)) return; const q = at(-4.4, 2.3, -30.5); if (q) s.write('no idea yet', q[0] - 30, q[1] - 16, 27); },
};
