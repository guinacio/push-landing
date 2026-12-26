"""Sin Kin Street, built from code. See kit.py for conventions.
blender -b -P tools/blender/street.py -- <workdir> <outdir> [--quick] [--nobake] [--props: only the things that move, three seconds]"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from kit import *
import inside, clutter
from extras import dim

ARGS = sys.argv[sys.argv.index("--") + 1:]
WORK, OUT = ARGS[0], ARGS[1]
QUICK, NOBAKE, PROPSONLY = "--quick" in ARGS, "--nobake" in ARGS, "--props" in ARGS
GL = json.load(open(WORK + "/glyphs.json", encoding="utf8"))
rnd = random.Random(44)

XF, KERB, KH = 6.2, 3.4, 0.14
LOT = 10.0
FLOOR, GROUND = 3.0, 4.35

ground = Mesh("ground")
walls = Mesh("walls")      # everything static that takes light
relief = Mesh("relief", lightmap=False)   # shop interiors, photographic, displaced by depth
neon = Mesh("neon", lightmap=False)
SIGNS = []                 # sid, centre, colour, size: the page hangs a halo and a switch on each

RED, GREEN, WARM, WHITE = (1, .10, .06), (.10, 1, .38), (1, .55, .18), (.85, .95, 1)
PINK, BLUE, YELLOW, CYAN = (1, .12, .55), (.12, .30, 1), (1, .78, .12), (.15, .9, 1)


def frame(o, right, inward):
    o, r, i = Vector(o), Vector(right), Vector(inward)
    return lambda h, z, d=0.0: o + r * h + i * d + Vector((0, 0, z))

def side(s, yc):
    return frame((s * XF, yc, 0), (0, -s, 0), (s, 0, 0))

def fq(m, f, h0, h1, z0, z1, d, **k):
    m.quad(f(h0, z0, d), f(h1, z0, d), f(h1, z1, d), f(h0, z1, d), **k)

def fbox(m, f, h0, h1, z0, z1, d0, d1, faces="flrtb", uv=None, **k):
    """d0 is the face nearer the street."""
    F = {"f": ((h0, z0, d0), (h1, z0, d0), (h1, z1, d0), (h0, z1, d0)),
         "l": ((h0, z0, d1), (h0, z0, d0), (h0, z1, d0), (h0, z1, d1)),
         "r": ((h1, z0, d0), (h1, z0, d1), (h1, z1, d1), (h1, z1, d0)),
         "t": ((h0, z1, d0), (h1, z1, d0), (h1, z1, d1), (h0, z1, d1)),
         "b": ((h0, z0, d1), (h1, z0, d1), (h1, z0, d0), (h0, z0, d0)),
         "k": ((h1, z0, d1), (h0, z0, d1), (h0, z1, d1), (h1, z1, d1))}
    for c in faces: m.quad(*[f(*p) for p in F[c]], uv=uv if c == "f" else None, **k)

def fcyl(m, f, a, b, r, **k): m.cyl(f(*a), f(*b), r, **k)


# ------------------------------------------------------------------ neon

def glyph_tubes(text, font, size, at, col, sid, r=0.02, off=0.05, emit=1.0, vertical=False, gap=1.06, painted=None, mirror=False):
    """Trace each character with tube, the way a real sign doubles the painted stroke.
    at(x, y, out) -> world; x right, y up in metres from the centre of the text block."""
    G = GL[font]
    adv = [G[c]["a"] if not vertical else 1.0 for c in text]
    total = sum(adv) * size * (1 if not vertical else gap)
    cur = -total / 2
    for c, a in zip(text, adv):
        g = G[c]
        if vertical:
            ox, oy = -g["a"] * size / 2, -(cur + size * gap / 2) - 0.38 * size
            cur += size * gap
        else:
            cap = 0.36 if ord(c) < 256 else 0.38
            ox, oy = cur, -cap * size
            cur += a * size
        for ct in g["c"]:
            pts = [at(ox + x * size, oy + y * size, off) for x, y in ct]
            neon.tube(pts, r, col=col, emit=emit, closed=True, sides=3 if size < .5 else 4, sid=sid)
        if painted:
            f = lambda x, y: at(ox + x * size, oy + y * size, 0.012)
            walls.fill(g["c"], f, col=painted, emit=0.10, sid=sid)

def ring(at, w, h, col, sid, r=0.022, off=0.05, rad=0.12, emit=1.0):
    p = []
    for cx, cy, a0 in ((w/2-rad, h/2-rad, 0), (-w/2+rad, h/2-rad, 90), (-w/2+rad, -h/2+rad, 180), (w/2-rad, -h/2+rad, 270)):
        for k in range(4):
            a = math.radians(a0 + 30 * k); p.append(at(cx + rad * math.cos(a), cy + rad * math.sin(a), off))
    neon.tube(p, r, col=col, emit=emit, closed=True, sides=4, sid=sid)

def faces_y(cx, y, z, t):
    """The two faces of a sign hung across the pavement: one for people walking up, one for people walking back."""
    return [lambda x, v, o=0: Vector((cx + x, y - t/2 - o, z + v)), lambda x, v, o=0: Vector((cx - x, y + t/2 + o, z + v))]

def blade(s, y, z, text, font, panel, tube, trim, sid, w=1.15, size=None, painted=(1, .9, .6), foot=None, footfont="jost", reach=0.35, r=0.021):
    size = size or w * 0.80
    h = len(text) * size * 1.06 + 0.36 + (0.42 if foot else 0)
    cx = s * (XF - reach - w / 2)
    SIGNS.append([sid, [cx, z, -y], [(a + b) / 2 for a, b in zip(tube, trim)], round(h * .8 + 2, 2)])
    walls.box((cx, y, z), (w, 0.24, h), col=panel, emit=0.05, sid=sid, dens=8)
    for a in faces_y(cx, y, z, 0.24):
        lift = 0.21 if foot else 0
        up = (lambda a, l: (lambda x, v, o=0: a(x, v + l, o)))(a, lift)
        glyph_tubes(text, font, size, up, tube, sid, vertical=True, painted=painted, r=r)
        ring(a, w - .10, h - .10, trim, sid)
        ring(a, w - .20, h - .20, trim, sid, r=0.013)
        if foot:
            k = min(0.30, (w - .3) / max(.1, sum(GL[footfont][c]["a"] for c in foot)))
            glyph_tubes(foot, footfont, k, (lambda a, l: (lambda x, v, o=0: a(x, v - l, o)))(a, h/2 - .30), trim, sid, r=0.010)
    # brackets and stays
    for dz in (-h * .36, h * .36):
        walls.tube([(s * XF, y, z + dz), (cx + s * w/2, y, z + dz)], 0.03, col=(.18, .18, .18), sides=4)
    walls.tube([(s * XF, y, z + h/2 + 1.3), (cx - s * w * .4, y, z + h/2)], 0.012, col=(.15, .15, .15), sides=3)
    return h

def pawn(s, y, z, sid):
    """Pawnbrokers' sign: a bat above, a coin below. The bat is luck, the coin is what it costs."""
    cx = s * (XF - 1.75); SIGNS.append([sid, [cx, z, -y], [.9, .5, .15], 5.5])
    def smooth(P, n=5):       # through the points, round the corners
        out = []
        for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
            for k in range(n):
                t = k / n; out.append(tuple(.5 * (2*b[i] + (c[i] - a[i])*t + (2*a[i] - 5*b[i] + 4*c[i] - d[i])*t*t + (3*b[i] - a[i] - 3*c[i] + d[i])*t**3) for i in (0, 1)))
        return out
    wing = [(-.12, 1.26), (0, 1.20), (.12, 1.26), (.40, 1.30), (.72, 1.16), (1.02, 1.14), (1.30, 1.30), (1.52, 1.18), (1.56, .92), (1.38, .74), (1.20, .80), (1.02, .62), (.78, .56), (.62, .64), (.40, .46), (0, .40), (-.40, .46)]
    half = smooth(wing); bat = half + [(-x, v) for x, v in reversed(half) if x > 1e-6]
    coin = [(1.02 * math.cos(q), -0.72 + 1.02 * math.sin(q)) for q in [math.tau * k / 28 for k in range(28)]]
    walls_poly = lambda pts, col: None
    for i, a in enumerate(faces_y(cx, y, z, 0.22)):
        for shape, col in ((bat, (.03, .16, .08)), (coin, (.34, .03, .03))):
            walls.fill([shape], lambda x, v: a(x, v, 0), col=col, emit=.12, sid=sid)
        for pts, col, k in ((bat, GREEN, 1.0), (coin, RED, 1.0)):
            neon.tube([a(x, v, .05) for x, v in pts], .024, col=col, emit=1, closed=True, sid=sid)
            mx, mv = sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)
            neon.tube([a(mx + (x-mx)*.92, mv + (v-mv)*.90, .05) for x, v in pts], .014, col=col, emit=1, closed=True, sid=sid)
        glyph_tubes("押", "sun", 1.15, lambda x, v, o=0: a(x, v - .70, o), YELLOW, sid, painted=(1, .85, .4), r=.024)
        glyph_tubes("遲早", "sun", .42, lambda x, v, o=0: a(x, v + .86, o), WARM, sid, r=.011)
    walls.tube([(s * XF, y, z + 1.0), (cx + s * 1.0, y, z + 1.0)], 0.04, col=(.16, .16, .16))
    walls.tube([(s * XF, y, z + 3), (cx - s * .6, y, z + 1.1)], 0.014, col=(.15, .15, .15), sides=3)

