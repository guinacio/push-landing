"""More of the street: things that drive past, sit, lean, get pushed, and glow at shop doors.
Every function returns a kit.Mesh standing on the ground at its footprint centre, front toward -Y.

    from extras import EXTRAS        # inside Blender, with this folder on sys.path
    props += EXTRAS()

settle() finishes each mesh: soft normals across shallow edges, every face wound outward, and the shade that
objects cast on themselves worked into the tint, because the page lights moving things without shadows.
Windows are holes. What looks like glass is the far side's inner face, which is culled from outside.
"""
import math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Mesh

V = Vector
UV = [(.5, .5)] * 4
BLK, RUB, CHR = (.018, .018, .020), (.030, .030, .032), (.66, .68, .70)


# ------------------------------------------------------------------ builders

def table(*p):
    """Piecewise-linear lookup from (key, value) pairs."""
    k, v = [a for a, _ in p], [b for _, b in p]
    return lambda x: float(np.interp(x, k, v))

def mix(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
def dim(c, k): return tuple(v * k for v in c)

def face(m, p, out=None, col=(1, 1, 1), emit=0.0, sid=0):
    """Triangle or quad whose visible side looks along `out`."""
    p = [V(q) for q in p]
    if len(p) == 3: p.append(p[2])
    if out is not None and (p[2] - p[0]).cross(p[3] - p[1]).dot(V(out)) < 0: p = [p[0], p[2], p[1], p[1]] if p[3] == p[2] else [p[0], p[3], p[2], p[1]]
    m.quad(*p, col=col, emit=emit, sid=sid, uv=UV)

def grid(m, G, out, col=(1, 1, 1), emit=0.0, sid=0, skip=()):
    """Open patch of points G[i][j]. col and emit may be functions of the cell (i, j)."""
    for i in range(len(G) - 1):
        for j in range(len(G[0]) - 1):
            if (i, j) in skip: continue
            q = [G[i][j], G[i][j+1], G[i+1][j+1], G[i+1][j]]; c = sum((V(a) for a in q), V((0, 0, 0))) / 4
            face(m, q, out(c) if callable(out) else out, col(i, j) if callable(col) else col, emit(i, j) if callable(emit) else emit, sid)

def sweep(m, R, col=(1, 1, 1), emit=0.0, sid=0, ends="", open=False):
    """Closed rings joined into a skin, facing out. ends: 'a' caps the first ring, 'b' the last. open drops the closing side."""
    n = len(R[0]); C = [sum((V(p) for p in r), V((0, 0, 0))) / n for r in R]
    for i in range(len(R) - 1):
        for j in range(n - open):
            k = (j + 1) % n; q = [R[i][j], R[i][k], R[i+1][k], R[i+1][j]]; o = sum((V(a) for a in q), V((0, 0, 0))) / 4 - (C[i] + C[i+1]) / 2
            if o.length < 1e-6: o = C[i+1] - C[i]
            face(m, q, o, col(i, j) if callable(col) else col, emit(i, j) if callable(emit) else emit, sid)
    if "a" in ends: lid(m, R[0], C[0] - C[1], col(0, 0) if callable(col) else col, sid=sid)
    if "b" in ends: lid(m, R[-1], C[-1] - C[-2], col(len(R) - 2, 0) if callable(col) else col, sid=sid)

def lid(m, r, out, col, emit=0.0, sid=0):
    n = len(r)
    for k in range(1, n - 1, 2): face(m, [r[0], r[k], r[k+1]] + ([r[k+2]] if k + 2 < n else []), out, col, emit, sid)

def basis(a):
    a = V(a).normalized(); u = a.cross(V((0, 0, 1)) if abs(a.z) < .9 else V((1, 0, 0))).normalized(); return a, u, a.cross(u)

def lathe(m, o, axis, prof, seg, col=(1, 1, 1), emit=0.0, sid=0, ph=0.0, bend=None):
    """Turned shape: prof is [(height, radius)...]. Faces look to the right of the direction of travel, so a
    profile that climbs faces outward and one that shrinks at constant height faces along the axis."""
    a, u, v = basis(axis); o = V(o); f = bend or (lambda p: p)
    R = [[f(o + a * h + (u * math.cos(ph + math.tau*j/seg) + v * math.sin(ph + math.tau*j/seg)) * r) for j in range(seg)] for h, r in prof]
    for i in range(len(R) - 1):
        for j in range(seg):
            k = (j + 1) % seg; m.quad(R[i][j], R[i][k], R[i+1][k], R[i+1][j], col=col(i, j) if callable(col) else col, emit=emit(i, j) if callable(emit) else emit, sid=sid, uv=UV)

def bev(m, c, s, b, col, emit=0.0, sid=0, rot=None, skip="", taper=(1, 1)):
    """Box with its edges knocked off. rot turns local offsets; taper narrows the top in x and y."""
    h = [q / 2 for q in s]; b = min(b, *(q * .98 for q in h)); c = V(c)
    def P(i, j, k, ax):
        q = [i * (h[0] - (b if ax != 0 else 0)), j * (h[1] - (b if ax != 1 else 0)), k * (h[2] - (b if ax != 2 else 0))]
        t = (q[2] / h[2] + 1) / 2; q[0] *= 1 + (taper[0] - 1) * t; q[1] *= 1 + (taper[1] - 1) * t; q = V(q)
        return c + (rot(q) if rot else q)
    S = (-1, 1); O = lambda *q: rot(V(q)) if rot else V(q)
    for s1 in S:
        for ax, nm in ((0, "xX"), (1, "yY"), (2, "zZ")):
            if nm[s1 > 0] in skip: continue
            f = lambda p, q: {0: (s1, p, q), 1: (p, s1, q), 2: (p, q, s1)}[ax]
            face(m, [P(*f(*t), ax) for t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], O(*f(0, 0)), col, emit, sid)
    if b < 1e-5: return
    for s1 in S:
        for s2 in S:
            for A, B, f in ((0, 1, lambda t: (s1, s2, t)), (0, 2, lambda t: (s1, t, s2)), (1, 2, lambda t: (t, s1, s2))):
                if any(nm[sg > 0] in skip for nm, sg in (("xX yY zZ".split()[A], s1), ("xX yY zZ".split()[B], s2))): continue
                face(m, [P(*f(-1), A), P(*f(1), A), P(*f(1), B), P(*f(-1), B)], O(*f(0)), col, emit, sid)
            for s3 in S:
                if any(nm[sg > 0] in skip for nm, sg in zip("xX yY zZ".split(), (s1, s2, s3))): continue
                face(m, [P(s1, s2, s3, a) for a in range(3)], O(s1, s2, s3), col, emit, sid)

def ball(m, c, r, col, seg=8, rings=5, emit=0.0, sid=0, rot=None, z0=0.0):
    """Ellipsoid with true normals; z0 > 0 leaves off the bottom."""
    r = (r, r, r) if not hasattr(r, "__len__") else r; T = rot or (lambda p: p); c = V(c)
    def Q(i, j):
        a, b = math.tau * i / seg, math.pi * (z0 + (1 - z0) * j / rings); d = V((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), -math.cos(b)))
        return c + T(V((d.x*r[0], d.y*r[1], d.z*r[2]))), tuple(T(V((d.x/r[0], d.y/r[1], d.z/r[2]))).normalized())
    for j in range(rings):
        for i in range(seg):
            q = [Q(i, j), Q(i+1, j), Q(i+1, j+1), Q(i, j+1)]; m.quad(*[a for a, _ in q], col=col, emit=emit, sid=sid, normals=[b for _, b in q], uv=UV)

def strokes(m, S, at, col, emit=0.0, sid=0, out=None):
    """Signwriting: each stroke is [(x, y, width)...], drawn as a ribbon."""
    for s in S:
        L, R = [], []
        for i, (x, y, w) in enumerate(s):
            a, b = s[max(0, i-1)], s[min(len(s)-1, i+1)]; d = V((b[0]-a[0], b[1]-a[1])).normalized(); L.append(at(x - d.y*w/2, y + d.x*w/2)); R.append(at(x + d.y*w/2, y - d.x*w/2))
        for i in range(len(s) - 1): face(m, [L[i], R[i], R[i+1], L[i+1]], out, col, emit, sid)

def pipe(m, pts, r, col=(1, 1, 1), emit=0.0, sid=0, sides=4, closed=False):
    """Round bar along a line. The ring is carried from point to point, so it never twists through a bend."""
    p = [V(q) for q in pts]; n = len(p); T = []
    for i in range(n):
        a = (p[i] - p[i-1]).normalized() if i or closed else V((0, 0, 0)); b = (p[(i+1) % n] - p[i]).normalized() if i < n - 1 or closed else V((0, 0, 0)); T.append(((a + b).normalized(), min(1.35, 2 / max(.1, (a + b).length)) if a.length and b.length else 1))
    u, R = basis(T[0][0])[1], []
    for q, (t, k) in zip(p, T):
        u = (u - t * u.dot(t)).normalized(); v = t.cross(u); D = [u * math.cos(math.tau * (j + .5) / sides) + v * math.sin(math.tau * (j + .5) / sides) for j in range(sides)]; R.append([(q + d * r * k, tuple(d)) for d in D])
    for i in range(n if closed else n - 1):
        A, B = R[i], R[(i+1) % n]
        for j in range(sides): q = [A[j], A[(j+1) % sides], B[(j+1) % sides], B[j]]; m.quad(*[a for a, _ in q], col=col, emit=emit, sid=sid, normals=[d for _, d in q], uv=UV)

def spin(ax, ang):
    """Rotation about x, y or z, as a function of a local offset."""
    c, s = math.cos(ang), math.sin(ang)
    return {"x": lambda p: V((p[0], p[1]*c - p[2]*s, p[1]*s + p[2]*c)), "y": lambda p: V((p[0]*c + p[2]*s, p[1], -p[0]*s + p[2]*c)), "z": lambda p: V((p[0]*c - p[1]*s, p[0]*s + p[1]*c, p[2]))}[ax]

def curve(p, n):
    """Catmull-Rom through p, n points."""
    p = [V(q) for q in p]; p = [p[0]*2 - p[1], *p, p[-1]*2 - p[-2]]; o = []
    for k in range(n):
        t = (len(p) - 3) * k / (n - 1); i = min(int(t), len(p) - 4); t -= i; a, b, c, d = p[i:i+4]
        o.append((b*2 + (c - a)*t + (a*2 - b*5 + c*4 - d)*t*t + (b*3 - a - c*3 + d)*t**3) / 2)
    return o

def wash(m, i0, f):
    """Repaint vertices from i0 on: f(position, colour, emit) -> colour, emit."""
    for i in range(i0, m.n): m.C[i], m.E[i] = f(m.P[i], m.C[i], m.E[i])

def matt(m, i0, to):
    """Lean the normals of dark hollows toward whoever is looking in, so their edges do not catch the light."""
    to = V(to)
    for i in range(i0, m.n, 4):
        n = (V(m.N[i]) * .7 + to).normalized()
        for k in range(4): m.N[i+k] = tuple(n)

def settle(m, crease=48, reach=.45, floor=.30, lit=.3, rays=36, near=.008):
    n = m.n // 4; P = np.array(m.P, float).reshape(n, 4, 3); N = np.array(m.N, float).reshape(n, 4, 3)
    g = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); a = np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12); u = g / a
    flat = (np.abs(N - N[:, :1]).max((1, 2)) < 1e-6) & (np.abs((u * N[:, 0]).sum(1)) > .999)
    # faces that came with their own normals (tubes, balls, hollows) say which way is out
    for f in np.nonzero(~flat & ((u * N.mean(1)).sum(1) < 0))[0]:
        for A in (m.P, m.N, m.C, m.E): A[f*4+1], A[f*4+3] = A[f*4+3], A[f*4+1]
        u[f] *= -1; P[f, [1, 3]] = P[f, [3, 1]]
    for f in np.nonzero(~flat)[0]:                              # tight bends in tubes
        for k in range(4):
            if u[f] @ np.array(m.N[f*4+k]) < 0: m.N[f*4+k] = tuple(u[f])
    at = {}; cos = math.cos(math.radians(crease)); key = np.round(P * 5000).astype(int)
    for f in np.nonzero(flat)[0]:
        for k in range(4): at.setdefault(tuple(key[f, k]), set()).add(int(f))
    for f in np.nonzero(flat)[0]:
        for k in range(4):
            o = np.array(sorted(at[tuple(key[f, k])])); o = o[(u[o] @ u[f]) > cos]; s = (u[o] * a[o]).sum(0) if len(o) else u[f]; m.N[f*4+k] = tuple(s / max(np.linalg.norm(s), 1e-12))
    # shade
    tree = BVHTree.FromPolygons([tuple(p) for p in P.reshape(-1, 3)], [(4*f, 4*f+1, 4*f+2, 4*f+3) if np.abs(P[f, 2] - P[f, 3]).max() > 1e-7 else (4*f, 4*f+1, 4*f+2) for f in range(n)])
    H = [(math.sqrt((k + .5) / rays), 2.399963 * k) for k in range(rays)]; memo = {}
    for f in range(n):
        if m.E[4*f] > lit: continue
        c, w = V(P[f].mean(0)), V(u[f]); _, s, t = basis(w)
        D = [(s * (r * math.cos(q)) + t * (r * math.sin(q)) + w * math.sqrt(max(0, 1 - r*r))) for r, q in H]
        for k in range(4):
            p = V(P[f, k]).lerp(c, .10) + w * .0015; h = tuple(round(x, 4) for x in (*p, *w))
            if h not in memo:
                q = 0.
                for d in D:
                    x = tree.ray_cast(p, d, reach)[3]; x = reach if x is None or x < near else x
                    if d.z < -1e-4 and p.z > 0: x = min(x, p.z / -d.z)
                    q += min(1., x / reach) ** .6
                memo[h] = floor + (1 - floor) * q / rays
            m.C[4*f+k] = dim(m.C[4*f+k], memo[h])
    return m


# ------------------------------------------------------------------ vehicles, shared parts

