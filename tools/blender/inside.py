"""What a shop looks like round the corner. The back wall is a photograph; the walls you see past it are made here:
pieces of the same photograph folded on to the side walls, standing out by their own depth, and the trade hung in front.

All of it goes in the `relief` mesh, which carries its own light, so it goes out with the shop. The light is worked out
here, once, from where the lamps are.

f(h, z, d) is the shop's own frame: h along the front, z up, d into the shop. See street.py.
"""
import math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Mesh
import extras as X
from extras import V, UV, mix, dim

SH, KH = 3.05, .14
clamp = lambda x, a=0., b=1.: min(b, max(a, x))
soft = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(clamp((x - a) / (b - a)))


def room_light(back, zt):
    """How much of the shop's light reaches a side wall: most under the lamps, less in the corners and by the floor."""
    def g(d, z):
        top, floor, far = zt + .34 - z, z - KH, back - d
        k = .52 + .48 * math.exp(-((z - 2.35) / 1.15) ** 2)
        return k * (1 - .42 * soft(.55, 0, top)) * (1 - .50 * soft(.5, 0, floor)) * (1 - .40 * soft(.6, 0, far)) * (1 - .30 * soft(.35, 0, d))
    return g

def flank(m, f, D, h, back, zt, piece, sid, emit, tint=(1, 1, 1), nx=10, nz=14):
    """One piece of picture on the side wall at h. piece: layer, (u at the street, v0, u at the back, v1), d0, d1, z0, z1, how far it stands out."""
    lay, (u0, v0, u1, v1), d0, d1, z0, z1, out = piece; into = -1 if h > 0 else 1; g = room_light(back, zt)
    a = D(lay) if out else None; H, W = a.shape if out else (1, 1)
    s = lambda i, j: float(a[min(H - 1, int((v0 + (v1 - v0) * j / nz) * (H - 1))), min(W - 1, int((u0 + (u1 - u0) * i / nx) * (W - 1)))]) if out else 0
    S = [[s(i, j) for j in range(nz + 1)] for i in range(nx + 1)]; lo = min(map(min, S)); hi = max(map(max, S)); k = out / max(.05, hi - lo)
    at = lambda i, j: f(h + into * (.012 + (S[i][j] - lo) * k), z0 + (z1 - z0) * j / nz, d0 + (d1 - d0) * i / nx)
    n = f(h + into, 0, 0) - f(h, 0, 0)
    for i in range(nx):
        for j in range(nz):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; p = [at(*q) for q in c]
            if (p[1] - p[0]).cross(p[3] - p[0]).dot(n) < 0: c = [c[0], c[3], c[2], c[1]]; p = [p[0], p[3], p[2], p[1]]
            i0 = m.n; m.quad(*p, mat=lay, emit=emit, sid=sid, uv=[(u0 + (u1 - u0) * q / nx, v0 + (v1 - v0) * r / nz) for q, r in c])
            if m.n > i0: m.C[i0:] = [dim(tint, g(d0 + (d1 - d0) * q / nx, z0 + (z1 - z0) * r / nz)) for q, r in c]

def lid(m, f, back, zt, sid, emit, col, floor):
    """Ceiling and floor, which are only ever glimpsed."""
    n = 5; g = lambda d: .30 + .45 * math.exp(-((d - .7) / .8) ** 2)
    for i in range(n):
        for j in range(6):
            a, b, c, e = -SH + 2 * SH * j / 6, -SH + 2 * SH * (j + 1) / 6, back * i / n, back * (i + 1) / n
            for z, o, k in ((zt + .34, -1, .6), (KH + .055, 1, .55)):
                q = [(a, z, c), (b, z, c), (b, z, e), (a, z, e)]; p = [f(*x) for x in q]
                if (p[1] - p[0]).cross(p[3] - p[0]).z * o < 0: q = [q[0], q[3], q[2], q[1]]; p = [p[0], p[3], p[2], p[1]]
                i0 = m.n; mt, cc = ("concrete", col) if o < 0 else floor; m.quad(*p, mat=mt, emit=emit * k, sid=sid)
                if m.n > i0: m.C[i0:] = [dim(cc, g(x[2])) for x in q]

# name: the wall at the far end (what you see walking up the street), then the near one (what you see looking back).
#       u runs from the street to the back wall
ROOMS = {
    "watch":    [[("watch", (.28, .03, .0, 1), .02, 1.5, KH, 3.46, .10)]],
    "movers":   [[("movers", (.63, .03, .995, 1), .02, 2.4, KH, 3.46, .45)]],
    "office":   [[("office", (.33, .03, .0, 1), .02, 2.3, KH, 3.46, .30)]],
    "umbrella": [[("umbrella", (.16, .03, .54, 1), .02, 2.4, KH, 3.46, .35)]],
    "seafood":  [[("seafood", (.38, .03, .01, 1), .02, 2.3, KH, 3.46, .35)]],
    "money":    [[("money", (.62, .26, .90, 1), .02, 1.9, 1.0, 3.46, .10)]],
    "karaoke":  [[("karaoke", (.28, .03, .0, 1), .02, 2.7, KH, 3.46, .25)]],
    "tailor":   [[("tailor", (.19, .03, .0, 1), .02, 1.25, KH, 3.46, .15), ("tailor", (.19, .03, .0, 1), 1.2, 2.0, KH, 3.46, .1)]],
    "laundry":  [[("laundry", (.14, .03, .50, 1), .02, 2.4, KH, 3.46, .35)]],
    "cafe":     [[("cafe", (.62, .03, .98, 1), .02, 2.4, KH, 3.46, .30)]],
}
def room(m, f, D, name, sid, emit, back, zt, s):
    far = s * -SH; R = ROOMS[name]
    for h, P, fine in ((far, R[0], 1), (-far, R[-1], 0)):
        for p in P: flank(m, f, D, h, back, zt, (*p[:3], min(p[3], back), *p[4:]), sid, emit * .85, nx=12 if fine else 5, nz=16 if fine else 7)
    lid(m, f, back, zt, sid, emit, (.5, .5, .46), ("pavers", (.5, .5, .5)))
