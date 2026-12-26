// Two copies of the same street. `now` is where you are; `ahead` is the same world stepped 240 ticks further.
// The physics is deterministic, so the drawing made from `ahead` comes true to the millimetre unless you interfere.
import { init, World, RigidBodyDesc, ColliderDesc } from 'rapier';

export const DT = 1 / 60, LEAD = 4, AHEAD = LEAD / DT;
const TOP = 9;                                // no push makes anything faster than this, in m/s, however often it is pushed
const F = 7;                                  // floats per body: position, quaternion

export async function loadPhysics(url) {
  const res = await fetch(url); if (!res.ok) throw new Error('physics ' + res.status);
  globalThis.__rapierWasm = await new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  await init(); delete globalThis.__rapierWasm;
}

export class Time {
  constructor() {
    this.n = 0; this.t = 0; this.acc = 0;
    this.things = [];                         // { mesh, shape, home, handle, ... } index = body index everywhere below
    this.movers = [];                         // things on rails: { half, pose(t) -> [x,y,z,yaw] or null }
    this.now = new World({ x: 0, y: -9.81, z: 0 }); this.now.timestep = DT;
    this.ahead = null; this.an = 0; this.fork = null; this.key = null; this.age = 0;
    this.ready = false; this.busy = false; this.redrawn = 0; this.hits = [];
    this.#ground();
  }

