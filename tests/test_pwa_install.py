"""Exercise the actual bilingual home pages in desktop/mobile Chromium.
Native OS prompts are mocked as browser events, not claimed as real device installs.
"""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'

DESKTOP = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/133.0.0.0 Safari/537.36'
ANDROID = 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/133.0.0.0 Mobile Safari/537.36'
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile Safari/604.1'
EDGE = DESKTOP + ' Edg/133.0.0.0'
FIREFOX = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0'

def open_page(browser, path, width, ua, ios_standalone=False):
    context = browser.new_context(viewport={'width': width, 'height': 900}, user_agent=ua,
                                  is_mobile=width < 700, has_touch=width < 700)
    # Isolate tests from Chromium's own install scheduling; we dispatch both outcomes explicitly.
    context.add_init_script("""window.addEventListener('beforeinstallprompt', e => {
        if (e.isTrusted) { e.preventDefault(); e.stopImmediatePropagation(); }
    }, true);""")
    if ios_standalone:
        context.add_init_script("Object.defineProperty(navigator, 'standalone', {value:true});")
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(base + path, wait_until='load')
    return context, page, errors

def fake_prompt(page, outcome='accepted', fails=False):
    page.evaluate("""({outcome, fails}) => {
        window.__installCalls = 0;
        const e = new Event('beforeinstallprompt', {cancelable: true});
        e.prompt = () => { window.__installCalls++; return fails ? Promise.reject(new Error('mock')) : Promise.resolve(); };
        e.userChoice = Promise.resolve({outcome});
        window.dispatchEvent(e);
    }""", {'outcome': outcome, 'fails': fails})

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
        for path, label in [('/', '安装到桌面'), ('/en/', 'Install app')]:
            for width, ua, platform in [(1440, DESKTOP, 'desktop'), (390, ANDROID, 'android'),
                                         (320, IOS, 'ios'), (1440, EDGE, 'edge'), (390, FIREFOX, 'other')]:
                ctx, page, errors = open_page(browser, path, width, ua)
                btn = page.locator('#pwa-button')
                assert btn.is_visible() and btn.inner_text() == label, (path, width)
                assert page.locator('header .header-tools #pwa-button').count() == 1
                assert page.locator('.hero #pwa-install').count() == 0
                bounds = btn.bounding_box()
                assert bounds['x'] >= width / 2 and bounds['x'] + bounds['width'] <= width, (path, width, bounds)
                assert btn.bounding_box()['height'] >= 44, (path, width)
                assert page.locator('#pwa-help').is_hidden()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (path, width, 'overflow')
                btn.click()
                assert page.locator('#pwa-help').is_visible()
                popup = page.locator('#pwa-help').bounding_box()
                assert popup['x'] >= 0 and popup['x'] + popup['width'] <= width, (path, width, popup)
                assert btn.get_attribute('aria-expanded') == 'true'
                assert page.locator('#pwa-help [data-platform]:visible').count() == 1
                assert page.locator(f'#pwa-help [data-platform="{platform}"]').is_visible(), (path, platform)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (path, width, 'help overflow')
                btn.click()
                assert page.locator('#pwa-help').is_hidden()
                assert not errors, (path, width, errors)
                ctx.close()
            # Native prompt on desktop Chrome/Edge and Android, including dismissal/error fallback.
            for width, ua in [(1440, DESKTOP), (1440, EDGE), (390, ANDROID)]:
                ctx, page, errors = open_page(browser, path, width, ua)
                fake_prompt(page)
                page.locator('#pwa-button').click()
                page.wait_for_function('window.__installCalls === 1 && document.getElementById("pwa-install").hidden')
                assert not errors, errors
                ctx.close()
            for outcome, fails in [('dismissed', False), ('dismissed', True)]:
                ctx, page, errors = open_page(browser, path, 390, ANDROID)
                fake_prompt(page, outcome, fails)
                page.locator('#pwa-button').click()
                page.wait_for_function('window.__installCalls === 1 && !document.getElementById("pwa-button").disabled')
                assert page.locator('#pwa-button').is_visible()
                if not fails:
                    page.locator('#pwa-button').click()
                assert page.locator('#pwa-help').is_visible()
                assert not errors, errors
                ctx.close()
            ctx, page, errors = open_page(browser, path, 390, IOS, True)
            assert page.locator('#pwa-install').is_hidden()
            ctx.close()
            ctx, page, errors = open_page(browser, path, 1440, DESKTOP)
            page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
            assert page.locator('#pwa-install').is_hidden()
            ctx.close()
        browser.close()
    for rel, start in [('manifest.webmanifest','/'), ('en/manifest.webmanifest','/en/')]:
        m = json.loads((ROOT / rel).read_text())
        assert m['start_url'] == start and m['id'] == '/' and m['display'] == 'standalone'
        for icon in m['icons']:
            assert (ROOT / icon['src'].lstrip('/')).is_file()
    print('PASS PWA: bilingual desktop/mobile layout, platform-specific help, native-event acceptance/dismissal/error, installed state and manifests.')
finally:
    server.shutdown()
