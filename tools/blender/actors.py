"""The three things on the street that people look at longest: somebody, an umbrella, the tram.

    from actors import ACTORS        # -> [person, umbrella, tram], replacing the ones in street.py

What the page relies on (js/shaders.js personVert and propVert, js/crowd.js):
  person    faces -Y, feet at 0. S is the part: 0 body, 1 and 2 legs (swing about z .84), 3 the umbrella arm (swings
            about z 1.36, hand at HAND), 4 the bag. A vertex coloured exactly (1,1,1) takes the coat colour, so a coat
            can only be shaded two ways: by its shape, and by vertices of HOLLOW where no light gets in.
  umbrella  canopy (1,1,1) outside and (.7,.7,.7) inside; closes by scaling x and y and dropping by radius.
  tram      runs along Y, front -Y, 8.6 by 1.92. S 1 is lamps and what they light, 2 is head and tail lamps.
"""
import math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Mesh
from extras import V, UV, BLK, table, mix, dim, face, grid, sweep, lid, lathe, bev, ball, pipe, spin, curve, wash, matt, settle, Flesh

tau, cos, sin, rad = math.tau, math.cos, math.sin, math.radians


# ------------------------------------------------------------------ person

COAT, HOLLOW = (1, 1, 1), (.022, .020, .022)
SKIN, HAIR, CLOTH, SHOE = (.50, .33, .245), (.032, .025, .022), (.125, .125, .150), (.060, .054, .050)
HAND = (.200, -.225, 1.235)

def oval(a, hw, front, back, cy, z, n=2.3):
    f = lambda v: math.copysign(abs(v) ** (2 / n), v); c, s = f(cos(a)), f(sin(a))
    return V((hw * c, cy + (back if s > 0 else front) * s, z))

def hose(m, pts, rr, seg, col, sid=0, wr=lambda i, a: 1, ends="", flat=1.0, u=None):
    """Cloth or limb round a line: radii per point, wr wrinkles them, flat squeezes across. Returns the rings."""
    p = [V(q) for q in pts]; R = []; u = V(u) if u else V((0, 1, 0))
    for i, q in enumerate(p):
        t = (p[min(i+1, len(p)-1)] - p[max(i-1, 0)]).normalized(); u = (u - t * u.dot(t)).normalized(); v = t.cross(u)
        R.append([q + (u * cos(tau*j/seg) + v * (sin(tau*j/seg) * flat)) * rr[i] * wr(i, tau*j/seg) for j in range(seg)])
    sweep(m, R, col, sid=sid, ends=ends); return R

def touch(m, i0):
    """Lays details on whatever has been built since i0, as seen from in front (s=-1) or behind."""
    t = BVHTree.FromPolygons(m.P[i0:], [q for i in range(0, m.n - i0, 4) for q in ((i, i+1, i+2), (i, i+2, i+3))])
    return lambda x, z, off=0.0, s=-1: t.ray_cast(V((x, s * .6, z)), V((0, -s, 0)))[0] + V((0, s * off, 0))

