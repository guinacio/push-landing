"""Shifters' counter: the gold cat, the things that pass for it, and everything a money changer keeps by the till.

    from cats import SHIFTERS        # -> [lucky, carton, saltfish, till]

js/stops/shifters.js draws these with its own shader, which reads the S number of a face as what it is made of:
  0 paint and paper   1 gold plastic   2, 3 the same on the arm that waves   4 steel   5 paper under glass   6 glass
All of them stand on z = 0, front toward -Y.
"""
import math, random
import numpy as np
from mathutils import Vector
from kit import Mesh
import extras as X
from extras import V, UV, BLK, dim, mix, face, grid, lathe, bev, ball, pipe, spin, curve, settle, strokes, Flesh

GOLD, RED, INK = (1.0, .565, .115), (.62, .018, .016), (.012, .009, .008)
H = .60                                       # how tall it stands; everything below is in cats, not metres
PIVOT = (.205, -.02, .425)                    # the shoulder that waves, for the page: x, y, z in cats

def nets(F, lo, hi, cell):
    """Skin of a distance field, as quads: one point in every cell the surface passes through, joined to its neighbours."""
    ax = [np.arange(a, b + cell, cell) for a, b in zip(lo, hi)]; n = [len(a) for a in ax]; P = np.stack(np.meshgrid(*ax, indexing="ij"), -1); D = F(P); S = D < 0
    acc = np.zeros([k - 1 for k in n] + [3]); cnt = np.zeros([k - 1 for k in n])
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; i0 = [slice(None)] * 3; i1 = list(i0); i0[a] = slice(0, -1); i1[a] = slice(1, None); d0, d1 = D[tuple(i0)], D[tuple(i1)]; x = S[tuple(i0)] != S[tuple(i1)]
        t = np.where(x, d0 / np.where(x, d0 - d1, 1), 0)[..., None]; q = P[tuple(i0)] * (1 - t) + P[tuple(i1)] * t
        for u in (0, 1):
            for v in (0, 1):
                s = [slice(None)] * 3; s[b] = slice(u, n[b] - 1 + u); s[c] = slice(v, n[c] - 1 + v); m = x[tuple(s)]; acc += np.where(m[..., None], q[tuple(s)], 0); cnt += m
    on = cnt > 0; idx = -np.ones(cnt.shape, int); idx[on] = np.arange(on.sum()); W = acc[on] / cnt[on][:, None]
    for _ in range(4): W = W - F.normal(W) * F(W)[:, None]
    Q = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; i0 = [slice(1, -1)] * 3; i0[a] = slice(0, -1); i1 = list(i0); i1[a] = slice(1, None); s0, s1 = S[tuple(i0)], S[tuple(i1)]
        for i, j, k in np.argwhere(s0 != s1):
            g = [i + (a != 0), j + (a != 1), k + (a != 2)]; r = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): h = list(g); h[b] -= u; h[c] -= v; r.append(idx[tuple(h)])
            Q.append(r if s0[i, j, k] else r[::-1])
    return W, F.normal(W), Q

class Cut:
    """A soft body with hollows pressed into it."""
    def __init__(s, F, holes, k=.012): s.F, s.H, s.k = F, holes, k
    def __call__(s, P):
        d = s.F(P)
        for c, r in s.H: q = (P - np.array(c)) / np.array(r); a = np.linalg.norm(q, axis=-1); b = np.linalg.norm(q / np.array(r), axis=-1); e = -a * (a - 1) / np.maximum(b, 1e-9); h = np.maximum(s.k - np.abs(d - e), 0) / s.k; d = np.maximum(d, e) + h*h*s.k/4
        return d
    normal = Flesh.normal

def skin(m, F, lo, hi, cell, col, sid):
    W, N, Q = nets(F, lo, hi, cell)
    for q in Q: m.quad(*[tuple(W[i]) for i in q], col=col, sid=sid, uv=UV, normals=[tuple(N[i]) for i in q])

