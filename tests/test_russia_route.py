"""Bilingual Russia route, geographic maps, photos, and responsive navigation."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
import threading, os
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',8769),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:8769'
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=['--no-sandbox'], **({'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}))
        for en in ('','/en'):
            for width in (320,390,768,1440):
                page=browser.new_page(viewport={'width':width,'height':900})
                page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
                page.goto(base+en+'/routes/russia-prison-travel/')
                assert page.locator('article.city-section').count()==7
                assert page.locator('.itinerary-map').count()==8
                assert page.locator('.gaze-diagram').count()==1
                assert page.locator('.national-map .map-key li').count()==7
                assert page.locator('.route-steps a').count()==7
                for j,d in enumerate(('6–7','3–4','7–9','5–7','5–7','7–10','4–5')):
                    assert d in page.locator('.route-steps a').nth(j).inner_text()
                page.locator('figure img').evaluate_all("(imgs)=>imgs.forEach(i=>i.loading='eager')")
                page.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(en,width)
                if width in (390,1440):
                    (root/'screenshots').mkdir(exist_ok=True)
                    page.screenshot(path=str(root/'screenshots'/f'russia-{en.strip("/") or "zh"}-{width}.png'))
                page.locator('header a[hreflang]').click()
                assert ('/en/' in page.url)==(not en)
                print('Russia',en or 'zh',width,'PASS')
                page.close()
            page=browser.new_page(viewport={'width':390,'height':900})
            page.goto(base+en+'/')
            assert page.locator(f'.route-list .route-card[href="{en}/routes/russia-prison-travel/"]').count() == 1
            assert page.locator(f'.route-list .route-card[href="{en}/routes/russia-prison-travel/"]').is_hidden()
            page.goto(base+en+'/routes.html')
            assert page.locator('article.itinerary#russia-seven').count()==1
            page.locator('#russia-seven h2 a').click()
            assert page.url.endswith('/routes/russia-prison-travel/')
            page.close()
        browser.close()
finally:
    server.shutdown()

