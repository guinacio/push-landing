"""Mesh builder for the street. Runs inside Blender.

Everything static becomes quads and triangles in numpy arrays with:
  pos, normal, uv0 (tiled or atlas, picks a texture-array layer), tint, emit, uv1 (lightmap).
The same arrays are handed to Blender for the light bake and written to disk for the page,
so what is baked and what is drawn can never drift apart.
World: X across (left is negative), Y down the street, Z up. Exported as glTF-style Y-up, street along -Z.
"""
import json, math, random, gzip, struct
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

LAYERS = ["white", "mosaic", "concrete", "pavers", "asphalt", "shutter", "windows", "bills",
          "fascia1", "fascia2", "pier", "misc",
          "watch", "movers", "office", "umbrella", "seafood", "money", "karaoke", "tailor", "laundry", "cafe", "trade"]
L = {n: i for i, n in enumerate(LAYERS)}
TILE = {"mosaic": 1.25, "concrete": 4.0, "pavers": 2.2, "asphalt": 4.0, "shutter": 2.4, "bills": 2.0, "white": 1.0}


class Mesh:
    """One draw call. Faces are quads (a,b,c,d counter-clockwise from the front) or fans."""
    def __init__(self, name, lightmap=True):
        self.name, self.lm = name, lightmap
        self.P, self.N, self.U, self.C, self.E, self.K, self.S, self.I, self.R = [], [], [], [], [], [], [], [], []
        self.n = 0

    def quad(self, a, b, c, d, mat="white", col=(1, 1, 1), emit=0.0, uv=None, dens=None, sid=0, normals=None):
        a, b, c, d = map(Vector, (a, b, c, d))
        n = (b - a).cross(d - a)
        if n.length < 1e-10: n = (c - b).cross(d - b)
        if n.length < 1e-10: return
        n.normalize()
        w, h = max((b - a).length, (c - d).length), max((d - a).length, (c - b).length)
        if uv is None:
            t = TILE.get(mat, 1.0)
            ax = max(range(3), key=lambda i: abs(n[i]))
            f = {0: lambda p: (p.y / t, p.z / t), 1: lambda p: (p.x / t, p.z / t), 2: lambda p: (p.x / t, p.y / t)}[ax]
            uv = [f(p) for p in (a, b, c, d)]
        elif len(uv) == 4 and not hasattr(uv[0], "__len__"):
            u0, v0, u1, v1 = uv
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        self.P += [tuple(a), tuple(b), tuple(c), tuple(d)]
        self.N += normals or [tuple(n)] * 4
        self.U += uv
        self.C += [col] * 4
        self.E += [emit] * 4
        self.K += [L[mat]] * 4
        self.S += [sid] * 4
        i = self.n
        self.I += [i, i + 1, i + 2, i, i + 2, i + 3]
        if self.lm:
            if dens is None: dens = zone_density((a + c) / 2, w * h)
            self.R.append((i, w, h, dens))
        self.n += 4

    def box(self, c, s, mat="white", col=(1, 1, 1), emit=0.0, faces="xXyYzZ", rz=0.0, uv=None, dens=None, sid=0):
        x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
        cr, sr = math.cos(rz), math.sin(rz)
        def p(i, j, k):
            X, Y = i * x, j * y
            return (c[0] + X * cr - Y * sr, c[1] + X * sr + Y * cr, c[2] + k * z)
        F = {"x": (p(-1, 1, -1), p(-1, -1, -1), p(-1, -1, 1), p(-1, 1, 1)),
             "X": (p(1, -1, -1), p(1, 1, -1), p(1, 1, 1), p(1, -1, 1)),
             "y": (p(-1, -1, -1), p(1, -1, -1), p(1, -1, 1), p(-1, -1, 1)),
             "Y": (p(1, 1, -1), p(-1, 1, -1), p(-1, 1, 1), p(1, 1, 1)),
             "z": (p(-1, 1, -1), p(1, 1, -1), p(1, -1, -1), p(-1, -1, -1)),
             "Z": (p(-1, -1, 1), p(1, -1, 1), p(1, 1, 1), p(-1, 1, 1))}
        for f in faces: self.quad(*F[f], mat=mat, col=col, emit=emit, uv=uv, dens=dens, sid=sid)

    def tube(self, pts, r, col=(1, 1, 1), emit=0.0, closed=False, sides=4, mat="white", sid=0, dens=None, up=None):
        pts = [Vector(p) for p in pts]
        m = len(pts)
        if m < 2: return
        # The first ring is squared to the world, or to `up`. After that the frame is carried along the path
        # (parallel transport), so a tube never twists on itself as it turns through the vertical.
        T, K = [], []
        for i, p in enumerate(pts):
            prv = pts[i - 1] if (i > 0 or closed) else p
            nxt = pts[(i + 1) % m] if (i < m - 1 or closed) else p
            t = nxt - prv
            if t.length < 1e-9: t = Vector((0, 0, 1))
            T.append(t.normalized())
            # keep the tube's width through corners
            k = 1.0
            if (i > 0 or closed) and (i < m - 1 or closed):
                d1, d2 = p - prv, nxt - p
                if d1.length > 1e-9 and d2.length > 1e-9:
                    k = min(1.6, 1 / max(0.6, math.cos(d1.angle(d2) / 2)))
            K.append(k)
        def square(t, s):
            s = s - t * s.dot(t)
            return s.normalized() if s.length > 1e-6 else t.cross(Vector((0.3, 1, 0.2))).normalized()
        def carry(s, a, b): return square(b, a.rotation_difference(b) @ s)
        S = [square(T[0], T[0].cross(up and Vector(up) or (Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0)))))]
        for a, b in zip(T, T[1:]): S.append(square(b, b.cross(Vector(up))) if up else carry(S[-1], a, b))
        roll, turn = 0.0, 0
        if closed and not up:       # coming back round: whole sides are taken up by the last band, the rest is spread evenly
            e, step = carry(S[-1], T[-1], T[0]), math.tau / sides
            roll = math.atan2(e.cross(S[0]).dot(T[0]), e.dot(S[0])); turn = round(roll / step); roll -= step * turn
        rings = []
        for i, (p, t, s, k) in enumerate(zip(pts, T, S, K)):
            v = t.cross(s); o = roll * i / m
            rings.append([(p + (s * math.cos(q) + v * math.sin(q)) * r * k, tuple(s * math.cos(q) + v * math.sin(q)))
                          for q in [math.tau * j / sides + math.pi / sides + o for j in range(sides)]])
        for i in range(m if closed else m - 1):
            A, B = rings[i], rings[(i + 1) % m]
            if i == m - 1: B = [B[(j - turn) % sides] for j in range(sides)]
            for j in range(sides):
                k = (j + 1) % sides
                self.quad(A[j][0], A[k][0], B[k][0], B[j][0], mat=mat, col=col, emit=emit, sid=sid, dens=dens,
                          uv=[(0.5, 0.5)] * 4, normals=[A[j][1], A[k][1], B[k][1], B[j][1]])

    def cyl(self, a, b, r, r2=None, sides=8, mat="white", col=(1, 1, 1), emit=0.0, cap=False, sid=0, dens=None, uvw=None):
        a, b = Vector(a), Vector(b); r2 = r if r2 is None else r2
        t = (b - a).normalized(); s = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized(); v = t.cross(s)
        d = [s * math.cos(math.tau * j / sides) + v * math.sin(math.tau * j / sides) for j in range(sides)]
        for j in range(sides):
            k = (j + 1) % sides
            uv = [(j / sides, 0), ((j + 1) / sides, 0), ((j + 1) / sides, 1), (j / sides, 1)] if uvw else [(0.5, 0.5)] * 4
            self.quad(a + d[j] * r, a + d[k] * r, b + d[k] * r2, b + d[j] * r2, mat=mat, col=col, emit=emit, sid=sid,
                      dens=dens, uv=uv, normals=[tuple(d[j]), tuple(d[k]), tuple(d[k]), tuple(d[j])])
        if cap:
            for (o, rr, sgn) in ((a, r, -1), (b, r2, 1)):
                if rr < 1e-4: continue
                for j in range(0, sides, 2):
                    p = [o + d[(j + q) % sides] * rr for q in range(3)]
                    q4 = [o, *p] if sgn > 0 else [o, *reversed(p)]
                    self.quad(*q4, mat=mat, col=col, emit=emit, sid=sid, dens=dens, uv=[(0.5, 0.5)] * 4)

    def fill(self, contours, at, mat="white", col=(1, 1, 1), emit=0.0, sid=0):
        """Flat filled glyph. `at` maps (x, y) in glyph space to a world point."""
        if not contours: return
        loops = [[Vector((x, y, 0)) for x, y in c] for c in contours]
        flat = [p for l in loops for p in l]
        x0, y0 = min(p.x for p in flat), min(p.y for p in flat); w, h = max(p.x for p in flat) - x0, max(p.y for p in flat) - y0
        first, st, lm = self.n, [], self.lm; self.lm = False      # one light patch for the whole shape: a patch per sliver catches nothing
        for t in tessellate_polygon(loops):
            p = [flat[i] for i in t]
            if (p[1] - p[0]).cross(p[2] - p[0]).z < 0: p.reverse()
            a, b, c = [Vector(at(q.x, q.y)) for q in p]; n = self.n
            self.quad(a, b, c, c, mat=mat, col=col, emit=emit, sid=sid)
            if self.n > n: st += [((q.x - x0) / w, (q.y - y0) / h) for q in (*p, p[2])]
        self.lm = lm
        if lm and st:
            o = Vector(at(x0, y0)); self.R.append((first, (Vector(at(x0 + w, y0)) - o).length, (Vector(at(x0, y0 + h)) - o).length, 16, st))

    def arrays(self):
        return dict(P=np.array(self.P, np.float32), N=np.array(self.N, np.float32), U=np.array(self.U, np.float32),
                    C=np.array(self.C, np.float32), E=np.array(self.E, np.float32), K=np.array(self.K, np.float32),
                    S=np.array(self.S, np.float32), I=np.array(self.I, np.uint32))