def wheel(m, x, y, r, w, s, seg=16, hub=(.25, .255, .27), rim=(.15, .155, .16), lip=True):
    """s is the side the hubcap looks to."""
    prof = [(-w, r * .985), (-.014, r), (0, r * .90), (-.002, r * .67), (-.028, r * .60), (-.010, r * .30), (-.002, 0)]
    cols = [(.014, .014, .015), (.022, .022, .023), (.030, .030, .031), dim(hub, 1.15), rim, hub]
    if not lip: del prof[4], cols[3]; prof[3] = (-.020, r * .66)
    k0 = 4 if lip else 3; paint = lambda i, j: dim(cols[i], .25) if i == k0 and j % 2 else cols[i]
    i0 = m.n; lathe(m, (x, y, r), (s, 0, 0), prof[:2], seg, col=paint); matt(m, i0, (s, 0, 0))
    lathe(m, (x, y, r), (s, 0, 0), prof[1:], seg, col=lambda i, j: paint(i + 1, j))

def bumper(m, path, sec, col, ends=True):
    """Bar bent round one end of a vehicle. path: plan points, sec: (outward, z) section."""
    p = [V((x, y, 0)) for x, y in path]; R = []
    for i, q in enumerate(p):
        d = (p[min(i+1, len(p)-1)] - p[max(i-1, 0)]).normalized(); n = V((d.y, -d.x, 0))
        if n.dot(q) < 0: n = -n
        R.append([q + n * o + V((0, 0, z)) for o, z in sec])
    sweep(m, R, col, ends="ab" if ends else "", open=True); return R

def hull(m, st, secs, ends, col, skip=None):
    """Body sides from cross-sections: secs[i] is a list of (x, z) from sill to shoulder at y = st[i][0]."""
    for s in (-1, 1): grid(m, [[(s * x, st[i][0], z) for x, z in secs[i]] for i in range(len(st))], (s, 0, .25), col, skip=(skip or {}).get(s, ()))
    for i, o in ends: grid(m, [[(-x, st[i][0], z), (x, st[i][0], z)] for x, z in secs[i]], (0, o, 0), lambda a, b: col(i if i >= 0 else len(st) - 2, a) if callable(col) else col)

def arches(m, runs, X, inner):
    """What is behind a wheel: a liner, and nothing. runs are the (y, z) edges the body was cut along."""
    for q in runs:
        ya, zc, top = (q[0][0] + q[-1][0]) / 2, q[1][1], max(z for _, z in q)
        for s in (-1, 1):
            i0 = m.n; grid(m, [[(s * X(z), y, z) for y, z in q], [(s * inner, y, z) for y, z in q]], lambda p: (0, ya - p.y, zc - p.z), dim(BLK, .4)); matt(m, i0, (s, 0, 0))
            face(m, [(s * inner, q[0][0], q[0][1]), (s * inner, q[-1][0], q[0][1]), (s * inner, q[-1][0], top), (s * inner, q[0][0], top)], (s, 0, 0), dim(BLK, .5))