def onto(F, d=(0, 1, 0), start=1.0):
    """Paint: takes a point on a flat drawing of the front, gives the point on the body behind it."""
    d = np.array(d, float); d /= np.linalg.norm(d)
    def at(p, lift=.004):
        q = np.array(p, float) - d * start
        for _ in range(90): q = q + d * F(q[None])[0] * .8
        return V(q + F.normal(q[None])[0] * lift)
    return at

def ribbon(m, at, S, col, sid=0, out=(0, -1, 0)):
    """A brush stroke, thick and thin: [(x, z, width)...] laid on a body."""
    n = len(S); L, C, R = [], [], []
    for i, (x, z, w) in enumerate(S):
        a, b = S[max(0, i-1)], S[min(n-1, i+1)]; t = V((b[0]-a[0], b[1]-a[1])).normalized(); L.append(at((x - t.y*w/2, 0, z + t.x*w/2))); C.append(at((x, 0, z))); R.append(at((x + t.y*w/2, 0, z - t.x*w/2)))
    grid(m, [L, C, R], out, col, sid=sid)

def blot(m, at, c, r, col, sid=0, rings=3, seg=14, lift=.004, turn=0.0):
    """A round spot of paint."""
    G = [[at((c[0] + math.cos(math.tau*j/seg + turn)*r[0]*i/rings, 0, c[1] + math.sin(math.tau*j/seg + turn)*r[1]*i/rings), lift) for j in range(seg + 1)] for i in range(rings + 1)]
    grid(m, G, (0, -1, 0), col, sid=sid)