def across(y, z, text, font, size, cx, w, h, panel, tube, trim, sid, painted=(1, .9, .6), sub=None):
    walls.box((cx, y, z), (w, .26, h), col=panel, emit=.05, sid=sid, dens=7); SIGNS.append([sid, [cx, z, -y], [(a + b) / 2 for a, b in zip(tube, trim)], round(w * .8 + 2, 2)])
    for a in faces_y(cx, y, z, .26):
        lift = .16 if sub else 0
        glyph_tubes(text, font, size, (lambda a: lambda x, v, o=0: a(x, v + lift, o))(a), tube, sid, painted=painted, r=.026)
        if sub: glyph_tubes(sub, "oleo", .36, (lambda a: lambda x, v, o=0: a(x, v - h/2 + .36, o))(a), trim, sid, r=.012)
        ring(a, w - .12, h - .12, trim, sid); ring(a, w - .24, h - .24, trim, sid, r=.014)
    for dx in (-w*.4, w*.4):
        walls.tube([(cx + dx, y, z + h/2), (cx + dx * 1.5, y, z + h/2 + 2.4)], .014, col=(.15, .15, .15), sides=3)


# ------------------------------------------------------------------ buildings

STYLES = [dict(mat="mosaic", col=(1, .92, .88)), dict(mat="concrete", col=(1, 1, 1)), dict(mat="mosaic", col=(.72, .86, .80)),
          dict(mat="concrete", col=(1.0, .86, .70)), dict(mat="mosaic", col=(.95, .95, .86)), dict(mat="concrete", col=(.78, .84, .95))]
CLOTHES = [(.85, .85, .82), (.55, .10, .10), (.12, .20, .45), (.80, .70, .35), (.25, .45, .35), (.88, .60, .62), (.15, .15, .17)]

def window_uv(cell):
    c, r = cell % 4, 1 - cell // 4
    e = .012
    return (c/4 + e/2, r/2 + e, (c+1)/4 - e/2, (r+1)/2 - e)

def facade(f, w, floors, st, seed, z0=GROUND, bays=4, skip=()):
    rg = random.Random(seed)
    H, wd, wh, sill = FLOOR, 1.55, 1.42, .92
    bw = w / bays
    for k in range(floors):
        z = z0 + k * H
        cage = rg.random() < .30
        for b in range(bays):
            hc = -w/2 + bw * (b + .5); h0, h1 = hc - bw/2, hc + bw/2
            a, c = hc - wd/2, hc + wd/2
            zb, zt = z + sill, z + sill + wh
            if (k, b) in skip or k in skip:
                fq(walls, f, h0, h1, z, z + H, 0, **st); continue
            fq(walls, f, h0, h1, z, zb, 0, **st); fq(walls, f, h0, h1, zt, z + H, 0, **st)
            fq(walls, f, h0, a, zb, zt, 0, **st); fq(walls, f, c, h1, zb, zt, 0, **st)
            R = .14
            for q in (((a, zb, 0), (c, zb, 0), (c, zb, R), (a, zb, R)), ((a, zb, R), (a, zt, R), (a, zt, 0), (a, zb, 0)),
                      ((c, zb, 0), (c, zt, 0), (c, zt, R), (c, zb, R)), ((a, zt, R), (c, zt, R), (c, zt, 0), (a, zt, 0))):
                walls.quad(*[f(*p) for p in q], mat=st["mat"], col=tuple(v * .7 for v in st["col"]))
            cell = rg.choice([0, 1, 1, 2, 3, 4, 5, 6, 6, 6, 7, 1])
            lit = {0: 1.1, 1: .05, 2: .9, 3: .9, 4: 1.1, 5: .8, 6: .04, 7: 1.0}[cell]
            fq(walls, f, a, c, zb, zt, R, mat="windows", uv=window_uv(cell), emit=lit, sid=30 if rg.random() < .8 else 31)
            if rg.random() < .62:   # air conditioner, and the towel under it
                x = hc + rg.choice([-.3, 0, .35]); zz = zb - .52
                g = rg.uniform(.45, .8)
                clutter.aircon(walls, f, x, zz, g * .9, k < 2)
                fcyl(walls, f, (x + .30, zz, -.2), (x + .30, zz - 1.1, -.05), .012, sides=3, col=(.5, .5, .48))
            if cage:
                D = .55
                for zz in (zb - .12, zt + .12): fbox(walls, f, a - .12, c + .12, zz - .02, zz + .02, -D, 0, col=(.35, .36, .34), dens=2)
                for q in range(9):
                    hh = a - .10 + (wd + .2) * q / 8
                    walls.tube([f(hh, zb - .12, -D), f(hh, zt + .12, -D)], .010, col=(.40, .41, .38), sides=3, dens=.5)
                walls.quad(f(a - .2, zt + .12, -D - .15), f(c + .2, zt + .12, -D - .15), f(c + .2, zt + .34, 0), f(a - .2, zt + .34, 0), mat="shutter", col=(.7, .85, .75))
                for q in range(rg.randint(1, 3)):
                    hh = rg.uniform(a, c); rr = rg.uniform(.08, .13)
                    for t in range(5): an = rg.uniform(0, 6.28)
                    if k < 3 or q == 0: clutter.plant(walls, f(hh, zb - .10, -.32), random.Random(int(an * 1e4)), max(0, 2 - k))
            elif rg.random() < .30:  # washing on a pole
                zz = zb - .10
                walls.tube([f(a - .2, zz, -.10), f(c + .3, zz + .05, -1.05)], .016, col=(.6, .5, .3), sides=4)
                for q in range(rg.randint(2, 5)):
                    t = (q + .6) / 5.5; hh = a - .2 + (wd + .5) * t; dd = -.10 - .95 * t; ww = .24; col = rg.choice(CLOTHES)
                    zp = zz + .05 * t - .015; e = Vector((wd + .5, -.95)).normalized(); at = lambda x, z, o: f(hh + e.x * x - e.y * o, zp + z, dd + e.y * x + e.x * o)
                    if k < 2: clutter.garment(walls, at, ("shirt", "towel", "trousers", "shirt")[(q + k + b) % 4], dim(col, .8), 1.05)
                    else: walls.quad(at(-ww, -.62, 0), at(ww, -.60, 0), at(ww, 0, 0), at(-ww, 0, 0), col=col, dens=4); walls.quad(at(ww, -.60, 0), at(-ww, -.62, 0), at(-ww, 0, 0), at(ww, 0, 0), col=col, dens=4)
        fbox(walls, f, -w/2, w/2, z - .07, z + .07, -.12, 0, faces="ftb", mat="concrete", col=(.75, .75, .72))
    top = z0 + floors * H
    fbox(walls, f, -w/2, w/2, top, top + .9, -.10, .25, faces="flrtk", mat="concrete", col=(.7, .7, .7))
    fq(walls, f, -w/2, w/2, top + .02, top + .02, 0, **st)
    walls.quad(f(-w/2, top, .2), f(w/2, top, .2), f(w/2, top, 9), f(-w/2, top, 9), col=(.2, .2, .2), dens=1)
    for e in (-w/2, w/2):   # party walls, seen where neighbours are shorter
        o = [f(e, z0, 0), f(e, z0, 9), f(e, top + .9, 9), f(e, top + .9, 0)]
        if e > 0: walls.quad(*o, mat="concrete", col=(.55, .55, .55), dens=2)
        else: walls.quad(*reversed(o), mat="concrete", col=(.55, .55, .55), dens=2)
    for q in range(2):
        hh = -w/2 + .18 + q * .22 if rg.random() < .5 else w/2 - .18 - q * .22
        fcyl(walls, f, (hh, z0 - 1.2, -.08), (hh, top, -.08), .05, sides=6, col=(.55, .52, .46))
    for q in range(3):      # aerials
        hh, dd = rg.uniform(-w*.4, w*.4), rg.uniform(1, 5); t = top + rg.uniform(1.8, 3)
        walls.tube([f(hh, top, dd), f(hh, t, dd)], .018, col=(.2, .2, .2), sides=3)
        for e in range(4): walls.tube([f(hh - .5 + e*.06, t - e*.14, dd), f(hh + .5 - e*.06, t - e*.14, dd)], .009, col=(.2, .2, .2), sides=3)
    if rg.random() < .7:    # the hut nobody admits to
        h0 = rg.uniform(-w*.3, 0); fbox(walls, f, h0, h0 + 3, top, top + 2.3, 1.2, 4, mat="shutter", col=(.55, .75, .68))
        fq(walls, f, h0 + .5, h0 + 1.6, top + .9, top + 1.8, 1.18, mat="windows", uv=window_uv(0), emit=1.0, sid=30)
    return top