def head(m, o):
    """Skull, jaw, features, then hair as its own thickness over it. The face looks toward -Y."""
    F = Flesh(.020); o = np.array(o, float)
    F.egg((0, .014, .020), (.0725, .0900, .0770)).egg((0, -.026, -.022), (.0550, .0550, .0660), .03).egg((0, -.024, -.066), (.0430, .0480, .0300), .03)      # skull, face, jaw
    F.egg((0, -.0695, -.0890), (.0165, .0135, .0125), .022).limb([(-.026, -.0755, .0195, .0095), (.026, -.0755, .0195, .0095)], .018)                               # chin, brow
    F.limb([(0, -.0830, .0060, .0048), (0, -.1000, -.0250, .0080)], .011).egg((0, -.0800, -.0560), (.0190, .0095, .0105), .013)                              # nose, mouth
    for s in (-1, 1): F.egg((s*.0400, -.0560, -.0190), (.0175, .0165, .0150), .022).egg((s*.0090, -.0900, -.0290), (.0065, .0075, .0058), .006)
    F.limb([(0, .016, -.060, .0490), (0, .022, -.175, .0545)], .030)
    H = table((0, 35), (18, 32), (38, 26), (54, 12), (66, -12), (74, -9), (82, 5), (100, 7), (112, -16), (126, -36), (150, -45), (180, -47))
    line = lambda t: H(abs(t)) + (7 * sin(rad(t * 3.2)) if abs(t) < 48 else 0) + 2.2 * sin(t * 1.9)
    under = lambda t: 9 + max(line((t + d + 180) % 360 - 180) for d in range(-40, 41, 8))                    # skin carries on beneath the hair, past every dip in its edge
    aim = lambda t, e: (cos(rad(e)) * sin(rad(t)), -cos(rad(e)) * cos(rad(t)), sin(rad(e)))
    th = [0, 7, 15, 25, 38, 56, 84, 122, 180]; th = [-t for t in th[1:-1]][::-1] + th; n = len(th); C, D = [], []
    for r, e in enumerate((60, 21, 13, 3, -7, -16, -23, -32, -47, -63)):
        C.append([(0, -.006, 0)] * n); D.append([aim(t, min(e, under(t) - 2.5 * r)) for t in th])
    C.append([(0, .020, -.170)] * n); D.append([aim(t, 0) for t in th])
    def tone(p):
        x, y, z = p - o; g = lambda X, Y, a, b: math.exp(-(((abs(x) - X) / a) ** 2 + ((z - Y) / b) ** 2)) if y < -.03 else 0
        c = dim(SKIN, 1 - .52 * g(.028, .004, .017, .010) - .34 * g(.017, -.012, .007, .014) - .50 * g(.0, -.038, .017, .006) - .30 * g(0, -.071, .017, .006) - .22 * g(.045, -.050, .012, .020) + .12 * g(0, -.012, .006, .02))
        c = mix(c, (.36, .165, .135), .60 * g(.0, -.056, .019, .0075)); c = mix(c, (.52, .27, .20), .35 * g(.040, -.022, .016, .014)); return mix(c, dim(c, .70), .6 * g(0, -.100, .05, .012))
    G = Flesh(); G.e, G.c = [(c + o, r, k) for c, r, k in F.e], [(a + o, b + o, x, y, k) for a, b, x, y, k in F.c]
    i0 = m.n; G.cast(m, np.array(C) + o, np.array(D), .150, tone)
    def reach(t, e):
        d = np.array(aim(t, e)); q = np.linspace(.03, .15, 121); return float(q[np.argmax(F(np.array((0, -.006, 0)) + d * q[:, None]) > 0)])
    on = touch(m, i0); on = lambda x, z, k, f=on: f(o[0] + x, o[2] + z, k)
    for s in (-1, 1):                                                                                    # eyes, looking where they are going, and brows
        a = [on(s*x, z, .0012) for x, z in ((.0165, -.0010), (.0240, .0038), (.0345, .0048), (.0440, .0015), (.0350, -.0030), (.0240, -.0038))]; d = (.034, .024, .021); face(m, [a[0], a[1], a[4], a[5]], (0, -1, 0), d); face(m, [a[1], a[2], a[3], a[4]], (0, -1, 0), d)
        b = [on(s*x, z, k) for x, z, k in ((.0130, .0212, .0016), (.0290, .0245, .0022), (.0460, .0200, .0030), (.0295, .0200, .0022), (.0135, .0165, .0016))]; face(m, [b[0], b[1], b[3], b[4]], (0, -1, 0), dim(SKIN, .30)); face(m, [b[1], b[2], b[3]], (0, -1, 0), dim(SKIN, .36))
        l = [on(s*x, z, .0016) for x, z in ((0, -.0542), (.0110, -.0538), (.0215, -.0560), (.0110, -.0560), (0, -.0560))]; face(m, [l[0], l[1], l[3], l[4]], (0, -1, 0), (.085, .034, .030)); face(m, l[1:4], (0, -1, 0), (.12, .050, .042))
    # hair: parted on one side, longer on top, cut in to the neck
    lk = lambda t, f: .5 + .5 * sin(t * .31 + 5 * f + 1.2 * sin(t * .11)); K = 18; th = [k * 360 / K - 180 for k in range(K)]; R = []; body = table((0, .017), (.45, .019), (.75, .017), (1, .0105))
    for f, k in ((0, 1), (.17, 1), (.34, 1), (.52, 1), (.70, 1), (.87, 1), (1, 1), (.985, -1.2)):
        r = []
        for t in th:
            e = 90 + (line(t) - 90) * f; w = body(f) * (.84 + .32 * lk(t, f) if f else 1) * k * (1 + .22 * max(0, -cos(rad(t))) * sin(math.pi * f)) * (.62 if 78 < abs(t) < 104 and f > .8 else 1)
            r.append(tuple(o + (0, -.006 + .030 * (1 - f) ** 2, 0) + np.array(aim(t, e)) * (reach(t, e) + w)))
        R.append(r)
    i0 = m.n; sweep(m, R[:-1], HAIR); [face(m, [R[-2][j], R[-2][(j+1) % K], R[-1][(j+1) % K], R[-1][j]], (0, 0, -1), HAIR) for j in range(K)]; wash(m, i0, lambda p, c, e: (dim(c, .60 + 1.2 * lk(math.degrees(math.atan2(p[0] - o[0], -(p[1] - o[1]))), 6 * (p[2] - o[2]))), e))
    for s in (-1, 1):                                                                                     # ears
        c = V((s*.0705, .0130, -.0060)) + V(o); E = [c + V((s * out, y, z)) for out, y, z in ((.004, -.010, .020), (.012, .006, .031), (.018, .018, .018), (.015, .015, -.004), (.008, .002, -.027), (.003, -.008, -.018))]; root = [c + V((-s*.006, (q - c).y * .55, (q - c).z * .75)) for q in E]
        sweep(m, [root, E], SKIN); b = c + V((s*.004, .002, .002)); [face(m, [E[k], E[k+1], E[(k+2) % 6], b], (s, -.5, 0), dim(SKIN, .55)) for k in (0, 2, 4)]

