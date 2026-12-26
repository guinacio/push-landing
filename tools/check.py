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
def turned(p):
    '''Turn the phone, or change the window, and you are still at the same shop'''
    for w, h, sizes in ((390, 844, ((844, 390), (390, 844))), (1280, 800, ((1280, 900), (1280, 700), (900, 800)))):
        with Visit(p, w=w, h=h) as v:
            for k in (3, 5, 9):
                v.go(k, 2.5); v.js("{ window.been = new Set(); const f = () => { been.add(app.here); window.watching = requestAnimationFrame(f); }; f(); } 0"); got = []
                for a, b in sizes: v.pg.set_viewport_size({'width': a, 'height': b}); v.wait(1.6); got.append(v.js('app.here'))
                ok(set(got) == {k} and v.js('[...been].join()') == str(k), f'{w} x {h}, shop {k}: {got}, and nowhere else on the way ({v.js("[...been].join()")})'); v.js('cancelAnimationFrame(watching)'); v.pg.set_viewport_size({'width': w, 'height': h}); v.wait(1)
@check
def glass(p):
    '''The steamed window: nothing wipes itself, the first touch is a touch, everything you did is on it, and it leaves nothing behind'''
    with Visit(p) as v:
        n = lambda: v.js('app.log.length'); lines = lambda: v.js('app.stops[9].L.join("; ")')
        v.go(6, 2.5); v.act('buy'); v.wait(1.5); v.go(5, 2.5); v.act('fish'); v.wait(.5); v.go(9, 3); L = lines(); ok('bought a' in L and 'smelled a fish' in L, L)
        v.js("{ window.strokes = []; const s = app.stops[9].s, w = s.wipe.bind(s); s.wipe = (...a) => { strokes.push(Math.hypot(a[2] - a[0], a[3] - a[1])); w(...a); }; } 0")
        v.pg.mouse.move(100, 700); v.pg.mouse.move(110, 700); v.pg.mouse.move(1200, 60); v.pg.mouse.move(700, 100); v.js('strokes.length = 0'); v.wait(.1); v.pg.mouse.move(120, 640); ok(v.js('strokes.length') == 1, 'a stroke is a stroke'); v.pg.mouse.move(1100, 400); v.wait(.2); v.js('strokes.length = 0'); v.pg.mouse.move(100, 100); ok(v.js('strokes.length') == 0, 'coming back over the glass from the sheet wipes nothing')
        v.act('wipe'); v.wait(.35); v.pg.mouse.move(60, 80)
        for i in range(60): v.pg.mouse.move(60 + (i % 2) * 640, 80 + i * 11)
        v.wait(3); ok(n() == 0, 'wiped, by hand and by itself at once'); v.go(4, 2.5); v.act('umbrella' if v.js("!!document.querySelector('#text .words.on [data-act=umbrella]')") else v.js("document.querySelector('#text .words.on [data-act]').dataset.act")); v.wait(.6); a = n(); v.pg.mouse.move(1200, 60); v.go(9, 5); ok(a > 0 and n() == a and not v.js('app.stops[9].clean'), f'the next time it does not wipe itself ({a}, {n()})')
        g = []
        for i in range(6): v.go(8, 1.6); v.go(9, 1.8); g.append(v.js('[app.renderer.info.memory.textures, app.renderer.info.memory.geometries].join()'))
        ok(len(set(g[1:])) == 1, f'six visits, the same memory: {g}')
        v.go(9, 2); r = v.js("(() => { const s = app.stops[9]; return [s.H, app.walk.H, app.walk.W]; })()"); v.pg.set_viewport_size({'width': 1000, 'height': 800}); v.wait(1); q = v.js("app.stops[9].H / 1024 * app.walk.W / app.walk.H"); ok(abs(q - 1) < .13, f'another window, another pane ({q:.2f})')
@check
def early_thread(p):
    '''The thread pulled before the street is here has been pulled'''
    with Visit(p, slow=10, wait=None) as v:
        v.pg.wait_for_selector('#map a'); v.wait(.6); v.pg.click('#map a:nth-of-type(8)'); v.wait(5); v.pg.focus('#thread'); v.pg.keyboard.press('End'); ok(not v.js('app.stops.length'), 'no street yet'); v.live(); v.wait(3); ok(v.js('app.thread') == 1 and v.js("app.done.has('stitches')"), f"mended all the same ({v.js('app.thread')})")