DEPTH = {}
def depth(name):
    if name not in DEPTH: im = bpy.data.images.load(f"{WORK}/depth/{name}.png"); w, h = im.size; DEPTH[name] = np.array(im.pixels[:]).reshape(h, w, 4)[:, :, 0]; im.colorspace_settings.name = "Non-Color"
    return DEPTH[name]

def depth_grid(name, nx=48, nz=32):
    a = depth(name); h, w = a.shape
    ys = np.linspace(0, h - 1, nz + 1).astype(int); xs = np.linspace(0, w - 1, nx + 1).astype(int)
    return a[np.ix_(ys, xs)]

def interior(f, name, h0, h1, z0, z1, back, rng, emit, sid, flip=False):
    D = depth_grid(name); nz, nx = D.shape[0] - 1, D.shape[1] - 1
    P = lambda i, j: f(h0 + (h1 - h0) * i / nx, z0 + (z1 - z0) * j / nz, back - rng * float(D[j, nx - i if flip else i]))
    for j in range(nz):
        for i in range(nx):
            u0, u1 = i / nx, (i + 1) / nx
            if flip: u0, u1 = 1 - u0, 1 - u1
            relief.quad(P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1), mat=name, emit=emit, sid=sid,
                        uv=[(u0, j/nz), (u1, j/nz), (u1, (j+1)/nz), (u0, (j+1)/nz)])

def fascia(f, row, h0, h1, sid, z0=3.12, z1=4.08, d=-.42, emit=.85):
    lay = "fascia1" if row < 6 else "fascia2"; r = row % 6
    v1 = 1 - r * 170 / 1024 - .002; v0 = 1 - (r + 1) * 170 / 1024 + .002
    fbox(walls, f, h0, h1, z0, z1, d, 0, faces="lrtb", col=(.30, .30, .30))
    fq(walls, f, h0, h1, z0, z1, d, mat=lay, uv=(0, v0, 1, v1), emit=emit, sid=sid)

def pier(f, h0, h1, panel, z1=3.1):
    fq(walls, f, h0, h1, KH, z1, 0, mat="pier", uv=(panel/4, .05, panel/4 + .25 * min(1, (h1-h0)/.8), .05 + .25 * (z1-KH)))
    fq(walls, f, h0, h1, z1, GROUND, 0, mat="concrete", col=(.8, .8, .78))

def stair(f, h0, h1, num, sid=31):
    """Every building has a slot of a doorway with a lit stair going up and a number on it."""
    fbox(walls, f, h0, h1, 2.55, GROUND, 0, .2, faces="fb", mat="mosaic", col=(.8, .8, .78))
    walls.quad(f(h0, KH, 0), f(h0, KH, 2.6), f(h0, 2.55, 2.6), f(h0, 2.55, 0), mat="mosaic", col=(.7, .85, .78))
    walls.quad(f(h1, KH, 2.6), f(h1, KH, 0), f(h1, 2.55, 0), f(h1, 2.55, 2.6), mat="mosaic", col=(.7, .85, .78))
    for q in range(8):
        z = KH + q * .18; d = .3 + q * .28
        fbox(walls, f, h0, h1, z, z + .18, d, d + .28, faces="ft", mat="concrete", col=(.8, .8, .8))
    walls.quad(f(h0, 2.55, 0), f(h0, 2.55, 2.6), f(h1, 2.55, 2.6), f(h1, 2.55, 0), col=(.5, .5, .5))
    fq(walls, f, h0, h1, KH, 2.55, 2.6, mat="mosaic", col=(.6, .75, .68))
    fbox(walls, f, h0 + .2, h1 - .2, 2.42, 2.48, .4, 1.4, faces="fb", col=(.9, 1, .95), emit=5, sid=sid)

def shutter(f, h0, h1, z1=3.05):
    fq(walls, f, h0, h1, KH, z1, .12, mat="shutter")
    fbox(walls, f, h0, h1, z1, z1 + .4, -.22, .12, faces="flrb", mat="shutter", col=(.6, .6, .62))

def canopy(f, h0, h1, z=GROUND, d=-1.25):
    fbox(walls, f, h0, h1, z - .10, z + .06, d, 0, mat="concrete", col=(.7, .7, .68))

SH = 3.05      # half width of a shop opening
def shell(f, s, name, row, sid, emit=1.15, rng=1.5, back=2.6, zt=3.12, strip=(.9, 1, .95), flip=False):
    """Opening, photographic relief behind it, floor lip, fascia and a tube along the lintel."""
    interior(f, name, -SH, SH, KH, zt + .35, back, rng, emit, sid, flip)
    inside.room(relief, f, depth, name, sid, emit, back, zt, s)
    fbox(walls, f, -SH, SH, KH, KH + .05, 0, 1.5, faces="ft", mat="pavers", col=(.8, .8, .8))
    fascia(f, row, -SH - .1, SH + .1, sid)
    fq(walls, f, -SH - .1, SH + .1, zt - .001, GROUND, 0, mat="concrete", col=(.6, .6, .6))
    for e in (-SH - .06, SH + .06): fbox(walls, f, e - .06, e + .06, KH, zt, -.05, .1, col=(.55, .56, .58))
    neon.tube([f(-SH + .1, zt - .06, -.32), f(SH - .1, zt - .06, -.32)], .024, col=strip, emit=.8, sid=sid)


def lot(s, yc, floors, style, shop=None, seed=0, slot=1):
    f = side(s, yc); w = LOT
    facade(f, w, floors, STYLES[style], seed or int(yc * 7 + s))
    a, b = -w/2, w/2
    pier(f, a, a + .78, (seed + 1) % 4); pier(f, b - .78, b, (seed + 2) % 4)
    fbox(walls, f, a - .12, a + .12, KH, GROUND, -.10, 0, faces="flr", mat="concrete", col=(.7, .7, .7))
    if slot > 0: stair(f, b - 1.88, b - .78, 0); fq(walls, f, a + .78, -SH - .12, KH, GROUND, 0, mat="mosaic", col=(.7, .7, .68))
    else: stair(f, a + .78, a + 1.88, 0); fq(walls, f, SH + .12, b - .78, KH, GROUND, 0, mat="mosaic", col=(.7, .7, .68))
    for q in ((-SH - .12, KH), ): pass
    canopy(f, a, b)
    return f


# ------------------------------------------------------------------ the nine shops, in walking order

