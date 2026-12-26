"""Sin Kin Street, built from code. See kit.py for conventions.
blender -b -P tools/blender/street.py -- <workdir> <outdir> [--quick] [--nobake]"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from kit import *

ARGS = sys.argv[sys.argv.index("--") + 1:]
WORK, OUT = ARGS[0], ARGS[1]
QUICK, NOBAKE = "--quick" in ARGS, "--nobake" in ARGS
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
    bat = []
    n = 40
    for k in range(n + 1):
        t = -1 + 2 * k / n; bat.append((1.35 * t, 0.85 + 0.30 * math.cos(t * math.pi * 1.5) * (1 - .25 * abs(t)) - .10 * abs(t)))
    for k in range(n + 1):
        t = 1 - 2 * k / n; bat.append((1.35 * t * .98, 0.28 + 0.16 * abs(math.sin(t * math.pi * 1.5)) + .12 * abs(t)))
    coin = [(1.02 * math.cos(q), -0.72 + 1.02 * math.sin(q)) for q in [math.tau * k / 28 for k in range(28)]]
    walls_poly = lambda pts, col: None
    for i, a in enumerate(faces_y(cx, y, z, 0.22)):
        for shape, col in ((bat, (.05, .20, .10)), (coin, (.35, .03, .03))):
            walls.fill([shape], lambda x, v: a(x, v, 0), col=col, emit=.12, sid=sid)
        for pts, col, k in ((bat, GREEN, 1.0), (coin, RED, 1.0)):
            neon.tube([a(x, v, .05) for x, v in pts], .024, col=col, emit=1, closed=True, sid=sid)
            mx, mv = sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)
            neon.tube([a(mx + (x-mx)*.92, mv + (v-mv)*.90, .05) for x, v in pts], .014, col=col, emit=1, closed=True, sid=sid)
        glyph_tubes("押", "sun", 1.15, lambda x, v, o=0: a(x, v - .70, o), YELLOW, sid, painted=(1, .85, .4), r=.024)
        glyph_tubes("遲早", "sun", .42, lambda x, v, o=0: a(x, v + .62, o), WARM, sid, r=.013)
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
                fbox(walls, f, x - .36, x + .36, zz, zz + .44, -.42, 0, col=(g, g, g * .93), mat="concrete")
                for q in range(5): fq(walls, f, x - .30, x + .30, zz + .06 + q * .07, zz + .09 + q * .07, -.425, col=(.05, .05, .05), dens=2)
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
                    fcyl(walls, f, (hh, zb - .10, -.3), (hh, zb + .12, -.3), rr, r2=rr * 1.2, sides=6, col=(.55, .25, .14))
                    for t in range(5):
                        an = rg.uniform(0, 6.28); walls.quad(f(hh, zb + .1, -.3), f(hh + .16*math.cos(an), zb + .32, -.3 + .16*math.sin(an)), f(hh + .06, zb + .52, -.3), f(hh, zb + .1, -.3), col=(.10, .30, .10), dens=1)
            elif rg.random() < .30:  # washing on a pole
                zz = zb - .10
                walls.tube([f(a - .2, zz, -.10), f(c + .3, zz + .05, -1.05)], .016, col=(.6, .5, .3), sides=4)
                for q in range(rg.randint(2, 5)):
                    t = (q + .6) / 5.5; hh = a - .2 + (wd + .5) * t; dd = -.10 - .95 * t; ww = .24; col = rg.choice(CLOTHES)
                    walls.quad(f(hh - ww, zz - .62, dd + .05), f(hh + ww, zz - .60, dd - .05), f(hh + ww, zz, dd - .04), f(hh - ww, zz, dd + .04), col=col, dens=6)
                    walls.quad(f(hh + ww, zz - .60, dd - .04), f(hh - ww, zz - .62, dd + .06), f(hh - ww, zz, dd + .05), f(hh + ww, zz, dd - .03), col=col, dens=6)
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

def depth_grid(name, nx=48, nz=32):
    im = bpy.data.images.load(f"{WORK}/depth/{name}.png"); w, h = im.size
    a = np.array(im.pixels[:]).reshape(h, w, 4)[:, :, 0]
    im.colorspace_settings.name = "Non-Color"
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
def shell(f, name, row, sid, emit=1.15, rng=1.5, back=2.6, zt=3.12, strip=(.9, 1, .95), flip=False):
    """Opening, photographic relief behind it, floor lip, fascia and a tube along the lintel."""
    interior(f, name, -SH, SH, KH, zt + .35, back, rng, emit, sid, flip)
    walls.quad(f(-SH, KH, 0), f(-SH, KH, back), f(-SH, zt, back), f(-SH, zt, 0), mat="mosaic", col=(.72, .74, .70))
    walls.quad(f(SH, KH, back), f(SH, KH, 0), f(SH, zt, 0), f(SH, zt, back), mat="mosaic", col=(.72, .74, .70))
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
    shell(f, "watch", 0, 1, emit=1.25, rng=.9, back=1.5, strip=(.8, 1, .95))
    fbox(walls, f, -SH + .1, .9, KH, .85, -.35, .3, mat="white", col=(.04, .16, .11))          # display bench
    fbox(walls, f, -SH + .1, .9, .85, .90, -.38, .3, col=(.75, .6, .25))
    for r in range(3):
        for q in range(18):
            h = -SH + .32 + q * .20; d = -.24 + r * .17; z = .93 + r * .05
            fbox(walls, f, h - .035, h + .035, z, z + .10, d, d + .05, faces="flrt", col=(.85, .82, .75), emit=.15, dens=2, sid=1)
            fq(walls, f, h - .028, h + .028, z + .02, z + .08, d - .003, col=(.95, .97, 1) if (q * r) % 3 else (.9, .7, .2), emit=.5, dens=1, sid=1)
    # 2 Movers, right
    f = lot(1, 19, 6, 1, seed=5)
    shell(f, "movers", 1, 2, emit=1.2, rng=1.5, back=2.4, strip=(.75, 1, .8))
    # 3 Pushers, left: the office is dull, the billboard over it is not
    f = lot(-1, 29, 6, 3, seed=8)
    shell(f, "office", 2, 3, emit=1.0, rng=1.3, back=2.3, strip=(1, .95, .5))
    fbox(walls, f, -4.35, 4.35, 4.75, 8.55, -.95, -.35, faces="lrtbk", col=(.16, .16, .17))
    for h in (-3.6, -1.2, 1.2, 3.6):
        walls.tube([f(h, 8.5, -.9), f(h, 9.1, -1.7)], .03, col=(.2, .2, .2)); fbox(walls, f, h - .2, h + .2, 9.02, 9.14, -1.85, -1.6, col=(1, .95, .8), emit=4, sid=3)
    # 4 Shadows, right
    f = lot(1, 39, 5, 2, seed=11)
    shell(f, "umbrella", 3, 4, emit=1.25, rng=1.4, back=2.4, strip=(1, .7, .35))
    # 5 Sniffs, left
    f = lot(-1, 49, 5, 4, seed=13)
    shell(f, "seafood", 4, 5, emit=1.2, rng=1.5, back=2.3, strip=(1, .75, .4))
    for q in range(5):       # trays that spill onto the pavement
        h = -2.45 + q * 1.22
        walls.quad(f(h - .55, .62, -1.15), f(h + .55, .62, -1.15), f(h + .55, .95, -.2), f(h - .55, .95, -.2), mat="seafood", uv=(.04 + q*.19, .02, .20 + q*.19, .20), emit=.35, sid=5)
        fbox(walls, f, h - .57, h + .57, .50, .66, -1.2, -1.14, col=(.40, .26, .14)); fbox(walls, f, h - .5, h + .5, KH, .55, -1.05, -.2, col=(.75, .73, .70))
        if q < 3: fbox(walls, f, h - .02, h + .38, .98, 1.27, -.22, -.21, faces="fk", mat="misc", uv=(850/1024, 1 - (q*140 + 130)/1024, 1, 1 - q*140/1024), emit=.4, sid=5)
    for h in (-1.6, .4, 2.2): # red market lamps
        fcyl(walls, f, (h, 2.10, -.75), (h, 2.32, -.75), .24, r2=.06, sides=12, col=(.9, .06, .04), emit=.9, sid=5)
        fcyl(walls, f, (h, 2.06, -.75), (h, 2.14, -.75), .06, sides=6, col=(1, .8, .5), emit=8, sid=5, cap=True)
        walls.tube([f(h, 2.32, -.75), f(h, 3.1, -.75)], .008, col=(.1, .1, .1), sides=3)
    # 6 Shifters, right
    f = lot(1, 59, 7, 5, seed=17)
    shell(f, "money", 5, 6, emit=1.1, rng=1.1, back=1.9, strip=(.7, 1, .9))
    fbox(walls, f, -.80, .80, 1.90, 2.95, .30, .42, col=(.08, .08, .08)); fq(walls, f, -.78, .78, 1.92, 2.93, .295, mat="misc", uv=(0, 1 - 620/1024, 640/1024, 1 - 200/1024), emit=1.7, sid=6)
    fbox(walls, f, -1.62, 1.62, KH, .88, -1.36, -.72, mat="white", col=(.42, .03, .03)); fbox(walls, f, -1.66, 1.66, .88, .92, -1.40, -.68, col=(.75, .55, .12))      # a table, a red cloth, five cats
    # 7 Bleeders, left
    f = lot(-1, 69, 6, 0, seed=19)
    shell(f, "karaoke", 6, 7, emit=1.35, rng=1.7, back=2.7, strip=(1, .15, .8))
    for k, c in enumerate((PINK, (.55, .15, 1), PINK)):
        d = -.10 - .07 * k; o = .10 * k
        neon.tube([f(-SH + .25 - o, KH + .02, d), f(-SH + .25 - o, 2.9 + o * .3, d), f(SH - .25 + o, 2.9 + o * .3, d), f(SH - .25 + o, KH + .02, d)], .022, col=c, emit=1, sid=7)
    # 8 Stitches, left
    f = lot(-1, 79, 5, 4, seed=23)
    shell(f, "tailor", 7, 8, emit=1.2, rng=1.2, back=2.0, strip=(1, .8, .5))
    for h in (-2.96, 1.70): fbox(walls, f, h - .035, h + .035, KH, 3.04, -.16, -.08, col=(.30, .19, .09))          # the frame the window sits in
    fbox(walls, f, -2.96, 1.70, .30, .38, -.17, -.06, col=(.30, .19, .09)); fbox(walls, f, -2.96, 1.70, 2.96, 3.04, -.16, -.08, col=(.30, .19, .09)); fbox(walls, f, -2.93, 1.67, KH, .30, -.13, -.09, col=(.22, .13, .06))
    # 9 Wipers, right
    f = lot(1, 89, 6, 2, seed=29)
    shell(f, "laundry", 8, 9, emit=1.2, rng=1.5, back=2.4, strip=(.85, .97, 1))
    for q in range(13):      # finished suits hung outside, against every bylaw
        h = 1.0 + q * .15; g = .75 + .2 * ((q * 7) % 3) / 3
        walls.quad(f(h, 1.25, -.62), f(h, 1.25, -.12), f(h, 2.35, -.20), f(h, 2.35, -.54), col=(g, g, g * 1.03) if q % 3 else (.10, .11, .16), dens=6)
    walls.tube([f(.8, 2.42, -.37), f(3.0, 2.42, -.37)], .016, col=(.6, .6, .6))

def build_fillers():
    def closed(s, y, fl, st, seed):
        f = lot(s, y, fl, st, seed=seed); shutter(f, -SH, SH, 3.05); fq(walls, f, -SH - .12, SH + .12, 3.05, GROUND, 0, mat="concrete", col=(.65, .65, .63)); return f
    f = closed(-1, 19, 4, 5, 31)
    f = lot(-1, 39, 6, 1, seed=37); shell(f, "cafe", 11, 12, emit=.95, rng=1.4, back=2.4, strip=(1, .8, .5), flip=True)
    f = closed(-1, 59, 5, 2, 41)
    f = closed(-1, 89, 4, 1, 43)
    f = closed(-1, 99, 6, 3, 47)
    f = lot(1, 9, 6, 3, seed=53); shell(f, "cafe", 10, 13, emit=.6, rng=1.0, back=2.0, strip=(.9, 1, 1))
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
    across(71.4, 13.0, "先見先知", "hei", .95, .8, 4.6, 1.6, (.03, .03, .14), BLUE, WHITE, 38)
    blade(1, 78.8, 6.1, "補習", "gor", (.16, .10, .01), YELLOW, GREEN, 39, w=1.05)
    blade(-1, 89.2, 6.4, "通渠", "lub", (.02, .06, .16), CYAN, WHITE, 40, w=1.05)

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
        x = s * (KERB + .45); walls.cyl((x, y, KH), (x, y, 1.05), .26, sides=12, col=(.95, .28, .03)); walls.cyl((x, y, 1.05), (x, y, 1.22), .28, r2=.14, sides=12, col=(.35, .10, .35), cap=True)
        walls.cyl((x, y, .84), (x, y, .97), .265, sides=12, col=(.02, .02, .02))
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
            f = side(s, y); h = rg.uniform(-2.6, 2.6); sz = rg.uniform(.35, .6); c = rg.choice([(.9, .9, .88), (.55, .38, .22), (.15, .25, .55), (.5, .36, .20)])
            walls.box(f(h, KH + sz * .35, -.45), (sz, sz * 1.2, sz * .7), col=c, rz=rg.uniform(-.4, .4))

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
    return m

def box_mesh(name, w, d, h, tint=(1, 1, 1)):
    m = Mesh(name, False); k = tuple(a * b for a, b in zip((.60, .41, .24), tint))
    m.box((0, 0, 0), (w, d, h), col=k)
    e = .003; t = (.74, .60, .40)
    m.box((0, 0, h/2 + e/2), (w + e, .07, e), col=t); m.box((0, 0, h/2 - .06), (w + 2*e, .07, .12), col=t, faces="xX")
    m.box((0, 0, -h/2 + .05), (w + e, d + e, .012), col=tuple(v * .8 for v in k), faces="xXyY")
    for s in (-1, 1): m.box((0, s * (d/2 + e/2), h * .22), (.10, e, .035), col=(.12, .08, .05), faces="yY")
    return m

def bag_mesh():
    m = Mesh("bag", False); w, d, h = .62, .36, .46
    n = 11
    for k in range(n):       # red, white, blue
        c = [(.75, .08, .08), (.85, .85, .85), (.10, .20, .55), (.85, .85, .85)][k % 4]; x0, x1 = -w/2 + w*k/n, -w/2 + w*(k+1)/n
        for s in (-1, 1):
            q = [(x0, s*d/2, -h/2), (x1, s*d/2, -h/2), (x1, s*d/2*.8, h/2), (x0, s*d/2*.8, h/2)]
            m.quad(*(q if s < 0 else reversed(q)), col=c)
        m.quad((x0, -d/2*.8, h/2), (x1, -d/2*.8, h/2), (x1, d/2*.8, h/2), (x0, d/2*.8, h/2), col=c)
    for s in (-1, 1):
        q = [(s*w/2, -d/2, -h/2), (s*w/2, d/2, -h/2), (s*w/2, d/2*.8, h/2), (s*w/2, -d/2*.8, h/2)]; m.quad(*(q if s > 0 else reversed(q)), col=(.80, .80, .82))
        m.tube([(-.12, s*.10, h/2), (-.10, s*.10, h/2 + .09), (.10, s*.10, h/2 + .09), (.12, s*.10, h/2)], .012, col=(.75, .08, .08))
    m.quad((-w/2, d/2, -h/2), (w/2, d/2, -h/2), (w/2, -d/2, -h/2), (-w/2, -d/2, -h/2), col=(.2, .2, .2))
    return m

def trolley_mesh():
    m = Mesh("trolley", False); g = (.55, .60, .66)
    for x in (-.19, .19): m.tube([(x, .10, -.55), (x, .06, .50), (x*.8, -.02, .60)], .018, col=g, sides=5)
    for z in (-.35, -.05, .25, .52): m.tube([(-.19, .085 - z*.03, z), (.19, .085 - z*.03, z)], .014, col=g, sides=4)
    m.box((0, -.06, -.58), (.42, .30, .02), col=g)
    for x in (-.24, .24): m.cyl((x - .025, .16, -.48), (x + .025, .16, -.48), .12, sides=12, col=(.04, .04, .04), cap=True)
    return m

def crate_mesh():
    m = Mesh("crate", False); c = (.06, .22, .55); w, d, h = .46, .34, .28
    for z, hh in ((-h/2 + .05, .10), (h/2 - .04, .08)):
        m.box((0, -d/2, z), (w, .02, hh), col=c); m.box((0, d/2, z), (w, .02, hh), col=c); m.box((-w/2, 0, z), (.02, d, hh), col=c); m.box((w/2, 0, z), (.02, d, hh), col=c)
    for x in (-w/2, -w/6, w/6, w/2):
        for y in (-d/2, d/2): m.box((x, y, 0), (.03, .03, h), col=c)
    m.box((0, 0, -h/2 + .01), (w, d, .02), col=tuple(v * .6 for v in c))
    return m

def bottle_mesh():
    m = Mesh("bottle", False); c = (.05, .32, .14)
    prof = [(0, .036), (.02, .038), (.15, .038), (.20, .022), (.27, .014), (.285, .017), (.30, .017)]
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]): m.cyl((0, 0, z0 - .15), (0, 0, z1 - .15), r0, r2=r1, sides=9, col=c)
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

def cat_mesh():
    """Lucky cat, facing -Y. Ours is slightly too pleased with itself."""
    m = Mesh("cat", False); g = (1.0, .62, .10); w = (.95, .92, .85); r = (.75, .05, .04); k = (.03, .02, .02)
    ball(m, (0, 0, -.06), (.125, .105, .135), g); ball(m, (0, -.012, .115), (.115, .098, .092), g)
    ball(m, (0, -.075, -.07), (.075, .045, .085), w, 10, 6)
    for s in (-1, 1):
        a = Vector((s*.075, 0, .175)); m.cyl(a, a + Vector((s*.030, 0, .085)), .042, r2=.003, sides=7, col=g)
        m.cyl(a + Vector((0, -.022, 0)), a + Vector((s*.026, -.024, .06)), .024, r2=.002, sides=5, col=r)
        ball(m, (s*.042, -.100, .128), (.014, .008, .017), k, 8, 5); ball(m, (s*.055, -.055, -.175), (.040, .055, .024), w, 8, 5)
        for q in (-1, 0, 1): m.tube([(s*.05, -.101, .098 + q*.004), (s*.10, -.085, .095 + q*.014)], .0022, col=k, sides=3)
    ball(m, (0, -.108, .108), (.010, .007, .007), r, 6, 4); m.tube([(-.022, -.106, .090), (-.010, -.109, .084), (0, -.110, .092), (.010, -.109, .084), (.022, -.106, .090)], .0025, col=k, sides=3)
    m.cyl((0, 0, .028), (0, 0, .050), .098, sides=14, col=r); ball(m, (0, -.102, .030), .017, (.95, .75, .2), 8, 6)
    m.cyl((.105, 0, -.02), (.135, -.01, .16), .030, r2=.026, sides=8, col=g); ball(m, (.137, -.018, .185), (.032, .030, .036), g, 8, 6)     # the arm that takes your money
    ball(m, (-.095, -.05, -.05), (.030, .045, .055), g, 8, 6); m.box((-.075, -.105, -.075), (.075, .012, .10), col=(.95, .75, .2))
    return m

def umbrella_mesh(name="umbrella"):
    """Open canopy, eight panels, ribs. Tip at +0.32; handle foot at -0.62."""
    m = Mesh(name, False); n, R = 8, .56
    def P(i, j):
        t = j / 4; a = math.tau * (i / n); sag = 0
        r = R * math.sin(t * 1.25) / math.sin(1.25); z = .30 - .24 * (1 - math.cos(t * 1.25)) / (1 - math.cos(1.25)); return Vector((r*math.cos(a), r*math.sin(a), z))
    for i in range(n):
        for j in range(4):
            a, b, c, d = P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1)
            if j == 3: mid = (c + d) / 2 * .93; mid.z = (c.z + d.z) / 2 + .015
            m.quad(d, c, b, a, col=(1, 1, 1)); m.quad(a, b, c, d, col=(.7, .7, .7))
        m.tube([P(i, j) * .99 for j in range(5)], .004, col=(.25, .25, .25), sides=3)
        q = P(i, 2) * .98; m.tube([(0, 0, .06), q], .003, col=(.3, .3, .3), sides=3)
    m.cyl((0, 0, -.55), (0, 0, .36), .007, sides=5, col=(.3, .3, .3))
    m.tube([(0, 0, -.50), (0, 0, -.60), (.03, 0, -.645), (.065, 0, -.63), (.07, 0, -.59)], .012, col=(.25, .12, .05), sides=5)
    return m

def person_mesh():
    """Anyone. S marks the part: 0 body, 1 and 2 legs, 3 the arm with the umbrella, 4 bag."""
    m = Mesh("person", False); coat, skin, trouser, shoe = (1, 1, 1), (.62, .44, .34), (.13, .14, .18), (.05, .05, .05)
    prof = [(.80, .165, .115), (.92, .175, .12), (1.05, .165, .11), (1.20, .19, .12), (1.36, .215, .115), (1.44, .17, .095), (1.49, .07, .06)]
    n = 12
    for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
        for k in range(n):
            q0, q1 = math.tau*k/n, math.tau*(k+1)/n
            m.quad((a0*math.cos(q0), b0*math.sin(q0), z0), (a0*math.cos(q1), b0*math.sin(q1), z0), (a1*math.cos(q1), b1*math.sin(q1), z1), (a1*math.cos(q0), b1*math.sin(q0), z1), col=coat,
                   normals=[(math.cos(q), math.sin(q), .1) for q in (q0, q1, q1, q0)], sid=0)
    m.cyl((0, 0, 1.46), (0, -.01, 1.54), .048, sides=8, col=skin); ball(m, (0, -.012, 1.625), (.078, .092, .108), skin, 10, 7)
    ball(m, (0, .012, 1.648), (.088, .100, .102), (.05, .04, .04), 10, 7)
    for s, part in ((-1, 1), (1, 2)):
        i0 = len(m.S)
        m.cyl((s*.082, 0, .84), (s*.085, 0, .44), .082, r2=.058, sides=7, col=trouser); m.cyl((s*.085, 0, .44), (s*.085, .01, .08), .058, r2=.042, sides=7, col=trouser)
        m.box((s*.085, -.045, .035), (.085, .235, .07), col=shoe); m.S[i0:] = [part] * (len(m.S) - i0)
    m.tube([(-.205, 0, 1.38), (-.245, .02, 1.12), (-.225, -.05, .88)], .042, col=coat, sides=6); ball(m, (-.222, -.055, .85), .040, skin, 6, 5)
    i0 = len(m.S)
    m.tube([(.205, 0, 1.38), (.255, -.03, 1.14), (.205, -.21, 1.22)], .042, col=coat, sides=6); ball(m, (.200, -.225, 1.235), .040, skin, 6, 5); m.S[i0:] = [3] * (len(m.S) - i0)
    i0 = len(m.S); m.box((-.235, -.03, .66), (.07, .26, .30), col=(.75, .12, .10)); m.S[i0:] = [4] * (len(m.S) - i0)
    return m

def tram_mesh():
    """A double-deck tram in our own livery. Travels along Y, length 8.6."""
    m = Mesh("tram", False); G, C, K = (.03, .22, .12), (.86, .80, .62), (.05, .05, .05); w, l = 1.92, 8.6
    hw, hl = w/2, l/2
    m.box((0, 0, .32), (w - .3, l - 1.6, .24), col=K)
    for y in (-1.5, -.4, .4, 1.5):
        for x in (-.55, .55): m.cyl((x - .05, y, .26), (x + .05, y, .26), .26, sides=12, col=(.2, .2, .2), cap=True)
    m.box((0, 0, .92), (w, l, .98), col=G); m.box((0, 0, 1.43), (w + .02, l + .02, .06), col=C)
    m.box((0, 0, 2.62), (w, l, .56), col=G); m.box((0, 0, 2.36), (w + .02, l + .02, .05), col=C)
    m.box((0, 0, 4.08), (w, l, .26), col=G); m.box((0, 0, 4.26), (w - .3, l - .5, .10), col=(.45, .45, .42))
    for z0, z1 in ((1.46, 2.34), (2.90, 3.95)):
        n = 7
        for x in (-hw, hw):
            for k in range(n + 1):
                y = -hl + .06 + (l - .12) * k / n; m.box((x * .985, y, (z0+z1)/2), (.07, .10, z1 - z0), col=C)
            m.box((x * .985, 0, z1 - .24), (.05, l, .035), col=C)
            q = [(x*.6, -hl + .1, z0), (x*.6, hl - .1, z0), (x*.6, hl - .1, z1), (x*.6, -hl + .1, z1)]
            m.quad(*(q if x > 0 else reversed(q)), col=(1, .86, .58), emit=1.5, sid=1)
            for k in range(6):          # somebody is always asleep against the glass
                if (k * 5 + int(z0 * 3) + (x > 0)) % 4 == 0: continue
                y = -hl + .9 + k * 1.22; X = x * .72; ball(m, (X, y, z0 + .46), (.10, .11, .13), (.05, .035, .03), 7, 5); m.box((X, y, z0 + .14), (.10, .42, .40), col=(.05, .05, .07))
        for y in (-hl, hl):
            for x in (-hw + .04, -hw * .33, hw * .33, hw - .04): m.box((x, y * .992, (z0+z1)/2), (.08, .06, z1 - z0), col=C)
            q = [(-hw + .1, y*.96, z0), (hw - .1, y*.96, z0), (hw - .1, y*.96, z1), (-hw + .1, y*.96, z1)]
            m.quad(*(q if y < 0 else reversed(q)), col=(1, .84, .55), emit=1.0, sid=1)
    v = lambda px: 1 - px / 1024
    for x in (-hw - .006, hw + .006):
        q = [(x, -hl + .5, 2.38), (x, hl - .5, 2.38), (x, hl - .5, 2.88), (x, -hl + .5, 2.88)]; m.quad(*(q if x > 0 else reversed(q)), mat="misc", uv=(0, v(788), .999, v(642)), emit=.35, sid=1)
        q = [(x, -.55, .86), (x, .55, .86), (x, .55, 1.32), (x, -.55, 1.32)]; m.quad(*(q if x > 0 else reversed(q)), mat="misc", uv=(520/1024, v(898), 668/1024, v(802)), emit=.05)
    for y in (-hl - .006, hl + .006):
        q = [(-.62, y, 2.44), (.62, y, 2.44), (.62, y, 2.80), (-.62, y, 2.80)]; m.quad(*(q if y < 0 else reversed(q)), mat="misc", uv=(4/1024, v(898), 508/1024, v(802)), emit=1.3, sid=1)
        q = [(-.24, y, .72), (.24, y, .72), (.24, y, 1.04), (-.24, y, 1.04)]; m.quad(*(q if y < 0 else reversed(q)), mat="misc", uv=(520/1024, v(898), 668/1024, v(802)), emit=.3)
        s = -1 if y < 0 else 1
        m.cyl((0, y, 1.18), (0, y + s*.05, 1.18), .14, sides=14, col=(1, .95, .8), emit=6, cap=True, sid=2)
        for x in (-.72, .72): m.cyl((x, y, .66), (x, y + s*.03, .66), .05, sides=8, col=(1, .08, .04), emit=2.5, cap=True, sid=2)
        m.box((0, y + s*.05, .48), (1.7, .10, .16), col=K)
    m.tube([(0, 1.2, 4.3), (0, 2.6, 5.72)], .02, col=K); m.tube([(-.4, 2.6, 5.72), (.4, 2.6, 5.72)], .016, col=K)
    return m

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

PROPS = lambda: [*extras(), stool_mesh(), box_mesh("boxA", .56, .42, .40), box_mesh("boxB", .40, .36, .32, (1.08, 1.05, 1.0)), box_mesh("boxC", .74, .50, .54, (.92, .92, .95)),
                 bag_mesh(), trolley_mesh(), crate_mesh(), bottle_mesh(), shard_mesh(), cat_mesh(), umbrella_mesh(), person_mesh(), tram_mesh(), door_mesh(),
                 clock_mesh(), hand_mesh("hourhand", .30, .045, (.03, .03, .03)), hand_mesh("minhand", .46, .03, (.03, .03, .03)), hand_mesh("sechand", .50, .012, (.8, .03, .02)), fish_mesh()]


def extras():
    try: import extras as X; return X.EXTRAS()
    except ImportError: return []

# ------------------------------------------------------------------ run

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
