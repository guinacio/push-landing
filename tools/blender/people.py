"""Everybody on the street: eight sets of clothes, six heads, a shopping trolley. Hong Kong, 28 degrees, raining.

    from people import PEOPLE       # -> bodies b-*, heads h-*, each also as a far version f-b-*, f-h-*, and the trolley

One skeleton for all of them, so that any head goes on any body and one set of joint angles moves everybody
(js/people.js poses it, js/shaders.js personVert bends it). They face -Y with their feet at 0 and arms held 22 degrees out.
What the page relies on, per vertex:
  S     the part it belongs to: 0 trunk and skirt, 1 right leg, 2 left leg, 3 left arm, 4 right arm, 5 head, 6 hangs from the
        left hand, 7 hangs from the right hand, 8 held in the right hand, 9 glasses. Left is +X.
  U     two weights: trunk (spine, skirt), leg (hip, knee up to .5 and ankle beyond), arm (shoulder, elbow), head (neck, -)
  E     what it is made of: 0 its own colour, 1 top, 2 bottom, 3 skin, 4 hair, 5 accent, 6 plastic in the colour of the top, 7 light;
        8 dress, 9 singlet, 10 blouse: a top whose neck and armholes the shader cuts, so that they are curves and not a row of quads
  C     shade, multiplied by that colour
"""
import math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Mesh
from extras import V, UV, table, mix, dim, face, grid, sweep, lid, lathe, bev, ball, pipe, spin, settle, Flesh

tau, cos, sin, rad = math.tau, math.cos, math.sin, math.radians
HIP, KNEE, ANKLE, SPINE, NECK, SHO, UP, FORE, GRIP = (.090, .905), .490, .085, .98, 1.470, (.172, 1.372), .275, .245, .062
OUT, CROWN = V((sin(rad(22)), 0, -cos(rad(22)))), 1.589                      # CROWN: middle of the skull
TRUNK, LEGR, LEGL, ARML, ARMR, HEAD, HANGL, HANGR, HOLD, SPECS = range(10)
OWN, TOP, BOT, SKIN, HAIR, ACC, PLAS, LIGHT, SCOOP, SINGLET, BLOUSE = range(11)
W, HOLLOW = (1, 1, 1), (.10, .10, .10)
mix1 = lambda a, b, t: a + (b - a) * t
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
T = lambda part, slot: part * 16 + slot
arm_at = lambda s, d: V((s * SHO[0], 0, SHO[1])) + V((s * OUT.x, 0, OUT.z)) * d

def oval(a, hw, front, back, cy, z, n=2.3):
    f = lambda v: math.copysign(abs(v) ** (2 / n), v); c, s = f(cos(a)), f(sin(a)); return V((hw * c, cy + (back if s > 0 else front) * s, z))

def rings(rows, seg, wob=None, cx=0, n=2.3, q=1):
    """Closed rings from rows of (z, half width, front, back, middle), bottom up. The far version leaves out every other row."""
    rows = rows if q else [r for i, r in enumerate(rows) if i % 2 == 0 or i == len(rows) - 1]; R = []
    for z, hw, fr, bk, cy in rows:
        r = []
        for j in range(seg): a = tau * (j + .5) / seg; p = oval(a, hw, fr, bk, cy, z, n) + V((cx, 0, 0)); r.append(p + wob(a, z) if wob else p)
        R.append(r)
    return R

def hose(m, pts, rr, seg, sid, col=W, wr=None, ends="", flat=1.0, u=(0, 1, 0)):
    """Limb or sleeve along a line; rr are the radii, wr wrinkles them, flat squeezes across."""
    p = [V(q) for q in pts]; R = []; u = V(u)
    for i, q in enumerate(p):
        t = (p[min(i+1, len(p)-1)] - p[max(i-1, 0)]).normalized(); u = (u - t * u.dot(t)).normalized(); v = t.cross(u); R.append([q + (u * cos(tau*(j+.5)/seg) + v * (sin(tau*(j+.5)/seg) * flat)) * rr[i] * (wr(i, tau*j/seg) if wr else 1) for j in range(seg)])
    sweep(m, R, col, sid=sid, ends=ends); return R

def tag(m, i0, f):
    """Recut clothes by colour: f(middle of face) -> None or (sid, colour)."""
    for i in range(i0, m.n, 4):
        c = sum((V(p) for p in m.P[i:i+4]), V((0, 0, 0))) / 4; r = f(c)
        if r: m.S[i:i+4] = [r[0]] * 4; m.C[i:i+4] = [r[1]] * 4

def touch(m, i0):
    """Lays details on whatever has been built since i0, seen from in front (s=-1) or behind."""
    t = BVHTree.FromPolygons(m.P[i0:], [q for i in range(0, m.n - i0, 4) for q in ((i, i+1, i+2), (i, i+2, i+3))])
    def on(x, z, off=0.0, s=-1): h = t.ray_cast(V((x, s * .7, z)), V((0, -s, 0)))[0]; return (h if h else V((x, 0, z))) + V((0, s * off, 0))
    return on

def strip(m, on, pts, w, sid, col, s=-1, off=.004, k=1):
    """A band of cloth laid along points (x, z) on the body: strap, placket, belt loop."""
    L, R = [], []; pts = [p for a, b in zip(pts, pts[1:]) for n in [max(1, math.ceil(math.hypot(b[0]-a[0], b[1]-a[1]) / .062))] for p in [(mix1(a[0], b[0], j / n), mix1(a[1], b[1], j / n)) for j in range(n)]] + [pts[-1]]
    for i, (x, z) in enumerate(pts):
        a, b = pts[max(0, i-1)], pts[min(len(pts)-1, i+1)]; d = V((b[0]-a[0], b[1]-a[1])).normalized(); L.append(on(x - d.y*w/2, z + d.x*w/2, off, s)); R.append(on(x + d.y*w/2, z - d.x*w/2, off, s))
    for i in range(len(pts) - 1): face(m, [L[i], R[i], R[i+1], L[i+1]], (0, s, 0), col, sid=sid)


# ------------------------------------------------------------------ limbs

def hand(m, s, q, k=1.0):
    """A hand that is half shut: it can hold a handle, a phone or nothing. The palm faces the body, the thumb forward."""
    a = rad(22) * s; T0 = spin("y", -a); o = arm_at(s, UP + FORE); at = lambda x, y, z: o + T0(V((x * -s, y, z)) * k)
    sid = T(ARML if s > 0 else ARMR, SKIN)
    if not q: hose(m, [at(0, 0, .01), at(.006, -.004, -.045), at(.020, -.004, -.092)], [.024*k, .034*k, .018*k], 4, sid, ends="b"); return
    F = Flesh(.012); g = lambda *p: tuple(at(*p[:3])) + (p[3] * k,)
    F.limb([g(0, 0, .012, .025), g(.002, -.002, -.030, .027)]).limb([g(.0, -.018, -.045, .021), g(.0, .018, -.045, .020)], .02)
    for y, r in ((-.030, .0098), (-.0105, .0105), (.0095, .0102), (.0285, .0090)): F.limb([g(.000, y, -.062, r), g(.012, y, -.092, r), g(.038, y, -.088, r * .95), g(.036, y, -.066, r * .85)], .006)
    F.limb([g(.012, -.030, -.028, .0125), g(.026, -.046, -.055, .0105), (*at(.034, -.040, -.074), .0085 * k)], .010)
    C, D = [], []; n = 8
    for z, e in ((.004, 1), (-.022, 1), (-.048, 1), (-.070, 1), (-.088, .75), (-.098, .25)):
        c = at(.010 if z < -.03 else 0, -.002, max(z, -.072)); C.append([tuple(c)] * n); D.append([tuple(T0(V((cos(tau*j/n) * e, sin(tau*j/n) * e, -math.sqrt(1 - e*e) if e < 1 else 0)))) for j in range(n)])
    i0 = m.n; F.cast(m, np.array(C), np.array(D), .085 * k, lambda p: W, sid=sid)
    lid(m, [V(p) for p in m.P[m.n-4:m.n]][:3], (0, 0, -1), W, sid=sid)