def build_shops():
    # 1 Watchers, left
    f = lot(-1, 9, 5, 0, seed=3)
    shell(f, -1, "watch", 0, 1, emit=1.25, rng=.9, back=1.5, strip=(.8, 1, .95))
    fbox(walls, f, -SH + .1, .9, KH, .85, -.35, .3, faces="lr", col=(.03, .11, .075)); fbox(walls, f, -SH + .1, .9, KH, .20, -.33, .3, faces="f", col=(.03, .03, .03))      # the counter: cupboards below, a lit case above
    fq(walls, f, -SH + .1, .9, .20, .50, -.35, mat="watch", uv=(.335, .004, .965, .098)); fq(walls, f, -SH + .1, .9, .50, .85, -.35, mat="watch", uv=(.335, .100, .965, .238), emit=.55, sid=1)
    fbox(walls, f, -SH + .1, .9, .485, .505, -.362, -.35, faces="ftb", col=(.50, .37, .13))
    fbox(walls, f, -SH + .1, .9, .85, .90, -.38, .3, col=(.75, .6, .25))
    for r in range(3):
        for q in range(18):
            h = -SH + .32 + q * .20; d = -.24 + r * .17; z = .93 + r * .05
            fbox(walls, f, h - .035, h + .035, z, z + .10, d, d + .05, faces="flrt", col=(.85, .82, .75), emit=.15, dens=2, sid=1)
            fq(walls, f, h - .028, h + .028, z + .02, z + .08, d - .003, col=(.95, .97, 1) if (q * r) % 3 else (.9, .7, .2), emit=.5, dens=1, sid=1)
    # 2 Movers, right
    f = lot(1, 19, 6, 1, seed=5)
    shell(f, 1, "movers", 1, 2, emit=1.2, rng=1.5, back=2.4, strip=(.75, 1, .8))
    # 3 Pushers, left: the office is dull, the billboard over it is not
    f = lot(-1, 29, 6, 3, seed=8)
    shell(f, -1, "office", 2, 3, emit=1.0, rng=1.3, back=2.3, strip=(1, .95, .5))
    fbox(walls, f, -4.35, 4.35, 4.75, 8.55, -.95, -.35, faces="lrtbk", col=(.16, .16, .17))
    for h in (-3.6, -1.2, 1.2, 3.6):
        walls.tube([f(h, 8.5, -.9), f(h, 9.1, -1.7)], .03, col=(.2, .2, .2)); fbox(walls, f, h - .2, h + .2, 9.02, 9.14, -1.85, -1.6, col=(1, .95, .8), emit=4, sid=3)
    # 4 Shadows, right
    f = lot(1, 39, 5, 2, seed=11)
    shell(f, 1, "umbrella", 3, 4, emit=1.25, rng=1.4, back=2.4, strip=(1, .7, .35))
    # 5 Sniffs, left
    f = lot(-1, 49, 5, 4, seed=13)
    shell(f, -1, "seafood", 4, 5, emit=1.2, rng=1.5, back=2.3, strip=(1, .75, .4))
    TRAY = [(.012, .165), (.178, .302), (.312, .438), (.445, .565), (.585, .78)]      # shrimp, scallops, mushrooms, fish maw, fish: each tray holds what its card says
    TAG = [(850, 0), (850, 140), (0, 900), (200, 900), (850, 280)]
    for q in range(5):       # trays that spill onto the pavement
        h = -2.45 + q * 1.22
        walls.quad(f(h - .55, .62, -1.15), f(h + .55, .62, -1.15), f(h + .55, .95, -.2), f(h - .55, .95, -.2), mat="seafood", uv=(TRAY[q][0], .10, TRAY[q][1], .225), emit=.35, sid=5)
        fbox(walls, f, h - .57, h + .57, .50, .66, -1.2, -1.14, col=(.40, .26, .14)); fbox(walls, f, h - .5, h + .5, KH, .55, -1.05, -.2, col=(.75, .73, .70))
        x, y = TAG[q]; fbox(walls, f, h - .02, h + .38, .98, 1.27, -.22, -.21, faces="fk", mat="misc", uv=(x/1024, 1 - (y + 124)/1024, (x + 174)/1024, 1 - y/1024), emit=.4, sid=5)
    for h in (-1.6, .4, 2.2): # red market lamps
        fcyl(walls, f, (h, 2.10, -.75), (h, 2.32, -.75), .24, r2=.06, sides=12, col=(.9, .06, .04), emit=.9, sid=5)
        fcyl(walls, f, (h, 2.06, -.75), (h, 2.14, -.75), .06, sides=6, col=(1, .8, .5), emit=8, sid=5, cap=True)
        walls.tube([f(h, 2.32, -.75), f(h, 3.1, -.75)], .008, col=(.1, .1, .1), sides=3)
    # 6 Shifters, right
    f = lot(1, 59, 7, 5, seed=17)
    shell(f, 1, "money", 5, 6, emit=1.1, rng=1.1, back=1.9, strip=(.7, 1, .9))
    fbox(walls, f, -.80, .80, 1.90, 2.95, .30, .42, col=(.08, .08, .08)); fq(walls, f, -.78, .78, 1.92, 2.93, .295, mat="misc", uv=(0, 1 - 620/1024, 640/1024, 1 - 200/1024), emit=1.7, sid=6)
    # the counter comes out to meet you: the same red marble as in the picture, chipped where people lean. What is on it is in cats.py
    fbox(walls, f, -2.97, 2.97, KH, .25, -.60, .8, faces="flr", col=(.05, .05, .055))
    for q in range(4): a, b = -2.99 + 5.98 * q / 4, -2.99 + 5.98 * (q + 1) / 4; fq(walls, f, a, b, .25, 1.0, -.66, mat="money", uv=(.022 + .947 * q / 4, .004, .022 + .947 * (q + 1) / 4, .242), emit=.12, sid=6)
    for h in (-2.99, 2.99): walls.quad(*(lambda k: k if h < 0 else k[::-1])([f(h, .25, .8), f(h, .25, -.66), f(h, 1.0, -.66), f(h, 1.0, .8)]), mat="money", uv=(.05, .0, .25, .24))
    for q in range(5): h = -2.97 + 5.94 * q / 4; fbox(walls, f, h - .014, h + .014, .25, 1.0, -.668, -.655, faces="flr", col=(.46, .47, .47))
    # 7 Bleeders, left
    f = lot(-1, 69, 6, 0, seed=19)
    shell(f, -1, "karaoke", 6, 7, emit=1.35, rng=1.7, back=2.7, strip=(1, .15, .8))
    for k, c in enumerate((PINK, (.55, .15, 1), PINK)):
        d = -.10 - .07 * k; o = .10 * k
        neon.tube([f(-SH + .25 - o, KH + .02, d), f(-SH + .25 - o, 2.9 + o * .3, d), f(SH - .25 + o, 2.9 + o * .3, d), f(SH - .25 + o, KH + .02, d)], .022, col=c, emit=1, sid=7)
    # 8 Stitches, left
    f = lot(-1, 79, 5, 4, seed=23)
    shell(f, -1, "tailor", 7, 8, emit=1.2, rng=1.2, back=2.0, strip=(1, .8, .5))
    for h in (-2.96, 1.70): fbox(walls, f, h - .035, h + .035, KH, 3.04, -.16, -.08, col=(.30, .19, .09))          # the frame the window sits in
    fbox(walls, f, -2.96, 1.70, .30, .38, -.17, -.06, col=(.30, .19, .09)); fbox(walls, f, -2.96, 1.70, 2.96, 3.04, -.16, -.08, col=(.30, .19, .09)); fbox(walls, f, -2.93, 1.67, KH, .30, -.13, -.09, col=(.22, .13, .06))
    # 9 Wipers, right
    f = lot(1, 89, 6, 2, seed=29)
    shell(f, 1, "laundry", 8, 9, emit=1.2, rng=1.5, back=2.4, strip=(.85, .97, 1))
    for q in range(8):      # finished suits hung outside, against every bylaw, turned a little so that they are suits from the road
        h = .98 + q * .255; g = .74 + .05 * (q % 3); at = lambda x, z, o: f(h - o * .78 + x * .62, 2.36 + z, -.37 + x * .78 + o * .62)
        clutter.garment(walls, at, "jacket", ((g, g, g * 1.02), (.06, .07, .14), (.17, .13, .10), (.10, .10, .11))[(0, 1, 2, 0, 3, 1, 0, 2)[q]], 1.12, True)
    walls.tube([f(.8, 2.42, -.37), f(3.0, 2.42, -.37)], .016, col=(.6, .6, .6))

def build_fillers():
    def closed(s, y, fl, st, seed):
        f = lot(s, y, fl, st, seed=seed); shutter(f, -SH, SH, 3.05); fq(walls, f, -SH - .12, SH + .12, 3.05, GROUND, 0, mat="concrete", col=(.65, .65, .63)); return f
    f = closed(-1, 19, 4, 5, 31)
    f = lot(-1, 39, 6, 1, seed=37); shell(f, -1, "cafe", 11, 12, emit=.95, rng=1.4, back=2.4, strip=(1, .8, .5), flip=True)
    f = closed(-1, 59, 5, 2, 41)
    f = closed(-1, 89, 4, 1, 43)
    f = closed(-1, 99, 6, 3, 47)
    f = lot(1, 9, 6, 3, seed=53); shell(f, 1, "cafe", 10, 13, emit=.6, rng=1.0, back=2.0, strip=(.9, 1, 1))
    f = closed(1, 29, 5, 4, 59)
    f = closed(1, 49, 6, 0, 61)
    f = lot(1, 69, 5, 1, seed=67); shutter(f, -SH, SH); fq(walls, f, -SH - .12, SH + .12, 3.05, GROUND, 0, mat="concrete", col=(.65, .65, .63))
    f = closed(1, 79, 4, 5, 71)
    f = closed(1, 99, 5, 0, 73)