@check
def shuffle_buy(p):
    '''Buying while the cats change places is kept until they stop'''
    with Visit(p) as v:
        v.go(6, 2.5); v.act('shuffle'); v.wait(.5); v.act('buy'); ok(v.js("document.querySelector('#text .words.on [data-act=buy]').classList.contains('sure')"), 'the ring says it was heard'); ok(v.js('app.log.filter(e => e.what === "cat").length') == 0, 'not yet'); v.wait(3); ok(v.js('app.log.filter(e => e.what === "cat").length') == 1 and v.say(6), v.say(6)); ok(not v.js("!!document.querySelector('.act.sure')"), 'and the ring lets go')
        v.act('shuffle'); v.wait(.4); v.act('buy'); v.go(3, 4); ok(v.js('app.log.filter(e => e.what === "cat").length') == 1, 'walk away and you did not want it')
@check
def resting(p):
    '''A pointer that already rests on a word when its shop is reached is a thought too; a thought is over when you leave; a window that gets its focus back has none'''
    with Visit(p) as v:
        v.go(3, 2.5); q = v.pg.locator('#text .words.on [data-act]').first.bounding_box(); v.go(2, 2.5); v.pg.mouse.move(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); v.wait(.2); v.js("document.querySelector('#pushers') && 0"); v.go(3, 2.5); on = v.js("document.elementFromPoint(%f, %f)?.closest('.act')?.dataset.act || null" % (q['x'] + q['width'] / 2, q['y'] + q['height'] / 2)); v.pg.mouse.move(q['x'] + q['width'] / 2 + 1, q['y'] + q['height'] / 2); v.wait(.3); ok(on and v.js('app.stops[3].maybe') == on, f'thinking about {on}')
        v.pg.mouse.move(300, 400); v.go(7, 2.5); v.pg.keyboard.press('Tab'); v.pg.focus('[data-act=scream]'); v.wait(.2); a = v.js('app.stops[7].maybe'); v.pg.keyboard.press('PageDown'); v.wait(3); v.go(7, 2); ok(a and not v.js('app.stops[7].maybe || app.stops[7].on'), 'gone when you left')
@check
def forgotten(p):
    '''After the Wipers the crowd has had no ideas, and the door can be pushed again and remembered'''
    with Visit(p) as v:
        v.pg.click('#gently'); v.wait(5); v.go(3, 2.5)
        for k in ('dry', 'queue', 'stove'): v.act(k); v.wait(.3)
        v.go(9, 2.5); v.act('wipe'); v.wait(4.5); ok(v.js('app.log.length') == 0 and v.js('app.cast.crowd.ideas.length') == 0 and v.js('app.cast.crowd.locals.every(p => p.plan.length === 1)'), 'nobody had an idea'); v.go(3, 7); ok(not v.say(3), 'and the sheet does not say all three'); v.go(0, 3); v.pg.click('#push'); v.wait(5); ok(v.js('app.log.map(e => e.what + e.loud).join()') == 'doortrue', f"the door is remembered ({v.js('app.log.map(e => e.what + e.loud).join()')})")
@check
def trolley(p):
    '''The shopping trolley stays with its owner, whatever they are thinking'''
    with Visit(p) as v:
        v.go(3, 2); v.js("{ window.far = 0; window.seen = 0; const c = app.cast.crowd, k = app.cast.cart, put = k.put.bind(k); k.put = (x, y, z, ...r) => { const S = c.buf[0]; far = Math.max(far, Math.min(...c.people.flatMap((p, i) => p.who.cart ? [Math.hypot(S[i].x - x, S[i].z - z)] : []))); seen++; return put(x, y, z, ...r); }; } 0"); v.act('stove'); v.wait(8); v.act('queue'); v.wait(8); v.act('stove'); v.wait(8); ok(v.js('seen') > 100 and v.js('far') < .7, f"never further than {v.js('far'):.2f} m, looked {v.js('seen')} times")
