"""ページをブラウザで動かす検査。クイズの全形式を解き、例外とはみ出しがないかを見る。写真の通信は偽物で返す。
使い方: pip install playwright pillow && playwright install chromium && python3 tests/page.py"""
import functools, http.server, io, pathlib, threading
from urllib.parse import unquote
from PIL import Image
from playwright.sync_api import sync_playwright
D = pathlib.Path(__file__).resolve().parent.parent/'docs'
b = io.BytesIO(); Image.new('RGB', (640, 420), (120, 150, 170)).save(b, 'JPEG'); JPG = b.getvalue(); CORS = {'access-control-allow-origin': '*'}
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
S = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(D))); threading.Thread(target=S.serve_forever, daemon=True).start()
U = f'http://localhost:{S.server_port}/'
def fake(r):
    u = unquote(r.request.url)
    if u.startswith(U): return r.continue_()
    if 'pageimages' in u: return r.fulfill(json={'query': {'pages': [{'title': 'x', 'thumbnail': {'source': 'https://thumb.wikimedia.org/a.jpg', 'width': 640, 'height': 420}, 'pageimage': 'A_b.jpg'}]}}, headers=CORS)
    if 'imageinfo' in u: return r.fulfill(json={'query': {'pages': [{'title': 'x', 'imageinfo': [{'extmetadata': {'Artist': {'value': '<a href="x">Taro <img src=x onerror=alert(1)></a>'}, 'LicenseShortName': {'value': 'CC BY-SA 4.0'}, 'LicenseUrl': {'value': 'https://creativecommons.org/licenses/by-sa/4.0'}}}]}]}}, headers=CORS)
    if 'thumb.wikimedia' in u: return r.fulfill(body=JPG, content_type='image/jpeg')
    r.abort()
with sync_playwright() as p:
    g = p.chromium.launch(args=['--no-proxy-server']).new_context(viewport={'width': 390, 'height': 900}).new_page(); err = []
    g.on('pageerror', lambda e: err.append(str(e))); g.route('**/*', fake); wide = lambda: g.evaluate('document.documentElement.scrollWidth')
    for v in ('', '#law', '#compare', '#data', '#t-9606'):
        g.goto('about:blank'); g.goto(U + v); g.wait_for_selector('#kind option', state='attached'); g.wait_for_timeout(300); assert wide() <= 390, (v, wide())
        assert g.locator('footer a[href*="edrdg.org/edrdg/licence"]').is_visible(), v
    g.goto('about:blank'); g.goto(U + '#quiz'); g.wait_for_selector('.q'); cred = 0
    for k in g.eval_on_selector_all('#kind option', 'o=>o.map(x=>x.value)')[1:]:
        g.select_option('#kind', k); g.wait_for_timeout(300)
        for _ in range(5):
            g.wait_for_selector('.ch button,#wi'); g.wait_for_timeout(680)  # 表示から0.6秒は誤タップ防止で押せない
            if g.query_selector('#wi'): g.fill('#wi', 'x'); g.click('#wf button')
            else: g.click('.ch button >> nth=1')
            g.wait_for_selector('#next'); g.wait_for_timeout(80); cred += g.locator('a[rel~=license]').count(); assert wide() <= 390, k; g.click('#next')
    assert cred, 'ライセンスへのリンクが出ていない'; assert not err, err; print('OK', 'ライセンスへのリンク', cred)