def lucky_mesh(GL):
    """Lucky cat. Ours is slightly too pleased with itself."""
    m = Mesh("lucky", False); F = Flesh(.05)
    F.egg((0, .015, .235), (.222, .192, .245)).egg((0, .01, .40), (.165, .145, .13))                                                       # pear of a body
    for s in (-1, 1): F.egg((s*.150, -.055, .125), (.105, .150, .122), .035)                                                                   # haunches
    F.egg((0, .005, .665), (.262, .212, .198), .012).egg((0, -.02, .615), (.275, .200, .140), .06)                                          # skull, and the cheeks under it
    for s in (-1, 1):
        F.egg((s*.046, -.205, .600), (.056, .036, .040), .03); F.limb([(s*.158, .010, .775, .092), (s*.196, .006, .885, .050), (s*.210, .004, .925, .026)], .035)
        F.egg((s*.118, -.195, .052), (.072, .092, .052), .018)
        for t in (-1, 0, 1): F.egg((s*.118 + t*.040, -.272, .046), (.027, .030, .038), .010)                                                  # toes
    F.limb([(-.190, -.03, .425, .072), (-.232, -.120, .345, .062), (-.150, -.215, .322, .054)], .02).egg((-.108, -.232, .322), (.062, .046, .052), .02)      # the arm that keeps hold of the coin
    F.limb([(.02, .190, .10, .05), (.10, .215, .10, .048), (.17, .185, .12, .040)], .03)                                                    # tail
    C = Cut(F, [((s*.203, -.066, .868), (.050, .060, .086)) for s in (-1, 1)]); i0 = m.n
    skin(m, C, (-.36, -.36, -.02), (.36, .30, 1.0), .031, GOLD, 1); at = onto(C)
    for i in range(i0, m.n): p = m.P[i]; m.P[i] = (p[0], p[1], max(p[2], .002))

    # face: eyes shut with satisfaction, and everything a brush would do in one go
    for s in (-1, 1):
        e = [(s*.118 + s*math.cos(a)*.055, .652 + math.sin(a)*.050, .008 + .024*math.sin(a) ** .7) for a in np.linspace(.12, math.pi - .12, 19)]; ribbon(m, at, e, INK)
        ribbon(m, at, [(s*(.118 + q*.040), .752 + .012*(1 - q*q), .012 + .008*(1 - abs(q))) for q in (-1, -.5, 0, .5, 1)], INK)                     # brows
        ribbon(m, at, [(0, .578, .008), (s*.008, .568, .009), (s*.020, .561, .010), (s*.034, .558, .011), (s*.048, .561, .011), (s*.060, .570, .010), (s*.070, .583, .007), (s*.076, .598, .003)], INK)
        for k, (z0, z1) in enumerate(((.632, .655), (.604, .606), (.577, .557))): ribbon(m, at, [(s*(.165 + .098*t), z0 + (z1 - z0)*t - .006*math.sin(math.pi*t), .009*(1 - t*.75)) for t in (0, .33, .67, 1)], INK)
        blot(m, at, (s*.196, .592), (.030, .021), (.85, .16, .07), 0, 2, 10, .003)
        a = onto(C); G = [[a((s*(.203 + .036*u*(1 - .72*v)) + s*.004*v, 0, .812 + .104*v), .003) for u in (-1, -.33, .33, 1)] for v in (0, .3, .6, .85, 1)]; grid(m, G, (0, -1, 0), RED)      # the ears, inside
        for t in (-.5, .5): ribbon(m, at, [(s*.118 + t*.040, .030, .004), (s*.118 + t*.041, .055, .007), (s*.118 + t*.040, .078, .003)], INK)
    ribbon(m, at, [(0, .592, .010), (0, .578, .007)], INK); G = [[at((u*.024*(1 - .75*v), 0, .612 - .024*v), .007) for u in (-1, 0, 1)] for v in (0, .5, 1)]; grid(m, G, (0, -1, 0), RED)

    # collar, bell
    n = 26; ring = []
    for k in range(n):
        a = math.tau * k / n; d = np.array((math.cos(a), math.sin(a), 0)); q = np.array((0, .005, .474)) + d * .5
        for _ in range(60): q = q - d * C(q[None])[0] * .7
        ring.append(V(q + d * .004))
    pipe(m, ring, .0225, col=RED, sides=6, closed=True); o = V((0, ring[int(n*.75)].y - .030, .452)); i0 = m.n
    lathe(m, o, (0, 0, 1), [(-.041, .0), (-.037, .019), (-.022, .036), (-.004, .042), (-.003, .047), (.006, .047), (.007, .042), (.024, .034), (.037, .018), (.041, .0)], 14, col=(1, .74, .28), sid=1)
    face(m, [o + V((-.006, -.0445, -.030)), o + V((.006, -.0445, -.030)), o + V((.006, -.0465, -.008)), o + V((-.006, -.0465, -.008))], (0, -1, 0), INK)

    # the coin: tall, oval, change for anything
    c, t = V((.022, -.270, .238)), spin("x", -.16); w, h = .106, .164; E = lambda k, y, n=30: [c + t(V((math.cos(math.tau*j/n)*w*k, y, math.sin(math.tau*j/n)*h*k + (1 - k)*0))) for j in range(n)]
    f0, r0 = t(V((0, -1, 0))), dict(sid=1); O = lambda p: (V(p) - c).normalized(); pale = (1, .76, .30)
    R = [E(.90, .016), E(1, .010), E(1, -.012), E(.965, -.020), E(.90, -.020), E(.86, -.011)]; k = len(R[0])
    for i, (a, b) in enumerate(zip(R, R[1:])): grid(m, [a + a[:1], b + b[:1]], (lambda p, i=i: O(p) if i in (1, 2) else f0 if i > 2 else -f0) if i != 4 else (lambda p: f0 - O(p)), pale, **r0)
    X.lid(m, R[-1], f0, dim(pale, .62), sid=1); X.lid(m, R[0], -f0, pale, sid=1)
    G = GL["wen"].get("變") or GL["hei"]["變"]; z = .172; ox, oy = -G["a"]*z/2, -.37*z; q = Mesh("t", False); q.fill(G["c"], lambda x, y: c + t(V((ox + x*z, -.017, oy + y*z*1.18))), col=(.50, .030, .012), sid=0)
    for i in range(0, q.n, 4): m.quad(*q.P[i:i+4], col=(.50, .030, .012), sid=0, uv=UV)

    # the arm that takes your money, as its own body so that it can swing
    A = Flesh(.03); p = PIVOT; A.egg((p[0] - .01, p[1], p[2]), (.074, .074, .080)); A.limb([(p[0], p[1], p[2], .070), (.292, -.035, .515, .064), (.318, -.050, .640, .060), (.308, -.066, .735, .060)], .02).egg((.304, -.092, .785), (.068, .074, .062), .03)
    for t_ in (-1, 0, 1): A.egg((.304 + t_*.037, -.152, .768), (.025, .032, .034), .010)
    skin(m, A, (.10, -.24, .31), (.42, .10, .90), .029, GOLD, 3); at = onto(A)
    for t_ in (-.5, .5): ribbon(m, at, [(.304 + t_*.037, .750, .004), (.304 + t_*.038, .775, .007), (.304 + t_*.037, .796, .003)], INK, 2)
    m.P = [tuple(v * H for v in p) for p in m.P]
    return settle(m, reach=.12, floor=.30)