def person_mesh():
    """Anyone, on a wet night in November, going home."""
    m = Mesh("person", False); T = 20
    def part(f, sid): i0 = len(m.S); f(); m.S[i0:] = [sid] * (len(m.S) - i0)
    head(m, (0, -.030, 1.6120))

    # coat: hangs from the shoulders, gathers in folds toward the hem. (z, half width, front, back, middle)
    rows = [(.688, .214, .176, .184, .002), (.722, .211, .171, .179, .002), (.810, .200, .154, .163, .001), (.920, .187, .138, .145, -.002), (1.035, .176, .128, .126, -.004), (1.150, .181, .131, .126, .000), (1.265, .189, .130, .133, .004),
            (1.350, .190, .114, .130, .008), (1.400, .180, .094, .116, .010), (1.436, .136, .078, .098, .010), (1.462, .086, .066, .078, .008)]
    col = [table(*[(r[0], r[i]) for r in rows]) for i in range(5)]; amp = table((.68, .0110), (.80, .0090), (.95, .0045), (1.05, .0045), (1.20, .0040), (1.36, .0014), (1.45, 0))
    fold = lambda a, z: amp(z) * (.62 * sin(5*a + 1.9 + 2.2*z) + .42 * sin(3*a - .8 - 5*z) + .30 * sin(7*a + 4*z))
    skin = lambda a, z: oval(a, *(c(z) for c in col[1:]), z) + V((cos(a), sin(a), 0)) * fold(a, z)
    R = [[skin(tau * (j + .5) / T, r[0]) for j in range(T)] for r in rows]
    for i, dz in ((0, .008), (1, .004)): R[i] = [p + V((0, 0, dz * sin(2*j*tau/T + 1))) for j, p in enumerate(R[i])]
    i0 = m.n; sweep(m, R, COAT); body = (i0, m.n); on = touch(m, i0)
    lid(m, [p + V((0, 0, .012)) for p in R[0]], (0, 0, -1), HOLLOW)
    zs = [r[0] for r in rows[:9]]; zs[0] += .010
    for z0, z1 in zip(zs, zs[1:]): face(m, [on(.020, z0, .003), on(.0265, z0, .003), on(.0265, z1, .003), on(.020, z1, .003)], (0, -1, 0), HOLLOW)
    for z in (1.26, 1.07): face(m, [on(.045 + x, z + y, .005) for x, y in ((-.010, 0), (0, -.010), (.010, 0), (0, .010))], (0, -1, 0), (.050, .045, .040))
    for z0, z1, w0, w1 in ((.695, .81, .007, .004), (.81, .92, .004, .001)): face(m, [on(-w0, z0, .003, 1), on(w0, z0, .003, 1), on(w1, z1, .003, 1), on(-w1, z1, .003, 1)], (0, 1, 0), HOLLOW)
    def strap(x0, x1, z0, z1, s, k=3, lift=.007):                                                          # a raised band of the same cloth, with its shadow
        xs = [x0 + (x1 - x0) * i / k for i in range(k + 1)]; g = [[on(x, z1, .001, s) for x in xs], [on(x, z1 - .006, lift, s) for x in xs], [on(x, z0, lift, s) for x in xs]]
        grid(m, g, (0, s, .2), COAT); grid(m, [g[2], [on(x, z0 - .009, .0015, s) for x in xs]], (0, s, -1), HOLLOW)
    strap(-.088, .088, 1.030, 1.072, 1)
    for s in (-1, 1):
        strap(s * .055, s * .135, .905, .945, -1, 2); face(m, [on(s*.074 + x, 1.051 + y, .009, 1) for x, y in ((-.008, 0), (0, -.008), (.008, 0), (0, .008))], (0, 1, 0), (.050, .045, .040))

    # collar, up against the rain
    N, rng = 12, 150; ang = [rad(-rng + 2 * rng * k / N) for k in range(N + 1)]; f = [abs(a) / rad(rng) for a in ang]
    ring = lambda rx, ry, z, cy=.004: [V((rx(q) * sin(a), cy + ry(q) * cos(a), z(q))) for a, q in zip(ang, f)]
    base = ring(lambda q: .062, lambda q: .062, lambda q: 1.446 - .010*q*q); top = ring(lambda q: .078 + .010*q, lambda q: .084, lambda q: 1.517 - .046 * q**3); drop = ring(lambda q: .098 + .012*q, lambda q: .105, lambda q: 1.448 - .046 * q**4)
    mid = [a.lerp(b, .25) + V((0, 0, .004)) for a, b in zip(top, drop)]
    grid(m, [base, top], lambda c: (-c.x, .004 - c.y, 0), HOLLOW); grid(m, [top, mid, drop], lambda c: (c.x, c.y - .004, .4), COAT)
    for e in (0, -1): face(m, [top[e], mid[e], drop[e], base[e]], (0, -1, 0), COAT)

    # sleeves and hands
    wr = lambda i, a: 1 + (.080 * cos(a + 2.4) * (-1) ** i if 4 <= i <= 6 else .025 * sin(2*a + i))
    def arm(s, elbow, wrist):
        sh = V((s*.193, .002, 1.336)); e, w = V(elbow), V(wrist); d = (w - e).normalized()
        p = [sh + V((-s*.044, 0, .048)), sh + V((-s*.021, 0, .033)), sh, sh.lerp(e, .42), sh.lerp(e, .80), e + (sh.lerp(w, .5) - e) * .10, e.lerp(w, .26), e.lerp(w, .66), w]
        R = hose(m, p, [.020, .037, .0540, .0560, .0545, .0555, .0510, .0450, .0405], 8, COAT, wr=wr); lid(m, [q - d * .005 for q in R[-1]], d, HOLLOW)
    arm(-1, (-.249, .032, 1.090), (-.238, -.036, .880))
    part(lambda: arm(1, (.254, .024, 1.084), (.2125, -.172, 1.200)), 3)
    def fist():
        c = np.array(HAND); F = Flesh(.010).egg(c + (.004, .004, 0), (.027, .032, .042)).limb([(.2125, -.170, 1.199, .0335), (.206, -.205, 1.224, .027)], .02)
        for z in (.031, .0105, -.0105, -.030): F.limb([(c[0] + .024, c[1] - .008, c[2] + z, .0112), (c[0] + .008, c[1] - .034, c[2] + z - .001, .0112), (c[0] - .018, c[1] - .028, c[2] + z - .002, .0100)], .006)
        F.limb([(c[0] - .012, c[1] + .012, c[2] + .030, .012), (c[0] - .020, c[1] - .020, c[2] + .046, .010)], .010)
        zz = (-.99, -.66, -.30, .04, .38, .72, .99); n = 7; w = [math.sqrt(1 - z**8 * .98) for z in zz]
        F.cast(m, np.array([[tuple(c + (.002, 0, z * .034))] * n for z in zz]), np.array([[(cos(tau*j/n) * k, sin(tau*j/n) * k, z ** 5) for j in range(n)] for z, k in zip(zz, w)]), .075, lambda p: dim(SKIN, .8 + .2 * cos((p[2] - c[2]) * 300)))
    part(fist, 3)
    hose(m, [(-.2370, -.036, .892), (-.2310, -.048, .852), (-.2270, -.056, .818), (-.2235, -.050, .790), (-.2200, -.034, .778)], [.033, .036, .036, .030, .016], 7, SKIN, flat=.52, ends="b"); hose(m, [(-.226, -.074, .862), (-.219, -.092, .832), (-.214, -.088, .806)], [.013, .012, .007], 4, SKIN, ends="b")

    # legs: loose at the knee, breaking over the shoe
    def leg(s):
        x = s * .088; st = [(.740, .074, .062, .066, 0), (.600, .070, .066, .068, -.001), (.475, .064, .068, .060, -.006), (.350, .061, .058, .068, .002), (.215, .057, .055, .062, .006), (.125, .056, .058, .062, .004), (.082, .062, .072, .066, .000), (.040, .061, .076, .066, -.002)]
        am = table((.04, .003), (.082, .0060), (.13, .0045), (.3, .0015), (.475, .0040), (.6, .0015), (.8, 0)); L = 10; R = []
        for z, hw, fr, bk, cy in st:
            r = []
            for j in range(L):
                a = tau * (j + .5) / L; w = am(z) * sin(3*a*s + z * 21 + s); p = oval(a, hw, fr, bk, cy, z, 2.1) + V((cos(a) * w + x, sin(a) * w, 0))
                if z < .05: p.z += .016 * max(0, -sin(a)) - .012 * max(0, sin(a))
                if .07 < z < .10: p.z += .010 * sin(a * 2 + s)
                r.append(p)
            R.append(r)
        sweep(m, R, CLOTH); lid(m, [p + V((0, 0, .008)) for p in R[-1]], (0, 0, -1), dim(CLOTH, .15))
        plan = [(.004, -.196), (.038, -.170), (.046, -.110), (.036, -.020), (.029, .066), (.000, .092), (-.029, .066), (-.033, -.020), (-.040, -.115), (-.026, -.176)]; t = spin("z", s * .13); n = len(plan)
        P = [t(V((s * a, b, 0))) + V((x, 0, 0)) for a, b in plan]; ank = [V((x + .034 * cos(q), .012 + .044 * sin(q), 0)) for q in [(-tau/4 + s * tau * k / n) for k in range(n)]]
        at = lambda k, z: [p.lerp(a, k) + V((0, 0, z(p.y))) for p, a in zip(P, ank)]; toe = lambda y: max(0, (-y - .13) / .066)
        sole = [at(0, lambda y: .002 + .010 * toe(y) ** 2), at(-.04, lambda y: .024 + .006 * toe(y))]; sweep(m, sole, dim(SHOE, 1.5)); lid(m, sole[0], (0, 0, -1), dim(SHOE, .5))
        sweep(m, [sole[1], at(.12, lambda y: .046 + .10 * max(0, y + .02)), at(.52, lambda y: .070 + .15 * max(0, y + .03)), at(.95, lambda y: .112)], SHOE)
    for s, sid in ((-1, 1), (1, 2)): part(lambda: leg(s), sid)

    # shopping
    def bag():
        w = random.Random(11); K = 8; R = []; c = V((-.266, -.040, 0))
        for z, hx, hy in ((.470, .024, .076), (.486, .040, .110), (.565, .047, .124), (.650, .042, .121), (.748, .006, .098)): R.append([oval(tau*(j+.5)/K, hx, hy, hy, 0, z + (w.random() - .5) * .014 * (z > .7), 2.6) + c + V((w.uniform(-.008, .008), w.uniform(-.007, .007), 0)) * (z > .475) for j in range(K)])
        sweep(m, R, (.5, .1, .1), ends="ab")
        for s in (-1, 1): pipe(m, [c + V((.001, s*.082, .735)), c + V((.017, s*.040, .772)), (-.2225, -.047 + s*.012, .786)], .0060, col=(.5, .1, .1), sides=3)
    part(bag, 4)
    return dress(m, body, fold)

