"""What people put outside: plants on a window cage, an air conditioner, and the things by a closed shutter.
All of it is static and takes baked light, so every face costs a little of the lightmap. near says how much work a thing is worth.
"""
import math, random
from extras import V, UV, dim, mix

POTS = [(.46, .19, .09), (.40, .16, .08), (.07, .17, .20), (.60, .60, .55), (.50, .05, .04), (.30, .33, .31)]
GREENS = [(.045, .17, .035), (.07, .22, .05), (.03, .13, .045), (.11, .24, .05)]

def leaf(m, a, b, w, up, col):
    """One folded leaf: a quad creased along the line from stalk to tip, seen from both sides."""
    a, b = V(a), V(b); s = (b - a).cross(V(up)); s = s.normalized() * w if s.length > 1e-6 else V((w, 0, 0)); c = a.lerp(b, .42); n = s.cross(b - a).normalized() * w * .35
    if n.z < 0: n = -n
    p = [a, c + s + n, b, c - s + n]; e = (p[1] - p[0]).cross(p[3] - p[0]).normalized() * -.003; m.quad(*p, col=col, uv=UV, dens=1); m.quad(*[v + e for v in (p[0], p[3], p[2], p[1])], col=dim(col, .75), uv=UV, dens=1)      # never two faces in one place: the bake would shade both black

def plant(m, o, rg, near):
    """o: where the middle of the pot stands. near: 2 at the first floor, 0 where nobody will ever count leaves."""
    o = V(o); r = rg.uniform(.085, .125); h = r * rg.uniform(1.5, 2.0); c = rg.choice(POTS); g = rg.choice(GREENS); top = o + V((0, 0, h)); n = 8 if near else 4; TAU = math.tau
    m.cyl(o, top, r * .78, r2=r, sides=n, col=c, dens=2)
    if near: m.cyl(top - V((0, 0, .028)), top + V((0, 0, .004)), r * 1.12, sides=n, col=dim(c, 1.15), dens=2); m.quad(*[top + V((x * r * .8, y * r * .8, -.012)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], col=(.05, .035, .02), dens=2)
    kind = rg.choice("money snake kumquat palm money".split()); q = lambda k: max(4, round(k * (1, .55, .2)[2 - near])); big = (1, 1.25, 1.9)[2 - near]; shade = lambda: dim(g, rg.uniform(.6, 1.35))
    if kind == "money":             # round leaves in a heap, some of them on their way downstairs
        for k in range(q(24)):
            a, e = 2.4 * k, rg.uniform(.05, 1.25); d = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); b = top + d * r * rg.uniform(.9, 1.7); leaf(m, b, b + (d + V((0, 0, -.45))) * rg.uniform(.10, .15) * big, .048 * big, (0, 0, 1), shade())
        for k in range((0, 1, 3)[near]):
            a = rg.uniform(0, TAU); p = top + V((math.cos(a), math.sin(a), 0)) * r * 1.1
            for j in range(5): p = p + V((rg.uniform(-.03, .03), rg.uniform(-.03, .03), -.075)); leaf(m, p, p + V((rg.uniform(-.09, .09), rg.uniform(-.09, .09), -.07)), .038, (0, 0, 1), shade())
    elif kind == "snake":           # upright blades with a pale edge
        for k in range(q(10)):
            a = 2.4 * k; b = top + V((math.cos(a), math.sin(a), 0)) * r * .55 * (k % 3) / 2; t = b + V((math.cos(a) * .10, math.sin(a) * .10, rg.uniform(.28, .50))); s = V((-math.sin(a), math.cos(a), 0)) * .026 * big; c1, mid = shade(), b.lerp(t, .55) - V((math.cos(a), math.sin(a), 0)) * .02
            for u, v, w0, w1, cc in ((b, mid, .8, 1.1, c1), (mid, t, 1.1, .12, mix(c1, (.35, .36, .10), .35))): m.quad(u - s*w0, u + s*w0, v + s*w1, v - s*w1, col=cc, uv=UV, dens=1); e = V((math.cos(a), math.sin(a), 0)) * -.003; m.quad(u + s*w0 + e, u - s*w0 + e, v - s*w1 + e, v + s*w1 + e, col=dim(cc, .75), uv=UV, dens=1)
    elif kind == "kumquat":         # left over from New Year, still trying
        c0 = top + V((0, 0, .30)); m.cyl(top, c0, .011, sides=3, col=(.16, .10, .05), dens=1)
        for k in range(q(28)):
            z = 1 - 1.7 * (k + .5) / q(28); a = 2.4 * k; s = math.sqrt(max(0, 1 - z*z)); d = V((s * math.cos(a), s * math.sin(a), z)); b = c0 + V((d.x * .15, d.y * .15, d.z * .19)); leaf(m, b, b + (d + V((0, 0, .15))) * .10 * big, .030 * big, (0, 0, 1), shade())
        for k in range((0, 4, 8)[near]):
            z = .7 - 1.4 * k / 8; a = 2.4 * k + 1; s = math.sqrt(1 - z*z); b = c0 + V((s * math.cos(a) * .20, s * math.sin(a) * .20, z * .22)); e = .022; X, Y, Z = V((e, 0, 0)), V((0, e, 0)), V((0, 0, e * 1.2))
            for i, j in ((X, Y), (Y, -X), (-X, -Y), (-Y, X)): m.quad(b + i, b + j, b + Z, b + Z, col=(.95, .30, .02), uv=UV, dens=1); m.quad(b + j, b + i, b - Z, b - Z, col=(.80, .22, .02), uv=UV, dens=1)
    else:                           # a palm that was told it would like it here
        for k in range(q(7)):
            a = 2.4 * k; u = V((math.cos(a), math.sin(a), 0)); H, R = rg.uniform(.30, .48), rg.uniform(.16, .28); P = lambda t: top + u * R * t ** 1.6 + V((0, 0, H * t * (1.35 - .62 * t))); cc = shade()
            for j in range((2, 3, 5)[near]):
                t = .35 + .65 * j / (1, 2, 4)[near]; b = P(t); s = V((-u.y, u.x, 0))
                for o_ in (-1, 1): leaf(m, b, b + (u * .55 + s * o_ * .85 + V((0, 0, .05 - .5 * t))) * .14 * big, .013 * big, (0, 0, 1), cc)
            leaf(m, P(.02), P(1), .006, (0, 0, 1), dim(cc, .8))

