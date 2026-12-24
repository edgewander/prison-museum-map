"""Static + light browser checks: share metadata, standalone essays, three-state trust copy."""
import json
import re
import threading
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://map.prison-art.cn'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.labels = []

    def handle_starttag(self, tag, attrs):
        if tag in ('a', 'link') and dict(attrs).get('href'):
            self.hrefs.append(dict(attrs)['href'])


def jpeg_size(path):
    data = Path(path).read_bytes()
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = int.from_bytes(data[i + 5:i + 7], 'big')
            w = int.from_bytes(data[i + 7:i + 9], 'big')
            return w, h
        i += 2 + int.from_bytes(data[i + 2:i + 4], 'big')
    raise ValueError('no SOF marker')


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def meta_content(html, attr, value):
    m = re.search(r'<meta[^>]+' + attr + r'="' + re.escape(value) + r'"[^>]+content="([^"]*)"', html)
    if not m:
        m = re.search(r'<meta[^>]+content="([^"]*)"[^>]+' + attr + r'="' + re.escape(value) + r'"', html)
    return m.group(1) if m else None


def json_ld(html):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    return [json.loads(b) for b in blocks]


def local_path(url):
    assert url.startswith(SITE + '/'), url
    return ROOT / url[len(SITE) + 1:]


MAIN_PAGES = {
    'index.html': (SITE + '/', 'zh'),
    'en.html': (SITE + '/en.html', 'en'),
    'atlas.html': (SITE + '/atlas.html', 'zh'),
    'stays.html': (SITE + '/stays.html', 'zh'),
    'stays-en.html': (SITE + '/stays-en.html', 'en'),
    'stories.html': (SITE + '/stories.html', 'zh'),
    'stories-en.html': (SITE + '/stories-en.html', 'en'),
    'routes.html': (SITE + '/routes.html', 'zh'),
    'routes-en.html': (SITE + '/routes-en.html', 'en'),
}

# 1) Share metadata on every indexable page.
for page, (url, lang) in MAIN_PAGES.items():
    h = read(page)
    assert f'<link rel="canonical" href="{url}">' in h, (page, 'canonical')
    for prop in ('og:title', 'og:description', 'og:url', 'og:image', 'og:type', 'og:site_name'):
        assert meta_content(h, 'property', prop), (page, prop)
    assert meta_content(h, 'property', 'og:url') == url, (page, 'og:url')
    assert meta_content(h, 'name', 'twitter:card') == 'summary_large_image', (page, 'twitter card')
    assert meta_content(h, 'name', 'twitter:title') and meta_content(h, 'name', 'twitter:image'), (page, 'twitter')
    img = local_path(meta_content(h, 'property', 'og:image'))
    assert img.exists(), (page, 'og:image file missing', img)
    assert jpeg_size(img) == (1200, 630), (page, 'og:image size', img)
    blocks = json_ld(h)
    assert blocks, (page, 'JSON-LD missing')
    types = {n.get('@type') for b in blocks for n in b.get('@graph', [b])}
    assert 'WebPage' in types or 'CollectionPage' in types, (page, types)
print('PASS share metadata on', len(MAIN_PAGES), 'main pages')

# 2) "今晚住监狱" wording replaced by "住在监狱" site-wide.
stays = read('stays.html')
assert '<title>住在监狱 | PRISON ART</title>' in stays
assert '<h1>住在监狱</h1>' in stays
for f in ROOT.glob('*.html'):
    assert '今晚住监狱' not in f.read_text(encoding='utf-8'), f
for f in (ROOT / 'essays').glob('*.html'):
    assert '今晚住监狱' not in f.read_text(encoding='utf-8'), f
print('PASS stays wording')