def carton_mesh():
    """A cardboard box, flaps up, that has been a cat for some years."""
    m = Mesh("carton", False); K, T = (.36, .225, .115), (.52, .37, .20); w, d, h = .40, .32, .30; t = .006
    m.box((0, 0, h/2), (w, d, h), col=K, faces="xXyYz"); grid(m, [[(x, y, .02) for x in (-w/2 + t, w/2 - t)] for y in (-d/2 + t, d/2 - t)], (0, 0, 1), dim(K, .35))
    for s in (-1, 1):
        grid(m, [[(x, s*(d/2 - t), z) for x in (-w/2 + t, w/2 - t)] for z in (.02, h)], (0, -s, 0), dim(K, .7)); grid(m, [[(s*(w/2 - t), y, z) for y in (-d/2 + t, d/2 - t)] for z in (.02, h)], (-s, 0, 0), dim(K, .7))
        for o in (-1, 1):
            grid(m, [[(x*w/2*(1 - .03*v), s*(d/2 + v*.105) - (t if o < 0 else 0)*s, h + v*(.075 if s < 0 else .115)) for x in (-1, 1)] for v in (0, .5, 1)], (0, s*o*.6, o*.8 if s < 0 else o*.5), dim(K, 1.08 if o < 0 else .85))
            grid(m, [[(s*(w/2 + v*.05) - (t if o < 0 else 0)*s, y*d/2*(1 - .03*v), h + v*.135) for y in (-1, 1)] for v in (0, .5, 1)], (s*o, 0, .2*o), dim(K, 1.05 if o < 0 else .85))
    face(m, [(-.03, -d/2 - .001, 0), (.03, -d/2 - .001, 0), (.03, -d/2 - .001, .10), (-.03, -d/2 - .001, .092)], (0, -1, 0), T)
    face(m, [(.055, -d/2 - .001, .150), (.165, -d/2 - .001, .154), (.164, -d/2 - .001, .235), (.054, -d/2 - .001, .231)], (0, -1, 0), (.62, .60, .54))
    for k in range(4): x1 = .148 - .02*(k % 2) - .03*(k == 3); face(m, [(.068, -d/2 - .002, .216 - k*.016), (x1, -d/2 - .002, .218 - k*.016), (x1, -d/2 - .002, .224 - k*.016), (.068, -d/2 - .002, .222 - k*.016)], (0, -1, 0), (.10, .09, .09))
    for s in (-1, 1): bev(m, (s*w/2, 0, .20), (.004, .085, .030), .001, (.05, .035, .025), skip="xX")
    for k, x in enumerate((-.135, -.085)): ar = [[(-.0, .0, .011), (0, .055, .011)], [(-.019, .036, .010), (0, .058, .012), (.019, .036, .010)]]; strokes(m, ar, lambda u, v, x=x: V((x + u, -d/2 - .0015, .165 + v)), (.10, .055, .035), out=(0, -1, 0))      # this way up
    return settle(m, reach=.25, floor=.30)