def build_signs():
    # one blade per shop so the walk itself is a directory
    blade(-1, 13.4, 7.6, "先見錶行", "sun", (.03, .12, .08), YELLOW, GREEN, 1, w=1.2)
    blade(1, 23.2, 7.2, "搬屋", "lub", (.10, .10, .30), RED, WHITE, 2, w=1.6, foot="MOVERS", footfont="bow")
    blade(-1, 34.0, 10.8, "入腦", "hei", (.25, .18, .01), YELLOW, RED, 3, w=1.3)
    blade(1, 43.3, 7.9, "無影遮廠", "wen", (.03, .05, .16), WHITE, BLUE, 4, w=1.25)
    blade(-1, 53.4, 7.3, "海味", "sun", (.22, .02, .02), WARM, RED, 5, w=1.7)
    blade(1, 63.6, 7.8, "找換", "gor", (.02, .16, .14), CYAN, YELLOW, 6, w=1.4, foot="CHANGE")
    blade(-1, 73.6, 8.6, "卡拉OK", "gor", (.16, .02, .14), PINK, BLUE, 7, w=1.35)
    blade(-1, 83.4, 7.0, "洋服", "wen", (.12, .10, .07), WHITE, WARM, 8, w=1.35)
    blade(1, 93.4, 7.6, "乾洗", "gor", (.03, .10, .20), CYAN, WHITE, 9, w=1.5)
    # the rest of the street, minding its own business
    pawn(1, 13.6, 7.9, 14)
    blade(1, 5.6, 7.2, "聽日旅館", "gor", (.20, .02, .02), RED, YELLOW, 15, w=1.15, foot="HOTEL")
    across(26.0, 11.8, "四時酒樓", "sun", 1.55, -1.2, 7.4, 2.7, (.18, .02, .02), RED, YELLOW, 16, sub="Four Seasons, all late")
    blade(-1, 23.8, 6.8, "跌打", "wen", (.04, .12, .07), GREEN, WARM, 17, w=1.2)
    blade(1, 33.6, 9.2, "麻雀", "lub", (.02, .14, .08), GREEN, RED, 18, w=1.5)
    blade(-1, 43.8, 6.7, "粥麵", "sun", (.22, .03, .02), YELLOW, RED, 12, w=1.35)
    blade(1, 53.8, 8.6, "冷氣", "hei", (.03, .06, .20), BLUE, CYAN, 19, w=1.3)
    blade(-1, 63.5, 9.6, "遲早旅館", "lub", (.18, .02, .10), PINK, WHITE, 20, w=1.2)
    across(57.0, 12.6, "聽日", "gor", 1.7, 1.6, 4.6, 2.4, (.02, .05, .16), CYAN, PINK, 21)
    blade(1, 74.0, 7.6, "藥房", "hei", (.02, .14, .08), GREEN, WHITE, 22, w=1.35)
    blade(1, 84.0, 9.0, "酒樓", "sun", (.20, .02, .02), RED, YELLOW, 23, w=1.6)
    blade(-1, 94.2, 8.0, "冰室", "lub", (.03, .14, .10), GREEN, WHITE, 24, w=1.3)

    # density is the whole point: the sky over a street like this is mostly somebody's name
    blade(-1, 8.2, 10.6, "茶餐廳", "gor", (.20, .03, .02), WARM, GREEN, 26, w=1.25, reach=1.5)
    blade(1, 18.2, 11.2, "燒臘", "sun", (.20, .02, .02), RED, YELLOW, 27, w=1.7, reach=.9)
    blade(-1, 36.4, 6.0, "士多", "lub", (.02, .10, .18), CYAN, RED, 28, w=1.1)
    blade(1, 28.6, 6.0, "牙醫", "hei", (.04, .10, .16), WHITE, GREEN, 29, w=1.0)
    blade(-1, 38.6, 11.6, "四季理髮"[2:], "gor", (.10, .02, .16), PINK, CYAN, 32, w=1.3, reach=1.2)
    blade(1, 48.6, 11.8, "金行", "sun", (.20, .12, .01), YELLOW, RED, 33, w=1.8, reach=.7)
    across(40.6, 9.6, "糖水", "wen", 1.1, -1.9, 2.9, 1.7, (.02, .12, .10), GREEN, WARM, 34)
    blade(-1, 58.6, 6.2, "藥房", "hei", (.02, .13, .07), GREEN, WHITE, 35, w=1.1)
    blade(1, 68.6, 10.9, "酒樓", "lub", (.18, .02, .03), WARM, PINK, 36, w=1.5, reach=1.0)
    blade(-1, 78.4, 11.0, "夜茶", "sun", (.03, .10, .08), GREEN, YELLOW, 37, w=1.5, reach=.9)
    across(71.4, 13.0, "未卜先知", "hei", .95, .8, 4.6, 1.6, (.03, .03, .14), BLUE, WHITE, 38)
    blade(1, 78.8, 6.1, "補習", "gor", (.16, .10, .01), YELLOW, GREEN, 39, w=1.05)
    blade(-1, 89.2, 6.4, "桑拿", "gor", (.02, .06, .16), CYAN, WHITE, 40, w=1.05)

def build_ground():
    for k in range(-1, 12):
        y0, y1 = k * 10, k * 10 + 10
        ground.quad((-KERB, y0, 0), (KERB, y0, 0), (KERB, y1, 0), (-KERB, y1, 0), mat="asphalt")
        for s in (-1, 1):
            a, b = sorted((s * KERB, s * (XF + .05)))
            ground.quad((a, y0, KH), (b, y0, KH), (b, y1, KH), (a, y1, KH), mat="pavers")
            q = [(s * KERB, y0, 0), (s * KERB, y1, 0), (s * KERB, y1, KH), (s * KERB, y0, KH)]
            walls.quad(*(q if s < 0 else reversed(q)), mat="concrete", col=(.8, .8, .8))
            for x in (s * (KERB - .18), s * (KERB - .28)):   # double yellow
                ground.quad((x - .035, y0, .004), (x + .035, y0, .004), (x + .035, y1, .004), (x - .035, y1, .004), col=(.75, .55, .05), dens=4)
        for x in (-.5335, .5335):
            ground.quad((x - .035, y0, .006), (x + .035, y0, .006), (x + .035, y1, .006), (x - .035, y1, .006), col=(.50, .52, .55), dens=4)
            ground.quad((x + .04, y0, .005), (x + .085, y0, .005), (x + .085, y1, .005), (x + .04, y1, .005), col=(.02, .02, .02), dens=4)
    # crossing at the door, and what is painted on every crossing in the city
    for k in range(7):
        x = -3.0 + k * 1.0; ground.quad((x - .25, 2.0, .007), (x + .25, 2.0, .007), (x + .25, 4.6, .007), (x - .25, 4.6, .007), col=(.80, .80, .76), dens=8)
    paint = lambda t, font, size, cx, cy: glyph_paint(t, font, size, cx, cy)
    paint("望右", "hei", .62, -2.35, 1.30); paint("LOOK RIGHT", "jost", .34, -2.35, .72)
    paint("望左", "hei", .62, 2.35, 1.30); paint("LOOK LEFT", "jost", .34, 2.35, .72)
    for y in range(6, 104, 7):
        for x in (-2.95, 2.95):
            ground.quad((x - .22, y, .006), (x + .22, y, .006), (x + .22, y + .45, .006), (x - .22, y + .45, .006), col=(.10, .10, .10), dens=6)
            for q in range(6): ground.quad((x - .20 + q*.07, y + .04, .008), (x - .17 + q*.07, y + .04, .008), (x - .17 + q*.07, y + .41, .008), (x - .20 + q*.07, y + .41, .008), col=(.01, .01, .01), dens=1)

def glyph_paint(text, font, size, cx, cy):
    G = GL[font]; tot = sum(G[c]["a"] for c in text) * size; cur = cx - tot / 2
    for c in text:
        ground.fill(G[c]["c"], lambda x, y: (cur + x * size, cy + y * size * 1.25, .009), col=(.82, .82, .78))
        cur += G[c]["a"] * size

def railing(s, y0, y1):
    x = s * (KERB + .18); n = max(1, round((y1 - y0) / 1.6)); g = (.42, .44, .45)
    for k in range(n + 1): walls.tube([(x, y0 + (y1-y0)*k/n, KH), (x, y0 + (y1-y0)*k/n, 1.12)], .028, col=g, sides=5)
    for z in (1.10, .38): walls.tube([(x, y0, z), (x, y1, z)], .022, col=g, sides=5)
    for k in range(int((y1 - y0) / .16)): walls.tube([(x, y0 + .08 + k*.16, .38), (x, y0 + .08 + k*.16, 1.10)], .008, col=g, sides=3, dens=.5)

