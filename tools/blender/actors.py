"""The things on the street that people look at longest: each other (people.py), an umbrella, the tram.

    from actors import ACTORS        # -> [everybody, umbrella, tram]

What the page relies on (js/shaders.js propVert, js/people.js):
  umbrella  canopy (1,1,1) outside and (.7,.7,.7) inside; closes by scaling x and y and dropping by radius.
  tram      runs along Y, front -Y, 8.6 by 1.92. S 1 is lamps and what they light, 2 is head and tail lamps.
            Whoever is riding is one of the people, put in a seat by js/people.js. Seats: BENCH and ROWS there.
"""
import math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Mesh
from extras import V, UV, BLK, mix, dim, face, grid, lathe, bev, pipe, settle, lid
from people import PEOPLE

tau, cos, sin = math.tau, math.cos, math.sin


# ------------------------------------------------------------------ umbrella

def umbrella_mesh():
    """Eight panels, pulled tight between the ribs. Folded, each rib tip drops by .9 of its own radius, so ribs and
    stretchers stay just under the cloth and nothing reaches past the handle."""
    m = Mesh("umbrella", False); n, R, OUT, IN, STEEL = 8, .56, (1, 1, 1), (.7, .7, .7), (.30, .30, .31)
    dome = lambda t: (R * sin(t * 1.22) / sin(1.22), .286 - .232 * (1 - cos(t * 1.22)) / (1 - cos(1.22)))
    def P(i, w, t, k=1.0):
        """Rib i, w of the way to the next, t from the crown to the rim. Cloth between ribs is a chord, drawn in a little more by its own tension."""
        r, z = dome(t); a, b = (V((r * cos(tau*q/n), r * sin(tau*q/n), z)) for q in (i, i + 1)); u = 4 * w * (1 - w); p = a.lerp(b, w); q = 1 - (.012 + .050 * max(0, (t - .72) / .28) ** 2) * u
        return V((p.x * q * k, p.y * q * k, p.z - .012 * u * sin(math.pi * min(1, t * 1.1)) + (.010 * u if t > .99 else 0) - (1 - k) * .10))
    def N(i, w, t):
        e = 1e-3; du = P(i, min(1, w + e), t) - P(i, max(0, w - e), t); dt = P(i, w, min(1, t + e)) - P(i, w, max(e, t - e)); return du.cross(dt).normalized() * -1 if t > .02 else V((0, 0, 1))
    for i in range(n):
        T = (0, .36, .70, 1.0); q = [[(0, 0), (0, T[1]), (.5, T[1]), (1, T[1])]] + [[(w, T[j]), (w, T[j+1]), (w + .5, T[j+1]), (w + .5, T[j])] for j in (1,) for w in (0, .5)]
        q += [[(0, T[2]), (0, 1), (.25, 1)], [(0, T[2]), (.25, 1), (.5, 1), (.5, T[2])], [(.5, T[2]), (.5, 1), (.75, 1), (1, T[2])], [(1, T[2]), (.75, 1), (1, 1)]]
        for f in q:
            f = f + f[-1:] * (4 - len(f)); p = [P(i, *a) for a in f]; k = [N(i, *a) for a in f]; k = [((v + (V((0, 0, 1)) if a[1] < .02 else v)) / 2).normalized() for v, a in zip(k, f)]
            m.quad(*p, col=OUT, normals=[tuple(v) for v in k], uv=UV); o = (0, 3, 2, 1) if f[2] != f[3] else (0, 2, 1, 1); m.quad(*[p[j] - V((0, 0, .0012)) for j in o], col=IN, normals=[tuple(-k[j]) for j in o], uv=UV)
        a = tau * i / n; u, s = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0)) * .0042                                  # rib, seen from below, and its stretcher
        L = [V((dome(t)[0] * .985, 0, dome(t)[1] - .007)) for t in (.05, .40, .74, 1.0)]; L = [u * q.x + V((0, 0, q.z)) for q in L]; grid(m, [[q - s, q + s] for q in L], (-u.x * .3, -u.y * .3, -1), STEEL)
        pipe(m, [u * .012 + V((0, 0, .050)), L[1] * .55 + L[2] * .45 - V((0, 0, .004))], .0032, col=dim(STEEL, .8), sides=3); e = u * dome(1)[0] + V((0, 0, dome(1)[1]))
        face(m, [e - s*1.4 - V((0, 0, .008)), e + s*1.4 - V((0, 0, .008)), e + u * .014 - V((0, 0, .010))], (0, 0, 1), (.62, .62, .62)); face(m, [e - s*1.4 - V((0, 0, .009)), e + s*1.4 - V((0, 0, .009)), e + u * .014 - V((0, 0, .011))], (0, 0, -1), (.5, .5, .5))
    lathe(m, (0, 0, 0), (0, 0, 1), [(-.50, .0072), (.284, .0060)], 6, STEEL); lathe(m, (0, 0, 0), (0, 0, 1), [(.030, .012), (.060, .010)], 6, dim(STEEL, .35))
    lathe(m, (0, 0, 0), (0, 0, 1), [(.280, .017), (.292, .008), (.326, .0045)], 6, lambda i, j: (.10, .10, .10) if i == 0 else (.45, .45, .46))
    hook = [(0, 0, -.462), (0, 0, -.578), (.007, 0, -.602), (.026, 0, -.620), (.048, 0, -.612), (.058, 0, -.588)]; pipe(m, hook, .0118, col=(.22, .10, .045), sides=5); return m


