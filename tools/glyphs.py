"""Flatten the outlines of every character used on the street's signs to polylines (em units).
uv run --no-project --with fonttools --with skia-pathops python tools/glyphs.py <fontdir> <out.json>"""
import json, sys, math
import pathops
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

CJK = ("推睇搬遮聞換嗌補抹先見錶行四方屋入腦銷無影廠香海味百變找大聲卡拉天衣洋服痕乾洗秒冰室遲早押聽日"
       "旅館知跌打時酒樓慢粥麵街望右左藥房通渠冷氣麻雀公司租此位招茶餐廳燒臘金牙醫習理髮糖水士多夜未卜桑拿")
LAT = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&.,'-/ "
SETS = {  # name: (file, wght or None, characters)
    "lub": ("lubrifont.ttf", None, CJK + LAT), "gor": ("goround.ttf", 800, CJK + LAT),
    "gol": ("goround.ttf", 500, CJK + LAT), "sun": ("chironsung.ttf", 900, CJK + LAT),
    "hei": ("chironhei.ttf", 700, CJK + LAT), "wen": ("wenkai.ttf", None, CJK),
    "jost": ("jost.ttf", 600, LAT), "oleo": ("oleo.ttf", None, LAT), "yes": ("yesteryear.ttf", None, LAT),
    "bow": ("bowlby.ttf", None, LAT), "rig": ("righteous.ttf", None, LAT),
}
def flat(ops, upm, n=5):
    out, cur, p = [], [], (0, 0)
    for op, a in ops:
        if op == "moveTo": cur = [a[0]]; p = a[0]
        elif op == "lineTo": cur.append(a[0]); p = a[0]
        elif op == "qCurveTo":
            pts = list(a)
            if pts[-1] is None: pts = pts[:-1] + [pts[0]]
            q = p
            for i in range(len(pts) - 1):
                c = pts[i]
                e = pts[-1] if i == len(pts) - 2 else ((pts[i][0] + pts[i+1][0]) / 2, (pts[i][1] + pts[i+1][1]) / 2)
                for k in range(1, n + 1):
                    t = k / n; cur.append(tuple((1-t)**2*q[j] + 2*t*(1-t)*c[j] + t*t*e[j] for j in (0, 1)))
                q = e
            p = q
        elif op == "curveTo":
            c1, c2, e = a
            for k in range(1, n + 1):
                t = k / n; cur.append(tuple((1-t)**3*p[j] + 3*t*(1-t)**2*c1[j] + 3*t*t*(1-t)*c2[j] + t**3*e[j] for j in (0, 1)))
            p = e
        elif op in ("closePath", "endPath"):
            if len(cur) > 2: out.append([(x / upm, y / upm) for x, y in cur])
            cur = []
    return out
def rdp(pts, eps):
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; L = math.hypot(x1 - x0, y1 - y0)
    best, bi = 0, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        d = abs((x1-x0)*(y0-y) - (x0-x)*(y1-y0)) / L if L > 1e-9 else math.hypot(x - x0, y - y0)
        if d > best: best, bi = d, i
    if best < eps: return [pts[0], pts[-1]]
    return rdp(pts[:bi+1], eps)[:-1] + rdp(pts[bi:], eps)
def simp(c, eps=0.006):
    if math.dist(c[0], c[-1]) < 1e-6: c = c[:-1]
    far = max(range(len(c)), key=lambda i: math.dist(c[0], c[i]))
    return rdp(c[:far+1], eps)[:-1] + rdp(c[far:] + [c[0]], eps)[:-1]
res = {}
for name, (file, w, chars) in SETS.items():
    f = TTFont(f"{sys.argv[1]}/{file}")
    if w and "fvar" in f: f = instantiateVariableFont(f, {"wght": w})
    gs, cm, upm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
    d = {}
    for ch in dict.fromkeys(chars):
        if ord(ch) not in cm: print(name, "lacks", ch); continue
        g = cm[ord(ch)]; pen = DecomposingRecordingPen(None)
        # these fonts build a character from overlapping strokes; a sign bender follows the outside of the whole thing
        one = pathops.Path(); gs[g].draw(one.getPen(glyphSet=gs)); one.simplify(fix_winding=True); one.draw(pen)
        cs = [[(round(x, 4), round(y, 4)) for x, y in simp(c)] for c in flat(pen.value, upm)]
        d[ch] = {"a": round(gs[g].width / upm, 4), "c": [c for c in cs if len(c) > 2]}
    res[name] = d
json.dump(res, open(sys.argv[2], "w", encoding="utf8"), ensure_ascii=False)
print({k: len(v) for k, v in res.items()})