def arms(m, q, r=1.0, sleeve=.0, wide=1.0, slot=TOP, bare=0.0, puff=0, hem=0):
    """r: how stout; sleeve: how far down the arm the cloth goes (0 none); wide: how loose it hangs."""
    for s in (-1, 1):
        part = ARML if s > 0 else ARMR; L = UP + FORE; at = lambda d, p=(0, 0, 0): arm_at(s, d) + V(p)
        if sleeve < L - .05:                                             # skin, from just inside the sleeve
            a = max(-.02, sleeve - .05); ds = [d for d in (-.02, .05, .13, .21, UP - .03, UP + .02, UP + .08, UP + .16, L) if d > a + .02]
            rr = table((-.055, .020), (-.02, .041), (.05, .0455), (.13, .043), (.21, .038), (UP, .036), (UP + .07, .0385), (UP + .16, .031), (L, .0235)); ds = [.028, *ds[2:]] if a <= 0 else [a, *ds]; ds = ds if q else ds[::2] + ([ds[-1]] if len(ds) % 2 == 0 else [])
            top = [V((s*.100, .006, 1.376)), V((s*.146, .003, 1.374))] if a <= 0 else []; hose(m, [*top, *[at(d) for d in ds]], [.030, .037 * r, *[rr(d) * r for d in ds]][2 - len(top):], 8 if q else 5, T(part, SKIN), flat=.94)
        if sleeve:
            ds = [.020, .055, .11, .17, .24, UP + .02, UP + .10, UP + .18, UP + .24]; ds = [d for d in ds if d < sleeve - .02] + [sleeve]; ds = ds if q else [.020, *ds[2::2], sleeve] if ds[-1] != ds[2::2][-1:] else ds
            ds = sorted(set(ds)); rr = lambda d: (.0525 + puff * .012 * math.exp(-((d - .05) / .04) ** 2) + (wide - 1) * .055 * smooth(0, .16, d)) * r * (1 - .20 * smooth(UP - .05, L, d) * (wide < 1.35))
            wr = lambda i, a: 1 + (.045 * cos(a + 2.4) * (-1) ** i if 2 <= i else .012 * sin(3*a))
            R = hose(m, [V((s*.106, .006, 1.390)), V((s*.147, .004, 1.378)), *[at(d) for d in ds]], [.036, .043 * r, *[rr(d) for d in ds]], 9 if q else 6, T(part, slot), wr=wr if q else None)
            d = V((s * OUT.x, 0, OUT.z)); lid(m, [p - d * .006 for p in R[-1]], d, HOLLOW, sid=T(part, slot))
        hand(m, s, q, (.94 if r < .9 else 1.0))

TROUSER = [(.030, .059, .074, .066, -.002), (.075, .060, .070, .066, .000), (.125, .055, .059, .063, .004), (.220, .055, .057, .062, .006), (.360, .060, .061, .069, .003), (.480, .063, .068, .064, -.005), (.600, .070, .071, .076, -.001), (.720, .078, .080, .088, .003), (.830, .083, .088, .098, .006), (.905, .076, .078, .088, .006)]
BARE = [(.062, .030, .036, .042, .006), (.105, .029, .031, .037, .006), (.200, .034, .034, .043, .008), (.300, .046, .042, .061, .011), (.370, .050, .045, .063, .009), (.440, .047, .049, .052, .002), (.500, .050, .058, .050, -.004), (.580, .058, .062, .058, -.002), (.700, .072, .074, .080, .003), (.905, .074, .076, .084, .006)]

def legs(m, q, rows, slot, k=1.0, top=.905, low=0.0, wob=.004, dark=1.0, col=W, loose=False, hollow=True, dx=0):
    """Two tubes. k scales them round their own middle; low and top cut them off."""
    f = [table(*[(r[0], r[i]) for r in rows]) for i in range(1, 5)]; zs = [z for z in (r[0] for r in rows) if low < z < top]; zs = sorted({*([low] if low else [zs[0]]), *zs, top})
    for s in (-1, 1):
        part = LEGL if s > 0 else LEGR; x = s * (HIP[0] - .002 + dx); am = lambda z: wob * (1.6 if z < .14 else 1 if .4 < z < .56 else .5)
        w = (lambda a, z: V((cos(a), sin(a), 0)) * am(z) * sin(2*a*s + z*17 + s)) if q and wob else None; i0 = m.n
        R = rings([(z, f[0](z)*k, f[1](z)*k, f[2](z)*k, f[3](z)) for z in zs], 9 if q else 5, w, x, 2.1, q)
        if low < .06 and not low:
            for p in R[0]: p.z += .016 * max(0, -(p.y / .07)) - .008 * max(0, p.y / .07)
        sweep(m, R, col, sid=T(part, slot))
        if hollow: lid(m, [p + V((0, 0, .006)) for p in R[0]], (0, 0, -1), HOLLOW, sid=T(part, slot))
        if loose: m.loose.append((i0, m.n))


# ------------------------------------------------------------------ what is on their feet

PLAN = [(.004, -.186), (.036, -.162), (.044, -.108), (.035, -.020), (.029, .060), (.000, .084), (-.029, .060), (-.033, -.020), (-.039, -.112), (-.026, -.168)]

def feet(m, q, kind, k=1.0, col=(.06, .054, .05), sole=(.09, .08, .07), slot=OWN):
    """shoe, trainer, slipper (a sole, a strap, toes), pump, boot (up to z .36)."""
    for s in (-1, 1):
        part = LEGL if s > 0 else LEGR; x = s * (HIP[0] - .002); t = spin("z", s * .14); plan = PLAN if q else PLAN[::2]; n = len(plan); S, Sk = T(part, slot), T(part, SKIN)
        P = [t(V((s * a, b, 0)) * k) + V((x, 0, 0)) for a, b in plan]; ank = lambda r, cy=.014: [V((x + r * cos(g), cy + r * 1.25 * sin(g), 0)) for g in [(-tau/4 + s * tau * j / n) for j in range(n)]]; A = ank(.034)
        toe = lambda y: max(0, (-y - .12) / .066); at = lambda e, z, a=A: [p.lerp(b, e) + V((0, 0, z(p.y))) for p, b in zip(P, a)]
        if kind in ("slipper",):
            th = .016; bot = at(0, lambda y: .002 + .006 * toe(y)); top = at(.0, lambda y: th + .006 * toe(y)); sweep(m, [bot, top], sole, sid=T(part, OWN)); lid(m, bot, (0, 0, -1), dim(sole, .4), sid=T(part, OWN)); lid(m, top, (0, 0, 1), dim(sole, .8), sid=T(part, OWN))
            F = [at(.10, lambda y: th + .002), at(.16, lambda y: th + .020), at(.42, lambda y: th + .034 + .10 * max(0, y + .10)), at(.80, lambda y: .062 + .10 * max(0, y + .06)), at(1, lambda y: .100)]; sweep(m, F if q else F[::2], W, sid=Sk)
            if q:                                                         # a broad strap over the toes, as sold in every market
                i0 = m.n; g = [[t(V((s * (.043 * cos(a)), y, th + .004 + .043 * sin(a) * h)) * k) + V((x, 0, 0)) for a in [math.pi * j / 6 for j in range(7)]] for y, h in ((-.128, .82), (-.080, 1.12))]; grid(m, g, lambda c: (c.x - x, 0, c.z - .01), col, sid=S)
            continue
        hi = {"shoe": .024, "trainer": .034, "pump": .012, "boot": .024}[kind]; bot = at(0, lambda y: .002 + .010 * toe(y) ** 2); mid = at(-.05 if kind == "trainer" else -.03, lambda y: hi + .006 * toe(y)); sweep(m, [bot, mid], sole, sid=T(part, OWN)); lid(m, bot, (0, 0, -1), dim(sole, .4), sid=T(part, OWN))
        if kind == "pump": sweep(m, [mid, at(.10, lambda y: .040 + .05 * max(0, y + .02)), at(.30, lambda y: .046 + .10 * max(0, y + .03))], col, sid=S); sweep(m, [at(.30, lambda y: .044 + .10 * max(0, y + .03)), at(.66, lambda y: .062 + .10 * max(0, y + .03)), at(1, lambda y: .100)], m.sock[1], sid=T(part, m.sock[0])); continue
        up = [mid, at(.12, lambda y: .048 + .10 * max(0, y + .02)), at(.52, lambda y: .074 + .15 * max(0, y + .03)), at(.95, lambda y: .112)]; up = up if q else up[::2] + up[-1:]
        if kind == "boot":
            B = ank(.052, .010); up = [mid, at(.14, lambda y: .052 + .10 * max(0, y + .02)), at(.55, lambda y: .090 + .12 * max(0, y + .03), B), at(1, lambda y: .15, B), [p + V((0, .002, .26)) for p in ank(.064, .010)], [p + V((0, 0, .36)) for p in ank(.072, .008)]]; up = up if q else [up[0], up[2], up[4], up[5]]
        sweep(m, up, col, sid=S)
        if kind == "boot": lid(m, [p - V((0, 0, .004)) for p in up[-1]], (0, 0, 1), dim(HOLLOW, .4), sid=T(part, OWN))
        elif q and kind == "trainer": face(m, [V((x, 0, 0)) + t(V((a, b, c))) * k for a, b, c in ((-.017, -.112, .080), (.017, -.112, .080), (.015, -.066, .102), (-.015, -.066, .102))], (0, -.5, 1), (.75, .75, .72), sid=T(part, OWN))