@check
def half_mended(p):
    '''With the thread half pulled the sheet draws what a scream would break; let go a moment early and there is still a window to break'''
    with Visit(p) as v:
        v.go(7, 2.5); q = v.pg.locator('[data-act=scream]').bounding_box(); at = (q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); v.pg.mouse.move(*at); v.js("app.stops[7].hold('scream', true)"); v.pg.wait_for_function('app.stops[7].c > .955'); v.js("app.stops[7].hold('scream', false)"); v.wait(.6); s = v.js("({ n: app.stops[7].bt.filter(b => b !== null).length, pane: app.stops[7].crash !== null, c: app.stops[7].c })")
        if s['n'] == 25 and not s['pane']: ok(not v.js('app.stops[7].spent()'), f'a window is left {s}')
        v.pg.mouse.move(300, 400); v.js("app.stops[7].act('scream')"); v.wait(4); v.go(8, 2); v.js("{ const r = document.getElementById('thread'); r.value = 60; r.dispatchEvent(new Event('input', { bubbles: true })); } 0"); v.wait(2.5); v.go(7, 2.5); v.pg.mouse.move(*at); v.wait(.6); ok(v.js('app.stops[7].again()') is True, 'thinking about it, with the glass half back'); v.js("{ window.wrote = []; const s = app.sheet, w = s.write.bind(s); s.write = (t, ...a) => { wrote.push(t); w(t, ...a); }; } 0"); v.wait(.6); ok('oh no' in v.js('wrote'), 'the sheet says so')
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
    for path, need in [('css/page.css', "getComputedStyle(document.getElementById('street')).position === 'fixed'"), ('js/main.js', 'true'), ('js/sheet.js', 'true'), ('vendor/three.js', 'true'), ('js/people.js', 'true'), ('assets/street.bin', 'true'), ('assets/tex/lm_on.webp', 'true'), ('assets/tex/fascia1.webp', 'true'), ('vendor/rapier.wasm.gz', 'true'), ('assets/audio/dooropen.mp3', 'true'), ('js/sound.js', 'true'), ('js/stops/door.js', 'Object.keys(app.stops[0]).length > 5'), ('js/stops/reach.js', '[1, 3, 5].every(i => Object.keys(app.stops[i]).length > 5)')]:
        b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--force_high_performance_gpu']); c = b.new_context(viewport={'width': 1280, 'height': 800}); g = c.new_page(); lost = []
        g.route('**/' + path + '*', lambda r: (lost.append(1), r.abort('connectionrefused')) if not lost else r.continue_()); said = []; g.on('console', lambda m: m.type == 'warning' and said.append(m.text[:120]))
        g.goto(BASE + '/?debug')
        try: g.wait_for_function(f"({LIVE}) && ({need})", timeout=20000); g.wait_for_timeout(1200); fine = len(lost) and not g.evaluate("document.documentElement.classList.contains('flat')") and g.evaluate("(() => { const a = app.sheet.el.getBoundingClientRect(); return a.width < 500 && a.right <= innerWidth && app.walk.H === innerHeight })()")
        except Exception as e: fine = False
        ok(fine, f'{path}  {said[:2] if not fine else ""}'); b.close()
