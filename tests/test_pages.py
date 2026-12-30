"""Static + light browser checks: share metadata, standalone essays, three-state trust copy."""
import json
import re
import threading
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from contextlib import contextmanager
from catalogue_expectations import IDS, TOTAL, COUNTS, STATUS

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


# file -> (canonical URL, language group, zh URL, en URL)
MAIN_PAGES = {
    'index.html': (SITE + '/', 'zh', SITE + '/', SITE + '/en/'),
    'en/index.html': (SITE + '/en/', 'en', SITE + '/', SITE + '/en/'),
    'atlas.html': (SITE + '/atlas.html', 'zh', SITE + '/atlas.html', SITE + '/en/atlas.html'),
    'en/atlas.html': (SITE + '/en/atlas.html', 'en', SITE + '/atlas.html', SITE + '/en/atlas.html'),
    'stays.html': (SITE + '/stays.html', 'zh', SITE + '/stays.html', SITE + '/en/stays.html'),
    'en/stays.html': (SITE + '/en/stays.html', 'en', SITE + '/stays.html', SITE + '/en/stays.html'),
    'stories.html': (SITE + '/stories.html', 'zh', SITE + '/stories.html', SITE + '/en/stories.html'),
    'en/stories.html': (SITE + '/en/stories.html', 'en', SITE + '/stories.html', SITE + '/en/stories.html'),
    'essays.html': (SITE + '/essays.html', 'zh', SITE + '/essays.html', SITE + '/en/essays.html'),
    'en/essays.html': (SITE + '/en/essays.html', 'en', SITE + '/essays.html', SITE + '/en/essays.html'),
    'routes.html': (SITE + '/routes.html', 'zh', SITE + '/routes.html', SITE + '/en/routes.html'),
    'en/routes.html': (SITE + '/en/routes.html', 'en', SITE + '/routes.html', SITE + '/en/routes.html'),
    'experiences.html': (SITE + '/experiences.html', 'zh', SITE + '/experiences.html', SITE + '/en/experiences.html'),
    'en/experiences.html': (SITE + '/en/experiences.html', 'en', SITE + '/experiences.html', SITE + '/en/experiences.html'),
    'merch.html': (SITE + '/merch.html', 'zh', SITE + '/merch.html', SITE + '/en/merch.html'),
    'en/merch.html': (SITE + '/en/merch.html', 'en', SITE + '/merch.html', SITE + '/en/merch.html'),
    'eat.html': (SITE + '/eat.html', 'zh', SITE + '/eat.html', SITE + '/en/eat.html'),
    'en/eat.html': (SITE + '/en/eat.html', 'en', SITE + '/eat.html', SITE + '/en/eat.html'),
}