def lamp(s, y):
    x = s * (KERB + .35)
    walls.cyl((x, y, KH), (x, y, 9.2), .09, r2=.055, sides=8, col=(.45, .47, .48))
    walls.tube([(x, y, 9.2), (x - s*.5, y, 9.7), (x - s*1.7, y, 9.8)], .04, col=(.45, .47, .48), sides=5)
    walls.box((x - s*1.9, y, 9.78), (.7, .26, .12), col=(.4, .4, .4)); walls.box((x - s*1.9, y, 9.71), (.55, .20, .02), col=(1, .72, .38), emit=8, sid=31, faces="z")

def build_furniture():
    for s, a, b in ((-1, 14.6, 23.4), (-1, 34.6, 43.4), (-1, 54.6, 63.4), (-1, 85.0, 94), (1, 5.4, 13.4), (1, 24.6, 33.4), (1, 44.6, 53.4), (1, 64.6, 83.4), (1, 94.6, 104)):
        railing(s, a, b)
    for s, y in ((-1, 14.2), (1, 34.3), (-1, 54.2), (1, 74.4), (-1, 95.0)): lamp(s, y)
    for s, y in ((1, 24.3), (-1, 44.0), (1, 64.2), (-1, 84.6)):       # litter bins, orange, always
        x = s * (KERB + .45); O, P = (.80, .20, .02), (.24, .06, .26); C = lambda a, b, r, r2, c, **k: walls.cyl((x, y, a), (x, y, b), r, r2=r2, sides=14, col=c, **k)
        C(KH, .20, .235, .235, (.02, .02, .02)); C(.20, .80, .25, .265, O); C(.80, .815, .265, .285, dim(O, .7)); C(.815, .875, .285, .285, (.035, .035, .035)); C(.875, .90, .285, .27, dim(O, .7)); C(.90, 1.10, .27, .27, O); C(1.10, 1.13, .295, .295, P); C(1.13, 1.25, .295, .16, P); C(1.25, 1.27, .16, .16, (.05, .05, .05), cap=True)
        for a in range(4):      # a mouth on every side, and the white band somebody has already stuck a card over
            t = math.pi / 2 * a + .2; e, u = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0)); o = Vector((x, y, 0)) + e * .276; Q = lambda w, z0, z1, c, d=0.0: walls.quad(*[o + e * d + u * i * w + Vector((0, 0, z)) for i, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))], col=c, dens=6)
            Q(.115, .925, 1.065, (.012, .012, .012)); Q(.10, .46, .66, (.62, .62, .58), -.012)
    for s, y in ((-1, 4.6), (1, 45.4), (-1, 95.6)):                    # street name plates
        x = s * (KERB + .35); f = frame((x, y, 0), (1, 0, 0), (0, 1, 0))
        for q in (-.55, .55): walls.tube([f(q, KH), f(q, 1.0)], .025, col=(.4, .4, .4))
        fbox(walls, f, -.62, .62, .62, .99, -.02, .02, col=(.9, .9, .9)); fq(walls, f, -.62, .62, .62, .99, -.025, mat="misc", uv=(0, 1 - 190/1024, 640/1024, 1), emit=.05)
        fk = frame((x, y, 0), (-1, 0, 0), (0, -1, 0)); fq(walls, fk, -.62, .62, .62, .99, -.025, mat="misc", uv=(0, 1 - 190/1024, 640/1024, 1), emit=.05)
    # tram wire, its span wires, and the other wires that nobody can account for
    for x in (-.05, ): walls.tube([(x, y, 5.75 - .10 * math.sin(math.pi * ((y % 20) / 20))) for y in range(-2, 110, 4)], .012, col=(.05, .05, .05), sides=3, dens=.5)
    for y in range(8, 108, 20): walls.tube([(-XF, y, 6.5), (-2, y, 5.95), (0, y, 5.85), (2, y, 5.95), (XF, y, 6.5)], .010, col=(.05, .05, .05), sides=3, dens=.5)
    rg = random.Random(9)
    for q in range(16):
        y = rg.uniform(4, 100); a, b = rg.uniform(7, 17), rg.uniform(7, 17); y2 = y + rg.uniform(-6, 6)
        walls.tube([(-XF + 12.4 * t, y + (y2 - y) * t, a + (b - a) * t - 1.4 * math.sin(math.pi * t)) for t in [k / 8 for k in range(9)]], .009, col=(.03, .03, .03), sides=3, dens=.3)
    # static clutter by the shutters: bags, crates, foam boxes
    for s, y, n in ((-1, 18.2, 5), (1, 28.5, 6), (1, 48.4, 7), (-1, 58.2, 5), (1, 78.6, 6), (-1, 88.5, 5), (-1, 98, 4), (1, 99, 4)):
        for q in range(n):
            f = side(s, y); h = rg.uniform(-2.6, 2.6); sz = rg.uniform(.35, .6); c = rg.choice((0, 1, 2, 3))
            clutter.heap(walls, f(h, KH, -.45), sz, math.pi / 2 + rg.uniform(-.4, .4), random.Random(int(sz * 1e6) + c))

def build_ends():
    # near end: the cafe we came out of
    f = frame((0, 0, 0), (-1, 0, 0), (0, -1, 0))
    facade(f, 13.0, 4, STYLES[4], 101, bays=5)
    fascia(f, 9, -3.6, 3.6, 10, z0=3.0, z1=4.05)
    for a, b in ((-6.4, -1.12), (1.12, 6.4)):
        for h0, h1, z0, z1, m, c in ((a, b, 0, .85, "mosaic", (.45, .75, .55)), (a, b, 2.55, GROUND, "concrete", (.8, .8, .75))): fq(walls, f, h0, h1, z0, z1, 0, mat=m, col=c)
        mid = (a + b) / 2; g0, g1 = (max(a, mid - 2.1), min(b, mid + 2.1))
        fq(walls, f, a, g0, .85, 2.55, 0, mat="mosaic", col=(.45, .75, .55)); fq(walls, f, g1, b, .85, 2.55, 0, mat="mosaic", col=(.45, .75, .55))
        fq(walls, f, g0, g1, .85, 2.55, .12, mat="cafe", uv=(.05, .28, .95, .88), emit=1.0, sid=10)
        for q in range(4): fbox(walls, f, g0 + (g1-g0)*q/3 - .03, g0 + (g1-g0)*q/3 + .03, .85, 2.55, 0, .1, col=(.55, .56, .55))
    fq(walls, f, -1.12, 1.12, 2.45, GROUND, 0, mat="mosaic", col=(.45, .75, .55))
    canopy(f, -6.4, 6.4, z=GROUND + .02, d=-1.1)
    # inside face of the same wall, seen for the first ten seconds only
    g = frame((0, -.24, 0), (1, 0, 0), (0, 1, 0))
    for a, b in ((-3.4, -1.12), (1.12, 3.4)):
        fq(walls, g, a, b, 0, 1.25, 0, mat="mosaic", col=(.35, .68, .48), dens=10); fq(walls, g, a, b, 1.25, 3.4, 0, mat="mosaic", col=(1, 1, .92), dens=10)
        fbox(walls, g, a, b, 1.24, 1.30, -.02, 0, col=(.3, .2, .1))
    fq(walls, g, -1.12, 1.12, 2.45, 3.4, 0, mat="mosaic", col=(1, 1, .92), dens=10)
    for h in (-1.12, 1.12):
        q = [(h, -.24, 0), (h, 0, 0), (h, 0, 2.45), (h, -.24, 2.45)]; walls.quad(*(q if h < 0 else reversed(q)), col=(.55, .56, .55))
    walls.quad((-1.12, 0, 2.45), (1.12, 0, 2.45), (1.12, -.24, 2.45), (-1.12, -.24, 2.45), col=(.5, .5, .5))
    ground.quad((-3.4, -4, .003), (3.4, -4, .003), (3.4, -.0, .003), (-3.4, -.0, .003), mat="mosaic", col=(.5, .5, .48))
    # far end: the street stops at a hotel that is always tomorrow
    f = frame((0, 114, 0), (1, 0, 0), (0, 1, 0))
    facade(f, 32, 9, STYLES[0], 103, bays=12)
    for q in range(5): fbox(walls, f, -12.5 + q*5.2, -8.2 + q*5.2, KH, 3.2, 0, .1, faces="f", mat="shutter");
    fq(walls, f, -16, 16, 0, GROUND, .1, mat="concrete"); SIGNS.append([25, [0, 15, -113], [1, .4, .1], 10])
    for a, b in ((-24, -8), (-8, 8), (8, 24)): ground.quad((a, 104, .001), (b, 104, .001), (b, 114, .001), (a, 114, .001), mat="asphalt")
    for a, b in ((-24, -KERB), (KERB, 24)): ground.quad((a, 0, .001), (b, 0, .001), (b, 4, .001), (a, 4, .001), mat="asphalt")
    for sx, sy, yy in ((-1, 1, 2.0), (1, -1, 109.0)):     # the tram comes in from one side street and leaves by the other
        f2 = frame((sx * 20, yy, 0), (0, -sx, 0), (sx, 0, 0)); facade(f2, 14, 6, STYLES[2 if sx < 0 else 5], 201 + sx, bays=6); fq(walls, f2, -7, 7, 0, GROUND, 0, mat="shutter")
        f3 = frame((-sx * (XF + .4), yy, 0), (0, sx, 0), (-sx, 0, 0)); facade(f3, 9.5, 5, STYLES[1], 211 + sx, bays=4); fq(walls, f3, -4.8, 4.8, 0, GROUND, 0, mat="shutter")
    walls.box((0, 113.6, 15), (9.0, .3, 3.0), col=(.14, .02, .02), emit=.05, sid=25)
    a = lambda x, v, o=0: Vector((x, 113.45 - o, 15 + v))
    glyph_tubes("聽日旅館", "sun", 1.9, lambda x, v, o=0: a(x, v + .1, o), RED, 25, painted=(1, .8, .5), r=.034); ring(a, 8.8, 2.8, YELLOW, 25, r=.03)
    # towers: public housing in the rain, every window somebody
    rg = random.Random(5)
    for q in range(26):
        if q < 12: x, y = rg.uniform(-60, 60), rg.uniform(135, 200)
        else: x, y = rg.choice([-1, 1]) * rg.uniform(34, 70), rg.uniform(-10, 120)
        w, d, h = rg.uniform(12, 20), rg.uniform(10, 16), rg.uniform(38, 105)
        t = rg.uniform(.3, .55); c = (t, t * .97, t * 1.05)
        for dx, dy, ww, F in ((0, -d/2, w, "y"), (-w/2, 0, d, "x"), (w/2, 0, d, "X"), (0, d/2, w, "Y")):
            nu, nv = max(1, round(ww / 9)), max(2, round(h / 5.5)); du = rg.randint(0, 3) / 4
            for e in range(4):
                z0, z1 = h * e / 4, h * (e + 1) / 4
                p = {"y": ((-w/2, -d/2), (w/2, -d/2)), "Y": ((w/2, d/2), (-w/2, d/2)), "x": ((-w/2, d/2), (-w/2, -d/2)), "X": ((w/2, -d/2), (w/2, d/2))}[F]
                du = rg.randint(0, 3) / 4
                walls.quad((x + p[0][0], y + p[0][1], z0), (x + p[1][0], y + p[1][1], z0), (x + p[1][0], y + p[1][1], z1), (x + p[0][0], y + p[0][1], z1),
                           mat="windows", col=c, emit=.50, sid=30, dens=.05, uv=(du, 0, du + nu, nv / 4))