def arc(ya, zc, r, angs): return [(ya + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in angs]

def glazing(m, at, cols, rows, holes, out, skin, dark, pane, depth=.028, seal=BLK, skip=()):
    """A framed run of windows. at(c, v, d) -> point: c column line, v height 0..1, d depth inward.
    holes: {(row, col)}. Frames get a dark inner face; each hole gets a seal and a pane that is only there from inside."""
    n, k = len(rows) - 1, cols - 1
    for r in range(n):
        for c in range(k):
            if (r, c) in skip: continue
            q = lambda d: [at(c, rows[r], d), at(c + 1, rows[r], d), at(c + 1, rows[r+1], d), at(c, rows[r+1], d)]
            if (r, c) in holes:
                a, b = q(0), q(depth); mid = sum((V(p) for p in a), V((0, 0, 0))) / 4
                for e in range(4): f = (e + 1) % 4; face(m, [a[e], a[f], b[f], b[e]], mid - (V(a[e]) + V(a[f])) / 2, seal)
                if pane:
                    i0 = m.n; face(m, b, tuple(-x for x in out), pane[0], pane[1]); wash(m, i0, pane[2]) if len(pane) > 2 else None
            else:
                face(m, q(0), out, skin(r, c) if callable(skin) else skin)
                if dark and 0 < r < n - 1: face(m, q(depth), tuple(-x for x in out), dark)


# ------------------------------------------------------------------ taxi

TAXI = [[(.02, .88, .15), (.98, .88, .15)], [(.5, .88, .17), (.5, .05, .17)],
        [(1.14, .02, .17), (1.52, .95, .17)], [(1.90, .02, .17), (1.52, .95, .17)], [(1.28, .33, .13), (1.76, .33, .13)],
        [(2.04, .95, .17), (2.80, .05, .17)], [(2.80, .95, .17), (2.04, .05, .17)], [(3.08, .95, .17), (3.08, .05, .17)]]

HIRE = [[(x + a, y0, .15), (x + b, y1, .15)] for x, L in ((0, "F"), (.95, "O"), (1.9, "R"), (3.3, "H"), (4.2, "I"), (4.65, "R"), (5.6, "E"))
        for a, y0, b, y1 in dict(F=((.07, 0, .07, 1), (.14, .92, .60, .92), (.14, .52, .50, .52)), O=((.07, 0, .07, 1), (.58, 0, .58, 1), (.14, .92, .51, .92), (.14, .08, .51, .08)),
            R=((.07, 0, .07, 1), (.14, .92, .55, .92), (.14, .48, .55, .48), (.55, 1, .55, .42), (.30, .44, .58, 0)), H=((.07, 0, .07, 1), (.58, 0, .58, 1), (.14, .5, .51, .5)),
            I=((.10, 0, .10, 1),), E=((.07, 0, .07, 1), (.14, .92, .60, .92), (.14, .5, .52, .5), (.14, .08, .60, .08)))[L]]

def taxi_mesh():
    """Urban taxi: red below, silver above, and older than its driver admits. 4.6 m. Kerb side is +X."""
    m = Mesh("taxi", False); RED, SIL = (.36, .012, .010), (.40, .42, .44)
    X = table((.20, .790), (.30, .824), (.48, .848), (.70, .853), (.84, .846), (.98, .830))
    top = table((-2.28, .818), (-2.25, .852), (-2.12, .880), (-.92, .950), (1.42, .990), (2.14, .985), (2.25, .965), (2.28, .930))
    wid = table((-2.28, .940), (-2.25, .975), (-2.14, 1), (2.12, 1), (2.25, .975), (2.28, .945))
    crown = table((-2.28, 0), (-2.24, .5), (-2.0, 1), (1.9, 1), (2.24, .5), (2.28, 0))
    ax, ra, zc, lo = (-1.50, 1.20), .350, .305, .235; A = (178, 152, 128, 103, 78, 51.0, 27, 2)
    st = [(-2.28, .25), (-2.25, .245), (-2.12, .24), (-1.858, lo), *arc(ax[0], zc, ra, A), (-1.142, lo), (-.92, lo), (-.10, lo), (.842, lo), *arc(ax[1], zc, ra, A), (1.558, lo), (2.10, .24), (2.25, .245), (2.28, .25)]
    def sec(y, z0):
        z1 = top(y) - .020; w = wid(y); r = [(X(z) * w, z) for z in (z0 + (z1 - z0) * f for f in (0, .36, .68, .90, 1))]; return r + [(r[-1][0] - .034, top(y))]
    S = [sec(*q) for q in st]; i0 = m.n
    hull(m, st, S, ((0, -1), (-1, 1)), RED)
    # what a wet street does to paint: road in the sills, shop light along the shoulder
    lacq = table((.24, .16), (.36, .34), (.55, .62), (.70, .74), (.80, 1.0), (.93, 1.35), (1.0, 1.15))
    wash(m, i0, lambda p, c, e: (mix((.050, .040, .034), dim(c, lacq(p[2])), min(1, max(.3, (p[2] - .20) / .30))), e))
    fr = (1, .62, 0, -.62, -1)
    for part in ([q for q in range(len(st)) if st[q][0] < -.91], [q for q in range(len(st)) if st[q][0] > 1.41]):
        grid(m, [[(S[i][-1][0] * f, st[i][0], S[i][-1][1] + .026 * (1 - f*f) * crown(st[i][0])) for f in fr] for i in part], (0, 0, 1), RED)
    arches(m, [[q for q in st if abs(q[0] - y) < .3582] for y in ax], X, .54)
    face(m, [(-.79, -2.2, lo), (.79, -2.2, lo), (.79, 2.2, lo), (-.79, 2.2, lo)], (0, 0, -1), BLK)
    for y in ax:
        for s in (-1, 1): wheel(m, s * .824, y, .305, .19, s)

    # glasshouse
    zb, zt = .966, 1.450; pane = ((.012, .015, .020), .0, lambda p, c, e: (mix((.026, .025, .026), (.006, .008, .012), (p[2] - zb) / (zt - zb)), .10))
    ln = [(-.92, -.42), (-.83, -.345), (.075, .095), (.150, .165), (.80, .775), (.825, .80), (1.02, .905), (1.43, 1.05)]
    for s in (-1, 1):
        at = lambda c, v, d, s=s: V((s * (.792 + (.655 - .792) * v - d), ln[c][0] + (ln[c][1] - ln[c][0]) * v, zb + (zt - zb) * v))
        glazing(m, at, 8, (0, .06, .915, 1), {(1, 1), (1, 3), (1, 5)}, (s, 0, 0), lambda r, c: SIL if r == 2 else BLK if c in (2, 4) else dim(RED, 1.15), dim(BLK, .6), pane)
        q = [(s * .800, y, zb + .006) for y in (-.88, .3, 1.43)]; grid(m, [q, [(x - s * .004, y, z + .016) for x, y, z in q]], (s, 0, .3), CHR)     # belt and gutter brightwork
        q = [at(0, 1, -.008), at(7, 1, -.008)]; grid(m, [[a + V((0, 0, -.014)) for a in q], [a + V((0, 0, .004)) for a in q]], (s, 0, 0), CHR)
    bx, tx = (-.792, -.722, -.26, .26, .722, .792), (-.655, -.605, -.21, .21, .605, .655)
    for sg, by, ty, bow in ((-1, -.92, -.42, .055), (1, 1.43, 1.05, .040)):
        def at(c, v, d, sg=sg, by=by, ty=ty, bow=bow):
            f = lambda x, w: 1 - (x / w) ** 2
            a = V((bx[c], by + sg * bow * f(bx[c], .792), zb + .012 * f(bx[c], .792))); b = V((tx[c], ty + sg * bow * .6 * f(tx[c], .655), zt)); return a.lerp(b, v) + V((0, -sg * .8, -.55)) * d
        glazing(m, at, 6, (0, .045, .935, 1), {(1, 1), (1, 2), (1, 3)}, (0, sg, .6), lambda r, c: dim(RED, 1.15) if c in (0, 4) else SIL if r == 2 else BLK, None, pane, depth=.016)
        if sg < 0:
            face(m, [at(1, .935, -.001), at(4, .935, -.001), at(4, .85, -.001), at(1, .85, -.001)], (0, -1, .6), (.010, .034, .026))      # sun strip
            for a, b in ((-.42, .10), (.12, .60)): pipe(m, [(a, -.985, .998), (a + .10, -.955, 1.018), (b, -.948, 1.008)], .007, col=BLK, sides=3)
    ys = (0, .05, .20, .55, .84, .955, 1); zs = (0, .45, .86, 1, .88, .48, 0); G = []
    for t, k in zip(ys, zs):
        r = []
        for x in (-.655, -.61, -.42, 0, .42, .61, .655):
            f = 1 - (x / .655) ** 2; y0, y1 = -.42 - .033 * f, 1.05 + .024 * f; r.append((x, y0 + (y1 - y0) * t, zt + .058 * k * (1 - abs(x / .655) ** 3.6)))
        G.append(r)
    grid(m, G, (0, 0, 1), SIL)
    i0 = m.n; grid(m, [[(x, y, zt - .006) for x in (-.60, 0, .60)] for y in (-.38, .30, .98)], (0, 0, -1), (.36, .27, .16), .3)
    wash(m, i0, lambda p, c, e: (c, .40 if abs(p[0]) < .1 and abs(p[1] - .3) < .1 else .05))
    face(m, [(-.07, .24, zt - .010), (.07, .24, zt - .010), (.07, .36, zt - .010), (-.07, .36, zt - .010)], (0, 0, -1), (1, .80, .50), 1.6, 1)

    # inside
    i0 = m.n; face(m, [(-.78, -.9, .42), (.78, -.9, .42), (.78, 1.42, .42), (-.78, 1.42, .42)], (0, 0, 1), dim(BLK, .5))
    for s in (-1, 1): face(m, [(s*.775, -.92, .42), (s*.775, 1.42, .42), (s*.775, 1.42, zb), (s*.775, -.92, zb)], (-s, 0, 0), (.016, .013, .011))
    n0 = m.n; face(m, [(-.73, -.95, .930), (.73, -.95, .930), (.73, -.60, .915), (-.73, -.60, .915)], (0, 0, 1), dim(BLK, .6)); matt(m, n0, (0, -1, .6))
    face(m, [(-.73, -.60, .915), (.73, -.60, .915), (.73, -.56, .80), (-.73, -.56, .80)], (0, 1, 0), BLK)
    seat = (.026, .020, .015); t = spin("x", -.18)
    for s in (-1, 1): bev(m, (s*.36, .13, .84), (.50, .13, .58), .045, seat, skip="z", rot=t); bev(m, (s*.36, .205, 1.215), (.25, .07, .15), .03, seat, skip="z", rot=t)
    bev(m, (0, 1.02, .86), (1.34, .16, .42), .05, seat, skip="z", rot=spin("x", -.3))
    face(m, [(-.72, 1.06, 1.015), (.72, 1.06, 1.015), (.70, 1.43, .985), (-.70, 1.43, .985)], (0, 0, 1), (.026, .020, .016))
    m.box((-.30, 1.21, 1.045), (.24, .12, .08), col=(.16, .26, .38), faces="xXyYZ")                                                # every one of them carries tissues
    for o in (-1, 1): face(m, [(-.34, 1.19, 1.085), (-.26, 1.19, 1.085), (-.29, 1.21, 1.15)], (0, o, 0), (.5, .5, .5))
    ball(m, (-.36, -.02, 1.225), (.080, .095, .112), (.040, .027, .020), 7, 5); ball(m, (-.36, .045, .955), (.235, .125, .20), (.030, .034, .045), 8, 4, z0=.35)
    c, t = V((-.36, -.50, 1.01)), spin("x", -.95); pipe(m, [c + t(V((.175 * math.cos(a), .175 * math.sin(a), 0))) for a in [math.tau * k / 9 for k in range(9)]], .012, col=BLK, closed=True, sides=3)
    wash(m, i0, lambda p, c, e: (c, .05))

    # for hire, and the meter as the back seat sees it
    at = lambda x, y, o=0: V((.445 - .28 * x, -.797 + .037 * y - o, 1.022 + .092 * y))
    face(m, [at(-.05, -1.05, -.004), at(1.05, -1.05, -.004), at(1.05, 1.08, -.004), at(-.05, 1.08, -.004)], (0, -1, 0), BLK)
    face(m, [at(0, 0), at(1, 0), at(1, 1), at(0, 1)], (0, -1, 0), (1, .030, .018), 1.9, 1)
    strokes(m, HIRE, lambda x, y: at(1 - (x + .45) / 7.9, .20 + y * .60, .002), (1, .85, .72), 2.2, 1, out=(0, -1, 0))
    face(m, [(-.02, -.60, .94), (.10, -.60, .94), (.10, -.595, .975), (-.02, -.595, .975)], (0, 1, .2), (1, .06, .03), 1.6, 1)

    # roof box
    m.box((0, -.12, 1.520), (.46, .19, .034), col=(.07, .07, .07), faces="xXyYZ"); i0 = m.n
    bev(m, (0, -.12, 1.603), (.43, .165, .135), .020, (1, .92, .76), 1.5, 1, skip="z", taper=(.90, .72))
    wash(m, i0, lambda p, c, e: (c, max(.6, 1.5 - 5 * abs(p[2] - 1.59) - 1.6 * abs(p[0]))))
    for s in (-1, 1): strokes(m, TAXI, lambda x, y: V((-s * (x - 1.54) * .092, -.12 + s * (.0825 * (1 - .28 * (y * .080 + .024) / .135) + .0022), 1.5595 + y * .080)), (.50, .010, .008), .50, 1, out=(0, s, 0))

    # front
    yf = -2.28; m.box((0, yf - .006, .700), (.88, .03, .160), col=dim(BLK, .7), faces="yzZxX")
    for k in range(4): m.box((0, yf - .024, .642 + k * .038), (.82, .012, .009), col=dim(CHR, .45), faces="yZ")
    m.box((0, yf - .014, .795), (1.56, .05, .022), col=CHR, faces="yzZxX")
    for s in (-1, 1):
        m.box((s*.590, yf - .010, .704), (.300, .05, .156), col=dim(CHR, .7), faces="yzZxX")
        face(m, [(s*.452, yf - .037, .640), (s*.728, yf - .037, .640), (s*.728, yf - .037, .770), (s*.452, yf - .037, .770)], (0, -1, 0), (.55, .48, .36), .9, 1)
        for k in (0, 1): face(m, [(s*(.464 + k*.130), yf - .039, .654), (s*(.586 + k*.130), yf - .039, .654), (s*(.586 + k*.130), yf - .039, .757), (s*(.464 + k*.130), yf - .039, .757)], (0, -1, 0), (1, .92, .74), 2.6 + 4 * k, 1)
        q = [(s*.745, yf - .036), (s*.802, yf - .016), (s*.826, yf + .080)]; grid(m, [[(x, y, z) for x, y in q] for z in (.630, .782)], (s, -1, 0), (1, .30, .02), .22, 1); face(m, [(x, y, .782) for x, y in q] + [(s*.745, yf + .06, .782)], (0, 0, 1), BLK)
        m.box((s*.8585, -1.03, .660), (.012, .07, .028), col=(1, .30, .02), emit=.10, faces="yYzZ" + ("X" if s > 0 else "x"))
    half = [(0, 2.355), (.52, 2.345), (.79, 2.310), (.868, 2.225), (.874, 1.90)]; path = [(-x, y) for x, y in half[::-1]] + half[1:]
    sc = [(-.05, .345), (0, .345), (.018, .372), (.018, .515), (0, .545), (-.05, .550)]
    for sg, end in ((-1, 1.90), (1, 1.59)):
        R = bumper(m, [(x, sg * (y if y > 1.91 else end)) for x, y in path], sc, RUB); n = [(r[2] - r[1]).normalized() * .002 for r in R]
        grid(m, [[r[2].lerp(r[3], k) + V((q.x, q.y, 0)) for r, q in zip(R, n)] for k in (.62, .76)], lambda c: (c.x * .4, c.y, 0), CHR)
        m.box((0, sg * 2.312, .295), (1.44, .03, .10), col=BLK, faces="yYzxX")                                                     # valance
    m.box((0, -2.378, .440), (.44, .012, .118), col=(.62, .62, .56), emit=.10, faces="yzZ")

    # back
    yb = 2.28; m.box((0, yb + .004, .735), (1.56, .03, .200), col=(.020, .008, .008), faces="YxXzZ")
    for s in (-1, 1):
        for x0, x1, c, e in ((.32, .44, (.50, .47, .43), .10), (.45, .56, (1, .24, .02), .12), (.57, .78, (1, .022, .012), 1.4)):
            for z0, z1, k in ((.650, .730, .45), (.738, .820, 1.0)): i0 = m.n; m.box((s*(x0+x1)/2, yb + .022, (z0+z1)/2), (x1 - x0, .03, z1 - z0), col=c, emit=e * (k if e > 1 else 1), faces="YzZxX" if e > 1 else "Y", sid=1)
    m.box((0, yb + .024, .720), (.46, .010, .115), col=(.72, .42, .02), emit=.16, faces="YzZ"); m.box((0, yb + .030, .808), (.58, .040, .022), col=CHR, faces="YzZxX"); m.box((0, yb + .036, .796), (.30, .02, .004), col=(1, .85, .6), emit=2.0, faces="z", sid=1)
    lathe(m, (-.52, 2.30, .235), (0, 1, 0), [(-.10, .026), (.05, .026), (.02, 0)], 7, col=(.10, .095, .09))

    # shut lines, handles, rubbing strip, mirrors
    dk, eps = (.020, .002, .002), .0022
    def line(s, pts, w=.009): grid(m, [[(s * (X(z) + eps), y + k, z) for y, z in pts] for k in (-w/2, w/2)], (s, 0, 0), dk)
    for s in (-1, 1):
        o = "X" if s > 0 else "x"
        line(s, [(-.875, .94), (-.905, .70), (-.905, .48), (-.900, .29)]); line(s, [(.110, .95), (.112, .70), (.112, .48), (.112, .27)]); line(s, [(1.00, .95), (.965, .80), (.905, .655), (.80, .50), (.775, .28)])
        for y in (.0, .86): m.box((s * .858, y, .815), (.026, .135, .030), col=CHR, faces="yYzZ" + o)
        x = s * .853; m.box((x + s*.006, -.15, .505), (.024, 1.95, .052), col=RUB, faces="zZyY" + o); m.box((x + s*.0185, -.15, .508), (.004, 1.95, .016), col=CHR, faces="Z" + o)
        bev(m, (s*.930, -.735, 1.045), (.185, .075, .118), .024, RUB); m.box((s*.840, -.735, 1.000), (.07, .045, .030), col=RUB, faces="yYzZ")
        face(m, [(s*.855, -.6965, 1.002), (s*1.005, -.6965, 1.002), (s*1.005, -.6965, 1.089), (s*.855, -.6965, 1.089)], (0, 1, 0), (.12, .14, .17), .06)
    for y0, y1, xx in ((-2.20, -.95, .71), (1.47, 2.27, .74)):
        for x in (-xx, xx): grid(m, [[(x + q, y, top(y) + .026 * (1 - (x / (X(top(y)) - .034)) ** 2) * crown(y) + .003) for y in (y0, y0 * .7 + y1 * .3, y0 * .35 + y1 * .65, y1)] for q in (-.004, .004)], (0, 0, 1), dk)
    pipe(m, [(.72, -.86, .97), (.755, -.62, 1.64)], .003, col=(.2, .2, .2), sides=3)
    return settle(m)


# ------------------------------------------------------------------ minibus

DAWN = [[(.18, .83, .09), (.82, .83, .09)], [(.08, .54, .09), (.92, .54, .09)], [(.50, .83, .10), (.47, .52, .10), (.34, .24, .10), (.10, .05, .06)], [(.50, .54, .06), (.66, .24, .10), (.92, .05, .12)],      # 天
        [(1.60, .95, .10), (1.60, .57, .09)], [(1.32, .86, .06), (1.44, .66, .11)], [(1.90, .88, .11), (1.76, .66, .06)], [(1.15, .56, .09), (2.05, .56, .09)],                                              # 光
        [(1.48, .56, .10), (1.44, .28, .10), (1.18, .04, .06)], [(1.72, .56, .10), (1.72, .13, .10), (1.98, .10, .09), (2.03, .27, .05)]]

def minibus_mesh():
    """Public light bus, sixteen seats, bound for daybreak. 6.5 m. The folding door is on the kerb side, +X."""
    m = Mesh("minibus", False); CREAM, RED = (.68, .60, .38), (.36, .014, .011); hw, hl = 1.02, 3.25
    X = table((.30, .975), (.55, 1.008), (.95, 1.02), (1.28, 1.012), (2.06, .965))
    rake = table((.30, .05), (.50, 0), (.95, .012), (1.12, .03), (2.06, .24)); tail = table((.30, .03), (.6, 0), (1.28, 0), (2.06, .05))
    lo, ra, zc, ax = .33, .43, .36, (-2.20, 1.50); A = (178, 150, 122, 90, 58, 30, 2)
    st = [(-2.90, lo), (-2.638, lo), *arc(ax[0], zc, ra, A), (-1.762, lo), (-1.64, lo), (-.80, lo), (.30, lo), (1.062, lo), *arc(ax[1], zc, ra, A), (1.938, lo), (2.95, lo)]
    front, back = [(0, -3.25), (.42, -3.243), (.80, -3.215), (.935, -3.15), (1.0, -3.04)], [(.995, 3.10), (.90, 3.20), (.45, 3.25), (0, 3.25)]
    plan = [(x, y, lo) for x, y in front] + [(hw, y, z) for y, z in st] + [(x, y, lo) for x, y in back]; nf, ns = len(front), len(st)
    def pt(i, z, s=1):
        x, y, _ = plan[i]; w = 1 if y < -2.95 else 0; t = min(1, max(0, (-2.6 - y) / .55)); b = min(1, max(0, (y - 2.6) / .55))
        return V((s * x * X(z) / hw, y + rake(z) * t - tail(z) * b, z))
    belt = lambda i: 1.12 if i < 3 else 1.18 if i == 3 else 1.24 if i == 4 else 1.28
    door = nf + [k for k, (y, _) in enumerate(st) if y == -1.64][0]; i0 = m.n
    for s in (-1, 1):
        G = [[pt(i, plan[i][2] + (belt(i) - plan[i][2]) * f, s) for f in (0, .34, .70, 1)] for i in range(len(plan))]
        grid(m, G, lambda c: (c.x * 2.2, c.y - max(-2.6, min(2.6, c.y)) + c.y * .001, 0), CREAM, skip=[(door, k) for k in range(3)] if s > 0 else ())
    lacq = table((.30, .12), (.45, .30), (.70, .52), (.95, .78), (1.16, 1.10), (1.28, 1.25))
    wash(m, i0, lambda p, c, e: (mix((.060, .046, .036), dim(c, lacq(p[2])), min(1, max(.25, (p[2] - .28) / .40))), e))
    arches(m, [[q for q in st if abs(q[0] - y) < .4385] for y in ax], X, .62); face(m, [(-.9, -3.1, lo), (.9, -3.1, lo), (.9, 3.1, lo), (-.9, 3.1, lo)], (0, 0, -1), BLK)
    for y in ax:
        for s in (-1, 1): wheel(m, s * .985, y, .36, .24, s, seg=14, hub=(.17, .17, .165), rim=(.26, .25, .22), lip=False)

    # windows. Panes face inward: from the pavement you look through the near side and see the far side's reflections
    zt = 2.06; lit = ((.36, .52, .24), .5, lambda p, c, e: (dim(c, .35 + .65 * max(0, (p[2] - 1.3) / .7)), .22 + .75 * max(0, (p[2] - 1.35) / .7)))
    near = [-2.90, -2.74, -1.86, -1.78, -.92, -.84, .10, .18, 1.12, 1.20, 2.06, 2.14, 2.82, 2.95]
    kerb = [-2.90, -2.74, -1.80, -1.64, -.80, -.68, .22, .30, 1.18, 1.26, 2.08, 2.16, 2.82, 2.95]
    for s, ys in ((-1, near), (1, kerb)):
        def at(c, v, d, s=s, ys=ys):
            z = 1.28 + (zt - 1.28) * v; y = ys[c]; t = min(1, max(0, (-2.6 - y) / .55)); b = min(1, max(0, (y - 2.6) / .55)); return V((s * (X(z) - d), y + rake(z) * t - tail(z) * b, z))
        k = len(ys); holes = {(1, c) for c in range(1, k - 1, 2)}
        glazing(m, at, k, (0, .045, .92, 1), holes, (s, 0, 0), lambda r, c: dim(CREAM, 1.1) if c % 2 == 0 or r != 1 else BLK, (.12, .16, .08), lit, depth=.035, skip={(0, 3), (1, 3)} if s > 0 else ())
        for c in range(5, k - 1, 2):                          # sliders: a mullion and a handle nobody can move
            y0, y1 = ys[c], ys[c+1]; ym = (y0 + y1) / 2 + .02; grid(m, [[(s * (X(z) - .018), ym + q, z) for z in (1.315, 1.998)] for q in (-.018, .018)], (s, 0, 0), dim(CHR, .5))
    for s in (-1, 1):                                          # corner posts
        G = [[pt(i, z, s) for z in (belt(i), 1.6, zt)] for i in range(2, nf + 1)]; grid(m, G, lambda c: (c.x, -.8, 0), CREAM)
        n = len(plan); G = [[pt(i, z, s) for z in (1.28, zt)] for i in range(n - 5, n - 2)]; grid(m, G, lambda c: (c.x, 1, 0), CREAM)
    glass = ((.07, .11, .06), .25)
    def ws(c, v, d): i = abs(c - 2); z = 1.12 + (zt - 1.12) * v; return pt(i, z, 1 if c >= 2 else -1) + V((0, d, -d * .2))
    glazing(m, ws, 5, (0, .035, .94, 1), {(1, 0), (1, 1), (1, 2), (1, 3)}, (0, -1, .2), BLK, None, glass, depth=.03)
    for c in (0, 4): a, b = ws(c, 0, -.004), ws(c, 1, -.004); w = V((-.035 if c else .035, 0, 0)); face(m, [a, a + w, b + w, b], (0, -1, 0), BLK)
    for a, b in ((-.62, -.05), (.05, .62)): pipe(m, [(a, -3.262, 1.145), (a + .06, -3.252, 1.175), (b, -3.248, 1.205)], .009, col=BLK, sides=3)
    N = len(plan)
    def rw(c, v, d): i = N - 1 - abs(c - 2); z = 1.28 + (zt - 1.28) * v; return pt(i, z, -1 if c >= 2 else 1) + V((0, -d, 0))
    glazing(m, rw, 5, (0, .10, .90, 1), {(1, 0), (1, 1), (1, 2), (1, 3)}, (0, 1, 0), dim(CREAM, 1.1), (.12, .16, .08), lit, depth=.03)

    # roof
    ro = [(x, y) for x, y in ((0, -3.25), (.42, -3.243), (.80, -3.215), (.935, -3.15), (1.0, -3.04), (1.02, -2.90), (1.02, 0), (1.02, 2.95), (.995, 3.10), (.90, 3.20), (.45, 3.25), (0, 3.25))]
    lev = [(2.045, .046, .232, .046), (2.115, .050, .245, .055), (2.27, .085, .31, .10), (2.38, .19, .47, .22), (2.445, .42, .80, .48)]; R = []
    for z, dx, f, b in lev:
        r = [(x * (hw - dx) / hw, (y * (hl - f) / hl if y < 0 else y * (hl - b) / hl), z) for x, y in ro]; R.append(r + [(-x, y, z) for x, y, z in r[-2:0:-1]])
    i0 = m.n; sweep(m, R, lambda i, j: dim(RED, .45) if i == 0 else RED); r = R[-1]; n = len(r)
    for i in range(len(ro) - 1): face(m, [r[i], r[i+1], r[(n - i - 1) % n], r[(n - i) % n]], (0, 0, 1), RED)
    wash(m, i0, lambda p, c, e: (dim(c, table((2.05, .8), (2.27, 1.0), (2.38, 1.35), (2.45, 1.1))(p[2])), e))
    for y in (-.6, ): m.box((0, y, 2.475), (.62, .62, .09), col=dim(RED, .8), faces="xXyYZ")                         # hatch
    # route box
    yb = -3.03; bev(m, (0, yb + .10, 2.285), (1.50, .30, .30), .03, RED, skip="Y"); c = lambda x, z, o=0: V((x, yb - .052 - o, z))
    i0 = m.n; grid(m, [[c(x, z) for x in (-.68, -.34, 0, .34, .68)] for z in (2.165, 2.285, 2.405)], (0, -1, 0), (.86, 1, .90), 1.5, 1)
    wash(m, i0, lambda p, c, e: (c, 1.75 - .55 * abs(p[0]) / .68 - (.35 if abs(p[2] - 2.285) > .05 else 0)))
    strokes(m, DAWN, lambda x, y: c(-.50 + x * .215 + (.07 if x > 1.05 else 0), 2.183 + y * .205, .002), (.55, .010, .008), .5, 1, out=(0, -1, 0))
    strokes(m, [[(x, y, .15) for x, y in q] for q in (((.52, .98), (.06, .32), (.80, .32)), ((.56, .66), (.56, .02)))], lambda x, y: c(.40 + x * .13, 2.195 + y * .18, .002), (.010, .035, .30), .5, 1, out=(0, -1, 0))   # a number 4, naturally

    # inside: tubes, vinyl, people who have had a long day
    i0 = m.n; F = .72
    face(m, [(-.95, -3.0, F), (.95, -3.0, F), (.95, 3.1, F), (-.95, 3.1, F)], (0, 0, 1), (.10, .10, .09), .10)
    wall = (.26, .34, .18)
    face(m, [(-.975, -2.9, F), (-.975, 3.1, F), (-.975, 3.1, 1.30), (-.975, -2.9, 1.30)], (1, 0, 0), wall, .22)
    for a, b in ((-2.9, -1.64), (-.80, 3.1)): face(m, [(.975, a, F), (.975, b, F), (.975, b, 1.30), (.975, a, 1.30)], (-1, 0, 0), wall, .22)
    face(m, [(-.95, 3.12, F), (.95, 3.12, F), (.95, 3.12, 1.32), (-.95, 3.12, 1.32)], (0, -1, 0), wall, .22)
    for s in (-1, 1): face(m, [(s*.945, -2.9, 1.97), (s*.945, 3.1, 1.97), (s*.93, 3.1, 2.09), (s*.93, -2.9, 2.09)], (-s, 0, 0), wall, .60)
    grid(m, [[(x, y, 2.09) for x in (-.93, 0, .93)] for y in (-2.85, -2.2, .4, 3.1)], (0, 0, -1), (.50, .68, .36), lambda i, j: .10 if i == 0 else .75)
    for x in (-.42, .42):
        for y0, y1 in ((-1.88, -.55), (-.35, 1.05), (1.25, 2.65)): m.box((x, (y0 + y1) / 2, 2.07), (.055, y1 - y0, .035), col=(.86, 1, .78), emit=3.4, faces="xXz", sid=1)
    face(m, [(-.93, -1.93, 1.95), (.93, -1.93, 1.95), (.93, -1.93, 2.09), (-.93, -1.93, 2.09)], (0, -1, 0), BLK, .1)       # header that keeps the glare off the windscreen
    vin = (.055, .095, .115); rows = (-1.05, -.22, .60, 1.42, 2.30); rg = random.Random(16)
    for r, y in enumerate(rows):
        for s in (-1, 1):
            if s > 0 and r == 0: continue
            m.box((s * .525, y + .30, 1.14), (.78, .09, .80), col=vin, emit=.34, faces="xXyYZ")
            for x in (s * .72, s * .33): m.box((x, y + .30, 1.60), (.29, .085, .12), col=dim(vin, .8), emit=.34, faces="xXyYZ"); face(m, [(x - .13, y + .2565, 1.565), (x + .13, y + .2565, 1.565), (x + .13, y + .2565, 1.662), (x - .13, y + .2565, 1.662)], (0, -1, 0), (.46, .50, .40), .3)
    for x, y, l, w in ((-.53, .72, 3.9, .76), (.53, 1.13, 3.1, .76), (-.45, -2.22, .42, .46)): m.box((x, y, .95), (w, l, .40), col=dim(vin, .7), emit=.12, faces="Zy" + ("X" if x < 0 else "x"))
    m.box((-.45, -2.02, 1.12), (.46, .10, .80), col=dim(vin, .6), emit=.08, faces="xXyYZ")
    def who(x, y, z=1.545, tilt=0, coat=(.030, .032, .040), hair=(.012, .010, .009)):
        t = spin("y", tilt); ball(m, V((x, y, z - .30)) + t(V((0, 0, .30))), (.078, .095, .115), hair, 6, 4, emit=.1); ball(m, (x, y + .02, z - .33), (.20, .12, .21), coat, 6, 2, emit=.1, z0=.45)
    for x, y, z, t, k in ((-.74, -1.0, 1.55, .0, 0), (-.72, -.12, 1.50, -.42, 1), (.70, -.10, 1.56, 0, 2), (-.72, 1.52, 1.53, .1, 2), (.74, 1.55, 1.49, .40, 1)): who(x, y, z, t, ((.030, .032, .040), (.085, .020, .018), (.045, .050, .035))[k])
    who(-.45, -2.22, 1.56); face(m, [(-.95, -3.08, 1.10), (.95, -3.08, 1.10), (.95, -2.62, 1.06), (-.95, -2.62, 1.06)], (0, 0, 1), BLK)
    c0, t = V((-.45, -2.70, 1.17)), spin("x", -.55); pipe(m, [c0 + t(V((.21 * math.cos(a), .21 * math.sin(a), 0))) for a in [math.tau * k / 7 for k in range(7)]], .013, col=BLK, closed=True, sides=3)
    for x, cc, e in ((.52, (1, .75, .10), 1.3), (.20, (1, .05, .03), 1.5)): face(m, [(x, -3.075, 1.18), (x + .24, -3.075, 1.18), (x + .24, -3.05, 1.33), (x, -3.05, 1.33)], (0, -1, 0), cc, e, 1)   # plastic signs on the dash, turned round

    # folding door
    x0 = .968; Z0, Z1 = .42, 2.0; ya, yb2 = -1.64, -.80; al = (.42, .43, .42)
    for y, o in ((ya, 1), (yb2, -1)): face(m, [(1.0, y, lo), (x0 - .06, y, lo), (x0 - .06, y, zt), (.965, y, zt)], (0, o, 0), BLK)
    face(m, [(1.0, ya, lo), (1.0, yb2, lo), (.70, yb2, Z0), (.70, ya, Z0)], (0, 0, 1), (.12, .12, .11), .1); face(m, [(1.005, ya, lo), (1.005, yb2, lo), (1.005, yb2, Z0), (1.005, ya, Z0)], (1, 0, 0), RUB)
    face(m, [(.70, ya, Z0), (.70, yb2, Z0), (.70, yb2, F), (.70, ya, F)], (1, 0, 0), (.30, .30, .22), .30)
    for k in range(2):
        a, b = ya + .015 + k * .41, ya + .415 + k * .41; col = lambda y0, y1, z0, z1: m.box((x0, (y0+y1)/2, (z0+z1)/2), (.03, y1 - y0, z1 - z0), col=al, faces="XyY" if z1 - z0 > 1 else "XzZ")
        col(a, a + .05, Z0, Z1); col(b - .05, b, Z0, Z1); col(a + .05, b - .05, Z0, Z0 + .22); col(a + .05, b - .05, Z1 - .06, Z1); col(a + .05, b - .05, 1.16, 1.205)
    m.box((x0 + .006, ya + .42, 1.21), (.03, .018, 1.58), col=BLK, faces="XyY"); m.box((x0 - .02, (ya + yb2) / 2, 2.0), (.05, .84, .03), col=(1, .9, .6), emit=1.6, faces="z", sid=1)

    # face
    yf = -3.25; m.box((0, yf - .002, .800), (.92, .03, .150), col=dim(BLK, .7), faces="yzZxX")
    for k in range(3): m.box((0, yf - .020, .752 + k * .047), (.86, .012, .010), col=dim(CHR, .4), faces="yZ")
    for s in (-1, 1):
        q = [(s*.50, yf - .014), (s*.80, yf + .012)]; o = V((s * .09, -1, 0))
        def pl(a, b, z0, z1, d, cc, e=0.): face(m, [V((q[0][0] + (q[1][0] - q[0][0]) * f, q[0][1] + (q[1][1] - q[0][1]) * f, z)) + o * d for f, z in ((a, z0), (b, z0), (b, z1), (a, z1))], o, cc, e, 1 if e else 0)
        pl(-.04, 1.04, .705, .895, 0, dim(CHR, .7)); pl(0, 1, .718, .882, .002, (.50, .45, .34), .8); pl(.05, .48, .730, .870, .004, (1, .92, .74), 6.0); pl(.52, .95, .730, .870, .004, (1, .92, .74), 2.4)
        g = [(s*.835, yf + .026), (s*.945, yf + .092), (s*.995, yf + .190)]; grid(m, [[(x, y - .010, z) for x, y in g] for z in (.715, .885)], (s, -1, 0), (1, .30, .02), .24, 1)
        bev(m, (s*1.165, -3.06, 1.78), (.20, .10, .34), .03, RUB); face(m, [(s*1.085, -3.008, 1.64), (s*1.245, -3.008, 1.64), (s*1.245, -3.008, 1.92), (s*1.085, -3.008, 1.92)], (0, 1, 0), (.13, .15, .18), .08)
        pipe(m, [(s*.96, -2.98, 2.08), (s*1.10, -3.06, 2.10)], .014, col=RUB, sides=4); pipe(m, [(s*1.10, -3.06, 2.10), (s*1.16, -3.06, 1.93)], .014, col=RUB, sides=4)
    half = [(0, 3.315), (.55, 3.305), (.86, 3.260), (1.005, 3.10), (1.035, 2.90), (1.038, 2.66)]; path = [(-x, y) for x, y in half[::-1]] + half[1:]; sc = [(-.06, .30), (0, .30), (.02, .33), (.02, .52), (0, .555), (-.06, .56)]
    for sg, end in ((-1, 2.66), (1, 2.60)): bumper(m, [(x, sg * (y if y > 2.7 else end)) for x, y in path], sc, dim(CREAM, .50) if sg < 0 else RUB)
    m.box((0, -3.340, .430), (.44, .012, .118), col=(.62, .62, .56), emit=.10, faces="yzZ")

    for s, runs in ((-1, ((-2.62, 2.66),)), (1, ((-2.62, -1.66), (-.78, 2.66)))):                                    # waistline and marker lamps
        for a, b in runs: face(m, [(s * (X(z) + .003), y, z) for y, z in ((a, 1.205), (b, 1.205), (b, 1.250), (a, 1.250))], (s, 0, 0), RED)
        for y in (-2.68, .32, 2.50): face(m, [(s * (X(z) + .004), y + k, z) for k, z in ((-.045, .66), (.045, .66), (.045, .70), (-.045, .70))], (s, 0, 0), (1, .30, .02), .5, 1)

    # back
    for s in (-1, 1):
        for z0, z1, cc, e in ((.72, .90, (1, .022, .012), 1.5), (.91, 1.02, (1, .24, .02), .14), (1.03, 1.13, (.50, .47, .43), .10)): m.box((s*.80, 3.225, (z0+z1)/2), (.17, .05, z1 - z0), col=cc, emit=e, faces="YxX", sid=1)
    m.box((0, 3.252, .72), (.46, .012, .125), col=(.72, .42, .02), emit=.18, faces="YzZ"); m.box((0, 3.27, .81), (.40, .05, .03), col=CHR, faces="YzZxX"); m.box((0, 3.27, .793), (.30, .03, .004), col=(1, .85, .6), emit=2., faces="z", sid=1)
    dk = (.05, .04, .02)
    for a, b, z0, z1 in ((-.62, -.60, .62, 1.27), (.60, .62, .62, 1.27), (-.62, .62, .61, .625)): face(m, [(a, 3.2535, z0), (b, 3.2535, z0), (b, 3.2535, z1), (a, 3.2535, z1)], (0, 1, 0), dk)
    for s in (-1, 1): grid(m, [[(s * (X(z) + .003), y, z) for y in (-1.70 if s > 0 else -1.76, 1.05)] for z in (.585, .600)] , (s, 0, 0), dk) if s < 0 else grid(m, [[(X(z) + .003, y, z) for y in (-.78, 1.05)] for z in (.585, .600)], (1, 0, 0), dk)
    return settle(m)


# ------------------------------------------------------------------ cats

class Flesh:
    """A soft body: ellipsoids and tapering limbs melted into one distance field. Skins are cast onto it from
    inside, so parts that overlap share one surface, one shading and one coat, and no seam shows."""
    def __init__(s, k=.022): s.k, s.e, s.c = k, [], []
    def egg(s, c, r, k=None): s.e.append((np.array(c, float), np.array(r, float), k or s.k)); return s
    def limb(s, pts, k=None):
        for a, b in zip(pts, pts[1:]): s.c.append((np.array(a[:3], float), np.array(b[:3], float), a[3], b[3], k or s.k))
        return s
    def __call__(s, P):
        d = np.full(P.shape[:-1], 9.0)
        def add(d, q, k): h = np.maximum(k - np.abs(d - q), 0) / k; return np.minimum(d, q) - h*h*k/4
        for c, r, k in s.e: q = (P - c) / r; a = np.linalg.norm(q, axis=-1); b = np.linalg.norm(q / r, axis=-1); d = add(d, a * (a - 1) / np.maximum(b, 1e-9), k)
        for a, b, ra, rb, k in s.c: ab = b - a; h = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); d = add(d, np.linalg.norm(P - a - h[..., None] * ab, axis=-1) - (ra + (rb - ra) * h), k)
        return d
    def normal(s, P):
        g = np.stack([s(P + e) - s(P - e) for e in np.eye(3) * 1e-3], -1); return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-12)
    def cast(s, m, C, D, far, coat, body=None, sid=0, ground=.0012):
        """C centres, D directions, both (rings, around, 3): where each ray first leaves this part. Shaded as part of `body`."""
        t = np.linspace(0, 1, 40); far = np.broadcast_to(far, C.shape[:-1]); f = s(C[..., None, :] + D[..., None, :] * (far[..., None] * t)[..., None])
        out = f > 0; k = np.where(out.any(-1), out.argmax(-1), 39); lo, hi = far * t[np.maximum(k - 1, 0)], far * t[k]
        for _ in range(14): mid = (lo + hi) / 2; o = s(C + D * mid[..., None]) > 0; hi = np.where(o, mid, hi); lo = np.where(o, lo, mid)
        P = C + D * hi[..., None]; N = (body or s).normal(P); P[..., 2] = np.maximum(P[..., 2], ground); n = P.shape[1]
        for i in range(len(P) - 1):
            for j in range(n):
                q = [(i, j), (i, (j+1) % n), (i+1, (j+1) % n), (i+1, j)]; p = [P[a] for a in q]
                if max(v[2] for v in p) <= ground + 1e-6 or np.linalg.norm(np.cross(p[2] - p[0], p[3] - p[1])) < 1e-9: continue
                g = np.cross(p[2] - p[0], p[3] - p[1]); g /= np.linalg.norm(g)
                if sum(N[a] @ g for a in q) < 0: q, p, g = [q[0], q[3], q[2], q[1]], [p[0], p[3], p[2], p[1]], -g
                i0 = m.n; m.quad(*p, normals=[tuple(N[a] if N[a] @ g > .1 else g) for a in q], sid=sid, uv=UV)
                if m.n > i0: m.C[i0:] = [coat(v) for v in p]
    def paw(s, m, c, body, coat, seg=7, rings=4):
        a = [[(math.pi * (i + (i == 0) * .001) / rings, math.tau * j / seg) for j in range(seg)] for i in range(rings + 1)]
        s.cast(m, np.array([[c] * seg] * (rings + 1), float), np.array([[(math.sin(q) * math.cos(w), math.sin(q) * math.sin(w), -math.cos(q)) for q, w in r] for r in a]), .030, coat, body)
    def limbskin(s, m, path, seg, far, coat, body=None, tip=False):
        """Skin along a line. tip closes the far end round."""
        p = [V(q) for q in path]; C, D = [], []; u = None
        for i, q in enumerate(p):
            d = (p[min(i+1, len(p)-1)] - p[max(i-1, 0)]).normalized(); r = u or basis(d)[1]; u = (r - d * r.dot(d)).normalized(); v = d.cross(u)
            C.append([tuple(q)] * seg); D.append([tuple(u * math.cos(math.tau*j/seg) + v * math.sin(math.tau*j/seg)) for j in range(seg)])
        if tip:
            for e in (.9, 0): C.append([tuple(p[-1])] * seg); D.append([tuple((V(w) * e + d * (1 - e*e) ** .5).normalized()) for w in D[len(p)-1]])
        s.cast(m, np.array(C), np.array(D), far, coat, body)