# 1) Share metadata, hreflang trio and language-correct JSON-LD on every indexable page.
for page, (url, lang, zh_url, en_url) in MAIN_PAGES.items():
    h = read(page)
    assert f'<html lang="{"zh-CN" if lang == "zh" else "en"}">' in h, (page, 'html lang')
    assert f'<link rel="canonical" href="{url}">' in h, (page, 'canonical')
    assert f'<meta property="og:url" content="{url}">' in h, (page, 'og:url')
    for hl, target in (('zh-CN', zh_url), ('en', en_url), ('x-default', zh_url)):
        assert f'<link rel="alternate" hreflang="{hl}" href="{target}">' in h, (page, 'hreflang', hl, target)
    assert len(re.findall(r'<link rel="alternate" hreflang=', h)) == 3, (page, 'exactly one hreflang trio')
    for prop in ('og:title', 'og:description', 'og:image', 'og:type', 'og:site_name'):
        assert meta_content(h, 'property', prop), (page, prop)
    assert meta_content(h, 'name', 'twitter:card') == 'summary_large_image', (page, 'twitter card')
    assert meta_content(h, 'name', 'twitter:title') and meta_content(h, 'name', 'twitter:image'), (page, 'twitter')
    img = local_path(meta_content(h, 'property', 'og:image'))
    assert img.exists(), (page, 'og:image file missing', img)
    assert jpeg_size(img) == (1200, 630), (page, 'og:image size', img)
    blocks = json_ld(h)
    assert len(blocks) == 1, (page, 'expected one JSON-LD block')
    nodes = blocks[0]['@graph']
    page_node = next(n for n in nodes if n.get('@type') in ('WebPage', 'CollectionPage'))
    assert page_node['@id'] == url + '#webpage' and page_node['url'] == url, (page, page_node['@id'])
    assert page_node['inLanguage'] == ('zh-CN' if lang == 'zh' else 'en'), (page, 'inLanguage')
    site = SITE + ('/en/' if lang == 'en' else '/')
    assert page_node['isPartOf'] == {'@id': site + '#website'}, (page, 'isPartOf')
    assert page_node['publisher'] == {'@id': SITE + '/#organization'}, (page, 'publisher')
    assert page_node['description'], (page, 'description')
    site_node = next(n for n in nodes if n.get('@type') == 'WebSite')
    assert site_node['@id'] == site + '#website' and site_node['url'] == site, (page, 'WebSite node')
    assert site_node['inLanguage'] == page_node['inLanguage']
    org = next(n for n in nodes if n.get('@type') == 'Organization')
    assert org['@id'] == SITE + '/#organization' and org['url'] == 'https://prison-art.cn/', page
    if page_node['@type'] == 'CollectionPage':
        crumbs = [n for n in nodes if n.get('@type') == 'BreadcrumbList']
        assert len(crumbs) == 1, (page, 'breadcrumb')
        items = crumbs[0]['itemListElement']
        assert items[0]['item'] == site and items[-1]['item'] == url and items[-1]['name'] == page_node['name'], page
        assert all(SITE + '/en.html' not in i['item'] for i in items), (page, 'stale en.html breadcrumb')
    if 'stays' in page:
        lst = page_node['mainEntity']
        assert lst['@type'] == 'ItemList' and lst['numberOfItems'] == 25 and len(lst['itemListElement']) == 25, page
        base = SITE + ('/en/stays/' if lang == 'en' else '/stays/')
        urls = [i['url'] for i in lst['itemListElement']]
        assert len(set(urls)) == 25 and all(u.startswith(base) and u.endswith('.html') and i['name'] for u, i in zip(urls, lst['itemListElement'])), page
print('PASS share metadata + hreflang + JSON-LD on', len(MAIN_PAGES), 'main pages')

# 1b) Legacy English URLs are permanent redirect stubs to the /en/ directory.
REDIRECTS = {
    'en.html': SITE + '/en/',
    'stays-en.html': SITE + '/en/stays.html',
    'stories-en.html': SITE + '/en/stories.html',
    'routes-en.html': SITE + '/en/routes.html',
}
for page, target in REDIRECTS.items():
    h = read(page)
    assert '<meta name="robots" content="noindex, follow">' in h, page
    assert f'<link rel="canonical" href="{target}">' in h, page
    assert f'<meta http-equiv="refresh" content="0; url={target}">' in h, page
    assert f"location.replace('{target}'" in h, page
    assert '<h1' not in h, (page, 'redirect stub should not compete for indexing')
print('PASS redirect stubs for', len(REDIRECTS), 'legacy English URLs')