def aircon(m, f, x, z, g, near):
    """Window unit: a pale box, a dark mouth, fins across it, a tray that drips on whoever is below."""
    c = (g, g * .985, g * .92); w, h, D = .36, .43, -.42; q = lambda h0, h1, z0, z1, d, **k: m.quad(f(h0, z0, d), f(h1, z0, d), f(h1, z1, d), f(h0, z1, d), **k)
    for a in ((( -w, 0, 0), (-w, 0, D), (-w, h, D), (-w, h, 0)), ((w, 0, D), (w, 0, 0), (w, h, 0), (w, h, D)), ((-w, h, D), (w, h, D), (w, h, 0), (-w, h, 0)), ((-w, 0, 0), (w, 0, 0), (w, 0, D), (-w, 0, D))): m.quad(*[f(x + p[0], z + p[1], p[2]) for p in a], col=c)
    q(x - w, x + w, z, z + h, D, col=(.020, .021, .022))
    for a, b, u, v in ((w - .15, w, .045, h - .055), (-w, w, h - .055, h), (-w, w, 0, .045), (-w, -w + .04, .045, h - .055))[:4 if near else 2]: q(x + a, x + b, z + u, z + v, D - .006, col=dim(c, 1.08))
    for k in range(6 if near else 3): u = z + .062 + k * (.052 if near else .104); v = u + (.030 if near else .060); m.quad(f(x - w + .04, u, D - .012), f(x + w - .15, u, D - .012), f(x + w - .15, v, D - .002), f(x - w + .04, v, D - .002), col=dim(c, .9), dens=2)
    if near: m.quad(f(x - w - .03, z - .012, 0), f(x + w + .03, z - .012, 0), f(x + w + .03, z - .012, D - .04), f(x - w - .03, z - .012, D - .04), col=(.30, .22, .16)); q(x - w - .03, x + w + .03, z - .012, z + .018, D - .04, col=(.34, .27, .20), dens=2)

