"""Turn the baked light and generated pictures into web textures.
uv run --no-project --with numpy --with pillow python tools/pack.py <workdir> <assetsdir>"""
import sys, os, numpy as np
from PIL import Image
W, A = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import ImageFilter
LAYERS = ["white", "mosaic", "concrete", "pavers", "asphalt", "shutter", "windows", "bills", "fascia1", "fascia2", "pier", "misc",
          "watch", "movers", "office", "umbrella", "seafood", "money", "karaoke", "tailor", "laundry", "cafe", "trade"]
SRC = {**{n: "t-" + n for n in LAYERS[1:8]}, "fascia1": "s-fascia1", "fascia2": "s-fascia2", "pier": "s-pier", "misc": "s-misc", "trade": "s-trade", **{n: "i-" + n for n in LAYERS[12:22]}}
os.makedirs(A + "/tex", exist_ok=True); tot = 0
only = sys.argv[3:] 
if not only or "tex" in only:
    for n, f in SRC.items():
        im = Image.open(f"{W}/gen/{f}.png").convert("RGB")
        if n in ("pavers", "asphalt", "mosaic", "concrete", "shutter", "bills"):    # lift the seam out of tiled textures
            if n == "mosaic":       # the painted streaks repeat every metre and read as planks: divide them out, the shader rains its own
                x = np.asarray(im.resize((1100, 1100), Image.LANCZOS), np.float32) + 6; g = Image.fromarray(x.mean(2).clip(0, 255).astype(np.uint8)); b = np.asarray(g.filter(ImageFilter.GaussianBlur(17)), np.float32)
                x = x * (b.mean() / b)[..., None] ** .92; d = x.mean(2, keepdims=True); x = np.where(d < 70, 70 * x / np.maximum(d, 1), x); im = Image.fromarray(x.clip(0, 255).astype(np.uint8))
            a = np.asarray(im.resize((1100, 1100), Image.LANCZOS), np.float32); m = 76; t = np.linspace(0, 1, m)[:, None, None]
            a = np.concatenate([a[-m:] * (1 - t) + a[:m] * t, a[m:-m]], 0); t = t.transpose(1, 0, 2)
            a = np.concatenate([a[:, -m:] * (1 - t) + a[:, :m] * t, a[:, m:-m]], 1); im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        q = 82 if n.startswith("fascia") or n in ("misc", "pier", "trade") else 74
        for s, d in ((1024, ""), (512, "s-")):
            p = f"{A}/tex/{d}{n}.webp"; im.resize((s, s), Image.LANCZOS).save(p, quality=q, method=6); tot += os.path.getsize(p) if not d else 0
def despeckle(a):
    """Cheap edge-aware pass: average with neighbours that are nearly as bright. Only touches noise."""
    for r in (1, 2):
        lum = a.mean(2) + .004; acc = a.copy(); w = np.ones(lum.shape, np.float32)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if not (dx or dy): continue
                b = np.roll(a, (dy, dx), (0, 1)); lb = np.roll(lum, (dy, dx), (0, 1)); k = np.exp(-(np.log(lb / lum) ** 2) / .10) * np.exp(-(dx*dx + dy*dy) / (2 * r * r)) * (lb > .0045)
                acc += b * k[..., None]; w += k
        a = acc / w[..., None]
    return a
def enc(a, peak): return (np.clip(a / peak, 0, 1) ** .25 * 255 + .5).astype(np.uint8)      # shader squares it twice
if not only or "light" in only:
    for tag, peak in (("on", 16.), ("off", 2.)):
        a = np.load(f"{W}/bake/lm_{tag}.npy").astype(np.float32); print(tag, "irradiance p50/p99/max", np.percentile(a, [50, 99, 100]).round(3))
        a = despeckle(a)[::-1]; im = Image.fromarray(enc(a, peak))
        if tag == "off": im = im.resize((1024, 1024), Image.BOX)
        p = f"{A}/tex/lm_{tag}.webp"; im.save(p, quality=86 if tag == "on" else 80, method=6); tot += os.path.getsize(p); print(p, os.path.getsize(p))
        b = np.load(f"{W}/bake/probe_{tag}.npy").astype(np.float32); print(tag, "probe p50/p99", np.percentile(b, [50, 99]).round(3))
        k = np.ones(5) / 5; b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 2, "edge"), k, "valid"), 1, b)
        Image.fromarray(enc(b, peak)[::-1]).save(f"{A}/tex/probe_{tag}.png")
print("total KB", tot // 1024)
