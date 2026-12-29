"""Unified route template regression: every theme route shares one responsive layout.

Checks all four bilingual routes (France, UK, Australia, Russia) at the required
viewports 390 / 768 / 1440 / 1920:

- no horizontal overflow, no JS errors, every image loads
- <= 768: single column, phone/tablet layout untouched
- >= 1024: 1200px canvas centred, title/hero span the canvas, intro copy uses
  two reading columns
- city sections with a lead photo or map (UK, Australia, Russia) keep a media
  column plus a wider reading column; sections without one (France) let the day
  list span the full row in two text columns
"""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ('australia-15-days', 'uk-15-days', 'france-15-days', 'russia-prison-travel')
WIDTHS = (390, 768, 1440, 1920)

server = ThreadingHTTPServer(('127.0.0.1', 8769), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'

MEASURE = '''() => {
  const main = document.querySelector('main').getBoundingClientRect();
  const intro = getComputedStyle(document.querySelector('.intro-copy')).columnCount;
  const hero = document.querySelector('.hero-photo img').getBoundingClientRect();
  const sections = [...document.querySelectorAll('.city-section')].map(sec => {
    const sr = sec.getBoundingClientRect();
    const media = sec.querySelector(':scope > .route-photo, :scope > aside');
    const dl = sec.querySelector(':scope > .day-list');
    const mr = media ? media.getBoundingClientRect() : null;
    const dr = dl.getBoundingClientRect();
    const days = [...dl.querySelectorAll(':scope > .day')].map(d => d.getBoundingClientRect());
    return {
      cols: getComputedStyle(sec).gridTemplateColumns,
      w: sr.width,
      hasMedia: !!media,
      mediaW: mr ? mr.width : 0,
      dlLeft: dr.left,
      dlW: dr.width,
      dlCols: getComputedStyle(dl).columnCount,
      dayWidths: days.map(r => r.width),
      dayLefts: days.map(r => Math.round(r.left)),
    };
  });
  return {
    vw: innerWidth,
    sw: document.documentElement.scrollWidth,
    mainLeft: main.left,
    mainW: main.width,
    introCols: intro,
    heroW: hero.width,
    heroRatio: hero.width / hero.height,
    sections,
  };
}'''

errors = []
try:
    with sync_playwright() as pw:
        launch_kw = {'args': ['--no-sandbox']}
        exe = os.environ.get('CHROMIUM_PATH')
        if exe:
            launch_kw['executable_path'] = exe
        browser = pw.chromium.launch(**launch_kw)
        for width in WIDTHS:
            for lang in ('', '/en'):
                for route in ROUTES:
                    path = f'{lang}/routes/{route}/'
                    page = browser.new_page(viewport={'width': width, 'height': 900})
                    page_errors = []
                    page.on('pageerror', lambda e: page_errors.append(str(e)))
                    page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                    resp = page.goto(base + path)
                    assert resp and resp.ok, (path, resp.status if resp else None)
                    page.locator('figure img').evaluate_all("(imgs) => imgs.forEach(i => i.loading = 'eager')")
                    page.wait_for_function('Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)')
                    m = page.evaluate(MEASURE)
                    assert not page_errors, (path, page_errors)
                    assert m['sw'] <= m['vw'], (path, width, m['sw'], m['vw'])
                    assert m['sections'], (path, 'no city sections')

                    if width <= 768:
                        # Phone/tablet: single stacked column, untouched proportions.
                        for sec in m['sections']:
                            assert len(sec['cols'].split()) == 1, (path, width, sec['cols'])
                            assert abs(sec['dlW'] - sec['w']) < 2, (path, width, sec['dlW'], sec['w'])
                            assert sec['dlCols'] in ('auto', '1'), (path, width, sec['dlCols'])
                        assert m['introCols'] in ('auto', '1'), (path, width, m['introCols'])
                        if width == 390:
                            assert abs(m['mainW'] - (390 - 34)) < 2, (path, m['mainW'])
                    else:
                        # Desktop: 1200px canvas centred, hero/copy fill it deliberately.
                        assert abs(m['mainW'] - 1200) < 2, (path, width, m['mainW'])
                        assert abs(m['mainLeft'] - (width - 1200) / 2) < 2, (path, width, m['mainLeft'])
                        assert m['introCols'] == '2', (path, width, m['introCols'])
                        assert abs(m['heroW'] - 1200) < 2, (path, width, m['heroW'])
                        assert 1.9 <= m['heroRatio'] <= 2.1, (path, width, m['heroRatio'])
                        for sec in m['sections']:
                            assert abs(sec['w'] - 1200) < 2, (path, width, sec['w'])
                            if sec['hasMedia']:
                                # Photo/map column + wider reading column, side by side.
                                assert 340 <= sec['mediaW'] <= 520, (path, width, sec['mediaW'])
                                assert sec['dlLeft'] >= sec['mediaW'] + 20, (path, width, sec['dlLeft'], sec['mediaW'])
                                assert sec['dlW'] > sec['mediaW'], (path, width, sec['dlW'], sec['mediaW'])
                            else:
                                # No lead media (France): full-width day list in two balanced columns.
                                assert abs(sec['dlW'] - sec['w']) < 2, (path, width, sec['dlW'], sec['w'])
                                assert sec['dlCols'] == '2', (path, width, sec['dlCols'])
                                assert sec['dayWidths'] and max(sec['dayWidths']) < sec['w'] * 0.55, (path, width, sec['dayWidths'])
                    page.close()
                    print(f'{width:4} {path:38} PASS')
        for lang in ('', '/en'):
            for route in ('/routes/australia-15-days/', '/routes/russia-prison-travel/',
                          '/places/fort-smith-national-historic-site.html'):
                page = browser.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
                page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                page.goto(base + lang + route)
                images = page.locator('img[srcset*="/assets/responsive/"]')
                assert images.count(), (lang, route)
                images.evaluate_all("imgs => Promise.all(imgs.map(i => {i.loading='eager';return i.decode()}))")
                assert images.evaluate_all("imgs => imgs.every(i => i.currentSrc.includes('/assets/responsive/'))"), (lang, route)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (lang, route)
                page.close()
        # Spain uses six regional maps and a national overview instead of a fixed daily itinerary.
        for lang in ('', '/en'):
            for width in WIDTHS:
                page = browser.new_page(viewport={'width': width, 'height': 900})
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                response = page.goto(base + lang + '/routes/spain-prison-travel/')
                assert response and response.ok
                page.locator('figure img').evaluate_all("(imgs) => imgs.forEach(i => i.loading = 'eager')")
                page.wait_for_function('Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)')
                assert page.locator('.spain-place').count() == 16
                assert page.locator('.itinerary-map').count() == 7
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (lang, width)
                assert not errors, errors
                page.close()
            page = browser.new_page(viewport={'width': 390, 'height': 844})
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            page.goto(base + lang + '/?q=' + ('Spain' if lang else '%E8%A5%BF%E7%8F%AD%E7%89%99'))
            assert page.locator('#home-search-list a[href="' + lang + '/routes/spain-prison-travel/"]').count() == 1
            page.close()
            print('Spain route and search', lang or 'zh', 'PASS')
        browser.close()
finally:
    server.shutdown()
print('Route layout template: all passed')