# ------------------------------------------------------------------ clothes

def folds(amp, k=1.0, seed=0.0):
    am = table(*amp); return lambda a, z: V((cos(a), sin(a), 0)) * am(z) * (.70 * sin(round(4*k)*a + 1.9 + seed + 2.2*z) + .50 * sin(3*a - .8 - 5*z + seed))

def trunk(m, q, rows, slot, seg=14, wob=None, n=2.4, bust=0.0, hem=True, part=TRUNK):
    """The body and whatever is round it. bust pushes the front out where it should."""
    def w(a, z):
        d = wob(a, z) if wob else V((0, 0, 0))
        if bust and sin(a) < 0: d += V((0, -bust * math.exp(-((z - 1.235) / .062) ** 2) * (.72 * math.exp(-((abs(cos(a)) - .52) / .30) ** 2) + .30), 0))
        return d
    R = rings(rows, seg if q else 8, w if q or bust else None, 0, n, q); i0 = m.n; sweep(m, R, W, sid=T(part, slot))
    if hem: lid(m, [p + V((0, 0, .010)) for p in R[0]], (0, 0, -1), HOLLOW, sid=T(part, slot))
    return i0

def seat(m, q, slot, k=1.0, waist=1.0, top=1.02):
    """Hips and the seat of the trousers, down to where the legs part."""
    trunk(m, q, [(.835, .160*k, .094*k, .112*k, .004), (.880, .170*k, .103*k, .119*k, .004), (.950, .165*k, .102*k, .112*k, .003), (top, .150*k*waist, .101*k*waist, .098*k*waist, 0)], slot)

def collar(m, q, slot, spread=.046, col=dim(W, 1)):
    """A shirt collar, open at the neck, with two points."""
    if not q: return
    n = 9; ang = [rad(-152 + 304 * k / n) for k in range(n + 1)]; ring = lambda r, ry, z: [V((r * sin(a), .010 + ry * cos(a), z(abs(a) / rad(152)))) for a in ang]
    top = ring(.064, .066, lambda f: 1.500 - .030 * f ** 3); base = ring(.060, .060, lambda f: 1.455 - .012 * f); drop = ring(.080, .080, lambda f: 1.462 - .040 * f ** 4)
    grid(m, [base, top], lambda c: (-c.x, .010 - c.y, 0), dim(W, .5), sid=T(TRUNK, slot)); grid(m, [top, drop], lambda c: (c.x, c.y - .010, .5), W, sid=T(TRUNK, slot))
    for s, e in ((-1, 0), (1, -1)): face(m, [top[e], drop[e], V((s * spread, -.093, 1.402)), V((s * .012, -.082, 1.428))], (0, -1, .3), W, sid=T(TRUNK, slot))

def market_bag(m, s, col, k=1.0, q=1, seed=11):
    """Thin plastic, too full, hanging from two loops."""
    w = random.Random(seed); n = 8 if q else 5; c = arm_at(s, UP + FORE + GRIP); part = HANGL if s > 0 else HANGR; R = []; rows = ((-.345, .030, .080), (-.330, .048, .112), (-.250, .058, .124), (-.150, .050, .116), (-.062, .008, .080)); rows = rows if q else rows[::2]
    for z, hx, hy in rows: R.append([oval(tau*(j+.5)/n, hx, hy, hy, 0, z + (w.random() - .5) * .016 * (z > -.1), 2.5) * k + c + V((w.uniform(-.010, .010), w.uniform(-.008, .008), 0)) * k * (z > -.34) for j in range(n)])
    sweep(m, R, col, sid=T(part, OWN), ends="ab")
    if q:
        for e in (-1, 1): pipe(m, [c + V((0, e*.066, -.070)) * k, c + V((0, e*.014, .004)) * k], .0052, col=dim(col, .9), sides=3, sid=T(part, OWN))

def phone(m):
    """Held in the right hand, screen toward the face."""
    c = arm_at(-1, UP + FORE + GRIP); t = spin("y", rad(22)); at = lambda x, y, z: c + t(V((x, y, z))); S = T(HOLD, OWN)
    # in the hand's own frame -y is where the thumb points: it looks up at the face once the elbow is bent
    f = lambda y: [at(x, y, z) for x, z in ((-.014, -.070), (.054, -.070), (.054, .066), (-.014, .066))]
    face(m, f(-.040), (0, 1, 0), (.03, .03, .035), sid=S); face(m, [p + V((0, -.0004, 0)) for p in f(-.048)], (0, -1, 0), (.55, .74, 1.0), sid=T(HOLD, LIGHT))

def body(name, q, make, swing=(.0, .0), ao=.34):
    m = Mesh(("" if q else "f-") + name, False); m.loose, m.swing, m.sock = [], swing, (SKIN, W); make(m, q); return finish(m, ao)