# 1c) 25 lodging detail pages per language, each with Hotel/Hostel schema, address, geo and price range.
STAY_SLUGS = sorted(Path(p).stem for p in re.findall(r'class="stay-detail-link" href="/stays/([a-z0-9-]+)\.html"', read('stays.html')))
assert len(STAY_SLUGS) == len(set(STAY_SLUGS)) == 25, STAY_SLUGS
assert sorted(Path(p).stem for p in re.findall(r'class="stay-detail-link" href="/en/stays/([a-z0-9-]+)\.html"', read('en/stays.html'))) == STAY_SLUGS
for slug in STAY_SLUGS:
    zh_url, en_url = f'{SITE}/stays/{slug}.html', f'{SITE}/en/stays/{slug}.html'
    share = f'{SITE}/assets/share/stay-{slug}.jpg'
    assert local_path(share).exists() and jpeg_size(local_path(share)) == (1200, 630), share
    for page, url, lang, other in ((f'stays/{slug}.html', zh_url, 'zh', en_url), (f'en/stays/{slug}.html', en_url, 'en', zh_url)):
        h = read(page)
        assert f'<link rel="canonical" href="{url}">' in h, (page, 'canonical')
        assert f'<meta property="og:url" content="{url}">' in h and meta_content(h, 'property', 'og:image') == share, page
        assert meta_content(h, 'property', 'og:type') == 'website' and meta_content(h, 'name', 'twitter:card') == 'summary_large_image', page
        zh_alt, en_alt = (url, other) if lang == 'zh' else (other, url)
        for hl, target in (('zh-CN', zh_alt), ('en', en_alt), ('x-default', zh_alt)):
            assert f'<link rel="alternate" hreflang="{hl}" href="{target}">' in h, (page, hl)
        assert f'<link rel="alternate" hreflang=' in h and len(re.findall(r'<link rel="alternate" hreflang=', h)) == 3, page
        nodes = json_ld(h)[0]['@graph']
        pg = next(n for n in nodes if n.get('@type') == 'WebPage')
        assert pg['@id'] == url + '#webpage' and pg['url'] == url and pg['inLanguage'] == ('zh-CN' if lang == 'zh' else 'en'), page
        assert pg['isPartOf'] == {'@id': SITE + ('/en/#website' if lang == 'en' else '/#website')}, page
        assert pg['primaryImageOfPage'] == share and pg['mainEntity'] == {'@id': url + '#lodging'}, page
        hotel = next(n for n in nodes if n.get('@type') == 'Hotel')
        assert hotel['@id'] == url + '#lodging' and hotel['url'] == url and hotel['name'] and hotel['description'], page
        assert hotel['image'][-1] == share and hotel['image'][0].startswith(SITE + '/'), page
        addr = hotel['address']
        assert addr['@type'] == 'PostalAddress' and addr['streetAddress'] and addr['addressLocality'] and len(addr['addressCountry']) == 2, (page, addr)
        geo = hotel['geo']
        assert geo['@type'] == 'GeoCoordinates' and -90 <= geo['latitude'] <= 90 and -180 <= geo['longitude'] <= 180, (page, geo)
        assert hotel['priceRange'] and hotel['priceRange'] != '0' and hotel['sameAs'].startswith('http'), (page, hotel['priceRange'])
        assert hotel['isPartOf'] == {'@id': SITE + ('/en/stays.html#webpage' if lang == 'en' else '/stays.html#webpage')}, page
        crumbs = next(n for n in nodes if n.get('@type') == 'BreadcrumbList')['itemListElement']
        assert crumbs[0]['item'] == SITE + ('/en/' if lang == 'en' else '/') and crumbs[-1]['item'] == url, page
        assert len(crumbs) == 3 and crumbs[1]['item'] == SITE + ('/en/stays.html' if lang == 'en' else '/stays.html'), page
print('PASS', len(STAY_SLUGS), 'stays x 2 languages: Hotel/Hostel schema, geo, address, priceRange, hreflang')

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
for f in ('index.html', 'en/index.html', 'data/shared-content.js'):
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
assert len(ids) == TOTAL and set(ids) == IDS
assert [p['id'] for p in idx['purposes']] == ['all', 'museum', 'heritage', 'merch', 'stay', 'eat', 'other']
valid = set(p['id'] for p in idx['purposes'])
for p in idx['places']:
    assert p['purpose'] and set(p['purpose']) <= valid and 'all' not in p['purpose'], p
    assert p['status'] in ('verified', 'unconfirmed', 'closed'), p
    assert p['name'] and p['en'] and p['country'] and p['region'], p
counts = {s: sum(1 for p in idx['places'] if p['status'] == s) for s in ('verified', 'unconfirmed', 'closed')}
assert counts == COUNTS, counts
assert {p['id']: p['status'] for p in idx['places']} == STATUS
place_info_src = read('data/place-pages.js').split('window.PLACE_INFO = ', 1)[1]
place_info = json.loads(place_info_src.rstrip().removesuffix(';'))
assert set(place_info) == {str(i) for i in ids}
assert all(place_info[str(p['id'])]['status'] == p['status'] for p in idx['places'])
assert place_info['253']['status'] == 'verified'
assert place_info['253']['type_zh'] == '现役监狱公众活动'
assert 'href="/en/vanished.html" lang="en" hreflang="en">English' in read('vanished.html')
assert place_info['55']['status'] == 'verified'  # public gate remains visible
print(f'PASS search index {TOTAL} places', counts)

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