# ------------------------------------------------------------------ things that move

def stool_mesh():
    m = Mesh("stool", False); c = (.82, .05, .04)
    m.cyl((0, 0, .20), (0, 0, .235), .165, r2=.15, sides=14, col=c, cap=True)
    m.cyl((0, 0, .15), (0, 0, .20), .17, sides=14, col=(.70, .04, .03))
    for q in range(4):
        a = math.tau * (q + .5) / 4; m.cyl((.19*math.cos(a), .19*math.sin(a), -.235), (.13*math.cos(a), .13*math.sin(a), .17), .026, r2=.034, sides=5, col=c)
    m.tube([(.165*math.cos(math.tau*k/12), .165*math.sin(math.tau*k/12), -.08) for k in range(12)], .012, col=c, closed=True)
    return grounded(m, .235, reach=.2)

def box_mesh(name, w, d, h, tint=(1, 1, 1)):
    m = Mesh(name, False); k = tuple(a * b for a, b in zip((.60, .41, .24), tint))
    m.box((0, 0, 0), (w, d, h), col=k)
    e = .003; t = (.74, .60, .40)
    m.box((0, 0, h/2 + e/2), (w + e, .07, e), col=t); m.box((0, 0, h/2 - .06), (w + 2*e, .07, .12), col=t, faces="xX")
    m.box((0, 0, -h/2 + .05), (w + e, d + e, .012), col=tuple(v * .8 for v in k), faces="xXyY")
    for s in (-1, 1): m.box((0, s * (d/2 + e/2), h * .22), (.10, e, .035), col=(.12, .08, .05), faces="yY")
    return m

def grounded(m, h, **k):
    """extras.settle, for a mesh whose origin is its middle, h above the ground."""
    from extras import settle
    m.P = [(x, y, z + h) for x, y, z in m.P]; settle(m, **k); m.P = [(x, y, z - h) for x, y, z in m.P]; return m

def bag_mesh():
    """Red, white and blue, woven, indestructible, full."""
    m = Mesh("bag", False); w, d, h = .62, .36, .46; ring, n = [], 0; S = [(.66, .05, .05), (.78, .78, .76), (.06, .13, .42), (.78, .78, .76)]
    def side(p, q, k): return [Vector(p).lerp(Vector(q), i / k) for i in range(k)]
    ring = side((-w/2, -d/2), (w/2, -d/2), 13) + side((w/2, -d/2), (w/2, d/2), 7) + side((w/2, d/2), (-w/2, d/2), 13) + side((-w/2, d/2), (-w/2, -d/2), 7); n = len(ring)
    def at(j, t): p = ring[j % n]; b = 1 + .07 * math.sin(math.pi * t) + .010 * math.sin(j * 2.1 + t * 7); k = (.94 + .06 * min(1, t * 6)) * b; return (p.x * k, p.y * k * (1 - .34 * max(0, t - .62) / .38), -h/2 + h * t + (.012 * math.sin(j * 1.7) if t > .9 else 0))
    T = (0, .12, .40, .70, .90, 1.0)
    for a, b in zip(T, T[1:]):
        for j in range(n): m.quad(at(j, a), at(j + 1, a), at(j + 1, b), at(j, b), col=S[j % 4] if j % 2 else tuple(v * .97 for v in S[j % 4]))
    for j in range(13): m.quad(at(j, 1), at(j + 1, 1), at(32 - j, 1), at(33 - j, 1), col=S[j % 4])
    m.box((0, 0, h/2 + .004), (w * .96, .018, .010), col=(.05, .05, .06), faces="xXyYZ"); m.box((w * .36, -.006, h/2 + .010), (.03, .012, .008), col=(.6, .55, .4))
    for s in (-1, 1):
        for x in (-.13, .13): m.box((x, s * (d/2 * 1.045), .02), (.034, .008, h * .86), col=(.60, .05, .05), faces="xXyYZ")
        m.tube([(-.13, s*.125, h/2 - .03), (-.115, s*.115, h/2 + .06), (-.05, s*.10, h/2 + .10), (.05, s*.10, h/2 + .10), (.115, s*.115, h/2 + .06), (.13, s*.125, h/2 - .03)], .012, col=(.60, .05, .05), sides=5)
    m.quad((-w/2, d/2, -h/2), (w/2, d/2, -h/2), (w/2, -d/2, -h/2), (-w/2, -d/2, -h/2), col=(.2, .2, .2))
    return grounded(m, h/2, reach=.25)

def trolley_mesh():
    m = Mesh("trolley", False); g = (.55, .60, .66)
    for x in (-.19, .19): m.tube([(x, .10, -.55), (x, .06, .50), (x*.8, -.02, .60)], .018, col=g, sides=5)
    for z in (-.35, -.05, .25, .52): m.tube([(-.19, .085 - z*.03, z), (.19, .085 - z*.03, z)], .014, col=g, sides=4)
    m.box((0, -.06, -.58), (.42, .30, .02), col=g)
    for x in (-.24, .24): m.cyl((x - .025, .16, -.48), (x + .025, .16, -.48), .12, sides=12, col=(.04, .04, .04), cap=True)
    return m