def cat_head(m, F, o, tilt, turn, coat, k=1.12, seg=14):
    """Skull, ears, face. o is the middle of the head; the face looks toward -Y before turning."""
    a, b = spin("x", tilt), spin("z", turn); T = lambda p: b(a(V(p))) * k; W = lambda p: V(o) + T(p); w = lambda p: tuple(W(p))
    H = Flesh(.022); e = lambda c, r, j=None: [f.egg(w(c), tuple(q * k for q in r), j) for f in (F, H)]
    e((0, 0, .002), (.043, .045, .038)); e((0, -.034, -.013), (.021, .019, .014), .016)
    for s in (-1, 1): e((s*.022, -.016, -.010), (.021, .022, .019))
    def skin():
        rings = 10; C, D = [], []
        for i in range(rings + 1):
            q = math.pi * i / rings; C.append([w((0, -.006, 0))] * seg); D.append([tuple(T((math.sin(q) * math.cos(math.tau*j/seg), -math.cos(q), math.sin(q) * math.sin(math.tau*j/seg)))) for j in range(seg)])
        H.cast(m, np.array(C), np.array(D), .070, coat, F)
        blk, pink = (.020, .018, .017), (.105, .068, .062)
        for s in (-1, 1):                              # ears: a scoop with a thin back
            tip = W((s*.0385, .002, .0665)); A = [W((s*x, y, z)) for x, y, z in ((.0070, -.008, .034), (.017, .013, .031), (.036, .014, .020), (.0465, -.006, .008))]; mid = W((s*.028, -.012, .030))
            for i in range(3): face(m, [A[i], A[i+1], tip], (A[i] + A[i+1]) / 2 - mid + T((0, .004, 0)), blk)
            h = W((s*.029, .004, .036)); [face(m, [p, q, tip * .94 + h * .06], T((0, -1, .1)), c) for p, q, c in ((A[0], h, dim(pink, .8)), (h, A[3], pink))]; face(m, [A[0], h, A[3]], T((0, -1, .3)), dim(pink, .5))
            e = W((s*.0195, -.0392, .0075)); t2 = lambda p, s=s: T(spin("z", s*.42)(spin("y", -s*.22)(V(p))))
            ball(m, e, (.0092*k, .0056*k, .0074*k), (.30, .27, .05), 8, 4, emit=.16, rot=lambda p, f=t2: f(p) / k); ball(m, e + t2((0, -.0040, 0)), (.0036*k, .0025*k, .0066*k), (.004, .004, .004), 5, 4, rot=lambda p, f=t2: f(p) / k)
        n = W((0, -.0535, -.0045)); face(m, [n + T((-.0062, .001, .0035)), n + T((.0062, .001, .0035)), n + T((0, -.0015, -.0045))], T((0, -1, .1)), pink)
        for s in (-1, 1): pipe(m, [W((0, -.0535, -.0105)), W((s*.007, -.0515, -.0165)), W((s*.0135, -.0455, -.0150))], .0011, col=blk, sides=3)
    return skin