@check
def halved_wire(p):
    '''A file that breaks off half way is asked for again'''
    import http.server, threading, pathlib
    root = str(pathlib.Path(__file__).resolve().parent.parent)
    for path in ('vendor/rapier.wasm.gz', 'assets/street.bin', 'assets/tex/lm_on.webp', 'assets/tex/fascia1.webp'):
        asked = []
        class Half(http.server.SimpleHTTPRequestHandler):
            def __init__(s, *a): super().__init__(*a, directory=root)
            def log_message(s, *a): pass
            def do_GET(s):
                if path not in s.path: return super().do_GET()
                asked.append(1); d = (pathlib.Path(root) / path).read_bytes(); s.send_response(200); s.send_header('Content-Type', 'application/octet-stream' if not path.endswith('webp') else 'image/webp'); s.send_header('Content-Length', str(len(d))); s.end_headers(); s.wfile.write(d if len(asked) > 1 else d[:len(d) // 2]); s.close_connection = True
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Half); threading.Thread(target=srv.serve_forever, daemon=True).start(); b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--force_high_performance_gpu']); g = b.new_page(viewport={'width': 1280, 'height': 800}); g.goto(f'http://127.0.0.1:{srv.server_port}/?debug')
        try: g.wait_for_function(LIVE, timeout=30000); fine = len(asked) > 1
        except Exception: fine = False
        ok(fine, f'{path}, asked for {len(asked)} times'); b.close(); srv.shutdown()
@check
def looked_away(p):
    '''A tab left for a minute while it loads is still a street when you come back'''
    clock = "{ const now = performance.now.bind(performance), raf = requestAnimationFrame.bind(window); let off = 0, held = []; window.away = true; performance.now = () => now() + off; window.requestAnimationFrame = f => away ? (held.push(f), 0) : raf(t => f(t + off)); window.back = () => { off = 7e4; away = false; held.splice(0).forEach(f => raf(t => f(t + off))); }; setTimeout(() => { away = false; held.splice(0).forEach(f => raf(f)); setTimeout(() => { away = true; }, 300); }, 0); }"
    with Visit(p, wait=None, init=clock) as v: v.wait(6); v.js('back()'); v.live(); v.wait(1); ok(v.js("!document.documentElement.classList.contains('flat') && !app.pictures.only"), 'the street, not the pictures')
@check
def boot_chip(p):
    '''The graphics chip taken away while the street is still being built: given back, the street is whole; not given back, the pictures stay'''
    lose = "{ const t = setInterval(() => { if (!window.app?.street?.scene?.children.length || !app.renderer) return; clearInterval(t); const x = app.renderer.getContext().getExtension('WEBGL_lose_context'); x.loseContext(); BACK }, 5); }"
    quiet = ('Context Lost', 'Context Restored', 'CONTEXT_LOST', 'context lost', 'went away', 'WebGL')
    with Visit(p) as v: v.go(3, 3); whole = bright(v)
    with Visit(p, init=lose.replace('BACK', 'setTimeout(() => x.restoreContext(), 250);'), quiet=quiet) as v: v.go(3, 3); b = bright(v); ok(abs(whole - b) < whole * .12, f'as bright as ever: {whole:.1f}, {b:.1f}')
    with Visit(p, init=lose.replace('BACK', ''), quiet=quiet, wait=None) as v: v.pg.wait_for_function("document.documentElement.classList.contains('flat')", timeout=30000); v.wait(1); ok(v.js("!document.documentElement.classList.contains('live')"), 'pictures')
@check
def early_word(p):
    '''A word pressed after the shops are there and before the first frame is done, at a time that exists'''
    with Visit(p, slow=20, wait=None) as v:
        v.pg.wait_for_selector('#map a'); v.wait(.5); v.go(10, .5); v.pg.wait_for_function("app.stops.length > 3 && !!app.stops[10].act && app.stops[10].far === 0 && !!app.lights", polling=5, timeout=60000); early = not v.js("document.documentElement.classList.contains('live')"); v.js("app.stops[10].act('further')"); a = v.js('app.stops[10].off'); v.live(); v.wait(14); ok(early and a is not None and a > 0 and v.js('app.stops[10].k === 7 && !Number.isNaN(app.stops[10].show)') and v.js("document.querySelector('#text .words.on .act').offsetWidth") > 0, f'early {early}, due at {a}')
@check
def same_spot(p):
    '''Two clicks on one spot: each pushes only what was drawn. And what was moved is written down where it belongs'''
    with Visit(p) as v:
        v.go(2, 3); v.js("{ window.done = []; const T = app.time, c = T.commit.bind(T); T.commit = a => { done.push(T.key); c(a); }; } 0"); v.pg.mouse.move(388, 402); v.pg.mouse.move(389, 402); v.wait(1.6); v.pg.mouse.down(); v.pg.mouse.up(); v.wait(7); v.pg.mouse.down(); v.pg.mouse.up(); v.wait(2); d = v.js('done'); ok(len(d) == 2 and all(d), f'both were drawn first: {d}')
        v.act('stack'); v.wait(2); v.act('shove'); v.wait(1.2); v.js("app.note('thought', { n: 'dry' })"); v.wait(3); ok(v.js("app.log.at(-1).n") == 'dry' and v.js("app.log.findLast(e => e.what === 'shove').n > 0"), 'the late report goes to its own entry')
@check
def refused_tape(p):
    '''A file that cannot be played is said to be one, tape or no tape, street or pictures'''
    junk = dict(name='notes.mp3', mimeType='audio/mpeg', buffer=b'this is not music' * 40)
    with Visit(p, quiet=('decode', 'DEMUXER')) as v:
        v.js("{ window.wrote = []; const s = app.sheet, w = s.write.bind(s); s.write = (t, ...a) => { wrote.push(t); w(t, ...a); }; app.deck.tape = 'good'; } 0"); v.pg.set_input_files('#sound input[type=file]', junk); v.wait(1.5); w = [t for t in v.js('wrote') if 'cannot play' in t or 'will not load' in t]; ok(w, 'on the drawing, over the tape that plays on'); ok(v.js("document.getElementById('where').textContent") in w, 'and read out')
    with Visit(p, q='&pictures', wait="document.documentElement.classList.contains('flat') && app.sound", quiet=('decode', 'DEMUXER')) as v: v.wait(.6); v.pg.set_input_files('#sound input[type=file]', junk); v.wait(1.5); ok('play' in v.js("document.getElementById('where').textContent"), 'in the picture edition too')
@check
def upright(p):
    '''The film's player never lies over the words when the window is turned'''
    with Visit(p, w=1180, h=820) as v: v.go(11, 3); v.pg.click('#listen .act'); v.wait(1); v.go(1, 3); ok(v.js("!!document.querySelector('.player.docked')"), 'docked'); v.pg.set_viewport_size({'width': 820, 'height': 1180}); v.wait(1); ok(not v.js("!!document.querySelector('.player')"), 'gone: there is no corner to spare')
@check
def poster_back(p):
    '''Walk ahead on the pictures and back, and the door has its own picture again'''
    with Visit(p, slow=1.5, wait=None) as v: v.pg.wait_for_selector('#map a'); v.wait(1); v.go(5, 2); a = v.js("document.getElementById('poster').src"); v.go(0, 2); ok('see-5' in a and 'see-0' in v.js("document.getElementById('poster').src"), 'see-5, then see-0')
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
    with Visit(p, reduced_motion='reduce') as v: v.pg.focus('#push'); v.pg.keyboard.press('Enter'); v.wait(.6); ok('Watchers' in v.js('document.activeElement.textContent') and v.js('document.activeElement !== document.body'), 'without motion too')
@check
def stillness(p):
    '''Reduced motion: no walking, no flicker, no shaking'''
    with Visit(p, reduced_motion='reduce') as v:
        v.pg.click('#push'); v.wait(1); ok(v.js('app.here') == 1, 'there at once'); v.go(7, 1); P = "[...app.walk.cam.position].map(x => +x.toFixed(4))"; a = v.js(P); v.pg.mouse.move(200, 300); v.js("app.wave(0, 2, -70, 1)"); v.wait(.4); ok(a == v.js(P) and v.js('app.post.u.uShake.value') == 0, 'the camera holds still')
        v.go(8, 1); v.pg.mouse.move(300, 300); c = v.pg.locator('#thread').bounding_box(); shots = set()
        for i in range(30): shots.add(v.pg.screenshot(clip=dict(x=c['x'], y=c['y'], width=c['width'], height=c['height']))); v.wait(.12)
        ok(len(shots) == 1, f'the needle does not tug ({len(shots)} pictures)')

names = sys.argv[1:]
with sync_playwright() as p:
    for f in ALL:
        if names and f.__name__ not in names: continue
        print(f'{f.__name__}: {f.__doc__}'); t = time.time()
        try: f(p)
        except Exception as e: ok(False, f'{f.__name__} stopped: ' + ' '.join(str(e).split())[:260])
print(f'\n{len(bad)} failed' if bad else '\nall well'); sys.exit(bool(bad))