def crate_mesh():
    """A bottle crate: ribbed, with a hand hole at each end and a grid inside."""
    from extras import bev
    m = Mesh("crate", False); c = (.035, .13, .40); w, d, h = .46, .34, .28
    for z, hh, o in ((-h/2 + .055, .11, 0), (h/2 - .035, .07, .006)):
        for s in (-1, 1): bev(m, (0, s*d/2, z), (w + 2*o, .018 + o, hh), .004, c); bev(m, (s*w/2, 0, z), (.018 + o, d + 2*o, hh), .004, c)
    for q in range(7):
        x = -w/2 + w*q/6
        for s in (-1, 1): m.box((x, s*(d/2 + .003), 0), (.022, .020, h*.96), col=c, faces="xXyY")
    for q in range(5):
        y = -d/2 + d*q/4
        for s in (-1, 1):
            if q != 2: m.box((s*(w/2 + .003), y, 0), (.020, .022, h*.96), col=c, faces="xXyY")
    for s in (-1, 1): m.box((0, s*(d/2 + .0125), -h/2 + .056), (w*.52, .002, .066), col=(.66, .64, .56), faces="yY")
    for x in (-w/6, w/6): m.box((x, 0, -.02), (.008, d - .02, h*.62), col=tuple(v * .6 for v in c), faces="xXZ")
    m.box((0, 0, -.02), (w - .02, .008, h*.62), col=tuple(v * .6 for v in c), faces="yYZ"); m.box((0, 0, -h/2 + .01), (w, d, .02), col=tuple(v * .6 for v in c))
    return grounded(m, h/2, reach=.2)

def bottle_mesh():
    m = Mesh("bottle", False); c = (.05, .32, .14)
    prof = [(0, .036), (.02, .038), (.15, .038), (.20, .022), (.27, .014), (.285, .017), (.30, .017)]
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]): m.cyl((0, 0, z0 - .15), (0, 0, z1 - .15), r0, r2=r1, sides=9, col=c, sid=6)      # 6 is glass, to the shader that asks (js/stops/shifters.js)
    m.cyl((0, 0, -.10), (0, 0, -.02), .0392, sides=9, col=(.85, .80, .62)); return m

def shard_mesh():
    m = Mesh("shard", False); a, b, c = (-.03, -.02, 0), (.035, -.015, .006), (-.005, .04, -.004)
    m.quad(a, b, c, c, col=(.35, .9, .55)); m.quad(c, b, a, a, col=(.35, .9, .55)); return m

def ball(m, c, r, col, seg=12, rings=8, emit=0):
    r = (r, r, r) if not hasattr(r, "__len__") else r
    P = lambda i, j: (c[0] + r[0]*math.sin(math.pi*j/rings)*math.cos(math.tau*i/seg), c[1] + r[1]*math.sin(math.pi*j/rings)*math.sin(math.tau*i/seg), c[2] - r[2]*math.cos(math.pi*j/rings))
    def N(i, j):
        v = Vector((math.sin(math.pi*j/rings)*math.cos(math.tau*i/seg)/r[0], math.sin(math.pi*j/rings)*math.sin(math.tau*i/seg)/r[1], -math.cos(math.pi*j/rings)/r[2])); v.normalize(); return tuple(v)
    for j in range(rings):
        for i in range(seg): m.quad(P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1), col=col, emit=emit, normals=[N(i, j), N(i+1, j), N(i+1, j+1), N(i, j+1)], uv=[(.5, .5)]*4)

def door_mesh():
    """One leaf, hinged at x=0, opening edge at x=1.10. Aluminium, a steel push plate, a rubber seal."""
    m = Mesh("door", False); A = (.62, .64, .65); W, H = 1.10, 2.42
    for (x, z, w, h) in ((.045, H/2, .09, H), (W - .045, H/2, .09, H), (W/2, .10, W, .20), (W/2, H - .05, W, .10)): m.box((x, 0, z), (w, .055, h), col=A)
    m.box((W + .004, 0, H/2), (.012, .03, H), col=(.03, .03, .03))
    for s in (-1, 1): m.box((W/2, s*.055, 1.02), (W - .16, .03, .045), col=(.75, .77, .78));
    for s in (-1, 1):
        for x in (.12, W - .12): m.box((x, s*.04, 1.02), (.03, .04, .045), col=(.6, .6, .6))
    return m

def clock_mesh():
    m = Mesh("clock", False); n = 40
    m.cyl((0, .10, 0), (0, -.10, 0), .62, sides=n, col=(.10, .10, .10))
    for s in (-1, 1):
        for k in range(n):
            a, b = math.tau*k/n, math.tau*(k+1)/n; q = [(0, s*.10, 0), (.60*math.cos(a), s*.10, .60*math.sin(a)), (.60*math.cos(b), s*.10, .60*math.sin(b))]
            if s > 0: q = [q[0], q[2], q[1]]
            m.quad(q[0], q[1], q[2], q[2], col=(1, .97, .88), emit=1.1)
        for k in range(12):
            a = math.tau*k/12; L0 = .44 if k % 3 == 0 else .50; m.box((.525*math.cos(a), s*.108, .525*math.sin(a)), (.03, .012, .03) if k % 3 else (.055, .012, .055), col=(.05, .05, .05))
    return m

def hand_mesh(name, L0, w, col):
    m = Mesh(name, False)
    for s in (-1, 1): m.box((0, s*.118, L0*.42), (w, .008, L0*1.16), col=col)
    return m

def fish_mesh():
    m = Mesh("fish", False); c = (.72, .58, .38); prof = [(-.26, .005, .01), (-.20, .03, .06), (-.08, .035, .085), (.08, .028, .07), (.20, .012, .025), (.24, .006, .05), (.30, .003, .075)]
    for (x0, a0, b0), (x1, a1, b1) in zip(prof, prof[1:]):
        for k in range(8):
            q0, q1 = math.tau*k/8, math.tau*(k+1)/8; m.quad((x0, a0*math.cos(q0), b0*math.sin(q0)), (x1, a1*math.cos(q0), b1*math.sin(q0)), (x1, a1*math.cos(q1), b1*math.sin(q1)), (x0, a0*math.cos(q1), b0*math.sin(q1)), col=c)
    for s in (-1, 1): ball(m, (-.21, s*.028, .015), .010, (.05, .04, .03), 6, 4)
    return m

from actors import ACTORS
from cats import SHIFTERS
PROPS = lambda: [*extras(), stool_mesh(), box_mesh("boxA", .56, .42, .40), box_mesh("boxB", .40, .36, .32, (1.08, 1.05, 1.0)), box_mesh("boxC", .74, .50, .54, (.92, .92, .95)),
                 bag_mesh(), trolley_mesh(), crate_mesh(), bottle_mesh(), shard_mesh(), *SHIFTERS(GL), *ACTORS(), door_mesh(),
                 clock_mesh(), hand_mesh("hourhand", .30, .045, (.03, .03, .03)), hand_mesh("minhand", .46, .03, (.03, .03, .03)), hand_mesh("sechand", .50, .012, (.8, .03, .02)), fish_mesh()]


def extras():
    try: import extras as X; return X.EXTRAS()
    except ImportError: return []

# ------------------------------------------------------------------ run

if PROPSONLY: props = PROPS(); print("props", {m.name: m.n // 4 for m in props}); os.makedirs(OUT, exist_ok=True); write_pack(OUT + "/props.bin", [(m, None, {}) for m in props]); sys.exit()
build_ground(); build_shops(); build_fillers(); build_signs(); build_furniture(); build_ends()
billboard = Mesh("billboard", False); f = side(-1, 29)
fq(billboard, f, -4.25, 4.25, 4.85, 8.45, -.96, uv=(0, 0, 1, 1), emit=1, sid=3)
props = PROPS()
for m in (ground, walls, relief, neon): print(f"{m.name}: {m.n // 4} quads")
print("props", {m.name: m.n // 4 for m in props})

SIZE = 1024 if QUICK else 2048
uvs, scale, fillr = pack_fit([ground, walls], SIZE)
print("lightmap scale", round(scale, 3), "fill", round(fillr, 3))
os.makedirs(OUT, exist_ok=True)
n = write_pack(OUT + "/street.bin", [(ground, uvs[0], {}), (walls, uvs[1], {}), (relief, None, {}), (neon, None, {}), (billboard, None, {})])
print("street raw MB", n / 1e6, "gz", os.path.getsize(OUT + "/street.bin") / 1e6)
n = write_pack(OUT + "/props.bin", [(m, None, {}) for m in props]); print("props gz", os.path.getsize(OUT + "/props.bin") / 1e6)

json.dump(dict(signs=SIGNS, shops=[[sid, [s_ * 6.0, 3.6, -y_]] for sid, s_, y_ in ((1,-1,9),(2,1,19),(3,-1,29),(4,1,39),(5,-1,49),(6,1,59),(7,-1,69),(8,-1,79),(9,1,89),(10,0,0),(12,-1,39),(13,1,9))]), open(OUT + "/street.json", "w"))
import bake
bake.run(WORK, OUT, dict(ground=(ground, uvs[0]), walls=(walls, uvs[1]), relief=(relief, None), neon=(neon, None), billboard=(billboard, None)), SIZE, QUICK, NOBAKE)