COAL, MILK = (.026, .023, .022), (.60, .57, .52)
def patches(white, black=(), soft=.16):
    """Two-colour coat, cow-cat rules: black unless inside a white spot, white unless inside a black one. Edges wander, as fur does."""
    def f(p):
        x, y, z = p; w = .12 * (math.sin(x*190 + z*90) + math.sin(y*170 - z*130)); q = lambda S: min([math.sqrt(sum(((a - b) / r) ** 2 for a, b, r in zip(p, c, rr))) - 1 for c, rr in S] or [9]) + w
        h = lambda d: min(1, max(0, .5 - d / soft)); g = 1 + .08 * math.sin(x*410 + 1) * math.sin(y*370) * math.sin(z*390); return dim(mix(COAL, MILK, h(q(white)) * (1 - h(q(black)))), g)
    return f

def straycat_mesh():
    """Black and white, nobody's, sitting where it can see both ends of the street."""
    m = Mesh("straycat", False); F, B = Flesh(.030), Flesh(.030)
    for f in (F, B):
        f.egg((0, .080, .078), (.076, .080, .074)).egg((0, .042, .140), (.064, .064, .078)).egg((0, .004, .192), (.054, .052, .060)).egg((0, -.024, .160), (.046, .040, .058)).egg((0, -.018, .258), (.042, .042, .046))
        for s in (-1, 1): f.egg((s*.056, .042, .062), (.037, .066, .058)).egg((s*.031, -.026, .128), (.026, .034, .056))
    fore = {s: [(s*.031, -.030, .140, .024), (s*.031, -.050, .088, .0175), (s*.030, -.056, .024, .0140)] for s in (-1, 1)}; hind = {s: [(s*.064, .010, .020, .018), (s*.067, -.036, .014, .014)] for s in (-1, 1)}
    P = {}
    for s in (-1, 1):
        for q, l, c in ((0, fore[s], (s*.030, -.068, .012)), (1, hind[s], (s*.068, -.046, .012))):
            g = P[s, q] = (Flesh(.014).limb(l).egg(c, (.0170, .0240, .0135), .010), c); F.limb(l, .018).egg(c, (.0170, .0240, .0135), .010)
    coat = patches([((0, -.070, .160), (.044, .055, .085)), ((.004, -.092, .284), (.027, .040, .022)), ((.010, -.080, .325), (.0075, .05, .035)), ((0, -.066, .03), (.070, .045, .075)), ((.068, -.045, .012), (.026, .034, .03)), ((-.068, -.045, .012), (.026, .034, .03)), ((-.075, .055, .060), (.040, .055, .065))])
    head = cat_head(m, F, (.004, -.036, .300), .08, .36, coat)
    tail = curve([(0, .118, .036), (.050, .170, .018), (.105, .120, .0155), (.120, .040, .0150), (.106, -.040, .0145), (.066, -.096, .0140), (.014, -.112, .0135)], 11)
    G = Flesh(.02); G.limb([(*p, q) for p, q in zip(tail, [.021, .020, .019, .018, .0175, .017, .0165, .016, .0155, .014, .012])]); tip = patches([((.02, -.108, .013), (.045, .03, .03))])
    # trunk: rings that turn from the rump up into the neck
    sp = curve([(0, .108, .003), (0, .100, .050), (0, .070, .105), (0, .036, .160), (0, .004, .208), (0, -.018, .256), (0, -.034, .300)], 12); C, D = [], []; n = 14
    for i, q in enumerate(sp):
        d = V((0, -.55, .85)) if i > 2 else V((0, -.12 - .2*i, 1)); d.normalize(); u = V((1, 0, 0)); v = d.cross(u); C.append([tuple(q)] * n); D.append([tuple(u * math.cos(math.tau*j/n) + v * math.sin(math.tau*j/n)) for j in range(n)])
    B.cast(m, np.array(C), np.array(D), .145, coat, F)
    for (s, q), (g, c) in P.items():
        a = [V(k[:3]) for k in (hind if q else fore)[s]]; g.limbskin(m, a if q else [a[0], a[1], a[1].lerp(a[2], .5), a[2]], 7, .030, coat, F); g.paw(m, c, F, coat)
    head(); G.limbskin(m, tail, 6, .03, tip, tip=True)
    return settle(m, reach=.16, floor=.35)

