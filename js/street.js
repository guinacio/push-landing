// The street as drawn: static meshes, pools of things that move, wet ground, rain, sky.
// Nothing here knows about stops or abilities; it is told where things are and draws them.
import * as THREE from 'three';
import * as S from './shaders.js';
import { loadPack, geometry, alongZ } from './pack.js';

const LAYERS = ['white', 'mosaic', 'concrete', 'pavers', 'asphalt', 'shutter', 'windows', 'bills', 'fascia1', 'fascia2', 'pier', 'misc',
  'watch', 'movers', 'office', 'umbrella', 'seafood', 'money', 'karaoke', 'tailor', 'laundry', 'cafe', 'trade'];
const U = S.U, V4 = THREE.Vector4, corner = new THREE.Vector3();

export class Pool {                          // instanced copies of one packed mesh
  constructor(pack, cap, vert, frag, extra = {}) {
    this.g = geometry(pack, true); this.cap = cap; this.a = {};
    for (const n of ['iP', 'iQ', 'iC', 'iF']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(n, a); this.a[n] = a.array; }
    this.g.instanceCount = 0;
    this.mesh = new THREE.Mesh(this.g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: vert, fragmentShader: frag, uniforms: { ...U, uUv: { value: pack.uvBox }, uGloss: { value: .1 }, ...extra } }));
    this.mesh.frustumCulled = false; this.n = 0;
  }
  begin() { this.n = 0; }
  put(px, py, pz, s, qx, qy, qz, qw, r = 1, g = 1, b = 1, sq = 1, red = 0, past = 0, hide = 0, emit = 1) {
    if (this.n >= this.cap) return; const k = this.n++ * 4, { iP, iQ, iC, iF } = this.a;
    iP[k] = px; iP[k + 1] = py; iP[k + 2] = pz; iP[k + 3] = s; iQ[k] = qx; iQ[k + 1] = qy; iQ[k + 2] = qz; iQ[k + 3] = qw;
    iC[k] = r; iC[k + 1] = g; iC[k + 2] = b; iC[k + 3] = sq; iF[k] = red; iF[k + 1] = past; iF[k + 2] = hide; iF[k + 3] = emit;
  }
  end() { this.g.instanceCount = this.n; this.mesh.visible = this.n > 0; for (const n of ['iP', 'iQ', 'iC', 'iF']) this.g.attributes[n].needsUpdate = true; }
}

const bitmap = async (url, flip = true) => createImageBitmap(await (await fetch(url)).blob(), { imageOrientation: flip ? 'flipY' : 'none', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
const raw = (vertexShader, fragmentShader, o = {}) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader, fragmentShader, uniforms: { ...U, ...(o.uniforms || {}) }, ...Object.fromEntries(Object.entries(o).filter(([k]) => k !== 'uniforms')) });

