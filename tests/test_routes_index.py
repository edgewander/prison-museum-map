"""Check that the simplified bilingual route index preserves every itinerary and anchor."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ["spain-regional","netherlands-9","japan","canada-10","germany-15","italy-15","usa-ten","russia-seven","france-15","uk-15","australia-15","london","chile","malaysia","fremantle","serbia","albania"]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
        for path, title in [('/routes.html', '透过监狱看世界'), ('/en/routes.html', 'Through Prisons, Discover the World')]:
            for width in (320, 390, 1440):
                page = browser.new_page(viewport={'width': width, 'height': 900})
                page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                page.goto(base + path, wait_until='domcontentloaded')
                intro = page.locator('.itinerary-intro')
                assert intro.locator('h1').inner_text() == title
                assert intro.locator(':scope > *').count() == 1
                assert page.locator('.notebook-index').count() == 0
                assert intro.bounding_box()['height'] < 170
                assert page.locator('#routes > article.itinerary').evaluate_all('(els)=>els.map(el=>el.id)') == EXPECTED
                assert page.locator('#routes > article.itinerary').first.is_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (path, width)
                japan = page.locator('#routes > article#japan')
                japan_path = ('/en' if path.startswith('/en/') else '') + '/routes/japan-prison-travel/'
                assert japan.locator('h2 a').get_attribute('href') == japan_path
                assert japan.locator('a.text-link').get_attribute('href') == japan_path
                assert japan.locator('h2').inner_text() == ('Japan Beyond the Walls ↗' if path.startswith('/en/') else '透过监狱看日本 ↗')
                if width == 1440:
                    japan.locator('h2 a').click()
                    assert page.url == base + japan_path
                    assert page.locator('h1').inner_text() == ('Japan Beyond the Walls' if path.startswith('/en/') else '透过监狱看日本')
                page.close()
        browser.close()
    print('PASS compact bilingual route index: visible title only, all 17 itineraries and anchor IDs, mobile and desktop.')
finally:
    server.shutdown()
