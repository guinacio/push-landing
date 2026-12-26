// Where a pavement can be walked. Every route begins and ends out of sight: up a lit staircase or round a corner.
// A route is a table of points .2 m apart, so "how far along" is the only thing a walker has to know.
export const stride = v => Math.min(2.2, Math.max(.72, .62 + .52 * Math.abs(v)));        // metres covered in two steps, by somebody 1.70 tall
const STEP = .2, BODY = .30, WALL = 6.2;
export const HOMES = [3.95, 4.62, 5.30];                 // three lanes: by the kerb, the middle, under the canopies
// what stands in the way, as [z near, z far, x from, x to], both measured away from the middle of the road
const LEFT = [[4.55, 4.65, 3.1, 4.4], [13.2, 13.6, 3.65, 3.85], [14.1, 14.3, 3.66, 3.84], [15.4, 19.9, 5.35, 6.2], [20.2, 21.8, 4.3, 5.2], [32.4, 32.8, 5.2, 5.4], [36.4, 37, 4.05, 4.65], [41, 41.9, 5.25, 6.2], [43.5, 44.1, 5.5, 6.2], [43.7, 44.3, 3.57, 4.13],
  [45.9, 53.8, 4.95, 6.2], [50.4, 50.8, 3.85, 4.05], [54.1, 54.3, 3.66, 3.84], [55.6, 60.9, 5.35, 6.2], [62, 63.2, 4.1, 4.85], [67.3, 69.2, 4.55, 5.1], [71.4, 71.8, 4.25, 4.45], [81.1, 81.5, 4.5, 4.7], [84.3, 84.9, 3.57, 4.13], [85.7, 91, 5.35, 6.2], [94.9, 95.1, 3.66, 3.84], [95.4, 100.6, 5.35, 6.2]];