def zone_density(c, area):
    """Lightmap texels per metre: generous where the camera stands and plays, thrifty upstairs."""
    if c.z < 0.2: return 20 if abs(c.x) < 6.4 else 6
    if c.z < 4.4: return 15 if area > 0.05 else 5
    return 6 if area > 0.4 else 2.5


def pack(meshes, size, scale=1.0):
    """Shelf-pack every quad of every mesh into one lightmap. Returns uv1 per mesh."""
    rects = []
    for mi, m in enumerate(meshes):
        for (i, w, h, d, *st) in m.R:         # st: where each vertex sits in the patch, when it is more than one quad
            least = 5 if st else 2; pw, ph = max(least, round(w * d * scale)), max(least, round(h * d * scale))
            rects.append((ph, pw, mi, i, False, *st) if ph <= pw else (pw, ph, mi, i, True, *st))
    rects.sort(key=lambda r: (-r[0], -r[1]))
    uv = [np.zeros((m.n, 2), np.float32) for m in meshes]
    x = y = 1; shelf = 0
    for (h, w, mi, i, rot, *st) in rects:
        w = min(w, size - 2)
        if x + w + 1 > size: x, y, shelf = 1, y + shelf + 1, 0
        shelf = max(shelf, h)
        if y + h + 1 > size: return None
        e = 0.5
        a = [(x + e, y + e), (x + w - e, y + e), (x + w - e, y + h - e), (x + e, y + h - e)]
        if rot: a = [a[0], a[3], a[2], a[1]]
        if st:
            for k, (s, t) in enumerate(st[0]): uv[mi][i + k] = [(a[0][q] + (a[1][q] - a[0][q]) * s + (a[3][q] - a[0][q]) * t) / size for q in (0, 1)]
        else:
            for k in range(4): uv[mi][i + k] = (a[k][0] / size, a[k][1] / size)
        x += w + 1
    return uv, (y + shelf) / size