# 7) Topic hub pages: real browser render at desktop and mobile widths.
TOPIC_PAGES = (
    '/experiences.html', '/en/experiences.html',
    '/merch.html', '/en/merch.html',
    '/eat.html', '/en/eat.html',
)
with site() as base, sync_playwright() as pw:
    import os
    exe = os.environ.get('CHROMIUM_PATH')
    launch = {'headless': True, 'args': ['--no-sandbox']}
    if exe:
        launch['executable_path'] = exe
    br = pw.chromium.launch(**launch)
    for prefix in ('/', '/en/'):
        for width in (320, 390, 1440):
            page = br.new_page(viewport={'width': width, 'height': 844})
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            page.goto(base + prefix + 'stays.html')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (prefix, width, 'listing')
            cards = page.locator('img[srcset*="responsive/stay-"]')
            assert cards.count() >= 18
            cards.evaluate_all('imgs => Promise.all(imgs.map(i => {i.loading="eager"; return i.decode()}))')
            assert cards.evaluate_all('imgs => imgs.every(i => i.currentSrc.includes("/assets/responsive/"))')
            page.locator('a.stay-photo-link[href$="/barabas-hotel-luzern.html"]').click(timeout=5000)
            image = page.locator('.stay-photo img')
            image.evaluate('i => i.decode()', timeout=5000)
            assert ('/assets/responsive/' in image.evaluate('i => i.currentSrc')) == (width <= 700)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (prefix, width, 'detail')
            page.close()
    print('PASS bilingual stay listings and detail image selection')
    for route in TOPIC_PAGES:
        for width, height in ((1440, 900), (390, 844), (320, 568)):
            ctx = br.new_context(viewport={'width': width, 'height': height}, is_mobile=width < 700, has_touch=width < 700)
            ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            page = ctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(base + route, wait_until='load', timeout=20000)
            page.wait_for_timeout(100)
            dims = page.evaluate('({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})')
            assert dims['sw'] <= dims['cw'], (route, width, dims)
            assert page.locator('h1').count() == 1, (route, 'one h1 required')
            assert page.locator('a[href="/"]').count() or page.locator('a[href="/en/"]').count(), (route, 'home navigation missing')
            for img in page.locator('main img').all():
                img.scroll_into_view_if_needed()
                assert img.evaluate('(el)=>el.complete && el.naturalWidth>0'), (route, 'broken content image', img.get_attribute('src'))
            assert not errors, (route, errors)
            ctx.close()
    br.close()
print('PASS six bilingual topic pages at 1440 / 390 / 320; no overflow, broken images or JS errors')
# 8) Curated food experiences must not display generic unverified placeholders.
CURATED_PLACE_PAGES = {
    'places/ingalera.html': ('预约开放', 'Via Cristina Belgioioso 120, 20157 Milano', '周二至周六供应午餐和晚餐'),
    'en/places/ingalera.html': ('Booking required', 'Via Cristina Belgioioso 120, 20157 Milan', 'Lunch and dinner, Tuesday to Saturday'),
    'places/the-bridewell-pub.html': ('正常开放', '1 Campbell Square, Liverpool L1 5FB', '不接受订位'),
    'en/places/the-bridewell-pub.html': ('Open to visitors', '1 Campbell Square, Liverpool L1 5FB', 'Walk-ins only'),
}
for page, expected in CURATED_PLACE_PAGES.items():
    h = read(page)
    for value in expected:
        assert value in h, (page, 'missing verified visitor detail', value)
    assert '具体可参观区域与体验项目：待核实' not in h, page
    assert '建置年代、建筑沿革与人物故事：待核实' not in h, page
    assert 'What can be seen or experienced on site: to be confirmed' not in h, page
    assert 'Founding date, architectural history and people: to be confirmed' not in h, page
print('PASS curated InGalera and Bridewell pages: no generic placeholders; visitor details present')
print('PAGES ALL PASSED')

# Regenerate in memory, never overwrite editorial files in CI.
import sys
sys.path.insert(0, str(ROOT / 'tools'))
import build_places as bp
source = bp.read_atlas()
entries, by_id = bp.build_registry(source)
assert {str(e['id']): e['zh_path'] for e in entries} == json.loads(
    read('data/place-pages.js').split('window.PLACE_PAGES = ')[1].split(';')[0])
assert set(ids) == {m['id'] for m in source['museums']} == {int(k) for k in source['en']}
for section in ('travel','history'):
    records = source[section]
    index = json.loads(read('data/essays.js').split('window.PRISON_ESSAYS = ')[1].strip().rstrip(';'))
    assert [a['id'] for a in records] == [e['id'] for e in index.values() if e['panel']==section]
    assert all(a['content'].strip() for a in records)
manifest = json.loads(bp.IMAGE_MANIFEST.read_text(encoding='utf-8'))
hubs = {g['slug'] for g in bp.country_hubs(entries)}
for lang, name in [('zh','places.html'), ('en','en/places.html')]:
    generated = bp.directory_html(lang, entries, manifest, hubs)
    assert generated.strip() == read(name).strip(), name + ' differs from generated directory'
print('PASS generated directories, bilingual IDs, article index and place URLs')