def dress(m, body, fold):
    """Shade everything. Skin and trousers take it in the tint. The coat has to stay (1,1,1), and light on the page
    is looked up by normal, brightest level with the shops and dimmest from below: so where the coat is sheltered its
    normals lean toward the ground, and along the folds they lean a little further than the cloth does."""
    n = m.n // 4; own = (np.array(m.C) > .98).all(1) | (np.array(m.S) == 4); coat = own.reshape(n, 4).all(1); dark = (np.array(m.C) == HOLLOW).all(1).reshape(n, 4).all(1)
    P, N = np.array(m.P).reshape(n, 4, 3), np.array(m.N).reshape(n, 4, 3); g = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
    for f in np.nonzero(np.abs(N - N[:, :1]).max((1, 2)) < 1e-6)[0]: m.N[4*f:4*f+4] = [tuple(g[f])] * 4           # bent cloth still counts as one face
    settle(m, crease=62, reach=.42, floor=.10, rays=48)
    P, N, C = np.round(np.array(m.P), 4), np.array(m.N), np.array(m.C); weld = {}; Q = np.array(m.P).reshape(n, 4, 3); g0 = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); g0 /= np.maximum(np.linalg.norm(g0, axis=1, keepdims=True), 1e-12)
    for i in range(m.n): weld.setdefault((*P[i], *np.round(N[i] + .013, 1)), []).append(i)
    for k in weld.values(): C[k] = C[k].mean(0)
    for f in range(n):
        for i in range(4*f, 4*f + 4):
            if dark[f] and m.N[i][2] > -.95: m.C[i] = HOLLOW; h = V((*m.N[i][:2], 0)); m.N[i] = tuple((h.normalized() + V((0, 0, .15))).normalized()) if h.length > .05 else m.N[i]; continue
            if not coat[f]: m.C[i] = tuple(C[i]); continue
            p, q = m.P[i], V(N[i]); shade = C[i].max() / (1 if m.S[i] != 4 else .5)
            if body[0] <= i < body[1]:
                a = math.atan2(p[1], p[0]); g = lambda da, dz: fold(a + da, p[2] + dz); q -= V((-sin(a), cos(a), 0)) * ((g(.04, 0) - g(-.04, 0)) / .08 / .17 * 2.0) + V((0, 0, 1)) * ((g(0, .01) - g(0, -.01)) / .02 * 1.6)
            q = V((q.x, q.y, 0)) if q.z < 0 and p[2] < .74 and m.S[i] == 0 else q; q.normalize()
            lean = math.asin(min(.90, math.sqrt(max(0, .90 - shade) / .73 * 1.15))); h = V((q.x, q.y, 0)); e = math.asin(max(-1, min(1, q.z)))
            if h.length > .05: e -= lean * (1 if e < .6 else .6); q = h.normalized() * cos(e) + V((0, 0, sin(e)))
            while q.dot(V(g0[f])) < .12: q = (q + V(g0[f]) * .1).normalized()
            m.N[i] = tuple(q)
            if m.S[i] != 4: m.C[i] = COAT
    return m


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