def heap(m, o, sz, rz, rg):
    """Something waiting to be collected."""
    o = V(o); co, si = math.cos(rz), math.sin(rz); at = lambda x, y, z: o + V((x * co - y * si, x * si + y * co, z)); kind = rg.choice(("carton", "foam", "crate", "bag", "carton", "foam")); w, d, h = sz, sz * .74, sz * .62
    def box(x0, x1, y0, y1, z0, z1, col, faces="xXyYZ", k=0.0):
        F = {"x": ((x0, y1, z0), (x0, y0, z0), (x0 + k, y0 + k, z1), (x0 + k, y1 - k, z1)), "X": ((x1, y0, z0), (x1, y1, z0), (x1 - k, y1 - k, z1), (x1 - k, y0 + k, z1)), "y": ((x0, y0, z0), (x1, y0, z0), (x1 - k, y0 + k, z1), (x0 + k, y0 + k, z1)), "Y": ((x1, y1, z0), (x0, y1, z0), (x0 + k, y1 - k, z1), (x1 - k, y1 - k, z1)), "Z": ((x0 + k, y0 + k, z1), (x1 - k, y0 + k, z1), (x1 - k, y1 - k, z1), (x0 + k, y1 - k, z1))}
        for c in faces: m.quad(*[at(*p) for p in F[c]], col=col)
    if kind == "carton":
        K = dim((.40, .26, .14), rg.uniform(.75, 1.15)); box(-w/2, w/2, -d/2, d/2, 0, h, K); e = .004; box(-w/2 - e, w/2 + e, -.035, .035, h - .11, h + e, (.56, .42, .24), "xXZ")
        for s in (-1, 1): y = s * (d/2 + e); u = [at(-w * .10, y, h * .55), at(w * .30, y, h * .55), at(w * .30, y, h * .85), at(-w * .10, y, h * .85)]; m.quad(*(u if s < 0 else u[::-1]), col=(.62, .60, .54), dens=3)
        if rg.random() < .6: box(-w * .42, w * .30, -d * .42, d * .38, h + e, h * 1.7, dim(K, 1.12)); box(-w * .42 - e, w * .30 + e, -.03, .03, h * 1.7 - .08, h * 1.7 + e, (.56, .42, .24), "xXZ")
    elif kind == "foam":            # fish came in it
        W = (.70, .71, .70)
        for k in range(rg.choice((1, 2, 2, 3))): z = k * h * .62; t = .012 * k; box(-w/2 + .02 + t, w/2 - .02 + t, -d/2 + .02, d/2 - .02, z, z + h * .46, W, "xXyY"); box(-w/2 + t, w/2 + t, -d/2, d/2, z + h * .46, z + h * .60, dim(W, .95)); box(-w * .22 + t, -w * .17 + t, -d/2 - .003, d/2 + .003, z, z + h * .605, (.05, .22, .38), "yYZ")
    elif kind == "crate":
        c = rg.choice([(.03, .13, .40), (.42, .04, .03), (.05, .26, .16)]); box(-w/2 + .02, w/2 - .02, -d/2 + .02, d/2 - .02, 0, h * .9, dim(c, .16), "xXyY"); box(-w/2 + .02, w/2 - .02, -d/2 + .02, d/2 - .02, 0, h * .35, (.10, .16, .05), "Z")
        for a, b in ((0, .16), (.27, .42), (.53, .68), (.80, 1.0)): box(-w/2, w/2, -d/2, d/2, h * a, h * b, c, "xXyY")
        for x in (-1, 1):
            for y in (-1, 1): box(x * w/2 - .022, x * w/2 + .022, y * d/2 - .022, y * d/2 + .022, 0, h, dim(c, 1.1))
    else:                           # tied at the neck
        n, B = 9, [(0, .62), (.12, .92), (.38, 1.0), (.66, .74), (.84, .26), (.92, .13), (1.06, .22)]; ph = rg.uniform(0, 6); R = lambda j, r: r * (1 + .10 * math.sin(3 * j + ph) + .07 * math.sin(5 * j + 2 * ph))
        P = [[at(math.cos(math.tau * j / n) * R(j % n, r) * w * .55, math.sin(math.tau * j / n) * R(j % n, r) * w * .50, z * h * 1.35) for j in range(n + 1)] for z, r in B]
        for i in range(len(B) - 1):
            for j in range(n): m.quad(P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j], col=(.030, .030, .034) if rg.random() < .8 else (.06, .06, .066), uv=UV)