def straycatwalk_mesh():
    """The same cat, going somewhere, not for you."""
    m = Mesh("straycatwalk", False); F, B = Flesh(.030), Flesh(.030)
    legs = [(0, [(-.033, -.130, .165, .029), (-.032, -.150, .105, .0175), (-.030, -.192, .058, .0130), (-.029, -.214, .026, .0120)], (-.029, -.228, .017)),        # reaching
            (0, [(.033, -.120, .165, .029), (.032, -.098, .105, .0175), (.030, -.062, .060, .0130), (.029, -.042, .024, .0120)], (.029, -.054, .012)),               # pushing back
            (1, [(.036, .112, .165, .042), (.038, .066, .118, .027), (.034, .072, .070, .0145), (.030, .036, .026, .0120)], (.030, .022, .012)),                      # stepping in
            (1, [(-.036, .122, .165, .042), (-.038, .108, .112, .027), (-.034, .172, .076, .0145), (-.030, .188, .032, .0120)], (-.030, .176, .014))]                 # leaving
    for f in (F, B):
        f.egg((0, -.105, .188), (.049, .070, .058)).egg((0, -.030, .186), (.054, .085, .056)).egg((0, .055, .188), (.047, .070, .050)).egg((0, .115, .190), (.052, .056, .054)).limb([(0, -.140, .205, .044), (0, -.185, .232, .038)])
        for s in (-1, 1): f.egg((s*.030, .110, .165), (.030, .050, .052)).egg((s*.028, -.125, .175), (.028, .040, .050))
    P = []
    for h, l, c in legs: P.append(Flesh(.016).limb(l).egg(c, (.0165, .0240, .0130), .010)); F.limb(l, .022).egg(c, (.0165, .0240, .0130), .010)
    coat = patches([((0, -.185, .175), (.050, .055, .060)), ((0, -.040, .118), (.075, .115, .046)), ((.004, -.285, .236), (.027, .050, .022)), ((.008, -.270, .275), (.0075, .05, .035)), ((-.05, .03, .16), (.03, .055, .045))] + [(c, (.04, .055, .072)) for *_, c in legs])
    head = cat_head(m, F, (0, -.220, .256), .05, 0, coat)
    C, D = [], []; n = 14; ys = [-.200, -.178, -.158, -.132, -.105, -.070, -.030, .010, .050, .088, .120, .146, .162]; zz = table((-.200, .240), (-.158, .216), (-.12, .195), (0, .188), (.12, .190), (.162, .196))
    for i, y in enumerate(ys):
        t = V((0, 1, -.62 if y < -.15 else -.25 if y < -.12 else 0)).normalized(); u = V((1, 0, 0)); v = t.cross(u); C.append([(0, y, zz(y))] * n); D.append([tuple(u * math.cos(math.tau*j/n) + v * math.sin(math.tau*j/n)) for j in range(n)])
    C.append([(0, .140, .194)] * n); D.append([(0, 1, .05)] * n); B.cast(m, np.array(C), np.array(D), .115, coat, F)
    for g, (h, p, c) in zip(P, legs):
        a = [V(q[:3]) for q in p]; g.limbskin(m, [a[0], a[1], a[1].lerp(a[2], .55), a[2], a[3]], 7, .048 if h else .034, coat, F); g.paw(m, c, F, coat, 7, 3)
    tail = curve([(0, .148, .205), (0, .190, .230), (0, .214, .282), (.002, .216, .338), (.004, .228, .388), (.006, .254, .410)], 7); G = Flesh(.02); G.limb([(*p, q) for p, q in zip(tail, (.018, .0165, .0155, .0145, .014, .013, .0105))]); G.limbskin(m, tail, 6, .03, patches([((.006, .256, .413), (.03, .026, .026))]), tip=True)
    head(); return settle(m, reach=.16, floor=.35)


# ------------------------------------------------------------------ loads and vessels

def steamers_mesh():
    """Seven bamboo steamers and a lid, stacked by someone in a hurry."""
    m = Mesh("steamers", False); rg = random.Random(7); n = 14; h = .064; z = 0.0; x = y = 0.0; lean = V((.40, -.92, 0))
    wood, dark, pale = (.185, .128, .072), (.060, .035, .018), (.29, .222, .138)
    for k in range(8):
        a = rg.uniform(0, math.tau); off = lean * (.0010 * k * k) + V((rg.uniform(-.005, .005), rg.uniform(-.005, .005), 0)); tl = V((0, 0, 1)) if k == 0 else spin("x", .010 * k)(spin("y", .006 * k)(V((0, 0, 1)))) + V((rg.uniform(-.012, .012), rg.uniform(-.012, .012), 0))
        o = V((off.x, off.y, z)); ax = tl.normalized(); g = rg.uniform(.82, 1.12) * (.72 if k in (2, 5) else 1); s = rg.uniform(.985, 1.015); w = [rg.uniform(.94, 1.05) for _ in range(n)]
        if k < 7:
            lathe(m, o, ax, [(0, .131 * s), (.020, .132 * s), (.023, .1255 * s), (h * .97, .129 * s), (h * .97, .112 * s)], n, col=lambda i, j: dim((pale, dark, wood, dim(wood, .55))[i], g * w[j] * (.72 if i in (0, 2) and j == (k * 5) % n else 1)), ph=a)
            z += h * ax.z - .0025
        else:
            lathe(m, o, ax, [(0, .133), (.024, .134), (.040, .112), (.058, .062), (.063, 0)], n, col=lambda i, j: dim(pale if i == 0 else wood, w[j] * (1, .95, .72, .95)[i] * (1 if i == 0 or (i + j) % 2 else .70)), ph=a)
            b, u, v = basis(ax); pipe(m, [o + b * q + u * r for r, q in ((-.030, .056), (-.022, .080), (.022, .080), (.030, .056))], .0065, col=dark, sides=4)
    lathe(m, (0, 0, .001), (0, 0, 1), [(0, .100), (.001, 0)], 8, col=dim(dark, .4))
    return settle(m, reach=.12, floor=.28)

def castor(m, x, y, r, w, turn=0.0, plate=.03, col=(.30, .31, .32), seg=10):
    t = spin("z", turn); o = V((x, y, r)); lathe(m, o + t(V((-w/2, .0, 0))), t(V((1, 0, 0))), [(0, 0), (0, r * .55), (.002, r), (w - .002, r), (w, r * .55), (w, 0)], seg, col=lambda i, j: dim(col, .55) if i in (0, 4) else RUB)
    for s in (-1, 1): p = [t(V((s * (w/2 + .006), q, k))) + o for q, k in ((-r*.35, 0), (r*.35, 0), (r*.8, r + .012), (-r*.5, r + .012))]; face(m, p, t(V((s, 0, 0))), col); face(m, p, t(V((-s, 0, 0))), dim(col, .5))
    bev(m, o + V((0, 0, r + .012 + plate / 2)), (w + .05, w + .06, plate), 1e-6, dim(col, .8), skip="Z")

def handcart_mesh():
    """Flat steel trolley. The city runs on these. Handle at the back, +Y."""
    m = Mesh("handcart", False); rg = random.Random(3); steel, paint, rust = (.125, .145, .165), (.030, .075, .062), (.105, .046, .022); L, W, Z = .92, .60, .215
    for s in (-1, 1): bev(m, (s * (W/2 - .02), 0, Z - .012), (.04, L, .055), .006, paint, skip="yY"); m.box((0, s * (L/2 - .012), Z - .012), (W, .024, .055), col=paint, faces="yYzZxX")
    i0 = m.n; n = 7                                                                                             # ribbed deck, worn bright where the loads go
    for k in range(n):
        x0 = -W/2 + .04 + (W - .08) * k / n; x1 = x0 + (W - .08) / n; c = dim(steel, rg.uniform(.75, 1.15))
        grid(m, [[(x, y, Z + z) for x, z in ((x0, -.004), (x0 + .008, .010), (x1 - .008, .010), (x1, -.004))] for y in (-L/2 + .024, -.12, .16, L/2 - .024)], (0, 0, 1), lambda i, j: dim(c, 1 if j == 1 else .45))
    def wear(p, c, e): d = math.sin(p[0]*23 + p[1]*9) * math.sin(p[1]*17 - p[0]*5); return mix(c, rust, max(0, d) * .75) if p[2] > .1 else c, e
    wash(m, i0, wear); face(m, [(-W/2 + .03, -L/2 + .02, Z - .02), (W/2 - .03, -L/2 + .02, Z - .02), (W/2 - .03, L/2 - .02, Z - .02), (-W/2 + .03, L/2 - .02, Z - .02)], (0, 0, -1), dim(BLK, .8))
    for s in (-1, 1):
        castor(m, s * (W/2 - .075), -L/2 + .11, .070, .034, .5 * s + .2); castor(m, s * (W/2 - .075), L/2 - .12, .070, .034, 0)
        pipe(m, [(s * (W/2 - .035), L/2 - .03, Z - .02), (s * (W/2 - .035), L/2 - .20, Z - .055)], .012, col=dim(paint, .8), sides=4)
    k = W/2 - .035; hp = [(-k, L/2 - .03, Z), (-k, L/2 + .055, .86), (-k + .02, L/2 + .070, .925), (-k + .08, L/2 + .076, .955), (k - .08, L/2 + .076, .955), (k - .02, L/2 + .070, .925), (k, L/2 + .055, .86), (k, L/2 - .03, Z)]
    pipe(m, hp, .0145, col=steel, sides=6); pipe(m, [(-k, L/2 + .010, .54), (k, L/2 + .010, .54)], .011, col=steel, sides=5)
    for s in (-1, 1): pipe(m, [(s * .19, L/2 + .076, .955), (s * .06, L/2 + .076, .955)], .0185, col=(.24, .018, .015), sides=6)       # grip, wound with red tape
    c = [(-k + .01, L/2 + .010, .56), (-.16, L/2 + .032, .50), (-.02, L/2 + .030, .555), (.14, L/2 + .034, .47), (k - .01, L/2 + .012, .56)]
    pipe(m, curve(c, 9), .0075, col=(.46, .22, .015), sides=4)                                                                            # the elastic cord that never leaves it
    return settle(m, reach=.25, floor=.28)

def bincart_mesh():
    """Refuse tub on wheels, ridden by a week of cardboard. Handle at the back, +Y."""
    m = Mesh("bincart", False); rg = random.Random(12); G = (.024, .070, .044); L, W, z0, z1 = 1.02, .60, .20, .80
    def ring(z, k, ins=0.0):
        w, l, c = W/2 * k - ins, L/2 * k - ins, .06; return [(sx * a, sy * b, z) for sx, sy, a, b in ((1, -1, w - c, l), (1, -1, w, l - c), (1, 1, w, l - c), (1, 1, w - c, l), (-1, 1, w - c, l), (-1, 1, w, l - c), (-1, -1, w, l - c), (-1, -1, w - c, l))]
    i0 = m.n; sweep(m, [ring(z0, .84), ring(.34, .875), ring(z1 - .05, .985)], G); sweep(m, [ring(z1 - .05, 1.0, -.012), ring(z1, 1.0, -.016), ring(z1 + .001, 1.0, .02)], dim(G, 1.3)); lid(m, ring(z0, .84), (0, 0, -1), dim(G, .3)); lid(m, ring(z1 - .06, .97), (0, 0, 1), BLK)
    for s in (-1, 1):
        for y in (-.26, .0, .26): m.box((s * (.272), y, .50), (.05, .035, .46), col=dim(G, .85), faces="yY" + ("X" if s > 0 else "x"))
    wash(m, i0, lambda p, c, e: (mix((.055, .045, .035), c, min(1, max(.15, (p[2] - .16) / .40 + .2 * math.sin(p[0]*31 + p[1]*19)))), e))
    for s in (-1, 1): castor(m, s * .215, -.33, .075, .036, .4 * s, plate=.035); lathe(m, (s * .235, .33, .115), (s, 0, 0), [(0, .110), (.052, .115), (.054, .070), (.040, .062), (.044, 0)], 12, col=lambda i, j: RUB if i < 2 else (.16, .165, .17))
    pipe(m, [(-.24, L/2 - .02, .70), (-.24, L/2 + .11, .86), (-.20, L/2 + .15, .90), (.20, L/2 + .15, .90), (.24, L/2 + .11, .86), (.24, L/2 - .02, .70)], .015, col=(.24, .25, .26), sides=5)
    # cardboard: thin, sagging, no two the same
    kraft = (.27, .180, .100); z = z1 + .004; X = []
    for k in range(9):
        w, l = rg.uniform(.60, .86), rg.uniform(.95, 1.34); a = spin("z", rg.uniform(-.16, .16)); ox, oy = rg.uniform(-.05, .05), rg.uniform(-.07, .05); t = rg.choice((.010, .014, .020)); c = dim(kraft, rg.uniform(.62, 1.18)); sag = rg.uniform(.012, .030) * (1.3 - k * .08)
        if k in (3, 6): c = mix(c, (.38, .37, .34), .7)
        f = lambda u, v, q: a(V((u * w/2, v * l/2, 0))) + V((ox, oy, z + q - sag * max(0, abs(v) - .45) ** 1.5 * 3.0))
        us, vs = (-1, 1), (-1, -.5, .5, 1); show = k == 8
        grid(m, [[f(u, v, t) for u in us] for v in vs], (0, 0, 1), c)
        for s in us: grid(m, [[f(s, v, q) for v in vs] for q in (0, t)], a(V((s, 0, 0))), dim(c, .50)); face(m, [f(-1, s, 0), f(1, s, 0), f(1, s, t), f(-1, s, t)], a(V((0, s, 0))), dim(c, .45))
        if k in (0, 1, 2, 3, 5): [face(m, [f(-1, s, 0), f(1, s, 0), f(1, s * .5, 0), f(-1, s * .5, 0)], (0, 0, -1), dim(c, .5)) for s in us]
        X.append((f, t))
        if show: face(m, [f(-.06, -1, t + .0015), f(.06, -1, t + .0015), f(.06, -.5, t + .0015), f(-.06, -.5, t + .0015)], (0, 0, 1), (.50, .38, .20)); grid(m, [[f(u, v, t + .0015) for u in (-.06, .06)] for v in (-.5, .5)], (0, 0, 1), (.50, .38, .20))
        z += t + .0035
    # raffia string, pulled tight over whatever sticks out furthest
    zt = z + .002; red = (.42, .022, .028)
    def hull(P):
        P = sorted(P, key=lambda p: -p[1]); o = [P[0]]
        while o[-1] is not P[-1]: a = o[-1]; o.append(min((p for p in P if p[1] < a[1] - 1e-6), key=lambda p: math.atan2(a[1] - p[1], p[0] - a[0])))
        return o
    def cross(along, at):                       # where the string leaves each sheet: scan its edge
        S = []
        for s in (-1, 1):
            E = [(0.0, zt)]
            for f, t in X:
                q = [f(s, v, t) if along == "x" else f(v, s, t) for v in np.linspace(-1, 1, 25)]; p = min(q, key=lambda p: abs((p.y if along == "x" else p.x) - at)); E.append((s * (p.x if along == "x" else p.y) + .004, p.z + .005))
            h = hull(E + [(.308 if along == "x" else .518, z1 - .03)]); S.append([((s * a, at, b) if along == "x" else (at, s * a, b)) for a, b in h[1:]])
        return [*S[0][::-1], *([(at, -.24, zt), (at, .24, zt)] if along == "y" else []), *S[1]]
    for along, at in (("x", -.27), ("x", .25), ("y", .02)): pipe(m, cross(along, at), .0065, col=red, sides=3)
    for s in (-1, 1): face(m, [(.02, -.27, zt + .006), (.02 + s * .085, -.31, zt + .020), (.02 + s * .06, -.235, zt + .028)], (0, 0, 1), red)
    # a carrier bag on the handle, tins inside
    lathe(m, (-.13, L/2 + .175, .50), (0, 0, 1), [(0, .03), (.02, .072), (.12, .088), (.20, .070), (.27, .030), (.36, .002)], 7, col=lambda i, j: dim((.24, .235, .22), (1, .62, 1.15, .80)[(i + j * 2) % 4]), bend=lambda p: p + V((.012 * math.sin(p.z * 41 + p.y * 30), .014 * math.sin(p.z * 37 + p.x * 50), 0)))
    return settle(m, reach=.30, floor=.26)