def pack_fit(meshes, size):
    s = 1.0
    while True:
        r = pack(meshes, size, s)
        if r: return r[0], s, r[1]
        s *= 0.95


# ---------------------------------------------------------------- writing

def oct_enc(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
    o = n[:, :2].copy(); m = n[:, 2] < 0
    s = np.where(o >= 0, 1.0, -1.0)
    o[m] = ((1 - np.abs(n[:, [1, 0]])) * s)[m]
    return np.clip(np.round(o * 127), -127, 127).astype(np.int8)


def yup(p):
    return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)


def write_pack(path, items):
    """items: list of (Mesh, uv1 or None, extra meta). Struct-of-arrays, delta coded, gzipped."""
    head, body, off = [], [], 0
    def put(a, delta=0):
        nonlocal off
        if delta:
            a = a.reshape(-1, delta); a = np.concatenate([a[:1], np.diff(a.astype(np.int64), axis=0).astype(a.dtype)])
            a = a.T  # planar compresses far better
        b = np.ascontiguousarray(a).tobytes(); r = [off, len(b)]
        body.append(b); off += len(b)
        pad = (-off) % 4
        if pad: body.append(b"\0" * pad); off += pad
        return r
    for m, uv1, meta in items:
        a = m.arrays()
        P = yup(a["P"]); lo, hi = P.min(0), P.max(0); ext = np.maximum(hi - lo, 1e-5)
        q = np.round((P - lo) / ext * 65535).astype(np.uint16)
        U = a["U"]; ulo, uhi = U.min(0), U.max(0); ue = np.maximum(uhi - ulo, 1e-6)
        h = dict(name=m.name, n=int(m.n), lo=lo.tolist(), ext=ext.tolist(), ulo=ulo.tolist(), ue=ue.tolist(), **meta)
        h["pos"] = put(q, 3)
        h["nor"] = put(oct_enc(yup(a["N"])), 2)
        h["uv"] = put(np.round((U - ulo) / ue * 65535).astype(np.uint16), 2)
        c = np.concatenate([np.clip(a["C"], 0, 1), np.clip(a["E"][:, None] / 8, 0, 1)], 1)
        h["col"] = put(np.round(c * 255).astype(np.uint8), 4)
        ks = np.stack([a["K"], a["S"]], 1).astype(np.uint8)
        h["ks"] = put(ks, 2)
        if uv1 is not None: h["uv1"] = put(np.round(uv1 * 65535).astype(np.uint16), 2)
        tri = a["I"]
        quads = (tri.size == m.n // 4 * 6)
        assert quads
        head.append(h)
    j = json.dumps(head, separators=(",", ":")).encode()
    j += b" " * ((-len(j)) % 4)
    raw = struct.pack("<I", len(j)) + j + b"".join(body)
    with open(path, "wb") as f: f.write(gzip.compress(raw, 9, mtime=0))
    return len(raw)
