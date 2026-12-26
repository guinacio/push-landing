// Where a pavement can be walked. Every route begins and ends out of sight: up a lit staircase or round a corner.
// A route is a table of points .2 m apart, so "how far along" is the only thing a walker has to know.
export const stride = v => Math.min(2.2, Math.max(.72, .62 + .52 * Math.abs(v)));        // metres covered in two steps, by somebody 1.70 tall
const STEP = .2, BODY = .30, WALL = 6.2;
export const HOMES = [3.95, 4.62, 5.30];                 // three lanes: by the kerb, the middle, under the canopies
// what stands in the way, as [z near, z far, x from, x to], both measured away from the middle of the road
const LEFT = [[4.55, 4.65, 3.1, 4.4], [13.2, 13.6, 3.65, 3.85], [14.1, 14.3, 3.66, 3.84], [15.4, 19.9, 5.35, 6.2], [20.2, 21.8, 4.3, 5.2], [32.4, 32.8, 5.2, 5.4], [36.4, 37, 4.05, 4.65], [41, 41.9, 5.25, 6.2], [43.5, 44.1, 5.5, 6.2], [43.7, 44.3, 3.57, 4.13],
  [45.9, 53.8, 4.95, 6.2], [50.4, 50.8, 3.85, 4.05], [54.1, 54.3, 3.66, 3.84], [55.6, 60.9, 5.35, 6.2], [62, 63.2, 4.1, 4.85], [67.3, 69.2, 4.55, 5.1], [71.4, 71.8, 4.25, 4.45], [81.1, 81.5, 4.5, 4.7], [84.3, 84.9, 3.57, 4.13], [85.7, 91, 5.35, 6.2], [94.9, 95.1, 3.66, 3.84], [95.4, 100.6, 5.35, 6.2]];
const RIGHT = [[16.1, 16.5, 5.4, 5.7], [16.9, 21.9, 3.9, 6.2, 1], [24, 24.6, 3.57, 4.13], [26.6, 30.1, 5.35, 6.2], [34.2, 34.4, 3.66, 3.84], [36, 36.4, 5.15, 5.35], [45.3, 45.5, 3.1, 4.4], [63.9, 64.5, 3.57, 4.13], [70.6, 71.2, 5.65, 6.2], [74.3, 74.5, 3.66, 3.84], [76, 81.2, 5.35, 6.2], [77.7, 78.9, 4.3, 5], [82.7, 84.1, 5, 6.2], [86, 88, 5.55, 6.2], [91.4, 91.8, 3.9, 4.1], [96.4, 101.6, 5.35, 6.2]];
function clear(side, k, z) {                              // the nearest free place to this lane's own
  let x = HOMES[k]; for (const [z0, z1, a, b, road] of side < 0 ? LEFT : RIGHT) if (z > z0 - .8 && z < z1 + .8 && x > a - BODY && x < b + BODY) { const lo = a - BODY - (road ? (2 - k) * .36 : 0), hi = b + BODY; x = road || (lo > 3.8 && (x - lo < hi - x || hi > 5.95)) ? lo : hi; } return x;
}
// ends: 'stair' at z, or 'corner' at z; pad is time spent out of sight, in metres
export function route(side, k, a, b, len = 0) {
  const raw = [], line = (x0, z0, x1, z1) => { const n = Math.ceil(Math.hypot(x1 - x0, z1 - z0) / .1); for (let i = 0; i < n; i++) raw.push([x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n]); };
  const far = e => e.corner ? 21 : 9.4, za = a.z, zb = b.z; line(side * far(a), za, side * clear(side, k, -za), za);
  for (let z = za; z > zb; z -= .1) raw.push([side * clear(side, k, -z), z]); line(side * clear(side, k, -zb), zb, side * far(b), zb); raw.push([side * far(b), zb]);
  // people cut corners and see an obstacle coming
  let p = raw; for (let r = 0; r < 2; r++) p = p.map((q, i) => { let x = 0, z = 0; const w = Math.min(7, i, p.length - 1 - i); for (let j = -w; j <= w; j++) { x += p[i + j][0]; z += p[i + j][1]; } return [x / (2 * w + 1), z / (2 * w + 1)]; });
  const X = [p[0][0]], Z = [p[0][1]]; let acc = 0; for (let i = 1; i < p.length; i++) { let [x0, z0] = p[i - 1]; const [x1, z1] = p[i]; let d = Math.hypot(x1 - x0, z1 - z0); while (acc + d >= STEP) { const f = (STEP - acc) / d; x0 += (x1 - x0) * f; z0 += (z1 - z0) * f; X.push(x0); Z.push(z0); d = Math.hypot(x1 - x0, z1 - z0); acc = 0; } acc += d; }
  const walk = (X.length - 1) * STEP; return { side, k, X, Z, walk, len: Math.max(walk, len) };
}
export function at(r, d, out) {                           // d wraps; whatever is left over after the last point is spent indoors
  const u = Math.min(r.walk - 1e-6, ((d % r.len) + r.len) % r.len) / STEP, i = Math.floor(u), f = u - i; out.x = r.X[i] + (r.X[i + 1] - r.X[i]) * f; out.z = r.Z[i] + (r.Z[i + 1] - r.Z[i]) * f; return out;
}
export function along(r, z, dir) {                        // how far along you are when you are level with z, a step further on
  let i = 0, best = 1e9; for (let j = 0; j < r.Z.length; j++) { if (Math.abs(r.X[j]) > 5.6) continue; const e = Math.abs(r.Z[j] - z); if (e < best) { best = e; i = j; } } return i * STEP;
}
export function ground(x, z) {
  const a = Math.abs(x); if (a < WALL) return .14 * Math.min(1, Math.max(0, (a - 3.32) / .12)); if (z > -4 || z < -104) return .14 * Math.max(0, 1 - (a - WALL) / .2); return .14 + Math.max(0, a - 6.42) * .643;
}
