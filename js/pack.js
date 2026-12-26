// Reads the packed geometry written by tools/blender/kit.py: planar, delta coded, gzipped.
import * as THREE from 'three';
import { get } from './get.js';

export async function gunzip(res) {
  if (!res.ok) throw new Error(res.status + ' ' + res.url);
  return new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

function unplane(src, n, k) {                       // undo the transpose and the running difference
  const out = new src.constructor(n * k);
  for (let c = 0; c < k; c++) { let v = 0; for (let i = 0, s = c * n; i < n; i++) { v += src[s + i]; out[i * k + c] = v; v = out[i * k + c]; } }
  return out;
}

export async function loadPack(url, onBytes) {
  let res = await get(url);
  if (onBytes && res.body) {
    const [a, b] = res.body.tee();
    (async () => { const r = a.getReader(); for (;;) { const { done, value } = await r.read(); if (done) break; onBytes(value.length); } })();
    res = new Response(b);
  }
  const buf = await gunzip(res), len = new DataView(buf).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))), base = 4 + len, out = {};
  for (const h of head) {
    const get = (T, [o, b], k) => unplane(new T(buf, base + o, b / T.BYTES_PER_ELEMENT), h.n, k);
    const q = get(Uint16Array, h.pos, 3), pos = new Float32Array(h.n * 3);
    for (let i = 0; i < pos.length; i++) pos[i] = h.lo[i % 3] + q[i] / 65535 * h.ext[i % 3];
    const quads = h.n / 4, idx = new Uint32Array(quads * 6);
    for (let i = 0, v = 0, j = 0; i < quads; i++, v += 4) { idx[j++] = v; idx[j++] = v + 1; idx[j++] = v + 2; idx[j++] = v; idx[j++] = v + 2; idx[j++] = v + 3; }
    const at = {
      position: new THREE.BufferAttribute(pos, 3),
      nor: new THREE.BufferAttribute(get(Int8Array, h.nor, 2), 2, true),
      uv: new THREE.BufferAttribute(get(Uint16Array, h.uv, 2), 2, true),
      col: new THREE.BufferAttribute(get(Uint8Array, h.col, 4), 4, true),
      ks: new THREE.BufferAttribute(get(Uint8Array, h.ks, 2), 2, false),
    };
    at.uv1 = h.uv1 ? new THREE.BufferAttribute(get(Uint16Array, h.uv1, 2), 2, true) : at.uv;
    out[h.name] = { attributes: at, index: new THREE.BufferAttribute(idx, 1), uvBox: new THREE.Vector4(...h.ulo, ...h.ue), n: h.n };
  }
  return out;
}

// The street is one long line, so its quads are put in order of their far end. Then "what this camera can see"
// is one stretch of the index buffer, and it is drawn nearest first.
const STEP = 2.5;
export function alongZ(p) {
  const pos = p.attributes.position.array, quads = p.n / 4, far = new Float32Array(quads), near = new Float32Array(quads); let lo = 1e9, hi = -1e9, side = 0;
  for (let q = 0; q < quads; q++) { let a = 1e9, b = -1e9; for (let v = q * 12; v < q * 12 + 12; v += 3) { const z = pos[v + 2]; if (z < a) a = z; if (z > b) b = z; side = Math.max(side, Math.abs(pos[v])); } far[q] = a; near[q] = b; lo = Math.min(lo, a); hi = Math.max(hi, a); }
  const n = Math.floor((hi - lo) / STEP) + 1, at = new Uint32Array(n + 1), reach = new Float32Array(n).fill(-1e9), slot = q => Math.floor((hi - far[q]) / STEP);
  for (let q = 0; q < quads; q++) { const s = slot(q); at[s + 1]++; if (near[q] > reach[s]) reach[s] = near[q]; } for (let i = 0; i < n; i++) at[i + 1] += at[i];
  const idx = p.index.array, put = at.slice(); for (let q = 0, j; q < quads; q++) { const v = q * 4; j = put[slot(q)]++ * 6; idx[j] = v; idx[j + 1] = v + 1; idx[j + 2] = v + 2; idx[j + 3] = v; idx[j + 4] = v + 2; idx[j + 5] = v + 3; }
  // the part of the index that can matter between z0 (near) and z1 (far)
  return { side, range(z0, z1) { const a = Math.min(n - 1, Math.max(0, Math.floor((hi - z0) / STEP))); let b = n - 1; while (b > a && reach[b] < z1) b--; return [at[a] * 6, (at[b + 1] - at[a]) * 6]; } };
}

export function geometry(p, instanced) {
  const g = instanced ? new THREE.InstancedBufferGeometry() : new THREE.BufferGeometry();
  for (const k in p.attributes) g.setAttribute(k, p.attributes[k]);
  g.setIndex(p.index);
  return g;
}
