# Every fault that was once found on this page, tried again. Needs a server on the folder and Microsoft Edge.
#   python -m http.server 8123 --bind 127.0.0.1
#   uv run --no-project --with playwright python -X utf8 tools/check.py [name ...]      all of them if none is named
import os, sys, time, traceback
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://127.0.0.1:8123'); ALL, bad = [], []
def check(f): ALL.append(f); return f
def ok(cond, what): print(('  ok    ' if cond else '  FAIL  ') + what); cond or bad.append(what)
LIVE = "document.documentElement.classList.contains('live') && app.painted && app.sound"

class Visit:
    def __init__(s, p, q='', w=1280, h=800, wait=LIVE, init=None, slow=None, js=True, quiet=(), **o):
        s.b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--force_high_performance_gpu', '--autoplay-policy=user-gesture-required'])
        phone = w < 600; s.c = s.b.new_context(viewport={'width': w, 'height': h}, java_script_enabled=js, **({'has_touch': True, 'is_mobile': True, 'device_scale_factor': 2} if phone else {}), **o); s.pg = s.c.new_page(); s.said = []; s.away = []
        s.pg.on('console', lambda m: m.type in ('error', 'warning') and not any(x in m.text for x in quiet) and s.said.append(m.text[:300])); s.pg.on('pageerror', lambda e: s.said.append('pageerror ' + str(e.stack or e)[:400]))
        s.pg.on('request', lambda r: s.away.append(r.url) if '127.0.0.1' not in r.url and not r.url.startswith(('blob:', 'data:')) else None)
        s.c.route('**/*youtube*/**', lambda r: r.fulfill(status=200, content_type='text/html', body='<body style="background:#246">stand-in</body>'))      # nobody is contacted by a test
        if init: s.pg.add_init_script(init)
        if slow: d = s.c.new_cdp_session(s.pg); d.send('Network.enable'); d.send('Network.emulateNetworkConditions', dict(offline=False, latency=60, downloadThroughput=slow * 125000, uploadThroughput=125000))
        s.pg.goto(f'{BASE}/?debug{q}', wait_until='commit' if slow else 'load')
        if wait: s.live(wait)
    def __enter__(s): return s
    def __exit__(s, *a): ok(not s.said, 'nothing in the console' + ''.join('\n          ' + x for x in s.said[:4])) if a[0] is None else None; s.b.close()
    def live(s, w=LIVE): s.pg.wait_for_function(w, timeout=90000); s.wait(.6)
    def wait(s, t): s.pg.wait_for_timeout(int(t * 1000))
    def js(s, x, *a): return s.pg.evaluate(x, *a)
    def go(s, k, t=1.5): s.js("k => { scrollTo(0, app.walk.tops[k]); }", k); s.wait(t)
    def say(s, k): return s.js("k => app.sheet.words[k].querySelector('.say')?.textContent", k)
    def act(s, a): s.pg.click(f'#text .words.on [data-act={a}]', timeout=4000)

@check
def early_push(p):
    '''Push pressed before the street has arrived is kept, and done, with sound'''
    with Visit(p, slow=10, wait=None) as v:
        v.pg.wait_for_selector('#push', state='visible'); v.wait(.7); ok(not v.js("document.documentElement.classList.contains('live')"), 'the street is not here yet'); v.pg.click('#push'); v.wait(.2); ok(v.js("document.querySelector('#push').classList.contains('sure')"), 'the ring says it was heard')
        v.live(); v.wait(5); ok(v.js('app.here') == 1, 'walked out'); ok(v.js('app.log[0]?.loud') is True, 'by the loud leaf'); ok(not v.js('app.sound.muted') and v.js('app.sound.level.bass + app.sound.level.mid') > 0, 'and it can be heard')
@check
def early_map(p):
    '''The map and the sound row work before the street does'''
    with Visit(p, slow=10, wait=None) as v:
        v.pg.wait_for_selector('#map a'); v.wait(.6); v.pg.click('#sound button:nth-child(1)'); v.pg.click('#map a:nth-of-type(5)'); v.wait(5); ok(v.js('app.here') == 5, 'standing at the fifth shop'); v.live(); v.wait(1); ok(v.js('app.here') == 5, 'and still there when it comes alive'); ok(not v.js('app.sound.muted'), 'loud was remembered')
