// Reads the packed geometry written by tools/blender/kit.py: planar, delta coded, gzipped.
import * as THREE from 'three';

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
  let res = await fetch(url);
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

export function geometry(p, instanced) {
  const g = instanced ? new THREE.InstancedBufferGeometry() : new THREE.BufferGeometry();
  for (const k in p.attributes) g.setAttribute(k, p.attributes[k]);
  g.setIndex(p.index);
  return g;
}