# 3) Standalone essay pages from data/essays.js.
manifest_src = read('data/essays.js')
manifest = json.loads(manifest_src[manifest_src.index('{'):manifest_src.rindex('};') + 1])
assert len(manifest) == 44, len(manifest)
internal_targets = set()
for key, essay in manifest.items():
    page = ROOT / essay['file']
    assert page.exists(), page
    h = page.read_text(encoding='utf-8')
    assert essay['file'] == f"essays/{essay['slug']}.html"
    assert f'<link rel="canonical" href="{SITE}/essays/{essay["slug"]}.html">' in h
    assert meta_content(h, 'property', 'og:type') == 'article'
    assert meta_content(h, 'property', 'og:title') == essay['title']
    image = meta_content(h, 'property', 'og:image')
    assert image == f"{SITE}/assets/share/essay-{essay['section']}-{essay['id']}.jpg", (key, image)
    assert local_path(image).exists() and jpeg_size(local_path(image)) == (1200, 630)
    assert meta_content(h, 'name', 'twitter:card') == 'summary_large_image'
    assert len(re.findall(r'<h1[ >]', h)) == 1
    assert f"<h1>{essay['title']}</h1>" in h
    blocks = json_ld(h)
    nodes = [n for b in blocks for n in b.get('@graph', [b])]
    art = next(n for n in nodes if n.get('@type') == 'Article')
    assert art['headline'] == essay['title'] and art['inLanguage'] == 'zh-CN'
    assert art['datePublished'] == essay['date'] and art['mainEntityOfPage']['@id'].endswith(essay['slug'] + '.html')
    assert '占位' not in h and '{IMAGE:' not in h
    parser = Links()
    parser.feed(h)
    for href in parser.hrefs:
        if href.startswith(('http://', 'https://', 'mailto:')):
            continue
        target = href.split('#')[0].split('?')[0]
        if not target:
            continue
        resolved = (page.parent / target).resolve()
        assert resolved.exists(), (essay['slug'], href)
        if resolved.parent == (ROOT / 'essays').resolve() and resolved.suffix == '.html':
            internal_targets.add(resolved.name)
assert internal_targets == {e['slug'] + '.html' for e in manifest.values()}, 'essay cross-links should cover all essays'
print('PASS', len(manifest), 'standalone essay pages')

# 4) Homepage links to essays resolve, and no old atlas article deep links remain.
for f in ('index.html', 'en.html', 'data/shared-content.js'):
    src = read(f)
    slugs = set(re.findall(r'essays/([a-z0-9-]+)\.html', src))
    assert slugs, f
    for slug in slugs:
        assert (ROOT / 'essays' / f'{slug}.html').exists(), (f, slug)
    assert not re.search(r'atlas\.html\?[^"\']*article=\d+', src), (f, 'old article deep link')
print('PASS homepage essay links')

# 5) Search index integrity and purpose taxonomy.
src = read('data/search-index.js')
idx = json.loads(src[src.index('{'):src.rindex('};') + 1])
ids = [p['id'] for p in idx['places']]
assert len(ids) == 295 and len(set(ids)) == 295
assert [p['id'] for p in idx['purposes']] == ['all', 'museum', 'heritage', 'merch', 'stay', 'eat', 'other']
valid = set(p['id'] for p in idx['purposes'])
for p in idx['places']:
    assert p['purpose'] and set(p['purpose']) <= valid and 'all' not in p['purpose'], p
    assert p['status'] in ('verified', 'unconfirmed', 'closed'), p
    assert p['name'] and p['en'] and p['country'] and p['region'], p
counts = {s: sum(1 for p in idx['places'] if p['status'] == s) for s in ('verified', 'unconfirmed', 'closed')}
assert counts == {'verified': 23, 'unconfirmed': 267, 'closed': 5}, counts
print('PASS search index 295 places', counts)

# 6) Light browser check: essay layout at desktop and narrow widths.
@contextmanager
def site():
    class H(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f'http://127.0.0.1:{srv.server_port}'
    finally:
        srv.shutdown()
        srv.server_close()
from playwright.sync_api import sync_playwright

with site() as base, sync_playwright() as pw:
    import os
    exe = os.environ.get('CHROMIUM_PATH')
    launch = {'headless': True, 'args': ['--no-sandbox']}
    if exe:
        launch['executable_path'] = exe
    br = pw.chromium.launch(**launch)
    for slug in ('prison-pruno', 'qinghai-prison-road-trip'):
        for width, height in ((1440, 900), (390, 844), (320, 568)):
            ctx = br.new_context(viewport={'width': width, 'height': height}, is_mobile=width < 700, has_touch=width < 700)
            ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            page = ctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(f'{base}/essays/{slug}.html', wait_until='load', timeout=20000)
            page.wait_for_timeout(120)
            dims = page.evaluate('({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})')
            assert dims['sw'] <= dims['cw'], (slug, width, dims)
            assert page.locator('h1').count() == 1 and page.locator('.essay-related a').count() == 4
            assert page.locator('.essay-brand img').evaluate('(img)=>img.naturalWidth>0'), (slug, 'logo')
            assert not errors, (slug, errors)
            ctx.close()
    br.close()
print('PASS essay layout at 1440 / 390 / 320')
print('PAGES ALL PASSED')