def gasbottles_mesh():
    """Three cylinders behind a restaurant, chained to each other as if that settled it."""
    m = Mesh("gasbottles", False); red = (.235, .013, .010); n = 14; P = [(-.175, -.10, 0, 1.0), (.170, -.115, .7, 1.0), (.010, .195, 1.9, .84)]; r = .158
    for q, (x, y, ph, k) in enumerate(P):
        H = .86 * k; prof = [(0, r * .84), (.045, r * .84), (.085, r), (H * .5, r * 1.012), (H - .10, r), (H - .035, r * .82), (H, r * .36)]
        i0 = m.n; lathe(m, (x, y, 0), (0, 0, 1), prof, n, col=lambda i, j: dim(red, .55) if i < 1 else red, ph=ph)
        wash(m, i0, lambda p, c, e: (mix((.10, .040, .020), dim(c, .85 + .32 * math.sin(p[2] * 9 + q * 2 + math.atan2(p[1] - y, p[0] - x) * 2) * math.sin(math.atan2(p[1] - y, p[0] - x) * 3 + q)), min(1, .25 + p[2] / .22)), e))
        if q < 2:                                              # the weld, and a label gone blank in the rain
            lathe(m, (x, y, H * .5), (0, 0, 1), [(-.006, r * 1.012 + .0015), (.006, r * 1.012 + .0015)], n, col=dim(red, .30), ph=ph)
            i0 = m.n; g = [-1.95 + q * .3 + .24 * j for j in range(4)]; grid(m, [[(x + (r * 1.009 + .003) * math.cos(a), y + (r * 1.009 + .003) * math.sin(a), z) for a in g] for z in (H * .5 + .03, H * .5 + .20)], lambda c: (c.x - x, c.y - y, 0), (.42, .39, .33)); wash(m, i0, lambda p, c, e: (dim(c, .7 + .3 * math.sin(p[0]*60 + p[2]*40)), e))
        # collar with hand holes, valve, hose
        a0 = -2.2 + ph; A = [a0 + 4.4 * j / 6 for j in range(7)]
        for o, rr in ((1, .086), (-1, .083)): grid(m, [[(x + rr * math.cos(a), y + rr * math.sin(a), z) for a in A] for z in (H - .03, H + .105)], lambda c, o=o: ((c.x - x) * o, (c.y - y) * o, 0), dim(red, .8 if o > 0 else .4))
        lathe(m, (x, y, H - .01), (0, 0, 1), [(0, .026), (.050, .020), (.052, .032), (.078, .032), (.080, 0)], 6, col=lambda i, j: (.34, .24, .09) if i < 2 else (.045, .045, .05))
        b = V((math.cos(ph + 2.9), math.sin(ph + 2.9), 0)); pipe(m, [V((x, y, H + .028)), V((x, y, H + .030)) + b * .055], .013, col=(.34, .24, .09), sides=5)
    c = [V((x, y, 0)) for x, y, *_ in P]; pipe(m, curve([c[0] + V((-.055, .013, .888)), c[0] + V((-.14, .06, .95)), c[2] + V((-.09, -.09, .92)), c[2] + V((-.053, .013, .748))], 6), .009, col=(.50, .20, .015), sides=4)
    # chain: a taut loop around all three
    loop = []; R = r + .012; C = [(-.175, -.10), (.170, -.115), (.010, .195)]
    for i, (a, b) in enumerate(((3.05, 4.67), (4.67, 6.76), (.476, 2.62))): loop += [V((C[i][0] + R * math.cos(q), C[i][1] + R * math.sin(q), .60)) for q in np.linspace(a, b, 6)]
    seg = [(loop[(i+1) % len(loop)] - p).length for i, p in enumerate(loop)]; T = sum(seg); N = 32; pts = []
    for k in range(N):
        d = T * k / N; i = 0
        while d > seg[i]: d -= seg[i]; i += 1
        pts.append(loop[i].lerp(loop[(i+1) % len(loop)], d / seg[i]) + V((0, 0, -.018 * abs(math.sin(k * math.pi / N * 3)))))
    for k in range(N):
        a, b = pts[k], pts[(k+1) % N]; d = (b - a).normalized(); o = V((d.y, -d.x, 0)); u = V((0, 0, 1)); w, t = (.013, .0045) if k % 2 else (.0045, .013); a, b = a - d * .004, b + d * .004; mid = (a + b) / 2; e = o * .004
        q = lambda p, i, j, f: p + e + u * (w * i * f) + o * (t * j * f)
        for i, j, out in ((1, 0, u), (0, 1, o)): face(m, [q(a, i, j, .6) - (o * t if i else u * w) * .6, q(a, i, j, .6) + (o * t if i else u * w) * .6, q(b, i, j, .6) + (o * t if i else u * w) * .6, q(b, i, j, .6) - (o * t if i else u * w) * .6], out, (.30, .30, .31))
    m.box((.0, -.292, .575), (.050, .026, .055), col=(.42, .30, .08), faces="xXyzZ")
    return settle(m, reach=.25, floor=.26)


# ------------------------------------------------------------------ things that glow at ankle height

EARTH = [[(.22, .64, .13), (.78, .64, .13)], [(.50, .95, .13), (.50, .12, .13)], [(.06, .09, .14), (.94, .09, .14)]]                          # 土: the foot longer than the arm, or it is a soldier
GROUND = [[(.03, .62, .11), (.41, .62, .11)], [(.22, .90, .11), (.22, .20, .11)], [(.01, .10, .12), (.42, .27, .08)],                          # 地
          [(.44, .47, .09), (.90, .66, .10), (.885, .36, .10), (.79, .33, .05)], [(.675, .95, .10), (.675, .26, .09)], [(.53, .80, .10), (.53, .13, .11), (.63, .06, .11), (.93, .06, .11), (.965, .25, .05)]]

def shrine_mesh():
    """The earth god's house, at ankle height, by the shutter. He gets electric candles now."""
    m = Mesh("shrine", False); R, G = (.165, .0095, .0080), (.46, .27, .050); W, D, H = .27, .19, .34; y0, y1 = -D/2, D/2; t = .012
    bev(m, (0, -.012, .014), (W + .05, D + .075, .028), .005, dim(R, .75), skip="z"); b = .028
    for s in (-1, 1):
        x = s * W/2; face(m, [(x, y0, b), (x, y1, b), (x, y1, b + H + .014), (x, y0, b + H + .014)], (s, 0, 0), dim(R, .9))
        xi = s * (W/2 - t); i0 = m.n; grid(m, [[(xi, y, z) for y in (y0, y1 - .010)] for z in (b, b + .10, b + .20, b + H)], (-s, 0, 0), (.42, .020, .012), .3); wash(m, i0, lambda p, c, e: (c, .10 + .62 * math.exp(-((p[2] - .11) / .11) ** 2)))
        m.box((s * (W/2 - .0085), y0 - .002, b + H/2), (.021, .008, H), col=G, faces="yxXY"); m.box((s * (W/2 - .0085), y0 - .0065, b + H/2), (.011, .001, H - .05), col=(.26, .010, .008), faces="y")      # couplet boards, blank
    face(m, [(W/2, y1, b), (-W/2, y1, b), (-W/2, y1, b + H), (W/2, y1, b + H)], (0, 1, 0), dim(R, .7)); face(m, [(-W/2 + t, y0, b + .001), (W/2 - t, y0, b + .001), (W/2 - t, y1 - .01, b + .001), (-W/2 + t, y1 - .01, b + .001)], (0, 0, 1), (.24, .016, .012), .22)
    # roof: a tin gable with turned-up corners and a scalloped gold edge
    zr = b + H; e = W/2 + .034; prof = [(-e, zr + .030), (-e + .035, zr + .012), (-.055, zr + .052), (0, zr + .066), (.055, zr + .052), (e - .035, zr + .012), (e, zr + .030)]
    grid(m, [[(x, y, z) for x, z in prof] for y in (y0 - .038, y1 + .006)], (0, 0, 1), lambda i, j: dim(R, 1.15)); grid(m, [[(x, y, z - .010) for x, z in prof] for y in (y0 - .038, y1 + .006)], (0, 0, -1), dim(R, .5))
    grid(m, [[(x, y0 - .039, z + o) for x, z in prof] for o in (-.013, .003)], (0, -1, 0), G); grid(m, [[(x, y1 + .006, z + o) for x, z in prof] for o in (-.010, 0)], (0, 1, 0), dim(R, .8))
    for s in (-1, 1): face(m, [(s*e, y0 - .038, zr + .020), (s*e, y1 + .006, zr + .020), (s*e, y1 + .006, zr + .030), (s*e, y0 - .038, zr + .030)], (s, 0, 0), dim(R, .9)); top = table(*[(x, z) for x, z in prof]); gx = [-W/2, -.095, -.055, 0, .055, .095, W/2]
    for y, o in ((y0 + .001, -1), (y1 - .001, 1)): grid(m, [[(x, y, zr - .001) for x in gx], [(x, y, top(x) - .0005) for x in gx]], (0, o, 0), dim(R, 1.1 if o < 0 else .7))
    ball(m, (0, y0 - .001, zr + .020), (.013, .005, .013), G, 8, 4, emit=.2)
    pipe(m, [(-W/2 + t, y0 - .001, b + H - .008), (W/2 - t, y0 - .001, b + H - .008)], .006, col=G, sides=4)
    # gold panel, lit from below by the candles
    yp = y1 - .022; i0 = m.n; hw, z0, z1 = .064, b + .070, b + .300; grid(m, [[(x, yp, z) for x in (-hw, 0, hw)] for z in np.linspace(z0, z1, 4)], (0, -1, 0), (.74, .43, .085), .5)
    wash(m, i0, lambda p, c, e: (c, .85 - 2.5 * (p[2] - z0))); i0 = m.n; grid(m, [[(x, yp + .012, z) for x in (-W/2 + t, 0, W/2 - t)] for z in (b, b + .16, b + H)], (0, -1, 0), (.38, .018, .011), .4); wash(m, i0, lambda p, c, e: (c, .10 + .45 * math.exp(-((p[2] - .11) / .11) ** 2)))
    for s in (-1, 1): m.box((s * (hw + .004), yp - .001, (z0+z1)/2), (.009, .008, z1 - z0 + .018), col=(.40, .015, .010), emit=.2, faces="yxX")
    for S, z in ((EARTH, z0 + .122), (GROUND, z0 + .014)): strokes(m, S, lambda x, y: V((-.046 + x * .092, yp - .0022, z + y * .094)), (.36, .006, .005), .10, out=(0, -1, 0))
    # candles, burner, incense, an orange
    for s in (-1, 1):
        c = V((s * .092, y0 + .030, b)); lathe(m, c, (0, 0, 1), [(0, .017), (.010, .017), (.012, .010), (.078, .010), (.080, 0)], 7, col=lambda i, j: G if i < 2 else (.62, .020, .014), emit=lambda i, j: .1 if i < 2 else .5)
        lathe(m, c + V((0, 0, .079)), (0, 0, 1), [(0, .0045), (.012, .0095), (.036, 0)], 6, col=(1, .30, .06), emit=lambda i, j: 6.5 if i == 0 else 4.5, sid=1)
    c = V((0, y0 + .040, b)); lathe(m, c, (0, 0, 1), [(0, .020), (.008, .017), (.024, .030), (.040, .029), (.036, 0)], 9, col=lambda i, j: (.20, .17, .14) if i == 3 else (.42, .23, .040), emit=.12)
    for k, (dx, dy) in enumerate(((-.016, .004), (.001, -.005), (.014, .006))):
        a, d = c + V((dx * .5, dy * .5, .034)), V((dx * 1.5, dy, .118 - .016 * k)); pipe(m, [a, a + d], .0014, col=(.24, .085, .035), sides=3, emit=.1); pipe(m, [a + d, a + d * 1.07], .0024, col=(1, .16, .03), emit=5.0, sides=4, sid=1)
    ball(m, (.052, y0 + .006, b + .021), (.0215, .0215, .0200), (.62, .20, .012), 9, 6, emit=.10); lathe(m, (.052, y0 + .006, b + .040), (0, 0, 1), [(0, .0045), (.003, 0)], 4, col=(.05, .09, .02))
    lathe(m, (.052, y0 + .006, b + .001), (0, 0, 1), [(0, .014), (.005, .026), (.003, 0)], 8, col=(.45, .45, .43))
    wash(m, 0, lambda p, c, e: (mix((.040, .028, .022), c, min(1, .45 + p[2] / .10)), e) if e == 0 else (c, e))
    return settle(m, reach=.10, floor=.30, lit=.12)

