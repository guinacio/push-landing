# uv run --no-project --with playwright python -X utf8 tools/book_check.py      (BASE, default http://127.0.0.1:8123)
# The notebook against a stand-in service: no model, no money.
import json, os, sys, tempfile
BASE, SHOTS = os.environ.get('BASE', 'http://127.0.0.1:8123'), tempfile.mkdtemp(prefix='book-')
from playwright.sync_api import sync_playwright
PAGE = ['alt: A kettle on a roof', '# kettle', 'black 4: 100 100, 400 120, 380 440', 'fill red 3 30: 100 100, 400 120, 380 440', 'write black 3 40 90 880: not yet']
bad = 0
def ok(v, t):
    global bad; bad += not v; print('  ok  ' if v else '  FAIL', t)
def nd(lines, end={'end': True}): return {'status': 200, 'content_type': 'application/x-ndjson', 'headers': {'access-control-allow-origin': '*'}, 'body': '\n'.join(json.dumps({'l': l}) for l in lines) + '\n' + json.dumps(end) + '\n'}
def js(o, status=200): return {'status': status, 'content_type': 'application/json', 'headers': {'access-control-allow-origin': '*'}, 'body': json.dumps(o)}
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge')
    def visit(reply, reduced=False, w=1280, h=800, store=None):
        c = b.new_context(viewport={'width': w, 'height': h}, reduced_motion='reduce' if reduced else 'no-preference'); g = c.new_page(); g.errs = []; g.sent = []; g.on('pageerror', lambda e: g.errs.append(str(e)))
        def serve(r):
            if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type'})
            g.sent.append(json.loads(r.request.post_data)); a = reply(len(g.sent)) if callable(reply) else reply; r.abort() if a is None else r.fulfill(**a)
        g.route('**/v1/push/**', serve)
        if store is not None: g.add_init_script(f"localStorage['push.book.1'] = {json.dumps(store)}")
        g.goto(BASE + '/?pictures'); g.wait_for_timeout(1200); g.locator('#map a').first.click(); g.wait_for_timeout(2500); g.locator('#book').click(); g.wait_for_selector('.book[open]'); g.wait_for_timeout(400); return g
    def draw(g, t): g.fill('#book-ask', t); g.keyboard.press('Tab'); g.locator('.go').click(); g.wait_for_function("!document.querySelector('.go').disabled", timeout=30000)
    told = lambda g: g.locator('.told').inner_text(); kept = lambda g: g.evaluate("JSON.parse(localStorage['push.book.1'] || '[]')")
    print('a page is drawn, kept, and there after a reload'); g = visit(nd(PAGE)); draw(g, 'Should I sell the car?'); ok('could go' in told(g), told(g)); ok(len(kept(g)) == 1 and kept(g)[0]['lines'] == PAGE, 'kept as it came'); ok(g.locator('.leaf').get_attribute('aria-label') == 'A kettle on a roof', 'and described')
    g.reload(); g.wait_for_timeout(1500); g.locator('#map a').first.click(); g.wait_for_timeout(2500); g.locator('#book').click(); g.wait_for_timeout(600); ok(g.locator('.book p.aside', has_text='sell the car').count() == 1, 'still the last page')
    print('a changed decision answers the page before'); g.locator('.change').click(); g.unroute('**/v1/push/**'); sent = []
    g.route('**/v1/push/**', lambda r: (sent.append(json.loads(r.request.post_data)), r.fulfill(**nd(['alt: gone', 'strike kettle', '# road', 'again kettle 100 200 60', 'again ghost 1 1 90'])))); draw(g, 'I kept it.'); ok(sent[0]['before']['things'][0]['name'] == 'kettle' and sent[0]['before']['ask'] == 'Should I sell the car?', 'the service is told what was there'); ok(kept(g)[1]['before'] == kept(g)[0]['id'], 'and the two are tied together'); ok('ghost' not in json.dumps(kept(g)), 'nothing comes back that was not there'); g.locator('.turn').first.click(); g.wait_for_timeout(300); g.screenshot(path=f'{SHOTS}/struck.png'); ok(not g.errs, f'no errors {g.errs}')
    print('trouble, limits, no service'); g = visit(js({'gentle': {'text': 'Talk to somebody.', 'links': [{'name': 'here', 'url': 'https://findahelpline.com'}, {'name': 'x', 'url': 'javascript:alert(1)'}]}})); draw(g, 'something heavy'); ok(told(g) == 'Talk to somebody.' and g.locator('.help a').count() == 1, 'a plain answer, one safe link'); ok(kept(g) == [], 'and no page')
    for code, e in ((429, 'slow'), (503, 'closed'), (422, 'not-this')): g = visit(js({'error': e}, code)); draw(g, 'anything at all'); ok(told(g) and g.input_value('#book-ask') == 'anything at all', f'{e}: {told(g)}')
    g = visit(None); draw(g, 'anything at all'); ok('old pages' in told(g), told(g)); g.locator('.turn').first.click(); ok(g.locator('.book p.aside').inner_text() != '', 'the first pages are there without it')
    print('what a page cannot do'); g = visit(nd(['alt: <img src=x onerror=window.hit=1>', '<script>window.hit=1</script>', 'write black 3 40 90 100: <b>hi</b>', 'red 4: 1 1, 90 90'])); draw(g, '<img src=x onerror=window.hit=1>'); ok(not g.evaluate('window.hit') and g.locator('.book img, .book script').count() == 0, 'no markup from the model or the visitor'); g = visit(nd(PAGE), store='{broken'); ok(not g.errs, 'a damaged memory is an empty one')
    print('hands and habits'); g = visit(nd(PAGE), reduced=True); draw(g, 'Should I go?'); ok('could go' in told(g), 'reduced motion: the page is simply there'); g.keyboard.press('Escape'); g.wait_for_timeout(200); ok(g.evaluate("document.activeElement.id") == 'book', 'Escape puts it back, and you where you were')
    g = visit(nd(PAGE)); g.fill('#book-ask', 'Should I go?'); g.locator('.go').click(); g.wait_for_timeout(150); g.keyboard.press('Escape'); g.wait_for_timeout(300); g.locator('#book').click(); g.wait_for_timeout(500); ok(g.locator('.go').is_enabled(), 'closed while it was drawing: it can be asked again'); ok(not g.errs, f'no errors {g.errs}')
    for w, h in ((390, 844), (844, 390), (1024, 600), (320, 568), (1280, 800), (1366, 768), (1920, 1080)): g = visit(nd(PAGE), w=w, h=h); r = g.evaluate("(() => { const d = document.querySelector('.book'), q = d.getBoundingClientRect(); return [d.scrollWidth - d.clientWidth, Math.round(q.left), Math.round(innerWidth - q.right), [...d.querySelectorAll('button')].every(b => b.offsetHeight >= 40)]; })()"); g.screenshot(path=f'{SHOTS}/{w}.png'); ok(r[0] <= 0 and r[1] >= 0 and r[2] >= 0 and r[3], f'{w} x {h}: {r}'); ok(g.evaluate("document.querySelector('.book').scrollTop") == 0, 'opens at the drawing')
    b.close()
print('\npictures in', SHOTS); print('all well' if not bad else f'\n{bad} failed'); sys.exit(bool(bad))