@check
def notches(p):
    '''One notch of the wheel is one shop, and nobody is left standing between two'''
    with Visit(p) as v:
        v.pg.mouse.move(300, 400); got = []
        for i in range(11): v.pg.mouse.wheel(0, 120); v.wait(3.1); got.append(round(v.js('app.walk.k'), 3))
        ok(got == list(range(1, 12)), f'down {got}'); got = []
        for i in range(3): v.pg.mouse.wheel(0, -120); v.wait(3.1); got.append(round(v.js('app.walk.k'), 3))
        ok(got == [10, 9, 8], f'up {got}'); ok(v.js('app.walk.bound === app.here'), 'the sheet and the feet agree')
@check
def door_twice(p):
    '''Push gives sound even if the door was walked through before'''
    with Visit(p) as v:
        v.go(2, 2); ok(v.js('app.sound.muted'), 'walked past: silent'); ok(v.js("(app.stops[1].noise.hidden)") is False, 'and the next sheet offers the noise'); v.go(0, 2.5); v.pg.click('#push'); v.wait(5); ok(not v.js('app.sound.muted'), 'pushed: loud'); v.go(0, 2.5); v.pg.click('#gently'); v.wait(5); ok(v.js('app.sound.muted'), 'gently: silent again')
FAR = "(() => { const T = app.time, a = window.was, b = T.cur; let w = 0; T.things.forEach((o, i) => { if (o.tag === 'load') w = Math.max(w, Math.hypot(a[i*7]-b[i*7], a[i*7+1]-b[i*7+1], a[i*7+2]-b[i*7+2])); }); return w; })()"
@check
def drawn_is_done(p):
    '''A box lands where the sheet drew it, not near it'''
    with Visit(p) as v:
        v.go(2, 3); v.js("app.time.movers.length = 0; app.time.disturbed()"); v.wait(1); worst = []
        for x, y in ((.30, .50), (.36, .62), (.25, .66), (.40, .48)):
            v.pg.wait_for_function('app.time.speed.every(x => x < .002)', timeout=30000); v.pg.mouse.move(1280 * x, 800 * y); v.pg.mouse.move(1280 * x + 5, 800 * y + 3, steps=4); v.wait(2.4)
            if not v.js('!!app.stops[2].hot'): continue
            v.js('window.was = app.time.next.slice()'); v.pg.mouse.down(); v.pg.mouse.up(); v.wait(6.5); worst.append(round(v.js(FAR), 4))
        ok(len(worst) > 1 and max(worst) < .02, f'metres off: {worst}')
@check
def impatient(p):
    '''Pushing the stack forty times does not throw it out of the world'''
    with Visit(p) as v:
        v.go(2, 2.5)
        for i in range(40): v.act('shove'); v.wait(.12)
        v.wait(6); ok(v.js("app.time.things.filter((o, i) => o.tag === 'load' && (app.time.cur[i*7+1] < -.5 || Math.abs(app.time.cur[i*7]) > 6.6)).length") == 0, 'every box is still on the street'); ok('moved' in v.say(2), v.say(2))
@check
def further(p):
    '''The ending cannot be skipped by a double click, and can be watched again'''
    with Visit(p) as v:
        v.go(10, 3); v.pg.dblclick('#text .words.on .act'); v.wait(1); ok(v.js('app.stops[10].far') == 1, 'two clicks are one'); ok(v.js("document.querySelector('#text .words.on .act').offsetWidth") == 0, 'nothing to press while the signs go out'); v.wait(13.5); ok(v.js('app.lights.struck(app.t).length === 0 && app.stops[10].k === 7'), 'the last sign is out')
        v.pg.click('#text .words.on .act'); v.wait(1); ok(v.js('app.stops[10].far') == 2, 'pushed'); v.go(8, 2.5); v.go(10, 3); ok(v.js('app.stops[10].far') == 0 and v.js("document.querySelector('#text .words.on .act').offsetWidth") > 0, 'come back and look further again')
@check
def capped(p):
    '''Thirty frames a second because a battery is being saved is not a reason to blur the street'''
    cap = "{ const f = requestAnimationFrame.bind(window); let last = 0; window.requestAnimationFrame = g => { const h = t => { if (t - last > 30) { last = t; q.splice(0).forEach(x => x(t)); } else f(h); }; q.push(g); if (q.length === 1) f(h); return 0; }; const q = []; }"
    with Visit(p, init=cap) as v:
        v.go(3, 3); v.js("{ window.sizes = 0; const o = app.renderer.setSize.bind(app.renderer); app.renderer.setSize = (...a) => { sizes++; return o(...a); }; } 0"); v.wait(22); ok(28 < v.js('app.stats.ms') < 45, f"{v.js('app.stats.ms'):.0f} ms a frame"); ok(v.js('app.stats.scale') == 1, 'all the pixels are kept'); v.js('sizes = 0'); v.wait(6); ok(v.js('sizes') == 0, f"at rest: resized {v.js('sizes')} times")