# ------------------------------------------------------------------ tram

GREEN, CREAM, WOOD, IRON, BRASS = (.012, .066, .037), (.54, .47, .33), (.105, .048, .021), (.030, .030, .032), (.46, .34, .14)
HW, HL, YC, XC = .96, 4.30, 4.16, .84                                                                      # half width, half length, where the corners are cut
BAY = [-YC + 2 * YC * k / 7 for k in range(8)]; WINDOWS = ((1.480, 2.320), (2.935, 3.920)); FLOOR = (.62, 2.42); BULB = (1, .80, .50)

def shell(m, prof, cols, skip=()):
    """A moulding or a run of panels carried right round the car. prof is (outward, z) from the bottom up. Sides are cut
    at every window post: 0-6 the kerb side from the front, 8 the back, 10-16 the far side from the back, 18 the front."""
    ring = lambda o, z: [V((HW + o, y, z)) for y in BAY] + [V((XC + o*.4, HL + o, z)), V((-XC - o*.4, HL + o, z))] + [V((-HW - o, y, z)) for y in BAY[::-1]] + [V((-XC - o*.4, -HL - o, z)), V((XC + o*.4, -HL - o, z))]
    R = [ring(*q) for q in prof]
    for i in range(len(R) - 1):
        do, dz = prof[i+1][0] - prof[i][0], prof[i+1][1] - prof[i][1]
        for j in range(20):
            if (i, j) in skip: continue
            k = (j + 1) % 20; e = R[i][k] - R[i][j]; face(m, [R[i][j], R[i][k], R[i+1][k], R[i+1][j]], V((e.y, -e.x, 0)).normalized() * dz - V((0, 0, do)), cols[i])

def panel(m, q, mat_uv, emit, sid=0): m.quad(*q, mat="misc", uv=mat_uv, emit=emit, sid=sid)

def lamplight(m, inside, bulbs, power=.078, fill=.17, keep=.50):
    """What the bulbs do to everything indoors, shadows included, kept as emission. Paint inside is stored at `keep` of its
    strength and the emission raised to match, so that the street's own light, which has no walls to stop it, counts for less."""
    P = np.array(m.P).reshape(-1, 4, 3); E = np.array(m.E).reshape(-1, 4)[:, 0]; solid = [f for f in range(len(P)) if E[f] < 1]
    tree = BVHTree.FromPolygons([tuple(v) for v in P.reshape(-1, 3)], [t for f in solid for t in ((4*f, 4*f+1, 4*f+2), (4*f, 4*f+2, 4*f+3))])
    for f in inside:
        if E[f] >= 1: continue
        c = V(P[f].mean(0)); g = V(np.cross(P[f, 2] - P[f, 0], P[f, 3] - P[f, 1])).normalized(); B = sorted(bulbs, key=lambda b: (b - c).length)[:7]
        for i in range(4*f, 4*f + 4):
            p, n, e = V(m.P[i]).lerp(c, .06) + g * .006, V(m.N[i]), fill
            for b in B:
                d = b - p; r = d.length; k = max(0, n.dot(d) / r)
                if k and tree.ray_cast(p, d / r, r - .05)[0] is None: e += power * k / (r * r + .015) * 1.6
            m.E[i] = min(1.3, e) / keep; m.C[i] = tuple(a * w * keep for a, w in zip(m.C[i], (1, .90, .72)))