def garment(m, at, kind, col, k=1.0, hanger=False):
    """Something on a hanger or a peg, seen from both sides. at(x, z, o): x across it, z from the pole (down is negative), o out of its plane (x cross o is up).
    The cloth falls in folds: each strip leans the other way, which is all the light needs."""
    def sheet(rows, col, o=0.0):
        n = len(rows[0]) - 1; P = [[[at(x * k, r[-1] * k, (o + (.030 if j % 2 else -.012) * min(1, -r[-1] * 2.2) + g) * k) for j, x in enumerate(r[:-1])] for r in rows] for g in (-.006, .006)]
        for i in range(len(rows) - 1):
            for j in range(n - 1):
                c = dim(col, 1.08 if j % 2 else .84)
                for A, w_ in zip(P, (1, .9)): q = (A[i][j], A[i + 1][j], A[i + 1][j + 1], A[i][j + 1]); m.quad(*(q if w_ == 1 else q[::-1]), col=dim(c, w_), uv=UV, dens=5)
    if kind == "towel": sheet([(-.21, -.07, .07, .21, 0), (-.21, -.07, .07, .21, -.62)], col); return
    if kind == "trousers":
        sheet([(-.18, -.06, .06, .18, 0), (-.20, -.07, .07, .20, -.26)], col)
        for s in (-1, 1): sheet([tuple(sorted((s * .20, s * .10, s * .005))) + (-.24,), tuple(sorted((s * .19, s * .12, s * .05))) + (-.70,)], col, .004)
        return
    L = .86 if kind == "jacket" else .64; w = .22
    sheet([(-.07, -.03, .03, .07, .0), (-.20, -.08, .08, .20, -.055), (-w, -.08, .08, w, -.30), (-w * 1.02, -.09, .09, w * 1.02, -L)], col)
    for s in (-1, 1): a = [(s * .19, s * .23, -.05), (s * .215, s * .30, -.24), (s * .23, s * .31, -.62 if kind == "jacket" else -.30)]; sheet([tuple(sorted(r[:2])) + (r[2],) for r in a], dim(col, .9), -.016)
    if kind == "jacket":            # shirt front, lapels, tie
        for o in (-1, 1):
            f = lambda *p: [at(x * k, z * k, o * .050 * k) for x, z in p]; q = f((-.065, -.01), (0, -.36), (.065, -.01), (.065, -.01)); m.quad(*(q if o < 0 else q[::-1]), col=(.62, .62, .60), uv=UV, dens=5)
            q = [at(x * k, z * k, o * .056 * k) for x, z in ((-.012, -.02), (-.016, -.30), (.016, -.30), (.012, -.02))]; m.quad(*(q if o < 0 else q[::-1]), col=(.30, .03, .03), uv=UV, dens=5)
    if hanger: p = at(0, 0, 0); m.tube([p, at(0, .05 * k, 0), at(.02 * k, .075 * k, 0)], .004, col=(.4, .4, .4), sides=3, dens=1)
