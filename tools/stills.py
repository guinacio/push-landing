"""Take the poster and the picture edition (for browsers without WebGL) from the live page.
Serve the repo on 127.0.0.1:8123, then: uv run --no-project --with playwright --with pillow python tools/stills.py"""
import base64, io, os
from PIL import Image
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8123"); OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "img")
# Trams are wanted at the door and at the watch shop, where the sheet is about them, and in nobody's way anywhere else.
STAND = """k => { const T = app.cast.tram; T.wanted ||= T.call; T.call = k < 2 ? T.wanted : () => {}; if (k > 1) T.runs = []; app.walk.settle = () => {}; scrollTo(0, app.walk.tops[k]); app.walk.k = k; }"""
def save(png, name, w, q=72):
    im = Image.open(io.BytesIO(png)).convert("RGB"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); p = f"{OUT}/{name}.webp"; im.save(p, quality=q, method=6); print(name, im.size, os.path.getsize(p) // 1024, "KB")
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--force_high_performance_gpu"])
    for tag, w, h, dpr in (("", 1440, 900, 1), ("-tall", 390, 844, 2)):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, is_mobile=w < 600, has_touch=w < 600); pg = c.new_page(); pg.goto(BASE + "/?debug")
        pg.wait_for_function("document.documentElement.classList.contains('live') && app.painted", timeout=60000); pg.wait_for_timeout(1200)
        for k in range(12):
            pg.evaluate(STAND, k); pg.wait_for_timeout(2900 if k else 300)
            if k == 0:        # the poster is the glass before anybody has written on it; the live door starts from there
                css = pg.add_style_tag(content=".sheet{opacity:0!important}"); pg.evaluate("app.door.steam.clear(), app.door.later = null"); pg.wait_for_timeout(250); save(pg.screenshot(), f"door{tag}", 1440 if not tag else 780, 74); css.evaluate("e => e.remove()")
                pg.evaluate("app.door.write(), app.door.steam.finish()"); pg.wait_for_timeout(1500)
            if not tag:       # the drawing, on white: the page multiplies it onto the paper
                d = pg.evaluate("document.getElementById('drawing').toDataURL('image/png')").split(",", 1)[1]; im = Image.open(io.BytesIO(base64.b64decode(d))); im = im.convert("RGBA"); im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB").resize((780, round(im.height * 780 / im.width)), Image.LANCZOS); f = f"{OUT}/ink-{k}.webp"; im.save(f, quality=34, method=6); print("ink", k, os.path.getsize(f) // 1024, "KB")
            pg.add_style_tag(content=".sheet{opacity:0!important}"); pg.wait_for_timeout(120); save(pg.screenshot(), f"see-{k}{tag}", 1440 if not tag else 780, 74 if k == 0 else 66)
        c.close()
    b.close()