export class Street {
  constructor(renderer, q) {
    this.r = renderer; this.q = q; this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.pools = {};
    U.uCam.value = new THREE.Vector3(); U.uFog.value = new THREE.Color(.026, .017, .030); U.uMirrorVP.value = new THREE.Matrix4();
    this.mirror = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: true });
    this.mcam = new THREE.PerspectiveCamera(); this.mcam.matrixAutoUpdate = false; this.mcam.matrixWorldAutoUpdate = false;
  }

  async load(onBytes) {
    const A = 'assets/';
    const [pack, props, meta] = await Promise.all([loadPack(A + 'street.bin', onBytes), loadPack(A + 'props.bin', onBytes), fetch(A + 'street.json').then(r => r.json())]);
    this.meta = meta; this.packs = props;
    await this.#light(A + 'tex/');
    this.#texArray(A + 'tex/' + (this.q.small ? 's-' : ''), this.q.small ? 512 : 1024, onBytes);
    const add = (m, order = 0) => { m.frustumCulled = false; m.renderOrder = order; this.scene.add(m); return m; };
    const uv = p => ({ uUv: { value: p.uvBox } });
    const sky = new THREE.BufferGeometry(); sky.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1,-1,-1, 1,-1,-1, 1,1,-1, -1,1,-1, -1,-1,1, 1,-1,1, 1,1,1, -1,1,1]), 3)); sky.setIndex([0,1,2,0,2,3, 5,4,7,5,7,6, 4,0,3,4,3,7, 1,5,6,1,6,2, 3,2,6,3,6,7, 4,5,1,4,1,0]);
    this.sky = add(new THREE.Mesh(sky, raw(S.skyVert, S.skyFrag, { side: THREE.DoubleSide, depthWrite: false })), 9);      // last of the solid things: only where nothing stands
    this.walls = add(new THREE.Mesh(geometry(pack.walls), raw(S.wallsVert, S.wallsFrag, { uniforms: { ...uv(pack.walls), uHasLm: { value: 1 } } })));
    this.relief = add(new THREE.Mesh(geometry(pack.relief), raw(S.wallsVert, S.wallsFrag, { uniforms: { ...uv(pack.relief), uHasLm: { value: 0 } } })));
    this.neon = add(new THREE.Mesh(geometry(pack.neon), raw(S.neonVert, S.neonFrag, { uniforms: uv(pack.neon) })));
    this.ground = add(new THREE.Mesh(geometry(pack.ground), raw(S.groundVert, S.groundFrag, { uniforms: uv(pack.ground) })), 1);
    this.billPack = pack.billboard; this.lines = [['walls', this.walls], ['relief', this.relief], ['neon', this.neon]].map(([n, m]) => [alongZ(pack[n]), m.geometry]);
    this.#rain(); this.#halos();
  }

  pool(name, cap, gloss = .1) {
    if (this.pools[name]) return this.pools[name];
    const person = name === 'person', p = new Pool(this.packs[name], cap, person ? S.personVert : S.propVert, S.propFrag, { uGloss: { value: gloss } });
    this.scene.add(p.mesh); return this.pools[name] = p;
  }

  blobs(cap) {                                 // contact shadows
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-.5,0,.5, .5,0,.5, .5,0,-.5, -.5,0,-.5]), 3)); g.setIndex([0,1,2,0,2,3]);
    const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iB', a);
    const m = new THREE.Mesh(g, raw(S.blobVert, S.blobFrag, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); m.frustumCulled = false; m.renderOrder = 2; this.scene.add(m);
    return this.shadow = { m, n: 0, cap, begin() { this.n = 0; }, put(x, y, z, r) { if (this.n < cap) { const k = this.n++ * 4; a.array[k] = x; a.array[k + 1] = y; a.array[k + 2] = z; a.array[k + 3] = r; } }, end() { g.instanceCount = this.n; a.needsUpdate = true; } };
  }

  async #light(dir) {
    const tex = async (f, filter) => { const t = new THREE.Texture(await bitmap(dir + f)); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = filter; t.minFilter = filter ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; };
    [U.uLmOn.value, U.uLmOff.value, U.uProbeOn.value, U.uProbeOff.value] = await Promise.all([tex('lm_on.webp', false), tex('lm_off.webp', false), tex('probe_on.png', false), tex('probe_off.png', false)]);
  }

  // One texture array for the whole street, filled as pictures arrive: a street that resolves out of the dark.
  // the graphics chip was taken away and given back empty: only these pictures are ours to bring again, three.js does the rest
  revive() { this.#texArray(...this.wall); this.paint(); }
  #texArray(dir, size, onBytes) { this.wall = [dir, size, onBytes];
    const gl = this.r.getContext(), t = gl.createTexture(), levels = Math.log2(size) + 1;
    const bind = () => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); };
    bind(); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, gl.SRGB8_ALPHA8, size, size, LAYERS.length);
    const P = gl.TEXTURE_2D_ARRAY; gl.texParameteri(P, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(P, gl.TEXTURE_WRAP_T, gl.REPEAT); gl.texParameteri(P, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(P, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    const an = gl.getExtension('EXT_texture_filter_anisotropic'); if (an) gl.texParameterf(P, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(this.q.small ? 4 : 8, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    // grey until told otherwise
    const grey = new Uint8Array(4).fill(120); const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    for (let i = 0; i < LAYERS.length; i++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, i); const v = i ? .10 : 1; gl.clearColor(v, v, v, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb); bind(); gl.generateMipmap(P);
    const tex = new THREE.DataArrayTexture(); this.r.properties.get(tex).__webglTexture = t; U.uTex.value = tex; this.r.resetState();
    this.painted = new Promise(done => { this.paint = () => Promise.all([next(), next(), next(), next(), next(), next()]).then(() => { bind(); gl.generateMipmap(P); this.r.resetState(); done(); }); });      // the pictures wait for the physics, which the street cannot start without
    const queue = LAYERS.slice(1); let dirty = false; this.pictures = 0;
    const next = async () => {
      const n = queue.shift(); if (!n) return;
      try {
        const r = await fetch(dir + n + '.webp'), b = await r.blob(); onBytes?.(b.size); const im = await createImageBitmap(b, { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
        bind(); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
        gl.texSubImage3D(P, 0, 0, 0, LAYERS.indexOf(n), size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, im); im.close(); dirty = true; this.r.resetState();
      } catch (e) { console.warn('picture', n, e.message); }
      this.pictures++; return next();
    };
    this.touch = () => { if (dirty) { dirty = false; bind(); gl.generateMipmap(P); this.r.resetState(); } };
  }

  #rain() {
    const n = this.q.small ? 1800 : 5200, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1,0,0, 1,0,0, 1,1,0, -1,1,0]), 3)); g.setIndex([0,1,2,0,2,3]);
    const a = new Float32Array(n * 4); for (let i = 0; i < a.length; i++) a[i] = Math.random(); g.setAttribute('iR', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = n;
    this.dry = new V4(0, 0, 0, 0);
    this.rain = new THREE.Mesh(g, raw(S.rainVert, S.rainFrag, { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uDry: { value: this.dry } } })); this.rain.frustumCulled = false; this.rain.renderOrder = 6; this.scene.add(this.rain);
  }

  #halos() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1,-1,0, 1,-1,0, 1,1,0, -1,1,0]), 3)); g.setIndex([0,1,2,0,2,3]);
    const L = this.meta.signs, a = [], k = []; for (const [sid, p, c, s] of L) { a.push(...p, s); k.push(...c, sid); }
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(a), 4)); g.setAttribute('iK', new THREE.InstancedBufferAttribute(new Float32Array(k), 4)); g.instanceCount = L.length;
    this.halo = new THREE.Mesh(g, raw(S.haloVert, S.haloFrag, { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); this.halo.frustumCulled = false; this.halo.renderOrder = 5; this.scene.add(this.halo);
  }

  size(w, h) { const k = this.q.mirror; this.mirror.setSize(Math.max(64, Math.round(w * k)), Math.max(64, Math.round(h * k))); }

  // Draw only the stretch of street that is inside this camera's view.
  see(cam) {
    const o = cam.position, side = this.lines.reduce((a, [l]) => Math.max(a, l.side), 0); let z0 = o.z, z1 = o.z;
    for (const x of [-1, 1]) for (const y of [-1, 1]) { const d = corner.set(x, y, .5).applyMatrix4(cam.projectionMatrixInverse).transformDirection(cam.matrixWorld), far = d.x ? Math.min(400, Math.max(0, (Math.sign(d.x) * side - o.x) / d.x)) : 400, z = o.z + d.z * far; z0 = Math.max(z0, z); z1 = Math.min(z1, z); }
    for (const [l, g] of this.lines) g.setDrawRange(...l.range(z0, z1));
  }

  // Flip the world through the wet ground and draw it again.
  reflect(cam) {
    const m = this.mcam, F = Street.F ||= new THREE.Matrix4().makeScale(1, -1, 1);
    m.projectionMatrix.copy(cam.projectionMatrix); m.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
    m.matrixWorldInverse.multiplyMatrices(cam.matrixWorldInverse, F); m.matrixWorld.copy(m.matrixWorldInverse).invert();
    U.uMirrorVP.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);      // sample where the mirrored point lands
    const hide = [this.ground, this.rain, this.shadow?.m]; for (const o of hide) if (o) o.visible = false;
    const cy = U.uCam.value.y; U.uCam.value.y = -cy; for (const o of this.scene.children) if (o.material.side === THREE.FrontSide) { o.material.side = THREE.BackSide; o.userData.f = 1; }
    this.r.setRenderTarget(this.mirror); this.r.clear(); this.r.render(this.scene, m);
    for (const o of this.scene.children) if (o.userData.f) { o.material.side = THREE.FrontSide; o.userData.f = 0; }
    U.uCam.value.y = cy; for (const o of hide) if (o) o.visible = true;
  }
}