def saltfish_mesh():
    """Salted fish, dried flat, balancing on its tail as it was asked to."""
    m = Mesh("saltfish", False); C, B, D = (.50, .36, .19), (.62, .52, .36), (.26, .17, .085); n = 16
    prof = [(.030, .012, .030, 0), (.075, .018, .034, 0), (.13, .028, .056, .004), (.20, .034, .082, .008), (.28, .036, .096, .010), (.35, .036, .092, .008), (.41, .034, .078, .004), (.46, .028, .060, .0), (.50, .019, .040, -.004), (.525, .008, .020, -.006)]      # height, half thickness, half depth, belly
    R = [[V((o + b*math.cos(math.tau*j/n)*(1 if math.cos(math.tau*j/n) > 0 else .92), a*math.sin(math.tau*j/n), z)) for j in range(n)] for z, a, b, o in prof]
    i0 = m.n; X.sweep(m, R, C, ends="ab")
    def coat(p, c, e): k = max(-1, min(1, p[0] / .085)); q = 1 + .10*math.sin(p[2]*61 + p[0]*38) + .07*math.sin(p[2]*140 - p[0]*95); return dim(mix(C, B if k > 0 else D, abs(k) ** 1.3), q * (.72 if p[2] > .43 else 1)), e
    X.wash(m, i0, coat)
    for o in (-1, 1):
        y = o*.003; F = lambda p, c, o=o, y=y: face(m, [(x, y, z) for x, z in p], (0, o, 0), c)
        for x0, x1 in ((-.105, -.02), (-.02, .0), (.0, .02), (.02, .105)): F([(x0*.28, .060), (x1*.28, .060), (x1, .0 + .014*(abs(x1) < .05)), (x0, .0 + .014*(abs(x0) < .05))], dim(D, .8 + .5*(abs(x0 + x1) < .05)))
        for z in range(6): a = .19 + z*.034; F([(-.070, a), (-.075, a + .034), (-.128 + .008*(z % 2) + abs(z - 1.5)*.008, a + .052), (-.126 + .006*(z % 2) + abs(z - 2.5)*.008, a + .016)], dim(D, .75 + .3*(z % 2)))
        F([(.062, .125), (.085, .17), (.125, .125), (.098, .105)], D)
        ball(m, (-.004, o*.0275, .468), (.013, .006, .013), (.55, .50, .40), 10, 5); ball(m, (-.004, o*.0325, .468), (.007, .003, .007), INK, 8, 4)
        i0 = m.n; g = [(.055, .400), (.030, .425), (-.005, .428), (-.040, .410), (-.058, .385)]; grid(m, [[(x, o*(.0375 - abs(x)*.09), z + q) for x, z in g] for q in (0, .007)], (0, o, 0), dim(D, .45))
        face(m, [(.012, o*.0375, .355), (.052, o*.0360, .372), (.046, o*.0400, .300), (.020, o*.0420, .285)], (0, o, 0), dim(D, 1.2))
        pipe(m, [(.002, o*.013, .518), (.022, o*.020, .500), (.030, o*.022, .488)], .0022, col=INK, sides=3)
    pipe(m, curve([(0, .034, .47), (0, .0, .56), (0, -.034, .47)], 7), .0045, col=(.45, .02, .02), sides=4)                                              # the raffia it used to hang by
    t = spin("y", .07); m.P = [tuple(t(V(p))) for p in m.P]; lathe(m, (0, 0, 0), (0, 0, 1), [(0, .062), (.006, .088), (.016, .100), (.017, .094), (.010, .070), (.010, 0)], 20, col=(.60, .60, .56))      # in a saucer
    return settle(m, reach=.15, floor=.35)

def card(m, x, y, z, w, h, cell, lean=.18, turn=0.0, back=(.30, .30, .28), sid=0):
    """A card that stands on its own fold. cell: x, y, w, h on the trade sheet, in pixels."""
    a, b = spin("x", -lean), spin("z", turn); T = lambda p: V((x, y, z)) + b(a(V(p))); u, v, cw, ch = cell; uv = (u/1024, 1 - (v + ch)/1024, (u + cw)/1024, 1 - v/1024)
    m.quad(T((-w/2, 0, 0)), T((w/2, 0, 0)), T((w/2, 0, h)), T((-w/2, 0, h)), mat="trade", uv=uv, sid=sid); m.quad(T((w/2, .004, 0)), T((-w/2, .004, 0)), T((-w/2, .004, h)), T((w/2, .004, h)), col=back, uv=UV)