  #ground() {
    const fixed = (hx, hy, hz, x, y, z, f = .7) => this.now.createCollider(ColliderDesc.cuboid(hx, hy, hz).setTranslation(x, y, z).setFriction(f).setRestitution(.1));
    fixed(3.4, .5, 60, 0, -.5, -52, .55); fixed(7, 4, .5, 0, 4, .4); fixed(7, 4, .5, 0, 4, -111);      // and nothing leaves by the ends
    for (const s of [-1, 1]) { fixed(1.45, .5, 60, s * 4.83, -.36, -52, .6); fixed(.5, 4, 60, s * 6.75, 4, -52, .4); }
  }

  add(def) {                                  // before start() only
    const d = RigidBodyDesc.dynamic().setTranslation(...def.pos).setLinearDamping(.12).setAngularDamping(.35);
    if (def.rot) d.setRotation({ x: def.rot[0], y: def.rot[1], z: def.rot[2], w: def.rot[3] });
    d.setCanSleep(true).setCcdEnabled(def.tag === 'load');       // what can be thrown must not pass through a wall between two ticks
    const b = this.now.createRigidBody(d), s = def.shape;
    const c = s[0] === 'box' ? ColliderDesc.cuboid(s[1] / 2, s[2] / 2, s[3] / 2) : s[0] === 'cyl' ? ColliderDesc.cylinder(s[1] / 2, s[2]) : ColliderDesc.ball(s[1]);
    this.now.createCollider(c.setDensity(def.density ?? 80).setFriction(def.friction ?? .6).setRestitution(def.bounce ?? .08), b);
    this.things.push({ ...def, handle: b.handle }); return this.things.length - 1;
  }

  addMover(m) {
    const b = this.now.createRigidBody(RigidBodyDesc.kinematicPositionBased().setTranslation(0, -50, 0));
    this.now.createCollider(ColliderDesc.cuboid(...m.half).setFriction(.2), b); this.movers.push({ ...m, handle: b.handle });
  }

  start() {
    for (let i = 0; i < 60; i++) this.now.step();      // let everything find its feet
    const N = this.things.length;
    this.cur = new Float32Array(N * F); this.prev = new Float32Array(N * F); this.next = new Float32Array(N * F); this.speed = new Float32Array(N);
    this.trail = new Float32Array(N * 3 * 31);          // where each thing travels in the next four seconds
    this.past = new Float32Array(N * F * 15 * 40);       // forty seconds of memory at 15 Hz, a ring
    this.pastN = new Float64Array(15 * 40).fill(-1);
    this.homes = this.now.takeSnapshot();
    this.#read(this.now, this.cur); this.prev.set(this.cur); this.next.set(this.cur);
    this.#refork(null); this.ready = true;
  }

  #read(w, out) {
    this.things.forEach((o, i) => { const b = w.getRigidBody(o.handle), p = b.translation(), q = b.rotation(), k = i * F; out[k] = p.x; out[k + 1] = p.y; out[k + 2] = p.z; out[k + 3] = q.x; out[k + 4] = q.y; out[k + 5] = q.z; out[k + 6] = q.w; });
  }

  #step(w, n) {
    for (const m of this.movers) {
      const p = m.pose((n + 1) * DT), b = w.getRigidBody(m.handle);
      if (!p) { b.setNextKinematicTranslation({ x: 0, y: -50, z: 0 }); continue; }
      if (b.translation().y < -10) b.setTranslation({ x: p[0], y: p[1], z: p[2] }, false);
      b.setNextKinematicTranslation({ x: p[0], y: p[1], z: p[2] }); b.setNextKinematicRotation({ x: 0, y: Math.sin(p[3] / 2), z: 0, w: Math.cos(p[3] / 2) });
    }
    w.step();
  }

  #refork(act) {
    this.fork?.free(); this.fork = World.restoreSnapshot(this.now.takeSnapshot()); this.fork.timestep = DT;
    act?.(this.api(this.fork)); this.fn = this.n; this.busy = true;
    for (let i = 0; i < this.things.length; i++) for (let c = 0; c < 3; c++) this.trail[i * 93 + c] = this.cur[i * F + c];
  }

  // what a stop is allowed to do to a world: the same function runs on the real one and on the imagined one
  api(w) {
    const T = this.things, body = i => w.getRigidBody(T[i].handle);
    return {
      push: (i, x, y, z) => { const b = body(i), v = b.linvel(), n = [v.x + x, v.y + y, v.z + z], k = Math.min(1, TOP / Math.hypot(...n)); b.setLinvel({ x: n[0] * k, y: n[1] * k, z: n[2] * k }, true); },
      spin: (i, x, y, z) => { const b = body(i), m = b.mass() * .06; b.applyTorqueImpulse({ x: x * m, y: y * m, z: z * m }, true); },
      place: (i, p, q) => { const b = body(i); b.setTranslation({ x: p[0], y: p[1], z: p[2] }, true); b.setRotation({ x: q[0], y: q[1], z: q[2], w: q[3] }, true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); },
      at: i => { const p = body(i).translation(); return [p.x, p.y, p.z]; },
      ids: tag => T.flatMap((o, i) => (!tag || o.tag === tag) ? [i] : []),
    };
  }

  // You are thinking about it. The paper already knows. `thought` is what it was drawn from, so it is also what has to be done.
  consider(key, act) {
    if (key === this.key && this.age < 1.2) return;
    const fresh = key !== this.key; this.key = key; this.age = 0; this.thought = act; this.#refork(act); if (fresh) this.redrawn++;
  }
  forget() { if (this.key !== null) { this.key = this.thought = null; this.#refork(null); this.redrawn++; } }
  // You did it.
  commit(act) { act(this.api(this.now)); this.key = this.thought = null; this.#refork(null); this.redrawn++; }
  disturbed() { this.#refork(null); this.redrawn++; }     // something on rails changed its mind

  tick(dt) {
    if (!this.ready) return;
    if (this.thought && !this.busy && this.age > 1.2 && this.speed.some(v => v > .05)) { this.age = 0; this.#refork(this.thought); }      // the street is still moving under the thought: think it again
    this.acc = Math.min(this.acc + dt, .1); this.age += dt; this.hits.length = 0;
    while (this.acc >= DT) {
      this.acc -= DT; this.prev.set(this.cur); this.#step(this.now, this.n); this.n++; this.t = this.n * DT; this.#read(this.now, this.cur);
      if (!this.busy) { this.#step(this.fork, this.fn); this.fn++; }
      for (let i = 0; i < this.things.length; i++) {      // a sudden stop is a sound
        const k = i * F, v = Math.hypot(this.cur[k] - this.prev[k], this.cur[k + 1] - this.prev[k + 1], this.cur[k + 2] - this.prev[k + 2]) / DT;
        if (this.speed[i] - v > 1.1) this.hits.push([i, this.speed[i] - v]); this.speed[i] = v;
      }
      if (this.n % 4 === 0) { const s = (this.n / 4) % 600; this.pastN[s] = this.t; this.past.set(this.cur, s * this.cur.length); }
    }
    if (this.busy) {
      const end = this.n + AHEAD, t0 = performance.now();
      while (this.fn < end && performance.now() - t0 < 5) {
        this.#step(this.fork, this.fn); this.fn++;
        const k = AHEAD - (end - this.fn); if (k % 8 === 0) this.things.forEach((o, i) => { const p = this.fork.getRigidBody(o.handle).translation(), j = i * 93 + Math.min(30, k / 8) * 3; this.trail[j] = p.x; this.trail[j + 1] = p.y; this.trail[j + 2] = p.z; });
      }
      if (this.fn >= end) { this.busy = false; this.#read(this.fork, this.next); this.fresh = true; }
    } else this.#read(this.fork, this.next);
  }

  // position between ticks, so motion is smooth at any refresh rate
  lerp(i, out) { const a = this.acc / DT, k = i * F; for (let c = 0; c < F; c++) out[c] = this.prev[k + c] + (this.cur[k + c] - this.prev[k + c]) * a; return out; }
  moved(i) { const a = i * F; const d = Math.hypot(this.next[a] - this.cur[a], this.next[a + 1] - this.cur[a + 1], this.next[a + 2] - this.cur[a + 2]); let q = 0; for (let c = 3; c < 7; c++) q += this.next[a + c] * this.cur[a + c]; return d > .05 || Math.abs(q) < .995; }
  // what was here at time t, for noses
  recall(t) { let best = -1, e = .3; for (let s = 0; s < 600; s++) { const d = Math.abs(this.pastN[s] - t); if (this.pastN[s] >= 0 && d < e) { e = d; best = s; } } return best < 0 ? null : this.past.subarray(best * this.cur.length, (best + 1) * this.cur.length); }
}
