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
        for url, lang, heading in [('/', 'zh-CN', '监狱的另一面'), ('/en/', 'en', 'The Other Side of Prison')]:
            for width in (1440, 390):
                page = browser.new_page(viewport={'width': width, 'height': 900})
                page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
                page.goto(base + url, wait_until='domcontentloaded')
                assert page.locator('#discover-title').inner_text() == heading
                feature = page.locator('#architecture')
                feature.scroll_into_view_if_needed()
                frame_el = page.locator('#architecture-map')
                assert frame_el.get_attribute('allow') == 'fullscreen'
                assert frame_el.get_attribute('allowfullscreen') is not None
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
                # Embedded fullscreen: iframe is promoted to fullscreen, then restored with exact height.
                assert frame.locator('#fullscreen').inner_text() == ('全屏' if lang=='zh-CN' else 'Fullscreen')
                frame.locator('#fullscreen').click()
                page.wait_for_function("()=>document.fullscreenElement?.id==='architecture-map'&&document.getElementById('architecture-map').classList.contains('architecture-iframe-fullscreen')")
                assert 'architecture-iframe-fullscreen' in (frame_el.get_attribute('class') or '')
                assert frame.locator('html').evaluate("el=>el.classList.contains('architecture-fullscreen')")
                assert frame.locator('.timeline').is_visible()
                assert frame.locator('#fullscreen').inner_text() == ('退出全屏' if lang=='zh-CN' else 'Exit fullscreen')
                frame.locator('#fullscreen').click()
                page.wait_for_function("()=>!document.fullscreenElement&&!document.getElementById('architecture-map').classList.contains('architecture-iframe-fullscreen')")
                assert frame.locator('#yearDisplay').inner_text() == '1881 — 1890'
                page.wait_for_function("""()=>{const f=document.querySelector('#architecture-map');const m=f.contentDocument.querySelector('main');return Math.abs(f.clientHeight-Math.ceil(m.getBoundingClientRect().height))<=2}""")
                page.close()

        # Fullscreen on the standalone pages: native API, landscape layout, preserved state, detail popup.
        for url, lang, enter, exit_text, hint in [('/architecture.html', 'zh-CN', '全屏', '退出全屏', '横屏观看效果更佳'),
                                                  ('/en/architecture.html', 'en', 'Fullscreen', 'Exit fullscreen', 'Rotate your phone')]:
            for width, height in [(1440, 900), (844, 390), (390, 844)]:
                page = browser.new_page(viewport={'width': width, 'height': height}, has_touch=width < 900)
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base + url)
                page.wait_for_selector('#yearDisplay')
                assert page.locator('#fullscreen').inner_text() == enter
                page.locator('#directYear').fill('1531')
                page.locator('#directYear').press('Tab')
                page.locator('.chip').first.click()
                assert page.locator('.maplabel').count() > 0
                page.locator('#fullscreen').click()
                page.wait_for_function("()=>document.fullscreenElement?.id==='fsRoot'")
                assert page.locator('html').evaluate("el=>el.classList.contains('architecture-fullscreen')")
                assert page.locator('#fullscreen').inner_text() == exit_text
                assert not page.locator('header').is_visible()
                assert not page.locator('#kicker').is_visible()
                assert not page.locator('.galleryhead').is_visible()
                assert not page.locator('.mapcaption').is_visible()
                assert page.locator('.timeline').is_visible()
                assert page.locator('#play').is_visible()
                assert page.locator('#decadeMode').is_visible()
                assert page.locator('#yearMode').is_visible()
                assert page.locator('.filters .chip').first.is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator('#stage').evaluate("el=>el.clientWidth>=innerWidth-2&&el.clientHeight>=180")
                assert page.locator('.chip').first.get_attribute('aria-pressed') == 'true'
                page.locator('.maplabel').first.click()
                page.locator('#floatingDetail').wait_for(state='visible', timeout=5000)
                assert page.locator('#closeDetail').is_visible()
                page.locator('#closeDetail').click()
                hint_box = page.locator('#rotateHint')
                if width < 500 and height > width:
                    assert hint_box.is_visible()
                    assert hint in hint_box.inner_text()
                    page.locator('.rotate-close').click()
                    assert not hint_box.is_visible()
                else:
                    assert not hint_box.is_visible()
                page.locator('#play').click()
                assert page.evaluate('!!running')
                assert page.locator('#play').inner_text() == ('暂停' if lang=='zh-CN' else 'Pause'), (lang, width, page.locator('#play').inner_text())
                page.locator('#fullscreen').click()
                page.wait_for_function("()=>!document.fullscreenElement&&!document.documentElement.classList.contains('architecture-fullscreen')")
                assert page.locator('header').is_visible()
                assert page.evaluate('bounds()[0]') >= 1071
                assert page.locator('.chip').first.get_attribute('aria-pressed') == 'true'
                assert page.evaluate('!!running')
                page.locator('#play').click()
                assert not errors, errors
                page.close()
        # iOS Safari fallback: no element Fullscreen API and no Screen Orientation lock.
        page = browser.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        page.add_init_script("""
          delete Element.prototype.requestFullscreen;
          delete Element.prototype.webkitRequestFullscreen;
          try{Object.defineProperty(screen,'orientation',{value:undefined,configurable:true})}catch(e){}
        """)
        page.goto(base + '/architecture.html')
        page.wait_for_selector('#yearDisplay')
        page.locator('#fullscreen').click()
        page.wait_for_timeout(120)
        assert page.locator('html').evaluate("el=>el.classList.contains('architecture-fullscreen')")
        assert page.locator('#fullscreen').inner_text() == '退出全屏'
        assert page.locator('#stage').evaluate("el=>Math.abs(el.getBoundingClientRect().height-el.clientHeight)<=2&&el.clientHeight>=400")
        assert page.locator('#rotateHint').is_visible()
        assert not page.locator('header').is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('#fullscreen').click()
        assert not page.locator('html').evaluate("el=>el.classList.contains('architecture-fullscreen')")
        assert page.locator('header').is_visible()
        page.close()
        browser.close()
    print('PASS architecture desktop/mobile, both languages, time windows, navigation, fullscreen and title')
finally:
    server.shutdown()