def rider(m, x, y, z, turn, coat, hair, tilt=(0, 0), phone=False, knees=False, skin=SKIN):
    """Somebody sitting down. Local frame faces -Y with the seat at 0; tilt is (nod, toward local +X)."""
    i0 = m.n; seg = 8; R = []
    for h, hw, hd, cy in ((0, .175, .125, .0), (.24, .170, .115, -.005), (.43, .208, .108, -.015), (.540, .150, .078, -.018), (.612, .060, .055, -.030)):
        lean = V((tilt[1] * .22 * h, -tilt[0] * .16 * h, 0)); R.append([oval(tau*(j+.5)/seg, hw, hd, hd, cy, h) + lean for j in range(seg)])
    sweep(m, R, coat); top = V((tilt[1] * .13, -tilt[0] * .10, .580))
    if knees: hose(m, [(0, -.02, .07), (0, -.40, .09), (0, -.44, -.38)], [.13, .115, .08], 5, dim(CLOTH, .7), flat=1.35)
    if knees or phone:
        for a in [[(s*.195, -.01, .47), (s*.235, -.06, .24), (s*.05, -.27, .30)] if phone else [(s*.195, -.01, .47), (s*.235, .0, .23), (s*.10, -.20, .12)] for s in (-1, 1)]: hose(m, [V(q) + V((tilt[1] * .1, 0, 0)) for q in a], [.062, .055, .040], 4, coat)
        ball(m, (0, -.285, .305) if phone else (.01, -.22, .115), (.055, .035, .035), skin, 4, 2)
    if phone: face(m, [(-.035, -.315, .33), (.035, -.315, .33), (.035, -.345, .45), (-.035, -.345, .45)], (0, 1, .3), (.45, .62, 1), 2.4)
    h0 = m.n; F = Flesh(.03).egg((0, .012, .018), (.080, .098, .096)).egg((0, -.030, -.045), (.054, .056, .062)).limb([(0, -.088, .0, .006), (0, -.100, -.022, .010)], .02).limb([(0, .01, -.05, .052), (0, .02, -.16, .056)], .03)
    th = (.02, .25, .40, .49, .64, .90); A = [[(sin(math.pi*a) * cos(b), sin(math.pi*a) * sin(b), cos(math.pi*a)) for b in (tau * j / 8 - tau/4 for j in range(8))] for a in th]
    def tone(p):
        x, y, z = p; back = y > -.012 and z > -.02 or y > .005 and z > -.098
        return hair if z > .050 or back else dim(skin, .66 if abs(z) < .016 and .02 < abs(x) and y < -.03 else 1)
    F.cast(m, np.zeros((6, 8, 3)), np.array(A), .24, tone, ground=-9); a, b = spin("x", tilt[0]), spin("y", tilt[1]); N = lambda v: b(a(V(v)))
    for i in range(h0, m.n): m.P[i], m.N[i] = tuple(N(m.P[i]) + top + V((0, -.028, .105))), tuple(N(m.N[i]))
    T = spin("z", turn)
    for i in range(i0, m.n): m.P[i], m.N[i] = tuple(T(m.P[i]) + V((x, y, z))), tuple(T(m.N[i]))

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

    # ---- nine going home, and the driver
    BL, GY, BR = (.016, .013, .012), (.16, .15, .14), (.040, .022, .014)
    who = [(-.62, -3.42, 1.06, 0, (.030, .045, .075), BL, (.05, 0)),                                                                                 # driver
           (-.66, -2.20, 1.05, tau/4, (.16, .035, .030), BL, (.30, 0), 0, 1), (-.66, .45, 1.05, tau/4, (.050, .055, .060), GY, (.05, .05), 0, 1), (.66, -1.35, 1.05, -tau/4, (.22, .20, .15), BR, (.42, 0), 1, 1), (.66, 1.20, 1.05, -tau/4, (.035, .070, .060), BL, (0, -.06), 0, 1),
           (.665, rows[1] - .20, 2.86, 0, (.055, .070, .125), BL, (.14, .60)),                                                                         # asleep on the glass
           (-.66, rows[2] - .20, 2.86, 0, (.20, .17, .12), BL, (.45, 0), 1), (-.30, rows[2] - .20, 2.86, .25, (.17, .030, .045), BR, (0, .08)), (.62, rows[4] - .20, 2.86, -.55, (.045, .045, .050), GY, (.05, 0)), (-.64, rows[5] - .20, 2.86, .5, (.060, .10, .085), BL, (.08, 0))]
    for q in who: indoors(rider, m, *q[:7], phone=bool(q[7]) if len(q) > 7 else False, knees=len(q) > 8, skin=dim(SKIN, .9))

    # ---- weather, shade, lamplight
    r = random.Random(7); streak = {}; lit = set(inside)
    def grime(p, c, e):                                                                                    # road along the bottom, a little rain-wash everywhere
        x, y, z = p; n = streak.setdefault((round(y * 9), round(x * 4)), r.random()); low = max(0, min(1, (1.0 - z) / .55)) ** 1.4; return mix(dim(c, 1.12 - .22 * n), (.040, .033, .027), low * (.50 + .35 * n)), e
    for i in range(i1):
        if m.K[i] < .5 and m.E[i] == 0 and i // 4 not in lit: m.C[i], m.E[i] = grime(m.P[i], m.C[i], m.E[i])
    settle(m, reach=.40, floor=.28, rays=28); lamplight(m, inside, bulbs)
    for f in inside: m.S[4*f:4*f+4] = [1] * 4
    return m


def ACTORS(): return [person_mesh(), umbrella_mesh(), tram_mesh()]
