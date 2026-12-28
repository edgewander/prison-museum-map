"""Regression for the three bilingual national routes and their geographic maps."""
import os
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
import threading
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(('127.0.0.1', 8768), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--no-sandbox'], **({'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}))
        for en in ('', '/en'):
            for route, count in [('france', 13), ('uk', 10), ('australia', 6)]:
                for width in (320, 390, 768, 1440):
                    page = browser.new_page(viewport={'width': width, 'height': 900})
                    page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                    page.goto(f'{base}{en}/routes/{route}-15-days/')
                    assert page.locator('section.day').count() == 15
                    assert page.locator('.itinerary-map .map-key li').count() == count
                    page.locator('figure img').evaluate_all("(imgs)=>imgs.forEach(i=>i.loading='eager')")
                    page.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (route, en, width)
                    if route == 'france':
                        stops = page.locator('section.day').evaluate_all("(days)=>days.flatMap(d=>d.dataset.prisonStops.split(',').filter(Boolean).map(Number))")
                        assert stops == list(range(1, 15)), stops
                        assert page.locator('figure.route-photo').count() == 9
                        if width in (390, 1440):
                            (ROOT/'screenshots').mkdir(exist_ok=True)
                            page.screenshot(path=str(ROOT/'screenshots'/f'france-{"en" if en else "zh"}-{width}.png'), full_page=True)
                        page.locator('header a[hreflang]').click()
                        assert ('/en/' in page.url) == (not en)
                    page.close()
                    print(route, en or 'zh', width, 'PASS')
            page = browser.new_page(viewport={'width':390,'height':900})
            page.goto(base+en+'/')
            assert page.locator(f'.route-list .route-card[href="{en}/routes/france-15-days/"]').count() == 1
            assert page.locator(f'.route-list .route-card[href="{en}/routes/france-15-days/"]').is_hidden()
            page.goto(base+en+'/routes.html')
            assert page.locator('article.itinerary#france-15').count() == 1
            page.locator('#france-15 h2 a').click()
            assert page.url.endswith('/routes/france-15-days/')
            page.close()
        browser.close()
finally:
    server.shutdown()