const RIGHT = [[16.1, 16.5, 5.4, 5.7], [16.9, 21.9, 3.9, 6.2, 1], [24, 24.6, 3.57, 4.13], [26.6, 30.1, 5.35, 6.2], [34.2, 34.4, 3.66, 3.84], [36, 36.4, 5.15, 5.35], [45.3, 45.5, 3.1, 4.4], [63.9, 64.5, 3.57, 4.13], [70.6, 71.2, 5.65, 6.2], [74.3, 74.5, 3.66, 3.84], [76, 81.2, 5.35, 6.2], [77.7, 78.9, 4.3, 5], [82.7, 84.1, 5, 6.2], [86, 88, 5.55, 6.2], [91.4, 91.8, 3.9, 4.1], [96.4, 101.6, 5.35, 6.2]];
// is somebody standing in a thing that is there?
export const blocked = (x, z) => { const a = Math.abs(x); return (x < 0 ? LEFT : RIGHT).some(([z0, z1, p, q]) => -z > z0 && -z < z1 && a > p && a < q); };
// Worked out once for the whole pavement: the way that strays least from the lane and turns least, never closer than a body to anything.
const DZ = .1, DX = .05, X0 = 2.7, NX = 66, NZ = 1100, ways = {};
function way(side, k) {
  const cost = new Float32Array(NX), next = new Float32Array(NX), from = new Int8Array(NX * NZ), out = new Float32Array(NZ), L = side < 0 ? LEFT : RIGHT;
  for (let i = 0; i < NZ; i++) {
    const near = L.filter(([a, b]) => i * DZ > a - BODY && i * DZ < b + BODY); for (let j = 0; j < NX; j++) {
      const x = X0 + j * DX; let best = 1e9, w = 0; for (let e = -2; e <= 2; e++) { const c = (cost[j + e] ?? 1e9) + Math.abs(e) * DX; if (c < best) { best = c; w = e; } } from[i * NX + j] = w;
      next[j] = best + Math.abs(x - HOMES[k]) * .06 + (x < 3.6 ? .1 : 0) + (near.some(([, , a, b, road]) => x > a - BODY - (road ? (2 - k) * .36 : 0) && x < b + BODY) ? 50 : 0); } cost.set(next);
  }
  let j = cost.indexOf(Math.min(...cost)); for (let i = NZ - 1; i >= 0; i--) { out[i] = X0 + j * DX; j += from[i * NX + j]; } return out;
}
export function clear(side, k, z) { const W = ways[side * 4 + k] ||= way(side, k), u = Math.min(NZ - 1.001, Math.max(0, z / DZ)), i = Math.floor(u); return W[i] + (W[i + 1] - W[i]) * (u - i); }
// Is there room for a child on the far side of whoever walks here? 1 there is, 0 there is not, and no step in between.
const wide = {};
export function abreast(side, k, z) {
  const W = wide[side * 4 + k] ||= (() => { const L = side < 0 ? LEFT : RIGHT, full = new Float32Array(NZ), out = new Float32Array(NZ); for (let i = 0; i < NZ; i++) for (let e = -18; e <= 18; e++) { const x = clear(side, k, (i + e) * DZ) + .4; if (L.some(([a, b, p, q]) => (i + e) * DZ > a && (i + e) * DZ < b && x > p - .2 && x < q + .2)) full[i] = 1; }
    for (let i = 0; i < NZ; i++) { let s = 0, n = 0; for (let e = -17; e <= 17; e++) { const w = 1 + Math.cos(e / 18 * Math.PI); s += w * (full[Math.min(NZ - 1, Math.max(0, i + e))]); n += w; } out[i] = 1 - s / n; } return out; })();
  const u = Math.min(NZ - 1.001, Math.max(0, z / DZ)), i = Math.floor(u); return W[i] + (W[i + 1] - W[i]) * (u - i);
}
// Somebody at x would like to be `by` further from the road: how much of that is there room for? Fades in and out along the pavement and across it, so nobody is stopped short.
export function room(x, z, by) {
  const a = Math.abs(x), ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  for (const [z0, z1, p, q] of x < 0 ? LEFT : RIGHT) { const near = 1 - Math.max(z0 + z, -z - z1, 0) / .8; if (near <= 0) continue; const most = by > 0 ? a < p - .12 ? Math.min(by, p - .12 - a) : by * ease((a - q + .3) / .6) : a > q + .12 ? Math.max(by, q + .12 - a) : by * ease((p - a + .3) / .6); by += (most - by) * ease(near * 2); } return by;
}
// ends: 'stair' at z, or 'corner' at z; pad is time spent out of sight, in metres
export function route(side, k, a, b, len = 0) {
  const raw = [], line = (x0, z0, x1, z1) => { const n = Math.ceil(Math.hypot(x1 - x0, z1 - z0) / .1); for (let i = 0; i < n; i++) raw.push([x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n]); };
  const far = e => e.corner ? 21 : 9.4, za = a.z, zb = b.z; line(side * far(a), za, side * clear(side, k, -za), za);
  for (let z = za; z > zb; z -= .1) raw.push([side * clear(side, k, -z), z]); line(side * clear(side, k, -zb), zb, side * far(b), zb); raw.push([side * far(b), zb]);
  const r = trace(raw); return { ...r, side, k, len: Math.max(r.walk, len) };
}
// a rough line of points made into a way somebody would walk, and its length
export function trace(raw) {
  // people cut corners and see an obstacle coming
  let p = raw; for (let r = 0; r < 2; r++) p = p.map((q, i) => { let x = 0, z = 0; const w = Math.min(7, i, p.length - 1 - i); for (let j = -w; j <= w; j++) { x += p[i + j][0]; z += p[i + j][1]; } return [x / (2 * w + 1), z / (2 * w + 1)]; });
  const C = [0]; for (let i = 1; i < p.length; i++) C.push(C[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); const all = Math.max(1e-4, C.at(-1)), n = Math.max(1, Math.round(all / STEP)), step = all / n, X = [], Z = [];
  for (let i = 0, j = 0; i <= n; i++) { const d = i * step; while (j < p.length - 2 && C[j + 1] < d) j++; const q = p[Math.min(j + 1, p.length - 1)], f = Math.min(1, (d - C[j]) / ((C[j + 1] - C[j]) || 1)); X.push(p[j][0] + (q[0] - p[j][0]) * f); Z.push(p[j][1] + (q[1] - p[j][1]) * f); }
  return { X, Z, step, walk: all, len: all + 1 };
}
export function at(r, d, out) {                           // d wraps; whatever is left over after the last point is spent indoors
  const u = Math.min(r.walk - 1e-6, ((d % r.len) + r.len) % r.len) / r.step, i = Math.floor(u), f = u - i; out.x = r.X[i] + (r.X[i + 1] - r.X[i]) * f; out.z = r.Z[i] + (r.Z[i + 1] - r.Z[i]) * f; return out;
}
export function along(r, z, dir) {                        // how far along you are when you are level with z, a step further on
  let i = 0, best = 1e9; for (let j = 0; j < r.Z.length; j++) { if (Math.abs(r.X[j]) > 5.6) continue; const e = Math.abs(r.Z[j] - z); if (e < best) { best = e; i = j; } } return i * r.step;
}
export function ground(x, z) {
  const a = Math.abs(x); if (a < WALL) return .14 * Math.min(1, Math.max(0, (a - 3.32) / .12)); if (z > -4 || z < -104) return .14 * Math.max(0, 1 - (a - WALL) / .2); return .14 + Math.max(0, a - 6.42) * .643;
}