def even(m, C0):
    """Faces that share a corner share its shade; otherwise cloth looks patched."""
    g = {}; f = lambda c, b: sum(c[:3]) / max(1e-6, sum(b))
    for i in range(m.n): g.setdefault((*[round(v / .0008) for v in m.P[i]], int(m.S[i])), []).append(i)
    for ix in g.values():
        N = [V(m.N[i]) for i in ix]; a = [f(m.C[i], C0[i]) for i in ix]
        for k, i in enumerate(ix): w = [max(0, N[k].dot(n) - .3) for n in N]; t = sum(w); m.C[i] = dim(C0[i], sum(x * y for x, y in zip(a, w)) / t if t else a[k])
    # and lean a little toward the next corner's direction: these are few faces for a lot of cloth
    for _ in range(2):
        at = {}; key = lambda i: (*[round(v / .0008) for v in m.P[i]], int(m.S[i]))
        for i in range(m.n):
            for j in (i // 4 * 4 + (i + 1) % 4, i // 4 * 4 + (i - 1) % 4): at.setdefault(key(i), []).append(V(m.N[j]))
        m.N = [m.N[i] if m.S[i] // 16 >= HEAD and (m.S[i] % 16 not in (HAIR, ACC)) or m.S[i] // 16 < HEAD and m.S[i] % 16 in (OWN, ACC, LIGHT) else tuple((V(m.N[i]) * .9 + sum((n for n in at[key(i)] if n.dot(V(m.N[i])) > .45), V((0, 0, 0))) * (1 / len(at[key(i)]))).normalized()) for i in range(m.n)]

def finish(m, floor=.34):
    C0 = [tuple(c[:3]) for c in m.C]; settle(m, crease=62, reach=.40, floor=floor, rays=40 if m.n > 1500 else 24); even(m, C0)
    loose = np.zeros(m.n, bool)
    for a, b in m.loose: loose[a:b] = True
    for i in range(m.n):
        part, slot = divmod(int(m.S[i]), 16); p = m.P[i]; x, y, z = p; w1 = w2 = 0
        if part == TRUNK: w1 = smooth(.96, 1.22, z); w2 = m.swing[0] * smooth(.925, m.swing[1], z) if m.swing[0] else 0
        elif part in (LEGR, LEGL): w1 = smooth(.945, .835, z); w2 = 0 if loose[i] else .5 * smooth(KNEE + .062, KNEE - .062, z) + .5 * smooth(ANKLE + .040, ANKLE - .010, z)
        elif part in (ARML, ARMR): s = 1 if part == ARML else -1; d = (V(p) - V((s * SHO[0], 0, SHO[1]))).dot(V((s * OUT.x, 0, OUT.z))); w1 = smooth(-.050, .060, d); w2 = smooth(UP - .050, UP + .050, d)
        elif part in (HEAD, SPECS): w1 = smooth(1.425, 1.495, z)
        else: w1 = w2 = 1
        m.U[i] = (round(w1 * 32) / 32, round(w2 * 32) / 32); m.S[i], m.E[i] = part, slot * 8 / 255; m.P[i] = tuple(round(v / .0004) * .0004 for v in p); m.C[i] = tuple(round(v * 64) / 64 for v in m.C[i])
    return m

def OFFICE(m, q):
    """Short-sleeved shirt, tucked in, a pass round the neck, a briefcase that has been to every meeting."""
    i0 = trunk(m, q, [(1.000, .150, .106, .101, 0), (1.030, .163, .118, .109, 0), (1.090, .160, .112, .106, 0), (1.190, .163, .112, .112, 0), (1.285, .169, .114, .117, .004), (1.350, .172, .104, .114, .008), (1.402, .156, .084, .101, .012), (1.436, .110, .066, .083, .014), (1.466, .062, .055, .060, .012)], TOP, 14, folds([(1.0, .006), (1.05, .008), (1.2, .003), (1.4, 0)]), hem=False)
    on = touch(m, i0); seat(m, q, BOT); legs(m, q, TROUSER, BOT); feet(m, q, "shoe"); arms(m, q, 1.0, .20, 1.42)
    if q:
        collar(m, q, TOP); trunk(m, q, [(.996, .154, .105, .102, 0), (1.026, .153, .108, .101, 0)], OWN, hem=False); tag(m, m.n - 56, lambda c: (T(TRUNK, OWN), (.035, .028, .024))); face(m, [on(x, z, .012) for x, z in ((-.018, .998), (.018, .998), (.018, 1.024), (-.018, 1.024))], (0, -1, 0), (.55, .50, .38), sid=T(TRUNK, OWN))
        strip(m, on, [(0, z) for z in (1.03, 1.16, 1.29, 1.405)], .022, T(TRUNK, TOP), W, off=.003); strip(m, on, [(-.075, 1.265), (-.022, 1.265)] if 0 else [(.030, 1.262), (.088, 1.262)], .072, T(TRUNK, TOP), dim(W, .93), off=.003)
        for s in (-1, 1): strip(m, on, [(s*.052, 1.425), (s*.040, 1.32), (s*.010, 1.175)], .010, T(TRUNK, ACC), W, off=.011)
        face(m, [on(x, z, .012) for x, z in ((-.030, 1.090), (.030, 1.090), (.030, 1.175), (-.030, 1.175))], (0, -1, 0), (.70, .70, .68), sid=T(TRUNK, OWN)); face(m, [on(x, z, .014) for x, z in ((-.020, 1.125), (0, 1.125), (0, 1.155), (-.020, 1.155))], (0, -1, 0), (.12, .10, .10), sid=T(TRUNK, OWN)); phone(m)
    c = arm_at(-1, UP + FORE + GRIP); S = T(HANGR, OWN); bev(m, c + V((0, 0, -.185)), (.075, .390, .270), .016 if q else 0, (.060, .034, .020), sid=S)
    if q: pipe(m, [c + V((0, y, z)) for y, z in ((-.060, -.050), (-.052, -.006), (.052, -.006), (.060, -.050))], .009, col=(.045, .026, .016), sides=4, sid=S); [face(m, [c + V((s*.0385, y + a, -.115 + b)) for a, b in ((-.012, -.016), (.012, -.016), (.012, .016), (-.012, .016))], (s, 0, 0), (.42, .34, .16), sid=S) for s in (-1, 1) for y in (-.11, .11)]

def DRESS(m, q):
    """A sleeveless summer dress to the knee, flat shoes, a bag on the shoulder."""
    am = folds([(.5, .024), (.75, .013), (.95, .003), (1.1, .001), (1.4, 0)], 1.35)
    i0 = trunk(m, q, [(.505, .232, .196, .206, .002), (.610, .216, .178, .190, .002), (.740, .196, .150, .166, .003), (.870, .172, .118, .136, .004), (.960, .148, .099, .108, .002), (1.055, .127, .091, .088, 0), (1.140, .134, .094, .094, 0), (1.235, .147, .100, .101, .002), (1.310, .148, .094, .102, .006), (1.372, .146, .078, .094, .010), (1.412, .120, .066, .084, .013), (1.440, .080, .056, .068, .013), (1.468, .050, .048, .050, .012)], SCOOP, 18, am, bust=.030)
    on = touch(m, i0)
    legs(m, q, BARE, SKIN, .93, wob=0, hollow=False); feet(m, q, "pump", .90, (1, 1, 1), (.10, .07, .05), slot=ACC); arms(m, q, .84)
    if q: strip(m, on, [(-.125, 1.062), (-.06, 1.060), (0, 1.058), (.06, 1.060), (.125, 1.062)], .030, T(TRUNK, TOP), dim(W, .55), off=.005); strip(m, on, [(-.10, 1.062), (0, 1.060), (.10, 1.062)], .030, T(TRUNK, TOP), dim(W, .55), 1, .005); phone(m)
    bag(m, q, on, -.110, 1.415, -.205, .965, (.055, .200, .160))

def bag(m, q, on, x0, z0, x, z, s):
    """On the right shoulder, strap and all."""
    bev(m, (x, .015, z), s, .020 if q else 0, W, sid=T(TRUNK, ACC), taper=(.8, .92))
    if not q: return
    for e in (-1, 1): strip(m, on, [(x0 + .004, z0), (x0 - .024, z0 - .11), (x0 - .038, z0 - .22)], .014, T(TRUNK, ACC), dim(W, .8), e, .008); a, b = on(x0 - .038, z0 - .22, .008, e), V((x, .015 + e * s[1] * .42, z + s[2] * .46)); face(m, [a - V((0, 0, .007)), a + V((0, 0, .007)), b + V((0, 0, .007)), b - V((0, 0, .007))], (-1, 0, 0), dim(W, .8), sid=T(TRUNK, ACC)); face(m, [a - V((0, 0, .007)), a + V((0, 0, .007)), b + V((0, 0, .007)), b - V((0, 0, .007))], (1, 0, 0), dim(W, .5), sid=T(TRUNK, ACC))
    face(m, [V((x - s[0] * .52, .015 + y, z + h)) for y, h in ((-.075, .060), (.075, .060), (.060, -.010), (-.060, -.010))], (-1, 0, 0), dim(W, .72), sid=T(TRUNK, ACC))

def UNCLE(m, q):
    """Singlet, shorts, slippers. It is his street."""
    i0 = trunk(m, q, [(.862, .176, .150, .122, 0), (.930, .180, .170, .121, -.002), (1.010, .177, .178, .114, -.004), (1.090, .169, .167, .110, -.003), (1.180, .160, .134, .110, 0), (1.262, .157, .112, .113, .006), (1.325, .156, .096, .112, .010), (1.372, .146, .080, .102, .014), (1.408, .126, .068, .090, .017), (1.440, .080, .058, .072, .018), (1.468, .054, .050, .054, .014)], SINGLET, 18, folds([(.86, .007), (1.0, .003), (1.2, .003), (1.35, 0)]))
    on = touch(m, i0); seat(m, q, BOT, 1.02, 1.05, .98)
    legs(m, q, [(.500, .098, .100, .104, 0), (.620, .098, .100, .106, 0), (.760, .094, .098, .108, .003), (.905, .080, .084, .094, .005)], BOT, 1.0, low=.500, wob=.006, loose=True); legs(m, q, BARE, SKIN, .88, top=.66, wob=0, hollow=False)
    feet(m, q, "slipper", 1.0, W, (.035, .040, .055), slot=ACC); arms(m, q, .93); market_bag(m, -1, (.46, .47, .48), .78, q, 5)
    if q: strip(m, on, [(-.03, .905), (-.012, .860), (-.016, .835)], .008, T(TRUNK, OWN), (.6, .6, .6), off=.006)

def STUDENT(m, q):
    """School summer uniform and all of tomorrow's books."""
    pl = lambda a, z: V((cos(a), sin(a), 0)) * smooth(1.0, .55, z) * (.0085 if round(a / tau * 20 - .5) % 2 else -.0085) if z < 1.0 else V((0, 0, 0))
    trunk(m, q, [(.520, .206, .180, .188, .002), (.640, .193, .164, .172, .002), (.780, .178, .138, .150, .003), (.900, .160, .112, .124, .003), (.985, .137, .098, .100, 0), (1.020, .131, .095, .094, 0)], BOT, 20, pl if q else None)
    i0 = trunk(m, q, [(1.005, .134, .099, .097, 0), (1.045, .146, .108, .103, 0), (1.130, .141, .098, .098, 0), (1.235, .148, .102, .102, .002), (1.315, .152, .096, .104, .006), (1.375, .150, .082, .098, .010), (1.412, .124, .068, .086, .013), (1.440, .084, .058, .070, .013), (1.466, .056, .050, .054, .012)], TOP, 14, folds([(1.0, .005), (1.05, .007), (1.2, .002), (1.4, 0)]), bust=.016, hem=False)
    on = touch(m, i0); legs(m, q, BARE, SKIN, .92, wob=0, hollow=False, low=.215); legs(m, q, [(.062, .033, .039, .044, .006), (.105, .032, .034, .040, .006), (.235, .040, .038, .050, .009)], OWN, .96, top=.235, wob=0, col=(.60, .60, .58), hollow=False); m.sock = OWN, (.60, .60, .58); feet(m, q, "pump", .92, (.030, .028, .030), (.03, .03, .03)); arms(m, q, .82, .165, 1.40, puff=.5)
    if q: collar(m, q, TOP, .050); [strip(m, on, [(x, 1.405), (x * .5, 1.33), (0, 1.30)], .020, T(TRUNK, BOT), W, off=.011) for x in (-.03, .03)]; strip(m, on, [(0, 1.31), (.010, 1.24), (.004, 1.175)], .026, T(TRUNK, BOT), W, off=.011); phone(m)
    pack(m, q, on)

def pack(m, q, on, k=1.0):
    """A schoolbag: two compartments, a pocket, a strap over each shoulder."""
    bev(m, (0, .185*k, 1.205), (.285*k, .150*k, .400*k), .045 if q else 0, W, sid=T(TRUNK, ACC), taper=(.88, .82), skip="" if q else "z")
    if not q: return
    bev(m, (0, .270*k, 1.115), (.215*k, .055, .185*k), .022, dim(W, .82), sid=T(TRUNK, ACC), skip="y"); face(m, [V((x, .264, z)) for x, z in ((-.10, 1.268), (.10, 1.268), (.10, 1.276), (-.10, 1.276))], (0, 1, 0), (.5, .5, .48), sid=T(TRUNK, OWN))
    pipe(m, [(-.035, .150, 1.395), (-.028, .160, 1.432), (.028, .160, 1.432), (.035, .150, 1.395)], .007, col=dim(W, .6), sides=3, sid=T(TRUNK, ACC))
    for s in (-1, 1): strip(m, on, [(s*.092, 1.425), (s*.100, 1.36), (s*.107, 1.27), (s*.110, 1.17), (s*.112, 1.09)], .032, T(TRUNK, ACC), dim(W, .75), off=.013); strip(m, on, [(s*.092, 1.425), (s*.090, 1.385)], .034, T(TRUNK, ACC), dim(W, .75), 1, .013)

def MAC(m, q):
    """A plastic raincoat from the corner shop, hood up, and rubber boots."""
    i0 = trunk(m, q, [(.430, .282, .232, .246, .004), (.560, .266, .216, .230, .004), (.720, .248, .194, .210, .004), (.880, .231, .176, .192, .004), (1.030, .215, .160, .172, .003), (1.170, .202, .146, .158, .004), (1.285, .194, .132, .150, .008), (1.360, .182, .112, .132, .010), (1.412, .150, .088, .108, .012), (1.448, .100, .074, .088, .012), (1.475, .078, .070, .076, .010)], PLAS, 18, folds([(.43, .017), (.8, .011), (1.1, .006), (1.35, .002), (1.45, 0)], 1.1, .7), 2.2)
    on = touch(m, i0); arms(m, q, 1.0, .455, 1.62, PLAS); legs(m, q, BARE, SKIN, .95, wob=0, hollow=False, low=.30, top=.80); feet(m, q, "boot", 1.0, W, (.05, .05, .05), slot=ACC)
    if q:
        strip(m, on, [(.012, z) for z in (.455, .62, .80, 1.0, 1.2, 1.40)], .030, T(TRUNK, PLAS), dim(W, .82), off=.005)
        for z in (.58, .78, .98, 1.18, 1.36): p = on(.012, z, .010); face(m, [p + V((a, 0, b)) for a, b in ((-.009, 0), (0, -.009), (.009, 0), (0, .009))], (0, -1, 0), (.5, .5, .5), sid=T(TRUNK, OWN))
        for s in (-1, 1): strip(m, on, [(s*.085, .955), (s*.165, .930)], .050, T(TRUNK, PLAS), dim(W, .84), off=.006)
    # the hood: arches from shoulder to shoulder, from the brow to the back of the neck
    o = V((0, -.030, CROWN)); arch = [(-.092, .098, .112, .070), (-.050, .118, .134, .040), (.020, .128, .142, .030), (.080, .120, .124, .030), (.122, .092, .080, .028), (.136, .046, .020, .040)]; n = 10; arch = arch if q else arch[::2] + arch[-1:]; n = n if q else 6; G = []
    for y, hw, zt, lift in arch:
        zb = 1.405 + lift - o.z; G.append([o + V((hw * (1 if abs(c) < 1 else 1) * c * (1.0 + .10 * max(0, -s2)), y + .030 - .012 * (1 - abs(c)), (zt if s2 > 0 else -zb) * s2)) for c, s2 in [(cos(g), sin(g)) for g in [rad(-62 + 304 * j / n) for j in range(n + 1)]]])
    grid(m, G, lambda c: c - o - V((0, .02, 0)), W, sid=T(HEAD, PLAS)); inn = [[o + (p - o) * .955 for p in g] for g in G[:3]]; grid(m, inn, lambda c: o - c, dim(W, .30), sid=T(HEAD, PLAS)); grid(m, [G[0], inn[0]], (0, -1, 0), dim(W, 1), sid=T(HEAD, PLAS))

def AUNTIE(m, q):
    """A loose blouse, trousers cut off at the shin, and dinner for six."""
    i0 = trunk(m, q, [(.850, .205, .160, .160, .002), (.930, .204, .162, .162, .002), (1.030, .197, .156, .150, 0), (1.120, .190, .150, .138, 0), (1.210, .184, .146, .130, .002), (1.290, .176, .126, .126, .006), (1.350, .166, .102, .118, .010), (1.398, .146, .082, .104, .014), (1.434, .104, .066, .086, .016), (1.466, .060, .054, .060, .014)], BLOUSE, 16, folds([(.85, .010), (1.0, .005), (1.2, .003), (1.35, 0)], 1, 1.3), bust=.014)
    on = touch(m, i0); seat(m, q, BOT, 1.10, 1.1, .98)
    legs(m, q, [(.290, .074, .074, .080, .004), (.400, .073, .073, .080, .003), (.500, .075, .080, .078, -.003), (.640, .083, .086, .092, 0), (.780, .092, .094, .106, .004), (.905, .082, .084, .096, .006)], BOT, 1.0, low=.290, wob=.004); legs(m, q, BARE, SKIN, .98, top=.40, wob=0, hollow=False)
    feet(m, q, "slipper", .92, (.10, .055, .035), (.055, .035, .025)); arms(m, q, 1.02, .225, 1.55)
    if q: strip(m, on, [(0, z) for z in (.862, 1.0, 1.15, 1.30, 1.37)], .018, T(TRUNK, TOP), dim(W, .85), off=.004); [face(m, [on(0, z, .010) + V((a, 0, b)) for a, b in ((-.007, 0), (0, -.007), (.007, 0), (0, .007))], (0, -1, 0), (.55, .5, .42), sid=T(TRUNK, OWN)) for z in (.93, 1.05, 1.17, 1.29)]
    market_bag(m, -1, (.52, .030, .026), 1.0, q, 11); market_bag(m, 1, (.52, .030, .026), .92, q, 23)

def COOK(m, q):
    """T-shirt, apron, white boots, a towel. Five minutes, he said."""
    i0 = trunk(m, q, [(.870, .184, .132, .134, .002), (.960, .178, .130, .124, .001), (1.060, .172, .126, .116, 0), (1.170, .172, .122, .117, 0), (1.275, .176, .121, .121, .004), (1.345, .177, .108, .118, .008), (1.398, .160, .087, .104, .012), (1.434, .112, .068, .086, .014), (1.462, .064, .056, .062, .012)], TOP, 14, folds([(.87, .008), (1.0, .004), (1.2, .003), (1.35, 0)], 1, 2.1))
    on = touch(m, i0); seat(m, q, BOT, 1.03, 1.05, .98); legs(m, q, TROUSER, BOT, 1.02, low=.28, hollow=False); feet(m, q, "boot", 1.0, (.50, .50, .48), (.30, .30, .29)); arms(m, q, 1.06, .215, 1.42)
    # the apron stands off him: a bib, a wrap, and a hem at the shin
    ap = [(.440, .205, .190), (.600, .206, .188), (.780, .200, .178), (.930, .190, .160), (1.000, .182, .146)]; ap = ap if q else ap[::2]; n = 8 if q else 4; aa = [rad(-168 + 156 * j / n) for j in range(n + 1)]
    A = [[V((hw * cos(g), -abs(fr * sin(g)) ** 1 - .004 + .010 * sin(5*g + z*9) * (z < .9), z)) for g in aa] for z, hw, fr in ap]; grid(m, A, lambda c: (c.x, c.y - .01, 0), W, sid=T(TRUNK, ACC)); grid(m, [[p + V((0, .006, 0)) for p in r] for r in A], lambda c: (-c.x, -c.y, 0), dim(W, .35), sid=T(TRUNK, ACC))
    bib = [[on(x, z, .017) for x in (-w, -w/2, 0, w/2, w)] for z, w in ((1.000, .150), (1.060, .130), (1.120, .118), (1.180, .110), (1.240, .104), (1.330, .092))]; grid(m, bib if q else bib[::5], (0, -1, 0), W, sid=T(TRUNK, ACC))
    if q:
        for s in (-1, 1): strip(m, on, [(s*.088, 1.325), (s*.070, 1.400), (s*.060, 1.430)], .014, T(TRUNK, ACC), dim(W, .9), off=.014)
        strip(m, on, [(-.165, 1.000), (-.08, .995), (0, .992), (.08, .995), (.165, 1.000)], .018, T(TRUNK, ACC), dim(W, .9), 1, .008); [face(m, [on(0, .992, .014, 1) + V((s*a, 0, b)) for a, b in ((0, 0), (.055, .025), (.075, -.004), (.050, -.030))], (0, 1, 0), dim(W, .9), sid=T(TRUNK, ACC)) for s in (-1, 1)]
        for e in (-1, 1): strip(m, on, [(-.108, 1.432 if e < 0 else 1.44), (-.118, 1.34), (-.122, 1.22 if e < 0 else 1.28)], .066, T(TRUNK, OWN), (.42, .50, .52), e, .021)
        c = arm_at(-1, UP + FORE + GRIP); t = spin("y", rad(22)); at = lambda *p: c + t(V(p)); face(m, [at(.028, -.050, -.012), at(.028, -.050, -.004), at(.040, -.112, -.004), at(.040, -.112, -.012)], (1, 0, 0), (.62, .60, .56), sid=T(HOLD, OWN)); face(m, [at(.0275, -.050, -.012), at(.0275, -.050, -.004), at(.0395, -.112, -.004), at(.0395, -.112, -.012)], (-1, 0, 0), (.62, .60, .56), sid=T(HOLD, OWN)); ball(m, at(.041, -.116, -.008), .0062, (1.0, .24, .04), 5, 3, sid=T(HOLD, LIGHT))

def TEE(m, q):
    """T-shirt a size up, long shorts, trainers, a bag across."""
    i0 = trunk(m, q, [(.845, .186, .136, .142, .002), (.930, .184, .134, .136, .001), (1.040, .177, .127, .122, 0), (1.160, .174, .121, .117, 0), (1.275, .176, .119, .121, .004), (1.345, .176, .107, .118, .008), (1.398, .160, .087, .104, .012), (1.434, .112, .068, .086, .014), (1.462, .064, .056, .062, .012)], TOP, 14, folds([(.845, .011), (1.0, .006), (1.2, .004), (1.35, 0)], 1, 4.0))
    on = touch(m, i0); seat(m, q, BOT, 1.02, 1.05, .98); legs(m, q, [(.470, .088, .090, .096, 0), (.590, .088, .090, .097, 0), (.740, .089, .092, .102, .003), (.905, .080, .084, .094, .005)], BOT, 1.0, low=.470, wob=.006, loose=True); legs(m, q, BARE, SKIN, 1.0, top=.64, low=.13, wob=0, hollow=False)
    legs(m, q, [(.062, .033, .039, .044, .006), (.105, .032, .034, .040, .006), (.150, .035, .036, .044, .007)], OWN, 1.06, top=.150, wob=0, col=(.58, .58, .56), hollow=False); feet(m, q, "trainer", 1.02, W, (.56, .56, .54), slot=ACC); arms(m, q, .97, .232, 1.55)
    if q:
        for e in (-1, 1): strip(m, on, [(.085, 1.432), (.055, 1.33), (.000, 1.20), (-.070, 1.06), (-.140, .945)] if e < 0 else [(.085, 1.442), (.050, 1.33), (-.010, 1.20), (-.080, 1.06), (-.145, .945)], .032, T(TRUNK, OWN), (.050, .050, .055), e, .012)
        phone(m)
    bev(m, (-.215, .010, .885), (.085, .270, .210), .024 if q else 0, (.060, .062, .070), sid=T(TRUNK, OWN), taper=(.8, .94))
    if q: face(m, [V((-.2585, .010 + y, .885 + z)) for y, z in ((-.118, .010), (.118, .010), (.110, .088), (-.110, .088))], (-1, 0, .1), (.085, .088, .098), sid=T(TRUNK, OWN))


# ------------------------------------------------------------------ heads

def head(name, q, style, jaw=1.0, cheek=1.0, nose=1.0, brow=.30, old=0.0, lip=(.36, .165, .135), eye=1.0, lash=0.0, specs=False):
    """Skull, jaw, features, then hair as its own thickness over it. The face looks toward -Y. Nobody in particular."""
    m = Mesh(("" if q else "f-") + name, False); m.loose, m.swing = [], (0, 0); o = np.array((0, -.030, CROWN)); F = Flesh(.020); S, H = T(HEAD, SKIN), T(HEAD, HAIR)
    F.egg((0, .014, .020), (.0725, .0900, .0770)).egg((0, -.026, -.022), (.0550 * cheek, .0550, .0660), .03).egg((0, -.024, -.066), (.0430 * jaw, .0480, .0300), .03)
    F.egg((0, -.0695, -.0890), (.0165 * jaw, .0135, .0125), .022).limb([(-.026, -.0755, .0195, .0095), (.026, -.0755, .0195, .0095)], .018)
    F.limb([(0, -.0830, .0060, .0048), (0, -.0940 - .006 * nose, -.0250, .0080 * nose)], .011).egg((0, -.0800, -.0560), (.0190, .0095, .0105), .013)
    for s in (-1, 1): F.egg((s*.0400 * cheek, -.0560, -.0190 - .006 * old), (.0175, .0165, .0150), .022).egg((s*.0090 * nose, -.0900, -.0290), (.0065 * nose, .0075, .0058), .006)
    F.limb([(0, .016, -.060, .0490 * (.86 if jaw < .95 else 1)), (0, .022, -.190, .0520 * (.86 if jaw < .95 else 1))], .030)
    H0 = table((0, 35), (18, 32), (38, 26), (54, 12), (66, -12), (74, -9), (82, 5), (100, 7), (112, -16), (126, -36), (150, -45), (180, -47)); HL = {"crop": H0, "cap": table((0, 22), (54, 12), (66, -10), (74, -8), (82, 5), (100, 7), (112, -16), (126, -34), (180, -44)),
          "bald": table((0, 60), (54, 40), (66, 0), (74, -6), (82, 5), (100, 7), (112, -16), (126, -34), (150, -42), (180, -44)), "bob": table((0, 17), (30, 15), (46, 6), (180, -40)), "pony": table((0, 37), (18, 33), (38, 25), (54, 8), (66, -14), (74, -8), (82, 6), (100, 9), (112, -10), (126, -26), (180, -38)),
          "perm": table((0, 33), (18, 30), (38, 22), (54, 4), (66, -16), (82, -14), (100, -16), (126, -36), (180, -46))}[style]
    line = lambda t: HL(abs(t)) + ({"crop": 7 * sin(rad(t * 3.2)), "pony": 10 * sin(rad(t * 2.6 + 25)) - 3}.get(style, 0) * smooth(62, 40, abs(t))) + 2.2 * sin(t * 1.9)
    under = (lambda t: 90) if style == "bald" else (lambda t: 9 + max(line((t + d + 180) % 360 - 180) for d in range(-40, 41, 8)))
    aim = lambda t, e: (cos(rad(e)) * sin(rad(t)), -cos(rad(e)) * cos(rad(t)), sin(rad(e)))
    th = [0, 7, 15, 25, 38, 56, 84, 122, 180] if q else [0, 22, 56, 110, 180]; th = [-t for t in th[1:-1]][::-1] + th; n = len(th); C, D = [], []
    els = ((86, 62, 40) if style == "bald" else (60,)) + ((21, 13, 3, -7, -16, -23, -32, -47, -63) if q else (16, -4, -20, -44))
    for r, e in enumerate(els): C.append([(0, -.006, 0)] * n); D.append([aim(t, min(e, under(t) - 2.5 * r)) for t in th])
    C.append([(0, .022, -.182)] * n); D.append([aim(t, 0) for t in th])
    def tone(p):
        x, y, z = p - o; g = lambda X, Y, a, b: math.exp(-(((abs(x) - X) / a) ** 2 + ((z - Y) / b) ** 2)) if y < -.03 else 0; far = 1.0 if q else 1.5
        k = 1 - .46 * far * g(.029, .004, .017, .010) - .30 * g(.017, -.012, .007, .014) - .46 * g(.0, -.038, .017, .006) - .28 * g(0, -.071, .017, .006) - (.20 + .25 * old) * g(.045, -.050, .012, .020) + .12 * g(0, -.012, .006, .02) - .22 * old * (g(.026, -.040, .008, .020) + g(.030, -.014, .014, .006)) - .10 * old * g(0, .045, .04, .004)
        if not q: k -= .35 * g(.029, .021, .016, .005)
        c = mix(dim(W, k), (.72, .50, .55), .55 * g(.0, -.056, .019, .0075)); c = mix(c, (1.03, .84, .82), .35 * g(.040, -.022, .016, .014)); return mix(c, dim(c, .70), .6 * g(0, -.100, .05, .012))
    G = Flesh(); G.e, G.c = [(c + o, r, k) for c, r, k in F.e], [(a + o, b + o, x, y, k) for a, b, x, y, k in F.c]
    i0 = m.n; G.cast(m, np.array(C) + o, np.array(D), .150, tone, sid=S)
    def reach(t, e): d = np.array(aim(t, e)); r = np.linspace(.03, .16, 131); return float(r[np.argmax(F(np.array((0, -.006, 0)) + d * r[:, None]) > 0)])
    if q:
        on0 = touch(m, i0); on = lambda x, z, k: on0(o[0] + x, o[2] + z, k)
        for s in (-1, 1):                                                    # eyes: a little white, a lot of dark, a lid; and brows
            Z = lambda z: z * eye - .0002; white, dark = (.95, 1.25, 1.35), (.055, .055, .065); f = lambda pts, col, k: face(m, [on(s*x, Z(z), k) for x, z in pts], (0, -1, 0), col, sid=S)
            f(((.0160, -.0012), (.0240, -.0040), (.0350, -.0034), (.0445, .0012)), white, .0012); f(((.0160, -.0012), (.0445, .0012), (.0350, .0044), (.0240, .0040)), white, .0012); f(((.0236, -.0042), (.0352, -.0038), (.0356, .0046), (.0234, .0044)), dark, .0017)
            f(((.0140, -.0006), (.0236, .0036), (.0238, .0066 + lash), (.0150, .0014)), dim(dark, 1.3), .0022); f(((.0236, .0036), (.0356, .0040), (.0360, .0070 + lash), (.0238, .0066 + lash)), dim(dark, 1.3), .0022); f(((.0356, .0040), (.0462 + lash, .0010 + lash), (.0470 + lash, .0024 + lash), (.0360, .0070 + lash)), dim(dark, 1.3), .0022)
            b = [on(s*x, z, k) for x, z, k in ((.0130, .0212, .0016), (.0290, .0245, .0022), (.0470, .0200, .0030), (.0295, .0245 - .0042 * (1.3 - lash * 200), .0022), (.0135, .0165, .0016))]; face(m, [b[0], b[1], b[3], b[4]], (0, -1, 0), dim(W, brow), sid=S); face(m, [b[1], b[2], b[3]], (0, -1, 0), dim(W, brow * 1.15), sid=S)
            l = [on(s*x, z, .0016) for x, z in ((0, -.0542), (.0110, -.0536), (.0222, -.0538), (.0110, -.0564), (0, -.0568))]; face(m, [l[0], l[1], l[3], l[4]], (0, -1, 0), (.17, .10, .12), sid=S); face(m, l[1:4], (0, -1, 0), (.25, .15, .17), sid=S)
    if style not in ("bob", "perm"):
        for s in (-1, 1):
            c = V((s*.0705, .0130, -.0060 - .003 * old)) + V(o); E = [c + V((s * a, y, z * (1 + .15 * old))) for a, y, z in ((.004, -.010, .020), (.012, .006, .031), (.018, .018, .018), (.015, .015, -.004), (.008, .002, -.027), (.003, -.008, -.018))]
            if not q: face(m, [E[0], E[2], E[3], E[5]], (s, -.4, 0), W, sid=S); face(m, [E[0], E[2], E[3], E[5]], (-s, .4, 0), W, sid=S); continue
            root = [c + V((-s*.006, (p - c).y * .55, (p - c).z * .75)) for p in E]; sweep(m, [root, E], W, sid=S); b = c + V((s*.004, .002, .002)); [face(m, [E[k], E[k+1], E[(k+2) % 6], b], (s, -.5, 0), dim(W, .55), sid=S) for k in (0, 2, 4)]
    # ---- hair
    K = 18 if q else 10; th = [k * 360 / K - 180 for k in range(K)]; P0 = lambda t, e, w: V(tuple(o + (0, -.006, 0) + np.array(aim(t, e)) * (reach(t, e) + w))); lk = lambda t, f: .5 + .5 * sin(t * .31 + 5 * f + 1.2 * sin(t * .11)); i1 = m.n
    fs = (0, .17, .34, .52, .70, .87, 1, 1.02) if q else (0, .30, .65, 1, 1.02); R = []
    if style in ("crop", "cap", "pony"):
        thick = {"crop": table((0, .017), (.45, .019), (.75, .017), (1, .0105)), "cap": table((0, .010), (1, .008)), "pony": table((0, .013), (.6, .012), (1, .007))}[style]
        for f in fs:
            r = []; g = min(f, 1); k = 1 if f <= 1 else -1.0
            for t in th: e = 90 + (line(t) - 90) * (g if f <= 1 else .985); w = thick(g) * (.84 + .32 * lk(t, g) if f else 1) * k * (1 + .22 * max(0, -cos(rad(t))) * sin(math.pi * g)) * (.62 if 78 < abs(t) < 104 and g > .8 else 1); r.append(P0(t, e, w) + V((0, .030 * (1 - g) ** 2, 0)))
            R.append(r)
    elif style == "bald":                                                     # what is left, round the back
        for f in fs:
            r = []; g = min(f, 1)
            for t in th: up = 14 + 22 * smooth(70, 150, abs(t)); e = up + (line(t) - up) * g; on_ = smooth(58, 78, abs(t)); w = (.0085 * math.sin(math.pi * min(1, .12 + g * .8)) if f <= 1 else -.006) * on_ - .006 * (1 - on_); r.append(P0(t, e, w))
            R.append(r)
    elif style == "bob":                                                      # over the skull, then straight down
        for f in fs:
            r = []; g = min(f, 1)
            for t in th:
                a = abs(t)
                if a < 44: e = 90 + (line(t) - 90) * (g if f <= 1 else .985); p = P0(t, e, (.017 if f <= 1 else -.010) * (1 + .15 * lk(t, g))) + V((0, .024 * (1 - g) ** 2, 0))
                else:
                    end = -.112 - .014 * smooth(60, 180, a); m0 = .56; e = 90 - 88 * min(1, g / m0); p = P0(t, e, .021 * (1 + .12 * lk(t, g))) + V((0, .024 * max(0, 1 - g) ** 2, 0))
                    if g > m0: u = (g - m0) / (1 - m0); d = V((sin(rad(t)), -cos(rad(t)), 0)); p = p + V((0, 0, (end - (p.z - o[2])) * u)) + d * (.010 * sin(math.pi * u) - .012 * u * u); p = p - d * (.020 if f > 1 else 0)
                r.append(p)
            R.append(r)
    else:                                                                     # set on Sunday, holds till Thursday
        for f in fs:
            r = []; g = min(f, 1)
            for t in th: b = 1 if (th.index(t) + fs.index(f)) % 2 else -1; e = 90 + (line(t) + 3.5 * b * (g > .8) - 90) * (g if f <= 1 else .985); w = (.026 + .0062 * b * smooth(0, .3, g) + .012 * math.sin(math.pi * g)) if f <= 1 else -.012; r.append(P0(t, e, w) + V((0, .016 * (1 - g) ** 2, 0)))
            R.append(r)
    sweep(m, R[:-1], W, sid=H); [face(m, [R[-2][j], R[-2][(j+1) % K], R[-1][(j+1) % K], R[-1][j]], (0, 0, -1) if style != "bob" else (0, -.3, -1), dim(W, .6), sid=H) for j in range(K)]
    for i in range(i1, m.n): p = m.P[i]; m.C[i] = dim(m.C[i], .62 + .55 * lk(math.degrees(math.atan2(p[0] - o[0], -(p[1] - o[1]))), 6 * (p[2] - o[2])))
    if style == "pony":
        hose(m, [V(o) + V(p) for p in ((0, .092, .034), (0, .122, .036), (.004, .146, .000), (.008, .146, -.070), (.006, .128, -.140), (.004, .120, -.185))][::1 if q else 2], [.012, .021, .027, .026, .018, .005][::1 if q else 2], 7 if q else 4, H, dim(W, .85), ends="b", flat=1.15)
        if q: lathe(m, V(o) + V((0, .100, .035)), (0, 1, .1), [(0, .0165), (.008, .021), (.016, .0165)], 7, W, sid=T(HEAD, ACC))
    if style == "cap":
        k = 16 if q else 8; tc = [360 * j / k - 180 for j in range(k)]; rim = lambda t: 15 - 7 * smooth(60, 180, abs(t)); D2 = [[P0(t, 90 + (rim(t) - 90) * f, (.021 if f < .99 else .016) + .006 * sin(math.pi * f)) + V((0, .010 * (1 - f), 0)) for t in tc] for f in ((0, .30, .58, .82, 1) if q else (0, .5, 1))]
        sweep(m, D2, W, sid=T(HEAD, ACC)); lid(m, D2[-1], (0, 0, -1), dim(W, .25), sid=T(HEAD, ACC)); a = [-52 + 104 * j / 6 for j in range(7)] if q else [-50, 0, 50]
        b0 = [P0(t, rim(t) + 1, .015) for t in a]; b1 = [p + V((sin(rad(t)) * .018, -.074 * cos(rad(t * .9)), -.016 + .010 * (abs(t) / 52) ** 2 * -1)) for p, t in zip(b0, a)]; grid(m, [b0, b1], (0, 0, 1), W, sid=T(HEAD, ACC)); grid(m, [[p - V((0, 0, .004)) for p in b0], [p - V((0, 0, .004)) for p in b1]], (0, 0, -1), dim(W, .3), sid=T(HEAD, ACC))
    if specs and q:
        G9 = T(SPECS, OWN); c = (.035, .030, .030); y = -.101
        for s in (-1, 1):
            a = [V(o) + V((s*x, y + .010 * (x > .04) + .004, z)) for x, z in ((.010, -.014), (.048, -.013), (.050, .013), (.009, .013))]; b = [p + (p - (a[0]+a[1]+a[2]+a[3]) / 4) * .16 for p in a]
            for j in range(4): face(m, [a[j], a[(j+1) % 4], b[(j+1) % 4], b[j]], (0, -1, 0), c, sid=G9)
            face(m, [b[2], b[2] - V((0, 0, .005)), V(o) + V((s*.076, .010, .008)), V(o) + V((s*.076, .010, .013))], (s, 0, 0), c, sid=G9)
        face(m, [V(o) + V(p) for p in ((-.010, y, .002), (.010, y, .002), (.010, y, .006), (-.010, y, .006))], (0, -1, 0), c, sid=G9)
    return finish(m, .42)

def trolley():
    """Two wheels, a frame, a tartan bag: it is pulled by whoever has done the shopping. The handle is at 0, the axle at (0, .30, -.70)."""
    m = Mesh("cart", False); g, w = (.42, .43, .45), random.Random(3); c = V((0, .30, -.70)); d = c.normalized(); up = -d; back = V((0, up.z, -up.y)) * -1
    P = lambda x, a, b: c + V((x, 0, 0)) + up * a + V((0, up.z, -up.y)) * b                    # a along the frame, b off it
    for x in (-.135, .135): m.tube([P(x, -.02, 0), P(x, .56, 0), P(x * .75, .72, .0), P(0.02 * (1 if x > 0 else -1), .765, .0)], .010, col=g, sides=4)
    for s in (-1, 1): m.cyl(P(s * .165 - .016, 0, 0), P(s * .165 + .016, 0, 0), .078, sides=10, col=(.035, .035, .038), cap=True); m.cyl(P(s * .165 + s*.0165 - .001, 0, 0), P(s * .165 + s * .018, 0, 0), .034, sides=6, col=g, cap=True)
    m.box(P(0, .02, -.085), (.27, .16, .014), col=g)
    R = [[P(x * k, a, b * k - .015) for x, b in ((-.150, 0), (.150, 0), (.150, -.185), (-.150, -.185))] for a, k in ((.035, .92), (.20, 1.02), (.38, 1.0), (.50, .96), (.545, .80))]
    A, B = (.060, .075, .165), (.33, .055, .050); sweep(m, R, lambda i, j: (A, B, A, mix(A, B, .3))[(i + j) % 4], ends="ab"); q = [P(x, a, b) for x, a, b in ((-.152, .40, -.204), (.152, .40, -.204), (.152, .425, -.206), (-.152, .425, -.206))]; face(m, q, (0, 1, .3), (.5, .46, .36))
    return settle(m, crease=30, reach=.3, floor=.35, rays=24)

BODIES = [("b-office", OFFICE, (.0, .8)), ("b-dress", DRESS, (.86, .66)), ("b-uncle", UNCLE, (.45, .80)), ("b-student", STUDENT, (.86, .66)), ("b-mac", MAC, (.70, .60)), ("b-auntie", AUNTIE, (.45, .80)), ("b-cook", COOK, (.80, .66)), ("b-tee", TEE, (.45, .80))]
HEADS = [("h-crop", dict(style="crop", specs=True)), ("h-bald", dict(style="bald", jaw=.98, cheek=.97, nose=1.12, brow=.55, old=1.0, specs=True)), ("h-bob", dict(style="bob", jaw=.86, nose=.86, brow=.36, eye=1.18, lash=.0012, lip=(.42, .12, .11), specs=True)),
         ("h-pony", dict(style="pony", jaw=.86, nose=.84, brow=.34, eye=1.20, lash=.0010)), ("h-perm", dict(style="perm", jaw=.95, cheek=1.10, nose=.98, brow=.45, old=.45)), ("h-cap", dict(style="cap", jaw=1.0))]

def PEOPLE():
    out = [f for name, make, swing in BODIES for f in (body(name, 1, make, swing), body(name, 0, make, swing))] + [f for name, spec in HEADS for f in (head(name, 1, **spec), head(name, 0, **spec))]; return [*out, trolley()]