def till_mesh():
    """The top of the counter. x runs along it, from the far end; y 0 is the line the cats stand on."""
    m = Mesh("till", False); L, y0, y1 = 2.99, -.50, .86; ST = (.56, .58, .57)
    # steel ledge with a rolled front edge, and a well of glass let into it
    G0, G1, ya, yb = -2.28, 1.36, -.42, -.06
    for a, b, c, d in ((-L, L, y0 + .02, ya), (-L, L, yb, y1), (-L, G0, ya, yb), (G1, L, ya, yb)):
        nx = max(1, round((b - a) / .75)); grid(m, [[(a + (b - a)*i/nx, y, 0) for y in (c, d)] for i in range(nx + 1)], (0, 0, 1), ST, sid=4)
    e = [(y0 + .02, 0), (y0 + .008, -.004), (y0, -.014), (y0, -.050), (y0 + .010, -.060), (y0 + .05, -.060)]; grid(m, [[(x, y, z) for y, z in e] for x in np.linspace(-L, L, 9)], lambda p: (0, y0 + .05 - p.y, -.028 - p.z) if False else (0, p.y - y0 - .03, p.z + .03), ST, sid=4)
    n = 5
    for i in range(n):          # money, under glass
        a, b = G0 + (G1 - G0)*i/n, G0 + (G1 - G0)*(i + 1)/n; m.quad((a, ya, -.001), (b, ya, -.001), (b, yb, -.001), (a, yb, -.001), mat="trade", uv=(0, .75, .5, 1) if i % 2 == 0 else (.5, 1, 0, .75), sid=5, col=(.9, .9, .9))
    for a, b, c, d in ((G0 - .012, G1 + .012, ya - .012, ya), (G0 - .012, G1 + .012, yb, yb + .012), (G0 - .012, G0, ya, yb), (G1, G1 + .012, ya, yb)): m.box(((a + b)/2, (c + d)/2, .002), (b - a, d - c, .008), col=(.62, .60, .52), faces="xXyYZ", sid=4)

    # the tray, pressed into the ledge
    tx, ty = 1.78, -.10; q = lambda k, z: [V((tx + sx*a*k, ty + sy*b*k, z)) for sx, sy, a, b in ((1, -1, .13, .13), (1, -1, .17, .09), (1, 1, .17, .09), (1, 1, .13, .13), (-1, 1, .13, .13), (-1, 1, .17, .09), (-1, -1, .17, .09), (-1, -1, .13, .13))]
    Q = [q(1.12, .001), q(1.10, .010), q(1.02, .010), q(.92, .002)]; k = len(Q[0])
    for i, (a, b) in enumerate(zip(Q, Q[1:])): grid(m, [a + a[:1], b + b[:1]], (lambda p, i=i: (p.x - tx, p.y - ty, .02)) if i == 0 else (lambda p, i=i: (0, 0, 1) if i == 1 else (tx - p.x, ty - p.y, .12)), (.60, .61, .61), sid=4)
    X.lid(m, Q[-1], (0, 0, 1), (.40, .41, .41), sid=4)
    for x, y, r in ((1.70, -.14, .013), (1.73, -.09, .011), (1.84, -.12, .013), (1.80, -.05, .010)): lathe(m, (x, y, .003), (0, 0, 1), [(0, r), (.003, r), (.003, 0)], 10, col=(1, .78, .34) if r > .012 else (.7, .7, .7), sid=1 if r > .012 else 4)
    # bell
    b = (1.98, -.31, 0); lathe(m, b, (0, 0, 1), [(0, .060), (.010, .062), (.012, .050)], 18, col=(.03, .03, .035)); lathe(m, b, (0, 0, 1), [(.014, .052), (.018, .0535), (.034, .047), (.047, .032), (.054, .012), (.055, .007), (.070, .007), (.071, .012), (.075, .010), (.076, 0)], 18, col=(.75, .76, .76), sid=4)
    # a calculator with very big keys, for people who would rather point
    o, t = V((1.50, -.30, .0)), spin("z", -.18); P = lambda x, y, z: o + t(V((x, y, z + (y + .10)*.16))); K = lambda x, y, w, h, c, z=.030, hh=.008, e=0.0: [face(m, [P(x, y, z + hh), P(x + w, y, z + hh), P(x + w, y + h, z + hh), P(x, y + h, z + hh)], (0, 0, 1), c, e), face(m, [P(x, y, z), P(x + w, y, z), P(x + w, y, z + hh), P(x, y, z + hh)], (0, -1, 0), dim(c, .7), e)]
    for f, out in (([(-.08, -.11), (.08, -.11)], (0, -1, 0)), ([(.08, -.11), (.08, .11)], (1, 0, 0)), ([(.08, .11), (-.08, .11)], (0, 1, 0)), ([(-.08, .11), (-.08, -.11)], (-1, 0, 0))): face(m, [P(*f[0], 0), P(*f[1], 0), P(*f[1], .030), P(*f[0], .030)], t(V(out)), (.045, .05, .055))
    face(m, [P(-.08, -.11, .030), P(.08, -.11, .030), P(.08, .11, .030), P(-.08, .11, .030)], (0, 0, 1), (.05, .055, .06)); K(-.068, .058, .136, .040, (.30, .42, .24), .030, .001, .55)
    for i in range(4):
        for j in range(4): K(-.066 + i*.0345, -.098 + j*.036, .028, .028, (.72, .18, .06) if i == 3 else (.62, .61, .56))
    strokes(m, [[(.0, 1, .16), (.0, .52, .16), (.5, .52, .16)], [(.5, 1, .16), (.5, 0, .16)], [(1.0, 1, .16), (1.0, .52, .16), (1.5, .52, .16)], [(1.5, 1, .16), (1.5, 0, .16)]], lambda x, y: P(.012 + x*.030, .064 + y*.027, .0325), (.03, .05, .03), out=(0, 0, 1))
    # cards. The prices are firm
    card(m, -2.02, -.23, .004, .27, .2025, (512, 0, 256, 192), .22, .10); card(m, 1.42, .455, .56, .44, .44, (768, 0, 256, 256), .0, .0)
    # receipts on a spike, a stamp and its pad
    s = V((1.34, .16, 0))
    lathe(m, (-1.92, .16, 0), (0, 0, 1), [(0, .055), (.012, .055), (.014, .0)], 14, col=(.10, .10, .11)); pipe(m, [(-1.92, .16, .01), (-1.92, .16, .22)], .003, col=(.6, .6, .6), sides=4, sid=4); rg = random.Random(4)
    for k in range(9):
        a = spin("z", rg.uniform(-.5, .5)); z = .022 + k*.011; c = rg.choice([(.62, .60, .52), (.60, .44, .46), (.50, .58, .62), (.64, .58, .34)]); q = [V((-1.92, .16, z)) + a(V((x, y, rg.uniform(0, .010)))) for x, y in ((-.035, -.065), (.04, -.06), (.04, .055), (-.035, .06))]
        face(m, q, (0, 0, 1), c); face(m, [q[0], q[1], q[1] - V((0, 0, .004)), q[0] - V((0, 0, .004))], (0, -1, 0), dim(c, .5))
    # the window: posts, a rail, the slot everything passes through
    for x in (-2.90, -1.02, 1.02, 2.90): m.box((x, .50, .98), (.045, .06, 1.96), col=(.50, .52, .51), faces="xXyY", sid=4)
    m.box((0, .50, .030), (5.8, .07, .06), col=(.52, .54, .53), faces="yYZ", sid=4); m.box((0, .50, 1.935), (5.8, .07, .05), col=(.50, .52, .51), faces="yzZ", sid=4)
    return settle(m, reach=.22, floor=.34)

SHIFTERS = lambda GL: [lucky_mesh(GL), carton_mesh(), saltfish_mesh(), till_mesh()]
