"""Read the runtime datasets embedded in atlas.html without duplicating them.

The catalogue is inline. Article bodies load on demand. Build scripts open it in headless
Chrome, read the live values, and close the page again, so atlas.html stays the
single source of truth.
"""
import os
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def chromium_path():
    for candidate in (
        os.environ.get('CHROMIUM_PATH'),
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/usr/bin/google-chrome',
        '/usr/bin/chromium',
    ):
        if candidate and Path(candidate).exists():
            return candidate
    return None


@contextmanager
def local_site():
    previous = os.getcwd()
    os.chdir(ROOT)
    server = ThreadingHTTPServer(('127.0.0.1', 0), _QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        os.chdir(previous)


def read_atlas():
    """Return {museums, en, history, travel} read from atlas.html."""
    from playwright.sync_api import sync_playwright

    with local_site() as base, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=chromium_path(), args=['--no-sandbox'])
        page = browser.new_page()
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        page.goto(base + '/atlas.html', wait_until='domcontentloaded', timeout=30000)
        page.wait_for_function('typeof MUSEUMS !== "undefined" && MUSEUMS.length > 0', timeout=20000)
        page.evaluate('loadAtlasArticles()')
        data = page.evaluate('({museums: MUSEUMS, en: ATLAS_EN, history: atlasArticles.history, travel: atlasArticles.travel})')
        browser.close()
    return data
