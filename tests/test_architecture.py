"""Bilingual architecture feature regression; run from the repository root."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
        for lang, url in [('zh-CN', '/architecture.html'), ('en', '/en/architecture.html')]:
            for width in (1440, 390, 320):
                page = browser.new_page(viewport={'width': width, 'height': 900})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base + url)
                page.wait_for_selector('#yearDisplay')
                assert page.locator('html').get_attribute('lang') == lang
                assert page.evaluate('D.length') == 218
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                for year, start, end in [(1880, 1871, 1880), (1881, 1881, 1890), (1890, 1881, 1890),
                                           (1891, 1891, 1900), (1900, 1891, 1900), (2027, 2021, 2027)]:
                    page.locator('#directYear').fill(str(year))
                    page.locator('#directYear').dispatch_event('change')
                    assert page.evaluate('bounds()') == [start, end]
                    assert page.evaluate('filtered.every(d=>d.year>=bounds()[0]&&d.year<=bounds()[1])')
                page.evaluate('setYear(1890)')
                page.locator('#yearMode').click()
                assert page.evaluate('bounds()') == [1890, 1890]
                page.locator('#decadeMode').click()
                assert page.evaluate('bounds()') == [1881, 1890]
                page.locator('#next').click()
                assert page.evaluate('bounds()')[0] > 1881
                page.locator('#lang').click()
                assert page.locator('html').get_attribute('lang') != lang
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert not errors, errors
                page.close()
        # The map itself must be visible and operable directly on the homepage.
        for url, lang in [('/', 'zh-CN'), ('/en/', 'en')]:
            for width in (1440, 390):
                page = browser.new_page(viewport={'width': width, 'height': 900})
                page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
                page.goto(base + url, wait_until='domcontentloaded')
                feature = page.locator('#architecture')
                feature.scroll_into_view_if_needed()
                frame_el = page.locator('#architecture-map')
                frame = page.frame_locator('#architecture-map')
                frame.locator('#yearDisplay').wait_for()
                assert frame.locator('html').get_attribute('lang') == lang
                assert frame.locator('html').evaluate("(el)=>el.classList.contains('architecture-embed')")
                assert frame.locator('#map').is_visible()
                assert frame.locator('.maplabel').count() > 0
                assert not frame.locator('#cards').is_visible()
                assert not frame.locator('header').is_visible()
                frame.locator('#directYear').fill('1881')
                frame.locator('#directYear').press('Tab')
                assert frame.locator('#yearDisplay').inner_text() == '1881 — 1890'
                frame.locator('.maplabel').first.click()
                frame.locator('#floatingDetail').wait_for(state='visible',timeout=5000)
                frame.locator('#closeDetail').click()
                # Resizing the child after a period change must not clip the timeline or legend.
                page.wait_for_function("""()=>{const f=document.querySelector('#architecture-map');const m=f.contentDocument.querySelector('main');return Math.abs(f.clientHeight-Math.ceil(m.getBoundingClientRect().height))<=2}""")
                assert frame_el.evaluate("(f)=>f.contentDocument.documentElement.scrollWidth <= f.clientWidth")
                assert page.locator('#architecture .architecture-cta').get_attribute('href') == ('/en/architecture.html' if lang=='en' else '/architecture.html')
                page.close()
        browser.close()
    print('PASS architecture desktop/mobile, both languages, time windows and navigation')
finally:
    server.shutdown()