def tram_mesh():
    """A double-deck tram, ours. Driver at -Y, kerb and doors at +X, stairs at the back. Runs on rails at x .5335."""
    m = Mesh("tram", False); w = random.Random(44); S = (-1, 1); inside, Z = [], V((0, 0, 1))
    def indoors(f, *a, **k): i = m.n // 4; f(*a, **k); inside.extend(range(i, m.n // 4))

    # ---- outside: panels and mouldings, bottom to top
    doors = {(i, j) for i in range(7) for j in (0, 6)}; g2, c2 = dim(GREEN, 1.25), dim(CREAM, 1.08)
    shell(m, [(-.035, .42), (-.006, .58), (0, 1.335), (.012, 1.345), (.012, 1.445), (.024, 1.455), (.024, 1.476), (-.05, 1.480)], [GREEN, GREEN, c2, CREAM, c2, c2, c2], doors)
    shell(m, [(-.05, 2.320), (.012, 2.324), (.012, 2.366), (0, 2.374), (0, 2.888), (.014, 2.894), (.020, 2.931), (-.05, 2.935)], [CREAM, CREAM, c2, GREEN, c2, CREAM, c2])
    shell(m, [(-.05, 3.920), (0, 3.922), (0, 4.150), (.034, 4.160), (.034, 4.196)], [CREAM, GREEN, dim(CREAM, .7), CREAM])
    shell(m, [(.034, 4.196), (-.10, 4.246), (-.42, 4.292)], [(.16, .16, .15)] * 2); face(m, [(-.55, -HL+.4, 4.292), (.55, -HL+.4, 4.292), (.55, HL-.4, 4.292), (-.55, HL-.4, 4.292)], Z, (.16, .16, .15))
    i0 = m.n
    for d, (z0, z1) in enumerate(WINDOWS):
        zf = z1 - .235
        for s in S:                                                                                        # sides: posts, round-cornered openings, a sash rail
            X, x = s * HW, s * (HW - .05); O, I = (s, 0, 0), (-s, 0, 0)
            for k in range(8):
                a, b = BAY[k] - .045 * (k > 0), BAY[k] + .045 * (k < 7); door = not d and s > 0; lo = [FLOOR[0] - .12 if door and k in q else z0 for q in ((1, 7), (0, 6))]
                face(m, [(X, a, z0), (X, b, z0), (X, b, z1), (X, a, z1)], O, CREAM); indoors(face, m, [(x, a, z0), (x, b, z0), (x, b, z1), (x, a, z1)], I, CREAM)
                if k > 0: indoors(face, m, [(X, a, lo[0]), (x, a, lo[0]), (x, a, z1), (X, a, z1)], (0, -1, 0), CREAM)
                if k < 7: indoors(face, m, [(X, b, lo[1]), (x, b, lo[1]), (x, b, z1), (X, b, z1)], (0, 1, 0), CREAM)
            for k in range(7):
                a, b = BAY[k] + .045 * (k > 0), BAY[k+1] - .045 * (k < 6)
                a, b = (BAY[k] if k == 0 else a), (BAY[k+1] if k == 6 else b)
                for y, t in ((a, 1), (b, -1)): face(m, [(X, y, z1), (X, y + t*.075, z1), (X, y + t*.022, z1 - .022), (X, y, z1 - .075)], O, CREAM)
                if door and k in (0, 6): continue
                h = zf if (k * 3 + d + (s > 0)) % 4 else z0 + .44                                              # some are pulled down for the air
                for x1, o, c in ((s*(HW-.012), O, WOOD), (s*(HW-.038), I, WOOD)): (face if o is O else lambda *q: indoors(face, *q))(m, [(x1, a, h), (x1, b, h), (x1, b, h + .038), (x1, a, h + .038)], o, c)
                indoors(face, m, [(s*(HW-.012), a, h), (s*(HW-.012), b, h), (s*(HW-.038), b, h), (s*(HW-.038), a, h)], -Z if h > 1.75 + d * 9 else -Z, dim(WOOD, .8))
        for e in S:                                                                                        # ends: three panes and solid corners
            Y, y = e * HL, e * (HL - .05); xs = [(-XC, -.79), (-.285, -.235), (.235, .285), (.79, XC)]
            for a, b in xs: face(m, [(a, Y, z0), (b, Y, z0), (b, Y, z1), (a, Y, z1)], (0, e, 0), CREAM); indoors(face, m, [(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], (0, -e, 0), CREAM)
            for q, o in ((-.79, 1), (-.285, -1), (-.235, 1), (.235, -1), (.285, 1), (.79, -1)): indoors(face, m, [(q, Y, z0), (q, y, z0), (q, y, z1), (q, Y, z1)], (o, 0, 0), CREAM)
            for (a, _), (b, _) in ((( -.79, 0), (-.285, 0)), ((-.235, 0), (.235, 0)), ((.285, 0), (.79, 0))):
                for q, t in ((a, 1), (b, -1)): face(m, [(q, Y, z1), (q + t*.075, Y, z1), (q + t*.022, Y, z1 - .022), (q, Y, z1 - .075)], (0, e, 0), CREAM)
            for s in S: face(m, [(s*XC, Y, z0), (s*HW, e*YC, z0), (s*HW, e*YC, z1), (s*XC, Y, z1)], (s, e, 0), CREAM); indoors(face, m, [(s*(XC-.02), y, z0), (s*(HW-.05), e*(YC-.02), z0), (s*(HW-.05), e*(YC-.02), z1), (s*(XC-.02), y, z1)], (-s, -e, 0), CREAM)
    for a, b in ((BAY[0], BAY[0] + .045), (BAY[1] - .045, BAY[1]), (BAY[6], BAY[6] + .045), (BAY[7] - .045, BAY[7])):
        for z0, z1, x0, x1, c in ((.42, .58, HW - .035, HW - .006, GREEN), (.58, 1.340, HW - .006, HW, GREEN), (1.340, 1.480, HW + .012, HW + .012, CREAM)): face(m, [(x0, a, z0), (x0, b, z0), (x1, b, z1), (x1, a, z1)], (1, 0, 0), c)
    # seams, louvres, a step, frames round the signs
    line = dim(BLK, .4)
    for s in S:
        for k in range(1, 7):
            for z0, z1 in ((.50, 1.330), (3.928, 4.146)): face(m, [(s*(HW+.0015), BAY[k] - .005, z0), (s*(HW+.0015), BAY[k] + .005, z0), (s*(HW+.0015), BAY[k] + .005, z1), (s*(HW+.0015), BAY[k] - .005, z1)], (s, 0, 0), line)
        for y0 in (-2.62, 2.0):
            for z in (.67, .72, .77, .82): face(m, [(s*(HW+.002), y0, z), (s*(HW+.002), y0 + .62, z), (s*(HW+.016), y0 + .62, z + .030), (s*(HW+.016), y0, z + .030)][::1], (s, 0, -.4), dim(GREEN, .28)); face(m, [(s*(HW+.016), y0, z + .030), (s*(HW+.016), y0 + .62, z + .030), (s*(HW+.002), y0 + .62, z + .036), (s*(HW+.002), y0, z + .036)], (s*.4, 0, 1), g2)
    def frame(pt, a0, a1, z0, z1, out, col=c2, t=.028):
        q = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]; r = [(a0 - t, z0 - t), (a1 + t, z0 - t), (a1 + t, z1 + t), (a0 - t, z1 + t)]
        for i in range(4): face(m, [pt(*r[i]), pt(*r[(i+1) % 4]), pt(*q[(i+1) % 4]), pt(*q[i])], out, col)
    v = lambda px: 1 - px / 1024; NUM = (520/1024, v(898), 668/1024, v(802))
    for s in S:
        x = s * (HW + .006); f = lambda q: q if s > 0 else [q[1], q[0], q[3], q[2]]
        panel(m, f([(x, -HL + .5, 2.38), (x, HL - .5, 2.38), (x, HL - .5, 2.88), (x, -HL + .5, 2.88)]), (0, v(788), .999, v(642)), .35, 1)
        panel(m, f([(x, -.55, .86), (x, .55, .86), (x, .55, 1.32), (x, -.55, 1.32)]), NUM, .05); frame(lambda a, z: (x + s*.004, a, min(z, 1.334)), -.55, .55, .86, 1.32, (s, 0, 0), dim(CREAM, .8), .020)
    for e in S:
        y = e * (HL + .006); f = lambda q: q if e < 0 else [q[1], q[0], q[3], q[2]]
        panel(m, f([(-.62, y, 2.44), (.62, y, 2.44), (.62, y, 2.80), (-.62, y, 2.80)]), (4/1024, v(898), 508/1024, v(802)), 1.3, 1); frame(lambda a, z: (a, y + e*.006, z), -.62, .62, 2.44, 2.80, (0, e, 0), IRON, .035)
        panel(m, f([(-.24, y, .72), (.24, y, .72), (.24, y, 1.04), (-.24, y, 1.04)]), NUM, .3); frame(lambda a, z: (a, y + e*.004, z), -.24, .24, .72, 1.04, (0, e, 0), dim(CREAM, .8), .020)
        lathe(m, (0, e*HL, 1.18), (0, e, 0), [(0, .168), (.050, .160), (.058, .138)], 14, lambda i, j: (.34, .34, .33)); lathe(m, (0, e*HL, 1.18), (0, e, 0), [(.050, .140), (.066, .085), (.072, 0)], 14, (1, .95, .8), 6, 2)
        for x in (-.72, .72): lathe(m, (x, e*HL, .66), (0, e, 0), [(0, .068), (.024, .060)], 8, IRON); lathe(m, (x, e*HL, .66), (0, e, 0), [(.024, .060), (.038, 0)], 8, (1, .08, .04), 2.5, 2)
        bev(m, (0, e*(HL + .045), .485), (1.72, .13, .15), .028, IRON, skip="y" if e > 0 else "Y")
        for k in range(6): m.box((0, e*(HL - .16 + .054*k), .175 - .014*k), (1.44, .030, .022), col=(.035, .024, .016), faces="yYZ")                       # the tray that is there for the careless
        for x in (-.62, .62): pipe(m, [(x, e*(HL - .16), .40), (x, e*(HL - .14), .17), (x, e*(HL + .13), .10)], .016, col=IRON, sides=4)
    pipe(m, [(-.30, -HL - .012, 1.50), (-.52, -HL - .020, 1.92)], .008, col=BLK, sides=3); pipe(m, [(-.60, -HL - .024, 1.70), (-.44, -HL - .024, 2.12)], .009, col=BLK, sides=3)        # wiper
    # roof: vents, a plank to walk on, the pole
    for y in (-3.0, -1.1, 3.3): m.box((0, y, 4.335), (.52, .62, .11), col=(.13, .13, .125), faces="xXyYZ")
    m.box((0, 1.05, 4.32), (.60, 1.5, .06), col=(.11, .10, .09), faces="xXyYZ"); bev(m, (0, 1.2, 4.40), (.30, .34, .16), .03, IRON, skip="z")
    m.tube([(0, 1.2, 4.42), (0, 1.9, 5.05), (0, 2.6, 5.70)], .020, col=IRON); m.tube([(0, .85, 4.42), (0, 1.55, 4.72)], .013, col=IRON, sides=3); m.tube([(-.52, 2.6, 5.66), (-.40, 2.6, 5.72), (.40, 2.6, 5.72), (.52, 2.6, 5.66)], .016, col=dim(BRASS, .5))

    # ---- below
    i1 = m.n; m.box((0, 0, .38), (1.84, 8.34, .10), col=line, faces="xXyYz")
    for s in S:
        m.box((s*.72, 0, .30), (.07, 3.3, .13), col=dim(IRON, .7), faces="xXyYZz")
        for y in (-1.10, 1.10):
            lid(m, [V((s*(.5335 - .045), y + .300 * cos(tau*k/8), .30 + .300 * sin(tau*k/8))) for k in range(8)], (-s, 0, 0), dim(IRON, .5))
            lathe(m, (s*.5335, y, .30), (s, 0, 0), [(-.045, .300), (.045, .298), (.045, .250), (.012, .235), (.022, 0)], 12, lambda i, j: [(.26, .26, .27), (.10, .09, .085), dim(IRON, .7), dim(IRON, .9)][i]); m.box((s*.775, y, .30), (.06, .22, .19), col=dim(IRON, 1.1), faces="xyYZz" if s < 0 else "XyYZz")
    for y0, y1 in ((BAY[0], BAY[1] - .045), (BAY[6] + .045, BAY[7])): face(m, [(.93, y0, .44), (.93, y1, .44), (.93, y1, .62), (.93, y0, .62)], (1, 0, 0), dim(IRON, .8)); m.box((HW - .05, (y0 + y1)/2, .455), (.24, y1 - y0, .05), col=(.10, .10, .10), faces="XZ")

    # ---- inside: boxes to be in
    bulbs = [V((s*.43, -3.42 + 1.14 * k + .10 * (s > 0), z)) for z in (2.235, 3.945) for s in S for k in range(7) if not (z < 3 and s < 0 and k == 6)]
    dome = lambda x: 4.030 + .055 * (1 - (x / .91) ** 2); xs = (-.91, -.43, 0, .43, .91); ys = [-4.25, -4.16, *(-3.42 + .57 * k for k in range(14)), 4.16, 4.25]; nip = lambda x, y: x * (.923 if abs(y) > 4.2 else 1)
    indoors(grid, m, [[(nip(x, y), y, dome(x)) for x in xs] for y in ys], -Z, CREAM)
    well = lambda i, j: j == 0 and 2.2 < ys[i] < 3.9
    indoors(grid, m, [[(nip(x, y), y, 2.319) for x in xs] for y in ys], -Z, CREAM, skip={(i, j) for i in range(len(ys) - 1) for j in range(4) if well(i, j)}); indoors(grid, m, [[(x, y, FLOOR[1]) for x in (-.91, -.33, .91)] for y in (-4.1, -1.4, 2.28, 3.99, 4.1)], Z, dim(WOOD, .5), skip={(2, 0)}); indoors(face, m, [(-.43, 2.28, 2.319), (-.43, 3.99, 2.319), (-.43, 3.99, 2.42), (-.43, 2.28, 2.42)], (-1, 0, 0), WOOD)
    indoors(grid, m, [[(nip(x, y), y, FLOOR[0]) for x in (-.91, 0, .93)] for y in (-4.25, -4.16, -1.4, 1.4, 3.1, 4.16, 4.25)], Z, dim(WOOD, .6))
    for s in S:
        for z0, z1, c in ((3.920, dome(.91), CREAM), (2.319, 2.935, dim(WOOD, 1.2)), (.62, 1.480, dim(WOOD, 1.2))):
            for k in range(7):
                if z0 < 1 and s > 0 and k in (0, 6): continue
                indoors(face, m, [(s*.91, BAY[k], z0), (s*.91, BAY[k+1], z0), (s*.91, BAY[k+1], z1), (s*.91, BAY[k], z1)], (-s, 0, 0), c)
    for e in S:
        for z0, z1, c in ((3.920, 4.075, CREAM), (2.42, 2.935, dim(WOOD, 1.2)), (.62, 1.480, dim(WOOD, 1.2))): indoors(face, m, [(-.84, e*4.25, z0), (.84, e*4.25, z0), (.84, e*4.25, z1), (-.84, e*4.25, z1)], (0, -e, 0), c); [indoors(face, m, [(s*.84, e*4.25, z0), (s*.91, e*4.16, z0), (s*.91, e*4.16, z1), (s*.84, e*4.25, z1)], (-s, -e, 0), c) for s in S]
    for b in bulbs: lathe(m, b, (0, 0, 1), [(-.046, 0), (-.014, .034), (.050, .015)], 4, BULB, lambda i, j: 5.5 if i < 1 else 4.5, 1)
    # benches along the walls below, rows of two and one above, all varnished slats
    slat = lambda q, out, k=1.0: indoors(face, m, q, out, dim(WOOD, k * w.uniform(.8, 1.25)))
    for s in S:
        ys2 = (-2.92, -1.6, -.3, 1.0, 2.05)
        for a, b in zip(ys2, ys2[1:]):
            a += .02; b -= .02
            for x0, x1 in ((.88, .76), (.75, .63), (.62, .50)): slat([(s*x0, a, 1.04), (s*x1, a, 1.04), (s*x1, b, 1.04), (s*x0, b, 1.04)], Z)
            slat([(s*.50, a, 1.04), (s*.50, b, 1.04), (s*.50, b, .97), (s*.50, a, .97)], (-s, 0, 0), .8)
            for z0, z1 in ((1.13, 1.22), (1.25, 1.34), (1.37, 1.46)): slat([(s*.875, a, z0), (s*.875, b, z0), (s*.895, b, z1), (s*.895, a, z1)], (-s, 0, 0))
    rows = [-3.25 + .84 * k for k in range(8)]
    for k, y in enumerate(rows):
        for x0, x1 in ((-.88, -.10), (.40, .88)):
            if k == 7 and x0 < 0: continue
            for z0, z1, d in ((3.02, 3.16, 0), (3.20, 3.32, .025)):
                q = lambda t, z0=z0, z1=z1, d=d: [(x0, y + d + t, z0), (x1, y + d + t, z0), (x1, y + d + .02 + t, z1), (x0, y + d + .02 + t, z1)]
                slat(q(0), (0, -1, 0)); slat(q(.0015), (0, 1, 0))
            slat([(x0, y - .40, 2.86), (x1, y - .40, 2.86), (x1, y, 2.84), (x0, y, 2.84)], Z); indoors(pipe, m, [(x0 + .02, y + .058, 3.352), (x1 - .02, y + .058, 3.352)], .013, col=BRASS, sides=3)
    # rails, straps, poles
    for s in S:
        indoors(pipe, m, [(s*.30, -2.9, 2.17), (s*.30, 2.5, 2.17)], .013, col=(.42, .42, .40), sides=4)
        for k in range(7):
            y, t = -2.6 + .74 * k + .1 * (s > 0), w.uniform(-.10, .10); a, b = V((s*.30, y, 2.165)), V((s*.30 + .02, y + t * .22, 1.985)); u = V((0, 1, 0))
            for o in S: indoors(face, m, [a - u*.013, a + u*.013, b + u*.013, b - u*.013], (o, 0, 0), (.10, .060, .035))
            L = [b + V((0, 0, .008)), b + V((.008, .054 + t*.1, -.098)), b + V((.008, -.054 + t*.1, -.098))]; mid = (L[0] + L[1] + L[2]) / 3; C = [q.lerp(mid, .40) for q in L]
            for e in range(3):
                for o in S: indoors(face, m, [L[e], L[(e+1) % 3], C[(e+1) % 3], C[e]], (o, 0, 0), (.50, .46, .36))
        for y in (-2.96, -.30, 2.10): indoors(pipe, m, [(s*.47, y, .62), (s*.47, y, 2.30)], .016, col=BRASS, sides=4)
    # stairs at the back, and the way in
    for k in range(9):
        y, z = 2.28 + .165 * k, .62 + .2 * k; slat([(-.90, y, z), (-.34, y, z), (-.34, y, z + .2), (-.90, y, z + .2)], (0, -1, 0), .8); slat([(-.90, y, z + .2), (-.34, y, z + .2), (-.34, y + .165, z + .2), (-.90, y + .165, z + .2)], Z, 1.2)
    for x, o in ((-.904, -1), (-.337, -1), (-.902, 1)): slat([(x, 2.279, .62), (x, 3.768, .62), (x, 3.768, 2.66), (x, 2.279, .88)], (o, 0, 0), .9)
    for k in range(5): y0, y1 = 2.279 + .2978 * k, 2.279 + .2978 * (k + 1); h = lambda y: .88 + (y - 2.279) * 1.195; slat([(-.335, y0, .62), (-.335, y1, .62), (-.335, y1, h(y1)), (-.335, y0, h(y0))], (1, 0, 0), 1.35)
    for k in range(4): slat([(-.904 + .1423 * k, 3.768, .62), (-.904 + .1423 * (k + 1), 3.768, .62), (-.904 + .1423 * (k + 1), 3.768, 2.66), (-.904 + .1423 * k, 3.768, 2.66)], (0, 1, 0), 1.2)
    indoors(pipe, m, [(-.33, 2.24, .62), (-.33, 2.24, 1.55), (-.33, 3.10, 2.30)], .017, col=BRASS, sides=4)
    indoors(pipe, m, [(.92, 3.52, .52), (.92, 3.52, 2.32)], .017, col=BRASS, sides=4); indoors(pipe, m, [(.42, 3.10, .62), (.42, 3.10, 1.50)], .030, col=IRON, sides=5)
    for a in (0, 2.1, 4.2): indoors(pipe, m, [(.42, 3.10, 1.42), (.42 + .30 * cos(a + .4), 3.10 + .30 * sin(a + .4), 1.36)], .014, col=(.42, .42, .40), sides=3)
    # the front doors are shut
    a, b = BAY[0] + .045, BAY[1] - .045; mid = (a + b) / 2; face(m, [(HW - .029, mid - .009, .50), (HW - .029, mid + .009, .50), (HW - .029, mid + .009, 2.31), (HW - .029, mid - .009, 2.31)], (1, 0, 0), BLK)
    for y0, y1 in ((a, mid), (mid, b)):
        ey, ez = (y0, y0 + .07, y1 - .07, y1), (.47, .66, 1.38, 1.50, 2.22, 2.325)
        for sg, o, x in ((1, (1, 0, 0), HW - .030), (-1, (-1, 0, 0), HW - .0315)):
            (grid if sg > 0 else lambda *q, **k: indoors(grid, *q, **k))(m, [[(x, y, z) for y in ey] for z in ez], o, (lambda i, j: GREEN if i < 2 else CREAM), skip={(3, 1)})
    # up front, somebody driving
    indoors(bev, m, (-.30, -3.92, 1.05), (.34, .24, .86), .04, IRON, skip="z"); indoors(pipe, m, [(-.30, -3.92, 1.48), (-.30, -3.92, 1.54), (-.16, -3.98, 1.55)], .014, col=BRASS, sides=4)

    # ---- weather, shade, lamplight
    r = random.Random(7); streak = {}; lit = set(inside)
    def grime(p, c, e):                                                                                    # road along the bottom, a little rain-wash everywhere
        x, y, z = p; n = streak.setdefault((round(y * 9), round(x * 4)), r.random()); low = max(0, min(1, (1.0 - z) / .55)) ** 1.4; return mix(dim(c, 1.12 - .22 * n), (.040, .033, .027), low * (.50 + .35 * n)), e
    for i in range(i1):
        if m.K[i] < .5 and m.E[i] == 0 and i // 4 not in lit: m.C[i], m.E[i] = grime(m.P[i], m.C[i], m.E[i])
    settle(m, reach=.40, floor=.28, rays=28); lamplight(m, inside, bulbs)
    for f in inside: m.S[4*f:4*f+4] = [1] * 4
    return m


def ACTORS(): return [*PEOPLE(), umbrella_mesh(), tram_mesh()]