def fishtank_mesh():
    """Supper, still swimming. The glass is there from inside only, so every side looks through to the lit water."""
    m = Mesh("fishtank", False); rg = random.Random(21); L, W, z0, z1 = 1.24, .56, .70, 1.24; hl, hw = L/2, W/2; al = (.24, .25, .26); wl = z1 - .055
    # stand: angle iron, a drip tray, a pump, a hose
    for sx in (-1, 1):
        for sy in (-1, 1): m.box((sx * (hw - .018), sy * (hl - .018), z0 / 2), (.036, .036, z0), col=dim(al, .55), faces="xXyY")
        m.box((sx * (hw - .018), 0, .20), (.03, L - .07, .03), col=dim(al, .5), faces="xXZz"); m.box((0, sx * (hl - .018), .20), (W - .07, .03, .03), col=dim(al, .5), faces="yYZz")
    m.box((0, 0, .222), (W - .06, L - .06, .012), col=(.09, .095, .10), faces="ZzxXyY"); bev(m, (0, .30, .315), (.24, .32, .17), .02, (.42, .43, .42), skip="z"); m.box((0, .30, .404), (.25, .33, .014), col=(.34, .35, .34), faces="xXyYZ")
    bev(m, (.03, -.30, .285), (.15, .20, .11), .02, (.020, .035, .085), skip="z"); pipe(m, curve([(.03, -.21, .30), (.10, -.05, .33), (.24, .02, .50), (.265, .03, .80), (.262, .03, z1 + .015), (.20, .03, z1 + .03), (.19, .03, wl - .02)], 8), .012, col=(.085, .11, .095), sides=4)
    # tank
    m.box((0, 0, z0 + .010), (W + .012, L + .012, .036), col=al, faces="xXyYz"); water = (.06, .62, .66)
    def lum(p): q = min(1, max(0, (p[2] - z0) / (wl - z0))); return .26 + 1.05 * q ** 1.7
    i0 = m.n; e = .010; zz = (z0 + .028, z0 + .20, z0 + .36, wl)
    for s in (-1, 1): grid(m, [[(s * (hw - e), y, z) for y in (-hl + e, -.2, .2, hl - e)] for z in zz], (-s, 0, 0), water); grid(m, [[(x, s * (hl - e), z) for x in (-hw + e, hw - e)] for z in zz], (0, -s, 0), water)
    wash(m, i0, lambda p, c, k: (mix((.018, .30, .42), c, min(1, (p[2] - z0) / .5)), lum(p) * (.82 + .18 * math.cos(p[1] * 5.0))))
    i0 = m.n; grid(m, [[(x, y, z0 + .030) for x in (-hw + e, 0, hw - e)] for y in np.linspace(-hl + e, hl - e, 5)], (0, 0, 1), (.20, .30, .26), .35); wash(m, i0, lambda p, c, k: (dim(c, rg.uniform(.7, 1.2)), k))
    grid(m, [[(x, y, wl) for x in (-hw + e, 0, hw - e)] for y in (-hl + e, -.3, 0, .3, hl - e)], (0, 0, 1), lambda i, j: (.30, .86, .84) if (i + j) % 2 else (.42, .95, .90), .85, 1); face(m, [(-hw + e, -hl + e, wl - .002), (hw - e, -hl + e, wl - .002), (hw - e, hl - e, wl - .002), (-hw + e, hl - e, wl - .002)], (0, 0, -1), (.55, 1, .95), 1.2, 1)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box((sx * (hw - .006), sy * (hl - .006), (z0 + z1) / 2), (.022, .022, z1 - z0), col=al, faces="xXyY")
        m.box((sx * (hw - .006), 0, z1), (.022, L, .024), col=al, faces="xXzZ"); m.box((0, sx * (hl - .006), z1), (W, .022, .024), col=al, faces="yYzZ")
    # lamp on two brackets
    for y in (-.42, .42): pipe(m, [(-hw + .004, y, z1), (-hw + .03, y, z1 + .10), (.0, y, z1 + .125)], .008, col=al, sides=4)
    m.box((0, 0, z1 + .135), (.17, 1.02, .030), col=(.36, .37, .37), faces="xXyYZ"); m.box((0, 0, z1 + .119), (.13, .98, .010), col=(.55, 1, .96), emit=4.6, faces="xXyYz", sid=1)
    # fish
    def fish(c, yaw, k, body, belly, fin, tall=1.0, roll=0.0):
        t = spin("z", yaw); r = spin("x", roll); P = lambda x, y, z: V(c) + t(r(V((x, y, z)))) * k; n = 6
        prof = [(-.150, .006, .010, -.002), (-.115, .022, .032, 0), (-.050, .034, .054, .004), (.030, .028, .046, .003), (.090, .012, .020, 0), (.115, .006, .017, 0)]; R = [[P(a * math.cos(math.tau * (j + .5) / n), y, b * tall * math.sin(math.tau * (j + .5) / n) + o) for j in range(n)] for y, a, b, o in prof]
        i0 = m.n; sweep(m, R, lambda i, j: belly if math.sin(math.tau * (j + 1) / n) < -.3 else dim(body, 1.25 if i % 2 else .85), .34, ends="a")
        for o in (-1, 1):
            q = t(V((o, 0, 0))); face(m, [P(0, .108, .012), P(0, .108, -.012), P(0, .165, -.045 * tall), P(0, .150, 0)], q, fin, .3); face(m, [P(0, .108, .012), P(0, .150, 0), P(0, .165, .045 * tall)], q, fin, .3)
            face(m, [P(0, -.070, .046 * tall), P(0, .060, .034 * tall), P(0, .070, .052 * tall), P(0, -.030, .080 * tall)], q, fin, .3); face(m, [P(o*.030, -.060, -.004), P(o*.028, -.050, -.020), P(o*.060, .0, -.026)], q, fin, .3); face(m, [P(o*.0245, -.118, .013), P(o*.0265, -.108, .005), P(o*.0275, -.099, .013), P(o*.0265, -.108, .021)], q, (.006, .006, .006))
    fish((-.10, -.30, z0 + .17), .22, 1.42, (.30, .10, .040), (.42, .24, .14), (.24, .07, .03), 1.0)                       # grouper, resigned
    fish((.11, .08, z0 + .33), -2.70, 1.10, (.50, .050, .030), (.62, .26, .20), (.55, .07, .04), 1.22)                     # red snapper
    fish((-.04, .36, z0 + .26), .15, 1.22, (.24, .29, .29), (.60, .64, .60), (.16, .20, .20), 1.30, .08)                    # bream
    fish((.12, -.28, z0 + .085), 1.25, 1.05, (.16, .14, .060), (.40, .36, .22), (.12, .10, .04), .85)
    # bubbles off an airstone, and a blank price ticket
    for k in range(9): z = z0 + .05 + (wl - z0 - .07) * k / 8; q = .004 + .0060 * k / 8 + rg.uniform(0, .003); ball(m, (-.17 + rg.uniform(-.018, .018), .10 + rg.uniform(-.03, .03) * (1 + k * .1), z), q, (.70, 1, 1), 4, 3, emit=1.7)
    for s in (-1, 1): face(m, [(s * (hw + .008), -.11, z0 + .035), (s * (hw + .008), .09, z0 + .035), (s * (hw + .008), .09, z0 + .155), (s * (hw + .008), -.11, z0 + .155)], (s, 0, 0), (.62, .42, .030), .22); face(m, [(s * (hw + .009), -.095, z0 + .050), (s * (hw + .009), .075, z0 + .050), (s * (hw + .009), .075, z0 + .066), (s * (hw + .009), -.095, z0 + .066)], (s, 0, 0), (.45, .02, .015), .22)
    return settle(m, reach=.25, floor=.35, lit=.2)

def menuboard_mesh():
    """Pavement board, two faces, nothing chalked on it yet. The frame is a strip of tube that somebody plugged in."""
    m = Mesh("menuboard", False); wd, hw, z0, z1 = (.060, .033, .019), .32, .10, 1.02; glow = (1, .62, .24)
    for s in (-1, 1):
        n = V((0, s, .245)).normalized(); f = lambda x, z, d=0.0, s=s, n=n: V((x, s * (.262 - .228 * z), z)) + n * d
        def bar(x0, x1, za, zb, d0, d1, col, faces="ftbiol", e=0.0, sid=0):
            q = {"f": [(x0, za, d1), (x1, za, d1), (x1, zb, d1), (x0, zb, d1)], "i": [(x0, za, d0), (x1, za, d0), (x1, zb, d0), (x0, zb, d0)], "t": [(x0, zb, d0), (x1, zb, d0), (x1, zb, d1), (x0, zb, d1)], "b": [(x0, za, d0), (x1, za, d0), (x1, za, d1), (x0, za, d1)], "l": [(x0, za, d0), (x0, zb, d0), (x0, zb, d1), (x0, za, d1)], "o": [(x1, za, d0), (x1, zb, d0), (x1, zb, d1), (x1, za, d1)]}
            O = {"f": n, "i": -n, "t": (0, 0, 1), "b": (0, 0, -1), "l": (-1, 0, 0), "o": (1, 0, 0)}
            for c in faces: face(m, [f(*p) for p in q[c]], O[c], col, e, sid)
        for x in (-1, 1): a, b = sorted((x * hw, x * (hw - .048))); bar(a, b, .006, z1, -.016, .020, wd)
        for za, zb in ((z0, z0 + .05), (z1 - .05, z1)): bar(-hw + .048, hw - .048, za, zb, -.014, .018, dim(wd, 1.1), "ftbi")
        # the board itself: dark, wiped with a wet cloth, warm at the edges where the tube reaches it
        xs, zs = [-hw + .048, -.235, -.12, 0, .12, .235, hw - .048], [z0 + .05, .20, .38, .58, .76, .92, z1 - .05]; i0 = m.n; grid(m, [[f(x, z) for x in xs] for z in zs], n, (.020, .024, .023), .4); face(m, [f(xs[0], zs[0], -.008), f(xs[-1], zs[0], -.008), f(xs[-1], zs[-1], -.008), f(xs[0], zs[-1], -.008)], -n, dim(wd, .5))
        def smear(p, c, e, s=s):
            edge = min(hw - .048 - abs(p[0]), p[2] - zs[0], zs[-1] - p[2]); g = math.exp(-edge / .045); k = .8 + .9 * max(0, math.sin(p[0] * 9 + p[2] * 6 + s)) * max(0, math.sin(p[2] * 11 - p[0] * 4)); return mix(dim(c, k), dim(glow, .30), g * .8), .05 + .75 * g
        for i in range(i0, m.n - 4): m.C[i], m.E[i] = smear(m.P[i], m.C[i], m.E[i])
        # tube round the inside of the frame
        a, b, c0, c1, k = -hw + .062, hw - .062, z0 + .064, z1 - .064, .022; p = [f(x, z, .013) for x, z in ((a + k, c0), (b - k, c0), (b, c0 + k), (b, c1 - k), (b - k, c1), (a + k, c1), (a, c1 - k), (a, c0 + k))]
        pipe(m, p, .0085, col=glow, emit=3.6, closed=True, sides=5, sid=1)
        for x, z in ((a, .36), (a, .74), (b, .36), (b, .74), (0, c0), (0, c1)): d = (.020, .012) if z in (.36, .74) else (.012, .020); bar(x - d[0]/2, x + d[0]/2, z - d[1]/2, z + d[1]/2, .0, .024, (.05, .05, .05), "ftblo")
        bar(-.055, .055, z1 - .012, z1 + .034, -.010, .012, dim(wd, .9), "ftibol")
    for x in (-hw + .024, hw - .024): pipe(m, [(x, -.262 + .228 * .40, .40), (x, -.05, .33), (x, .06, .335), (x, .262 - .228 * .40, .40)], .0035, col=(.20, .20, .20), sides=3)
    for x in (-.22, .22): pipe(m, [(x - .05, 0, z1 - .002), (x + .05, 0, z1 - .002)], .013, col=(.20, .19, .17), sides=5)
    # a water bottle holds it down against the trams; the lead goes back to the shop
    pipe(m, [(.0, -.175, .19), (.0, .175, .19)], .010, col=wd, sides=4); lathe(m, (.10, .02, .0), (0, 0, 1), [(0, .040), (.008, .045), (.135, .045), (.165, .018), (.185, .018), (.187, 0)], 8, col=lambda i, j: (.10, .15, .16) if i < 3 else (.04, .12, .30))
    pipe(m, curve([(-.27, .19, .14), (-.33, .215, .040), (-.40, .26, .010), (-.30, .38, .009), (-.42, .47, .009)], 9), .0055, col=(.05, .05, .05), sides=4)
    return settle(m, reach=.20, floor=.30, lit=.2)


def brollystand_mesh():
    """A tall tin by the door of the umbrella shop, with room for one, and a card that says whose it is: yours."""
    m = Mesh("brollystand", False); C, D, n = (.030, .060, .20), (.012, .022, .07), 18
    lathe(m, (0, 0, 0), (0, 0, 1), [(0, .125), (.018, .128), (.020, .118), (.30, .124), (.306, .132), (.322, .132), (.328, .124), (.50, .130), (.506, .140), (.520, .141), (.526, .134)], n, lambda i, j: (.50, .40, .16) if i in (0, 5, 9) else C)
    lathe(m, (0, 0, 0), (0, 0, 1), [(.526, .134), (.524, .126), (.10, .116), (.10, 0)], n, D)
    strokes(m, [[(-.055, .37, .016), (-.03, .41, .018), (0, .425, .018), (.03, .41, .018), (.055, .37, .016)], [(0, .42, .010), (0, .345, .010), (.012, .335, .010), (.022, .345, .008)]], lambda x, z: V((.1295 * math.sin(x / .128), -.1295 * math.cos(x / .128), z)), (.72, .62, .34), out=(0, -1, 0))
    pipe(m, [(-.128, .02, .30), (-.150, .02, .62), (-.160, .02, .90)], .006, col=(.10, .10, .11), sides=5)
    w, h, z = .34, .227, .78; x0 = -.33; t = spin("z", 0); m.quad((x0, 0, z), (x0 + w, 0, z), (x0 + w, 0, z + h), (x0, 0, z + h), mat="trade", uv=(832/1024, 1 - 800/1024, 1, 1 - 672/1024), emit=.30); bev(m, (x0 + w/2, .010, z + h/2), (w + .024, .014, h + .024), .003, (.42, .34, .16))
    return settle(m, reach=.2)

EXTRAS = lambda: [brollystand_mesh(), taxi_mesh(), minibus_mesh(), straycat_mesh(), straycatwalk_mesh(), steamers_mesh(), handcart_mesh(), bincart_mesh(), gasbottles_mesh(), shrine_mesh(), fishtank_mesh(), menuboard_mesh()]