@check
def chip_lost(p):
    '''The graphics chip taken away and given back leaves the street as it was; not given back, there are the pictures'''
    with Visit(p, quiet=('Context Lost', 'Context Restored', 'CONTEXT_LOST', 'context lost')) as v:
        v.go(4, 3); a = bright(v); v.js("window.lose = app.renderer.getContext().getExtension('WEBGL_lose_context'); lose.loseContext()"); v.wait(1.2); ok(v.js("!document.documentElement.classList.contains('live') && document.getElementById('poster').src.includes('see-4')"), 'the picture of the same place steps in'); v.js('lose.restoreContext()'); v.wait(5); b = bright(v)
        ok(v.js("document.documentElement.classList.contains('live')"), 'live again'); ok(abs(a - b) < a * .12, f'as bright as before: {a:.1f}, {b:.1f}'); v.js('lose.loseContext()'); v.wait(6.5); ok(v.js("document.documentElement.classList.contains('flat')"), 'gone for good: pictures')
def bright(v):
    import zlib, struct
    d = v.pg.screenshot(clip=dict(x=40, y=120, width=560, height=560)); i, z, w, h, n = 8, b'', 0, 0, 3
    while i < len(d):
        L, t = struct.unpack('>I4s', d[i:i+8]); c = d[i+8:i+8+L]; i += 12 + L
        if t == b'IHDR': w, h, _, ct = struct.unpack('>IIBB', c[:10]); n = 4 if ct == 6 else 3
        if t == b'IDAT': z += c
    r, s, prev, o = zlib.decompress(z), 0, bytearray(w * n), 0
    for y in range(h):
        f, row = r[o], bytearray(r[o+1:o+1+w*n]); o += 1 + w * n
        for k in range(w * n):
            A = row[k-n] if k >= n else 0; B = prev[k]; C = prev[k-n] if k >= n else 0
            if f == 1: row[k] = (row[k] + A) & 255
            elif f == 2: row[k] = (row[k] + B) & 255
            elif f == 3: row[k] = (row[k] + (A + B) // 2) & 255
            elif f == 4: q = A + B - C; pa, pb, pc = abs(q-A), abs(q-B), abs(q-C); row[k] = (row[k] + (A if pa <= pb and pa <= pc else B if pb <= pc else C)) & 255
        s += sum(row); prev = row
    return s / (w * h * n)
@check
def wiped(p):
    '''The dry cleaner's window steams up again if you did something new'''
    with Visit(p) as v:
        v.go(2, 2.5); v.act('shove'); v.wait(2); v.go(6, 3); v.act('buy'); v.wait(1.5); v.go(9, 3); v.act('wipe'); v.wait(5); ok(v.js('app.log.length') == 0 and v.js("document.querySelectorAll('.map .done').length") == 0, 'everything forgotten'); ok(not v.say(2) and not v.say(6), 'the other sheets too'); ok(v.js('Object.keys(app.stops[6].shown).length') == 0, 'and five gold cats again'); v.go(2, 2.5); v.act('shove'); v.wait(2); v.go(9, 3); ok(v.js('app.stops[9].f') > .8 and not v.js('app.stops[9].clean'), 'steamed up again'); v.act('wipe'); v.wait(5); ok(v.js('app.log.length') == 0, 'and forgotten again')
@check
def scream_twice(p):
    """scream, mend, scream: it all breaks again, the thread goes slack, and nobody says there is nothing left"""
    with Visit(p) as v:
        STATE = "({ n: app.stops[7].bt.filter(b => b !== null).length, pane: app.stops[7].crash !== null, thread: app.thread, needle: +document.getElementById('thread').value, ticks: [7, 8].map(i => app.sheet.links[i - 1].classList.contains('done')).join() })"
        def scream():
            q = v.pg.locator('[data-act=scream]').bounding_box(); v.pg.mouse.move(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); v.pg.mouse.down(); v.wait(2); v.pg.mouse.up(); v.wait(2.4); return v.js(STATE)
        def pull(): v.go(8); v.pg.focus('#thread'); v.pg.keyboard.press('End'); v.wait(2.5); return v.js(STATE)
        v.go(7, 2.5); a = scream(); ok(a['n'] == 25 and a['pane'], f'the first scream breaks all of it {a}'); scream(); ok('Nothing left' in (v.say(7) or ''), 'a second one is told so')
        m = pull(); ok(m['thread'] == 1 and m['ticks'] == 'true,true', f'the thread mends it {m}'); v.go(7, 2.5); ok(not v.say(7), 'and the karaoke no longer says there is nothing left')
        a = scream(); ok(a['n'] == 25 and a['pane'] and a['thread'] == 0 and a['needle'] == 0 and a['ticks'] == 'true,false', f'the next scream breaks it all again, the tailor included {a}')
        m = pull(); ok(m['thread'] == 1, 'which can be mended again')
        v.go(7, 2.5); v.pg.locator('[data-act=scream]').dispatch_event('click'); v.wait(5); ok(v.js(STATE)['n'] == 25, 'a click with no press, as a screen reader sends, screams to the end by itself')

@check
def film(p):
    '''The film's player: only when asked for, never over the drawing elsewhere, and Silent means silent'''
    with Visit(p) as v:
        ok(not v.away, 'nobody outside is contacted'); v.go(11, 3); v.pg.click('#listen .act'); v.wait(1); ok(v.js("!!document.querySelector('.player iframe') && !document.querySelector('.player.docked')"), 'playing, on the sheet'); v.go(2, 3); r = v.js("(() => { const a = document.querySelector('.player').getBoundingClientRect(), b = app.sheet.el.getBoundingClientRect(); return a.right < b.left && a.width >= 200 && a.height >= 200 - 1 })()"); ok(r, 'in the corner of the street, clear of the sheet'); v.pg.click('#sound button:nth-child(2)'); v.wait(.5); ok(not v.js("!!document.querySelector('.player')") and v.js('app.sound.muted'), 'Silent takes it away')
    with Visit(p, w=390, h=844) as v: v.go(11, 3); v.pg.tap('#listen .act'); v.wait(1); ok(v.js("!!document.querySelector('.player')"), 'on a phone too'); v.go(9, 3); ok(not v.js("!!document.querySelector('.player')"), 'where it stops when you leave')
@check
def no_script(p):
    '''Without JavaScript there are still all the words'''
    for w, h in ((390, 844), (1280, 800)):
        with Visit(p, w=w, h=h, js=False, wait=None) as v:
            t = v.pg.inner_text('body'); ok(all(x in t for x in ('Watchers', 'Wipers', '120,000', 'Rotten Tomatoes', 'unofficial')) and not v.pg.is_visible('#sheet') and not v.pg.is_visible('#push'), f'{w}: words, and nothing dead to press')
@check
def in_pictures(p):
    '''The picture edition walks the whole street'''
    for w, h in ((1280, 800), (390, 844)):
        with Visit(p, q='&pictures', w=w, h=h, wait="document.documentElement.classList.contains('flat')") as v:
            v.wait(1); ok(v.pg.is_visible('.words.on .pics'), 'says so at the door'); (v.pg.tap if w < 600 else v.pg.click)('#push'); v.wait(3); ok(v.js('app.here') == 1, 'Push walks'); v.go(10, 2); ok('120,000' in v.pg.inner_text('.words.on'), 'the ending is told'); ok(v.js("document.getElementById('poster').src").count('see-10') == 1, 'with its picture'); ok(v.js("[...document.querySelectorAll('.words.on .act')].filter(b => b.offsetWidth).length") == 0, 'nothing dead to press')
@check
def broken_wire(p):
    '''If the 3D code cannot be had, the pictures stay'''
    b = p.chromium.launch(channel='msedge'); c = b.new_context(viewport={'width': 1280, 'height': 800}); g = c.new_page(); g.route('**/vendor/three.js', lambda r: r.abort()); g.goto(BASE + '/?debug'); g.wait_for_timeout(5000); ok(g.evaluate("document.documentElement.classList.contains('flat') && document.getElementById('poster').naturalWidth > 0"), 'pictures'); g.click('#push'); g.wait_for_timeout(3500); ok(g.evaluate('app.here') == 1, 'and Push still walks'); b.close()
@check
def dropped_wire(p):
    '''One lost request, whichever it is, costs a moment and not the street'''
    for path, need in [('css/page.css', "getComputedStyle(document.getElementById('street')).position === 'fixed'"), ('js/main.js', 'true'), ('js/sheet.js', 'true'), ('vendor/three.js', 'true'), ('js/people.js', 'true'), ('assets/street.bin', 'true'), ('assets/tex/lm_on.webp', 'true'), ('assets/tex/fascia1.webp', 'true'), ('vendor/rapier.wasm.gz', 'true'), ('assets/audio/dooropen.mp3', 'true')]:
        b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--force_high_performance_gpu']); c = b.new_context(viewport={'width': 1280, 'height': 800}); g = c.new_page(); lost = []
        g.route('**/' + path + '*', lambda r: (lost.append(1), r.abort('connectionrefused')) if not lost else r.continue_()); said = []; g.on('console', lambda m: m.type == 'warning' and said.append(m.text[:120]))
        g.goto(BASE + '/?debug')
        try: g.wait_for_function(f"({LIVE}) && ({need})", timeout=20000); g.wait_for_timeout(1200); fine = len(lost) and not g.evaluate("document.documentElement.classList.contains('flat')") and g.evaluate("(() => { const a = app.sheet.el.getBoundingClientRect(); return a.width < 500 && a.right <= innerWidth && app.walk.H === innerHeight })()")
        except Exception as e: fine = False
        ok(fine, f'{path}  {said[:2] if not fine else ""}'); b.close()
@check
def slow_wire(p):
    '''On a slow line no loose words are shown on the door, and if the script never comes the words are readable without it'''
    with Visit(p, slow=1.2, wait=None) as v:
        seen = []
        for i in range(30): v.wait(.15); seen.append(v.js("(() => { const w = document.querySelector('main .words'); return w ? getComputedStyle(w).visibility : 'placed' })()"))
        ok('visible' not in seen and v.js("document.querySelectorAll('#text .words').length") == 12, 'no words anywhere but on the sheet')
    b = p.chromium.launch(channel='msedge'); g = b.new_page(); g.route('**/js/sheet.js', lambda r: r.abort()); g.goto(BASE + '/'); g.wait_for_timeout(2600); ok(g.is_visible('#watchers .words') and not g.is_visible('#sheet'), 'one long sheet of words'); b.close()
@check
def bad_start(p):
    '''A street that fails in its first frame is not left half alive: the pictures stay, and stay alone'''
    with Visit(p, wait=None, quiet=('broken on purpose',), init="WebGL2RenderingContext.prototype.drawElementsInstanced = function () { throw new Error('broken on purpose'); }") as v:
        v.pg.wait_for_function("document.documentElement.classList.contains('flat')", timeout=30000); v.wait(3); ok(not v.js("document.documentElement.classList.contains('live')"), 'pictures only'); v.pg.click('#push'); v.wait(3.5); ok(v.js('app.here') == 1, 'and Push walks')
@check
def keyboard(p):
    '''From the door to a shop and its button without a mouse'''
    with Visit(p) as v:
        v.pg.focus('#push'); v.pg.keyboard.press('Enter'); v.wait(5.5); ok('Watchers' in v.js("document.activeElement.textContent"), 'put down at the heading'); v.pg.keyboard.press('Tab'); ok(v.js("document.activeElement.dataset.act") == 'tram', 'next is the first word to press')
        v.pg.focus('#map a:nth-of-type(8)'); v.pg.keyboard.press('Enter'); v.wait(6); ok('Stitches' in v.js("document.activeElement.textContent"), 'the map does the same'); ok(v.js("document.querySelectorAll('main .words').length") == 0, 'one copy of the words')
@check
def stillness(p):
    '''Reduced motion: no walking, no flicker, no shaking'''
    with Visit(p, reduced_motion='reduce') as v:
        v.pg.click('#push'); v.wait(1); ok(v.js('app.here') == 1, 'there at once'); v.go(7, 1); P = "[...app.walk.cam.position].map(x => +x.toFixed(4))"; a = v.js(P); v.pg.mouse.move(200, 300); v.js("app.wave(0, 2, -70, 1)"); v.wait(.4); ok(a == v.js(P) and v.js('app.post.u.uShake.value') == 0, 'the camera holds still')

names = sys.argv[1:]
with sync_playwright() as p:
    for f in ALL:
        if names and f.__name__ not in names: continue
        print(f'{f.__name__}: {f.__doc__}'); t = time.time()
        try: f(p)
        except Exception as e: ok(False, f'{f.__name__} stopped: ' + ' '.join(str(e).split())[:260])
print(f'\n{len(bad)} failed' if bad else '\nall well'); sys.exit(bool(bad))
