"""Static SEO checks for the bilingual site (no browser needed).

Covers: robots.txt, sitemap.xml coverage and hreflang consistency, per-page title/description/
canonical/Open Graph/JSON-LD on every indexable URL, internal link + fragment resolution,
place detail pages and directories generated from the shared catalogue, English topic hubs,
and the pre-rendered home sections.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from place_registry import CITY_HUBS  # noqa: E402
from catalogue_expectations import TOTAL, IDS
SITE = 'https://map.prison-art.cn'
SM_NS = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9', 'x': 'http://www.w3.org/1999/xhtml'}
GUIDE_SLUGS = ['prison-hotels', 'prison-museums', 'prison-tourism-guide', 'former-prisons-you-can-visit',
               'prison-architecture', 'prison-experiences', 'former-prisons-reimagined']
STUB_FILES = {'en.html', 'stays-en.html', 'stories-en.html', 'routes-en.html',
              'places/old-st-johns-county-jail.html', 'en/places/old-st-johns-county-jail.html'}


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def meta_content(h, attr, value):
    m = re.search(r'<meta[^>]+' + attr + r'="' + re.escape(value) + r'"[^>]+content="([^"]*)"', h)
    if not m:
        m = re.search(r'<meta[^>]+content="([^"]*)"[^>]+' + attr + r'="' + re.escape(value) + r'"[^>]*>', h)
    return m.group(1) if m else None


def json_ld(h):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
    return [json.loads(b) for b in blocks]


class PageParse(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []
        self.imgs = []
        self.ids = set()
        self.h1 = []
        self._h1 = None
        self._title = None
        self.title = ''
        self.shared = defaultdict(int)  # data-shared key -> descendant count
        self._stack = []  # (tag, shared_key_or_None)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'a' and 'href' in a:
            self.hrefs.append(a['href'])
        if tag == 'img':
            self.imgs.append(a)
        if tag == 'h1':
            self._h1 = []
        if tag == 'title':
            self._title = []
        key = None
        for attr in ('data-shared-cards', 'data-shared-gallery'):
            if attr in a:
                key = ('cards:' if attr == 'data-shared-cards' else 'gallery:') + a[attr]
        self._stack.append((tag, key))
        # count this element against every open shared container
        for t, k in self._stack[:-1]:
            if k:
                if tag == 'article' and 'brief' in (a.get('class') or '').split():
                    self.shared[k + ':brief'] += 1
                if tag == 'a' and 'photo-card' in (a.get('class') or '').split():
                    self.shared[k + ':photo'] += 1

    def handle_startendtag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'img':
            self.imgs.append(a)
        if a.get('id'):
            self.ids.add(a['id'])

    def handle_endtag(self, tag):
        if tag == 'h1' and self._h1 is not None:
            self.h1.append(''.join(self._h1).strip())
            self._h1 = None
        if tag == 'title' and self._title is not None:
            self.title = ''.join(self._title).strip()
            self._title = None
        # pop to the matching open tag (tolerates unclosed void/optional tags)
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        if self._h1 is not None:
            self._h1.append(data)
        if self._title is not None:
            self._title.append(data)


_parsed = {}


def parse(rel):
    if rel not in _parsed:
        p = PageParse()
        p.feed(read(rel))
        _parsed[rel] = p
    return _parsed[rel]


def jpeg_size(path):
    data = Path(path).read_bytes()
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[i + 7:i + 9], 'big'), int.from_bytes(data[i + 5:i + 7], 'big')
        i += 2 + int.from_bytes(data[i + 2:i + 4], 'big')
    raise ValueError('no SOF marker: ' + str(path))


def url_to_rel(url):
    assert url.startswith(SITE + '/'), url
    rel = url[len(SITE) + 1:]
    if rel == '':
        return 'index.html'
    if rel.endswith('/'):
        return rel + 'index.html'
    return rel


# ---------------------------------------------------------------- 1) robots.txt
robots = read('robots.txt')
assert 'User-agent: *' in robots and 'Allow: /' in robots, 'robots must allow crawling'
assert 'Disallow: /\n' not in robots and not robots.rstrip().endswith('Disallow: /'), robots
assert f'Sitemap: {SITE}/sitemap.xml' in robots
print('PASS robots.txt allows crawling and points to the sitemap')

# ---------------------------------------------------------------- 2) sitemap.xml
tree = ET.parse(ROOT / 'sitemap.xml')
url_nodes = tree.getroot().findall('s:url', SM_NS)
entries = {}
for node in url_nodes:
    loc = node.find('s:loc', SM_NS).text
    lastmod = node.find('s:lastmod', SM_NS).text
    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}', lastmod), (loc, lastmod)
    alts = [(l.get('hreflang'), l.get('href')) for l in node.findall('x:link', SM_NS)]
    assert loc not in entries, ('duplicate sitemap loc', loc)
    entries[loc] = alts
assert len(entries) == len(url_nodes)

# Expected coverage: every indexable HTML file and nothing else.
expected = set()
for f in ROOT.glob('*.html'):
    # Google Search Console verification files are not indexable pages.
    if f.name not in STUB_FILES and not re.fullmatch(r'google[0-9a-f]+\.html', f.name):
        expected.add(f.name)
for sub in ('en', 'essays', 'places', 'stays', 'en/places', 'en/stays', 'en/guides', 'en/countries', 'en/cities'):
    for f in (ROOT / sub).glob('*.html'):
        rel = f.relative_to(ROOT).as_posix()
        if rel not in STUB_FILES:
            expected.add(rel)
for sub in ('routes', 'en/routes', 'merch', 'en/merch'):
    for f in (ROOT / sub).glob('*/index.html'):
        expected.add(f.relative_to(ROOT).as_posix())
def rel_to_url(rel):
    if rel == 'index.html':
        return SITE + '/'
    if rel == 'en/index.html':
        return SITE + '/en/'
    if rel.endswith('/index.html'):
        return SITE + '/' + rel[:-len('index.html')]
    return SITE + '/' + rel


expected_urls = {rel_to_url(rel) for rel in expected}
assert set(entries) == expected_urls, ('sitemap mismatch', sorted(set(entries) - expected_urls)[:5], sorted(expected_urls - set(entries))[:5])
n_pairs = sum(1 for v in entries.values() if any(h == 'zh-CN' for h, _ in v) and any(h == 'en' for h, _ in v))
n_zh_only = sum(1 for v in entries.values() if [h for h, _ in v] == ['zh-CN', 'x-default'])
n_en_only = sum(1 for v in entries.values() if [h for h, _ in v] == ['en', 'x-default'])
assert (n_pairs, n_zh_only, n_en_only) == (1010, 44, 39), (n_pairs, n_zh_only, n_en_only)
for stub in STUB_FILES:
    assert SITE + '/' + stub not in entries, stub
assert not any('?' in u or '#' in u for u in entries), 'sitemap must contain clean canonical URLs only'
print(f'PASS sitemap.xml: {len(entries)} URLs = {n_pairs} bilingual pairs + {n_zh_only} zh essays + {n_en_only} English hubs/guides')

# ---------------------------------------------------------------- 3) every indexable page
titles, descs = defaultdict(list), defaultdict(list)
for loc, alts in entries.items():
    rel = url_to_rel(loc)
    path = ROOT / rel
    assert path.is_file(), ('missing sitemap page', loc, rel)
    h = read(rel)
    is_en = rel.startswith('en/')
    lang = 'en' if is_en else 'zh-CN'
    # html lang
    m = re.search(r'<html[^>]*\blang="([^"]+)"', h)
    assert m and m.group(1) == lang, (rel, 'html lang', m.group(1) if m else None)
    # title + description
    tm = re.search(r'<title>(.*?)</title>', h, re.S)
    assert tm, (rel, 'title')
    title = unescape(tm.group(1)).strip()
    desc = unescape(meta_content(h, 'name', 'description') or '')
    assert title and desc, (rel, 'title/description empty')
    assert 20 <= len(desc) <= 200, (rel, 'description length', len(desc))
    assert len(title) <= 95, (rel, 'title length', len(title), title)
    titles[title].append(rel)
    descs[desc].append(rel)
    # canonical + og + twitter
    assert f'<link rel="canonical" href="{loc}">' in h, (rel, 'canonical')
    assert meta_content(h, 'property', 'og:url') == loc, (rel, 'og:url')
    og_title = unescape(meta_content(h, 'property', 'og:title') or '')
    assert og_title, (rel, 'og:title')
    # The home/atlas pages use short social copy and essays drop the section suffix on shares;
    # every generated page mirrors its title.
    if rel not in ('index.html', 'atlas.html', 'en/atlas.html') and not rel.startswith('essays/'):
        assert og_title == title, (rel, 'og:title should mirror title', og_title, title)
    assert unescape(meta_content(h, 'property', 'og:description') or '') == desc, (rel, 'og:description should mirror description')
    assert meta_content(h, 'property', 'og:site_name'), (rel, 'og:site_name')
    assert meta_content(h, 'property', 'og:locale') == ('en_US' if is_en else 'zh_CN'), (rel, 'og:locale')
    assert meta_content(h, 'name', 'twitter:card') == 'summary_large_image', (rel, 'twitter:card')
    assert meta_content(h, 'name', 'twitter:title') and meta_content(h, 'name', 'twitter:description') and meta_content(h, 'name', 'twitter:image'), (rel, 'twitter')
    og_img = meta_content(h, 'property', 'og:image')
    assert og_img and og_img.startswith(SITE + '/'), (rel, 'og:image', og_img)
    img_file = ROOT / og_img[len(SITE) + 1:]
    assert img_file.is_file(), (rel, 'og:image file missing', img_file)
    assert jpeg_size(img_file) == (1200, 630), (rel, 'og:image must be 1200x630', img_file)
    assert meta_content(h, 'property', 'og:image:width') == '1200' and meta_content(h, 'property', 'og:image:height') == '630', rel
    assert meta_content(h, 'property', 'og:image:alt') or meta_content(h, 'name', 'twitter:image:alt'), (rel, 'og:image:alt')
    # hreflang on the page must equal the sitemap alternates
    page_alts = sorted((hl, href) for hl, href in re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', h))
    assert page_alts == sorted(alts), (rel, 'hreflang differs from sitemap', page_alts, alts)
    hreflangs = [hl for hl, _ in page_alts]
    assert len(hreflangs) == len(set(hreflangs)), (rel, 'duplicate hreflang')
    self_href = dict((hl, href) for hl, href in page_alts)[lang]
    assert self_href == loc, (rel, 'self hreflang must point to canonical', self_href)
    assert dict(page_alts)['x-default'] == dict(page_alts)['zh-CN' if 'zh-CN' in hreflangs else 'en'], (rel, 'x-default')
    # no accidental noindex
    assert not re.search(r'<meta[^>]+name="robots"[^>]*noindex', h), (rel, 'noindex on indexable page')
    # JSON-LD
    blocks = json_ld(h)
    assert len(blocks) == 1, (rel, 'one JSON-LD block expected')
    raw = json.dumps(blocks[0], ensure_ascii=False)
    assert 'aggregateRating' not in raw and '"review"' not in raw and 'ratingValue' not in raw, (rel, 'no invented ratings/reviews')
    nodes = blocks[0]['@graph']
    if rel.startswith('essays/'):
        art = next(n for n in nodes if n.get('@type') == 'Article')
        assert art['headline'] and art['inLanguage'] == 'zh-CN' and art['mainEntityOfPage']['@id'] == loc, rel
        assert art['isPartOf']['url'] == SITE + '/' and art['publisher']['name'], rel
    else:
        page_node = next(n for n in nodes if n.get('@type') in ('WebPage', 'CollectionPage'))
        assert page_node['url'] == loc and page_node['@id'] == loc + '#webpage', (rel, page_node.get('@id'))
        assert page_node['inLanguage'] == lang, (rel, 'JSON-LD inLanguage', page_node.get('inLanguage'))
        site_id = SITE + ('/en/#website' if is_en else '/#website')
        assert page_node['isPartOf'] == {'@id': site_id}, (rel, 'isPartOf')
        assert page_node.get('publisher') == {'@id': SITE + '/#organization'}, (rel, 'publisher')
    if rel in ('index.html', 'en/index.html'):
        continue
    crumbs = [n for n in nodes if n.get('@type') == 'BreadcrumbList']
    assert len(crumbs) == 1, (rel, 'BreadcrumbList')
    crumb_items = crumbs[0]['itemListElement']
    assert crumb_items[0]['item'] == SITE + ('/en/' if is_en else '/'), (rel, 'breadcrumb root')
    assert crumb_items[-1]['item'] == loc, (rel, 'breadcrumb last')
    assert all(c.get('position') == i + 1 for i, c in enumerate(crumb_items)), (rel, 'breadcrumb positions')
    for c in crumb_items:
        if c['item'].startswith(SITE + '/'):
            assert (ROOT / url_to_rel(c['item'].split('?')[0].split('#')[0])).is_file(), (rel, 'breadcrumb target missing', c['item'])

dup_t = {t: v for t, v in titles.items() if len(v) > 1}
dup_d = {d: v for d, v in descs.items() if len(v) > 1}
assert not dup_t, ('duplicate titles', list(dup_t.items())[:3])
assert not dup_d, ('duplicate descriptions', list(dup_d.items())[:3])
print(f'PASS {len(entries)} indexable pages: unique titles/descriptions, canonical, og/twitter, hreflang=sitemap, JSON-LD, no noindex')

# ---------------------------------------------------------------- 4) links, fragments, images
_link_errors = []
for loc, alts in entries.items():
    rel = url_to_rel(loc)
    p = parse(rel)
    for img in p.imgs:
        raw = (img.get('src') or '').split('?')[0]
        if raw.startswith(('http://', 'https://', 'data:')):
            pass
        elif raw.startswith('/'):
            if not (ROOT / unquote(raw).lstrip('/')).is_file():
                _link_errors.append((rel, 'img missing', raw))
        else:
            if not ((ROOT / rel).parent / unquote(raw)).is_file():
                _link_errors.append((rel, 'img missing', raw))
        if 'alt' not in img or img['alt'] is None:
            _link_errors.append((rel, 'img without alt', raw))
    for href in p.hrefs:
        if href.startswith(('http://', 'https://', 'mailto:', 'tel:', 'javascript:')):
            continue
        if href.startswith('#'):
            if href[1:] and href[1:] not in p.ids:
                _link_errors.append((rel, 'fragment missing', href))
            continue
        target, _, frag = href.partition('#')
        target = target.split('?')[0]
        if not target:
            tpath = ROOT / rel
        elif target.startswith('/'):
            trel = 'index.html' if target == '/' else (target.strip('/') + '/index.html' if target.endswith('/') else target.lstrip('/'))
            tpath = ROOT / unquote(trel)
        else:
            tpath = ((ROOT / rel).parent / unquote(target)).resolve()
            if ROOT.resolve() not in tpath.parents:
                _link_errors.append((rel, 'relative link escapes site root', href))
                continue
        if not tpath.is_file():
            _link_errors.append((rel, 'link target missing', href))
            continue
        if frag:
            trel = tpath.resolve().relative_to(ROOT.resolve()).as_posix()
            if frag not in parse(trel).ids:
                _link_errors.append((rel, 'fragment target missing', href))
assert not _link_errors, _link_errors[:15]
imgs_total = sum(len(parse(url_to_rel(u)).imgs) for u in entries)
print(f'PASS internal links, fragments and {imgs_total} images resolve on all indexable pages')

# ---------------------------------------------------------------- 4b) essay inline photos
# The old site served inline photos from prison-art.cn/images/<name>; those URLs now 404 on the main site.
# Essays (and the inline copies in atlas.html / en/atlas.html) must use the current hashed assets or local files,
# and every inline photo needs real alt text.
image_map = json.loads(read('data/essay-images.json'))
assert len(image_map) >= 1330, len(image_map)
for rel in ('atlas.html', 'en/atlas.html'):
    h = read(rel)
    assert 'prison-art.cn/images/' not in h, (rel, 'retired main-site image URLs')
    assert len(re.findall(r'<img [^>]*alt=""', h)) == 0, (rel, 'inline article photos without alt text')
essay_content_imgs = 0
for f in sorted((ROOT / 'essays').glob('*.html')):
    rel = f'essays/{f.name}'
    h = read(rel)
    body = h[h.index('<article class="essay-body">'):h.rindex('</article>')]
    tags = re.findall(r'<img [^>]*>', body)
    if not tags:
        continue
    h1_text = parse(rel).h1[0]
    for tag in tags:
        src = re.search(r'\bsrc="([^"]+)"', tag).group(1)
        alt = re.search(r'\balt="([^"]*)"', tag).group(1)
        assert alt.strip(), (rel, 'essay photo without alt text', src)
        assert h1_text in unescape(alt), (rel, 'essay photo alt should name the article', alt)
        if src.startswith('https://'):
            assert src.startswith('https://prison-art.cn/assets/'), (rel, 'essay photo on retired host', src)
            stem = re.search(r'/assets/([^/]+?)\.([A-Za-z0-9_-]{6,12})\.(webp|jpe?g|png|gif|avif)$', src)
            assert stem and src == image_map.get(stem.group(1)), (rel, 'essay photo not in the asset map', src)
        elif src.startswith('/'):
            assert (ROOT / unquote(src).lstrip('/')).is_file(), (rel, 'local essay photo missing', src)
        else:
            assert ((ROOT / 'essays') / unquote(src)).is_file(), (rel, 'relative essay photo missing', src)
        essay_content_imgs += 1
    assert len(re.findall(r'<img [^>]*alt=""', h)) == 0, (rel, 'empty alt left in essay')
assert essay_content_imgs == 1346, essay_content_imgs
print(f'PASS essay photos: {essay_content_imgs} inline images use live URLs or local files with alt text; atlas inline copies patched')

# ---------------------------------------------------------------- 5) place pages + directories
pp_src = read('data/place-pages.js')


def js_object(name):
    marker = f'window.{name} = '
    i = pp_src.index(marker) + len(marker)
    obj, _ = json.JSONDecoder().raw_decode(pp_src, i)
    return obj


PLACE_PAGES = js_object('PLACE_PAGES')
PLACE_INFO = js_object('PLACE_INFO')
IMAGES = json.loads(read('data/place-images.json'))
assert set(PLACE_PAGES) == set(PLACE_INFO) == {str(i) for i in IDS}
zh_paths = set(PLACE_PAGES.values())
assert len(zh_paths) == TOTAL
stays_n = sum(1 for p in zh_paths if p.startswith('/stays/'))
places_n = sum(1 for p in zh_paths if p.startswith('/places/'))
assert (stays_n, places_n) == (25, TOTAL - 25), (stays_n, places_n)
REDIRECT_STUBS = {'places/old-st-johns-county-jail.html', 'en/places/old-st-johns-county-jail.html'}
assert sorted(x.name for x in (ROOT / 'places').glob('*.html') if f'places/{x.name}' not in REDIRECT_STUBS) == sorted(p.rsplit('/', 1)[1] for p in zh_paths if p.startswith('/places/'))
assert sorted(x.name for x in (ROOT / 'en' / 'places').glob('*.html') if f'en/places/{x.name}' not in REDIRECT_STUBS) == sorted(p.rsplit('/', 1)[1] for p in zh_paths if p.startswith('/places/'))
for stub, target in (('places/old-st-johns-county-jail.html', '/places/old-jail-museum-st-augustine.html'),
                     ('en/places/old-st-johns-county-jail.html', '/en/places/old-jail-museum-st-augustine.html')):
    h = read(stub)
    assert '<meta name="robots" content="noindex">' in h, stub
    assert f'content="0;url={target}"' in h and f"location.replace('{target}')" in h, stub
assert len(IMAGES) == 286, len(IMAGES)
for pid, dims in IMAGES.items():
    f = ROOT / 'assets' / 'places' / f'{pid}.webp'
    data = f.read_bytes()
    assert data[:4] == b'RIFF' and data[8:12] == b'WEBP', f
    assert len(dims) == 2 and all(isinstance(v, int) and v > 0 for v in dims), (pid, dims)

for pid, zh_path in PLACE_PAGES.items():
    info = PLACE_INFO[pid]
    for lang, rel, loc, name in (
        ('zh', zh_path.lstrip('/'), SITE + zh_path, info['zh']),
        ('en', ('en' + zh_path).lstrip('/'), SITE + '/en' + zh_path, info['en']),
    ):
        h = read(rel)
        p = parse(rel)
        is_place = zh_path.startswith('/places/')
        nodes = json_ld(h)[0]['@graph']
        hrefs = set(p.hrefs)
        if not is_place:
            # The 25 reviewed stay pages were built earlier from the same catalogue; keep their checks light here
            # (tests/test_pages.py verifies their full Hotel/Hostel schema).
            hotel = next(n for n in nodes if n.get('@id') == loc + '#lodging')
            assert len(p.h1) == 1 and p.h1[0], (rel, 'h1', p.h1)
            assert hotel['@type'] == 'Hotel' and hotel['url'] == loc and hotel['description'], rel
            assert hotel['address']['@type'] == 'PostalAddress' and hotel['address']['addressCountry'], rel
            assert hotel['geo']['@type'] == 'GeoCoordinates', rel
            assert ('/stays.html' if lang == 'zh' else '/en/stays.html') in hrefs, (rel, 'stays link')
            assert any(x.startswith('/atlas.html') or x.startswith('/en/atlas.html') for x in hrefs), (rel, 'atlas link')
            continue
        assert len(p.h1) == 1 and p.h1[0] == name, (rel, 'h1 should be the place name', p.h1, name)
        place = next(n for n in nodes if n.get('@id') == loc + '#place')
        te = info['type_en']
        exp = 'Hotel' if te == 'Prison hotel & stay' else ('Museum' if te == 'Prison museum' else 'TouristAttraction')
        assert place['@type'] == exp, (rel, place['@type'], exp)
        assert place['name'] == (info['zh'] if lang == 'zh' else info['en']), (rel, 'schema name', place['name'])
        assert place['url'] == loc and place['isPartOf'] == {'@id': SITE + ('/en/#website' if lang == 'en' else '/#website')}, rel
        addr = place['address']
        assert addr['@type'] == 'PostalAddress' and addr['addressCountry'], (rel, addr)
        if str(pid) in IMAGES:
            w, ht = IMAGES[str(pid)]
            assert place['description'], (rel, 'schema description')
            schema_imgs = place['image'] if isinstance(place['image'], list) else [place['image']]
            assert schema_imgs[0] == SITE + f'/assets/places/{pid}.webp', (rel, 'schema image', schema_imgs)
            share = SITE + f'/assets/share/place-{pid}{"" if lang == "zh" else "-en"}.jpg'
            assert share in schema_imgs, (rel, 'schema share image', schema_imgs)
            assert f'<meta property="og:image" content="{share}">' in h, (rel, 'og:image share card')
            assert f'<img src="/assets/places/{pid}.webp"' in h and f'width="{w}" height="{ht}"' in h, (rel, 'optimized hero image')
            assert len(p.imgs) >= 2, rel
        if 'geo' in place:
            g = place['geo']
            assert g['@type'] == 'GeoCoordinates' and -90 <= g['latitude'] <= 90 and -180 <= g['longitude'] <= 180, (rel, g)
        # links back to the directory / guides / country hubs exist
        assert ('/places.html' if lang == 'zh' else '/en/places.html') in hrefs, (rel, 'directory link')
        if lang == 'en':
            assert any(x.startswith('/en/guides/') for x in hrefs), (rel, 'guide links')
            assert any(x.startswith('/en/countries/') or '#country-' in x for x in hrefs), (rel, 'country link')
        else:
            assert any('#country-' in x for x in hrefs), (rel, 'country anchor')
        assert any(x.startswith('/atlas.html') or x.startswith('/en/atlas.html') for x in hrefs), (rel, 'atlas link')
        assert SITE + (zh_path if lang == 'zh' else '/en' + zh_path) + '#place' in h
print('PASS 270 place detail pages x 2 languages: h1, schema type/address/geo/image, hero webp, hub links; 25 stay pages linked too')

# directories
for rel, loc, is_en in (('places.html', SITE + '/places.html', False), ('en/places.html', SITE + '/en/places.html', True)):
    h = read(rel)
    p = parse(rel)
    nodes = json_ld(h)[0]['@graph']
    page_node = next(n for n in nodes if n.get('@type') == 'CollectionPage')
    lst = page_node['mainEntity']
    assert lst['@type'] == 'ItemList' and lst['numberOfItems'] == TOTAL and len(lst['itemListElement']) == TOTAL, rel
    urls = [i['url'] for i in lst['itemListElement']]
    prefix = SITE + ('/en' if is_en else '')
    assert {u[len(prefix):] for u in urls} == zh_paths, (rel, 'directory ItemList should cover all catalogue places')
    linked = {x[3:] if is_en else x for x in p.hrefs if x.startswith(('/en/places/' if is_en else '/places/')) or x.startswith(('/en/stays/' if is_en else '/stays/'))}
    assert linked == zh_paths, (rel, 'directory links', len(linked))
    country_ids = [i for i in p.ids if i.startswith('country-')]
    assert len(country_ids) >= 60, (rel, 'country anchor ids', len(country_ids))
    assert all(x[1:] in p.ids for x in p.hrefs if x.startswith('#')), (rel, 'in-page anchors')
    assert all(f'id="{cid}"' in h for cid in country_ids), rel
print(f'PASS places.html + en/places.html: {TOTAL}-entry ItemList, links and country anchors')

# ---------------------------------------------------------------- 6) English topic hubs
guide_files = sorted(p.stem for p in (ROOT / 'en' / 'guides').glob('*.html'))
assert guide_files == sorted(GUIDE_SLUGS), guide_files
hub = parse('en/guides.html')
hub_links = set(hub.hrefs)
for slug in GUIDE_SLUGS:
    assert f'/en/guides/{slug}.html' in hub_links, slug
    rel = f'en/guides/{slug}.html'
    loc = SITE + '/' + rel
    h = read(rel)
    p = parse(rel)
    assert len(p.h1) == 1 and p.h1[0], rel
    assert meta_content(h, 'property', 'og:type') == 'article', rel
    nodes = json_ld(h)[0]['@graph']
    art = next(n for n in nodes if n.get('@type') == 'Article')
    assert unescape(art['headline']) == p.h1[0], (rel, 'headline vs h1', art['headline'], p.h1[0])
    assert art['inLanguage'] == 'en' and art['datePublished'] and art['publisher'] and art['image'] == meta_content(h, 'property', 'og:image'), rel
    assert art['mainEntityOfPage'] == {'@id': loc + '#webpage'} and art['isPartOf'] == {'@id': SITE + '/en/#website'}, rel
    places = {x for x in p.hrefs if x.startswith(('/en/places/', '/en/stays/'))}
    assert len(places) >= (6 if slug == 'prison-tourism-guide' else 10), (rel, 'guide should link to real places', len(places))
    assert any(x.startswith('/en/countries/') or x.startswith('/en/cities/') or x == '/en/places.html' for x in p.hrefs), (rel, 'hub links')
    if slug == 'prison-museums':
        expected = {'/en' + PLACE_PAGES[pid] for pid, info in PLACE_INFO.items()
                    if info['type_en'] == 'Prison museum'}
        assert expected <= places, (rel, 'missing museum links', sorted(expected - places))
    if slug == 'prison-hotels':
        assert sum(1 for x in places if x.startswith('/en/stays/')) >= 25, rel
hub_files = set()
for d in ('en/countries', 'en/cities'):
    for f in (ROOT / d).glob('*.html'):
        assert f'/en/{d.split("/")[1]}/{f.name}' in hub_links, ('guides index missing hub', f.name)
        hub_files.add(f.name)
assert len(hub_files) == 31

country_files = sorted(p.stem for p in (ROOT / 'en' / 'countries').glob('*.html'))
assert len(country_files) == 20, country_files
for slug in country_files:
    rel = f'en/countries/{slug}.html'
    h = read(rel)
    p = parse(rel)
    cat = next(n for n in json_ld(h)[0]['@graph'] if n.get('@type') == 'CollectionPage')
    lst = cat['mainEntity']
    items = lst['itemListElement']
    assert lst['@type'] == 'ItemList' and lst['numberOfItems'] == len(items) >= 4, (rel, len(items))
    assert cat['about'] and cat['about']['@type'] == 'Place', rel
    places = [x for x in p.hrefs if x.startswith('/en/places/') or x.startswith('/en/stays/')]
    assert {i['url'] for i in items} == {SITE + x for x in places}, (rel, 'ItemList vs cards')
    assert len(set(places)) == len(items), rel
    assert any(x.startswith('/en/guides/') for x in p.hrefs), (rel, 'guide cross-links')

city_files = sorted(p.stem for p in (ROOT / 'en' / 'cities').glob('*.html'))
assert len(city_files) == 11, city_files
for slug in city_files:
    rel = f'en/cities/{slug}.html'
    h = read(rel)
    p = parse(rel)
    cat = next(n for n in json_ld(h)[0]['@graph'] if n.get('@type') == 'CollectionPage')
    items = cat['mainEntity']['itemListElement']
    assert cat['mainEntity']['numberOfItems'] == len(items) >= 2, (rel, len(items))
    places = [x for x in p.hrefs if x.startswith('/en/places/') or x.startswith('/en/stays/')]
    assert {i['url'] for i in items} == {SITE + x for x in places} and len(set(places)) == len(items), rel
    country_slug = {c[0]: c[2] for c in CITY_HUBS}[slug]
    if country_slug in country_files:
        assert f'/en/countries/{country_slug}.html' in h, (rel, 'country hub link')
    else:
        assert '/en/places.html' in h, (rel, 'directory link for countries without a hub')
    other_cities = [c[0] for c in CITY_HUBS if c[0] != slug]
    assert all(f'/en/cities/{other}.html' in h for other in other_cities), (rel, 'cross-links to other city guides')

# every English place page is reachable through hub pages (directory / guides / countries / cities / home)
reach = set()
for rel in ['en/places.html', 'en/guides.html', 'en/index.html', 'en/stays.html'] + \
           [f'en/guides/{s}.html' for s in GUIDE_SLUGS] + [f'en/countries/{s}.html' for s in country_files] + \
           [f'en/cities/{s}.html' for s in city_files]:
    reach |= {x for x in parse(rel).hrefs if x.startswith(('/en/places/', '/en/stays/'))}
assert reach == {'/en' + p for p in zh_paths}, ('unreachable en place pages', len(reach))
print(f'PASS English hubs: {len(GUIDE_SLUGS)} guides, {len(country_files)} country pages, {len(city_files)} city pages; all {TOTAL} English place pages linked internally')

# ---------------------------------------------------------------- 7) pre-rendered home sections
zh_home, en_home = parse('index.html'), parse('en/index.html')
for key, kind, minimum in (('cards:stay', 'brief', 3), ('gallery:museums', 'photo', 12),
                           ('gallery:stay', 'photo', 12), ('gallery:eat', 'photo', 5)):
    assert zh_home.shared[f'{key}:{kind}'] >= minimum, ('index.html', key, zh_home.shared)
for key, minimum in (('gallery:museums', 12), ('gallery:stay', 12), ('gallery:eat', 5)):
    assert en_home.shared[f'{key}:photo'] >= minimum, ('en/index.html', en_home.shared)
for rel in ('index.html', 'en/index.html'):
    assert read(rel).count('class="exp-card') == 6, (rel, 'six pre-rendered featured experience cards expected')

reverse = {p: pid for pid, p in PLACE_PAGES.items()}
for rel in ('index.html', 'en/index.html'):
    h = read(rel)
    assert 'data/shared-content.js' in h and 'data/place-pages.js' in h, (rel, 'shared scripts')
    assert h.index('data/shared-content.js') < h.index('data/place-pages.js') < h.index('home-sections.js'), (rel, 'script order')
    en = rel.startswith('en/')
    cards = re.findall(r'<a class="photo-card" href="([^"]+)" data-place-id="(\d+)"[^>]*>(.*?)</a>', h, re.S)
    assert len(cards) >= 24, (rel, len(cards))
    for href, pid, inner in cards:
        assert pid in PLACE_PAGES and pid in PLACE_INFO
        zhp = PLACE_PAGES[pid]
        assert href == ('/en' + zhp if en else zhp), (rel, 'card href', href, zhp)
        name = PLACE_INFO[pid]['en' if en else 'zh']
        card_title = re.search(r'<strong>(.*?)</strong>', inner, re.S)
        assert card_title and unescape(card_title.group(1)).strip(), (rel, 'card title missing', pid)
        # Context-specific galleries may use a more precise display title than the atlas canonical name.
        alt = re.search(r'<img[^>]+alt="([^"]*)"', inner)
        assert alt and unescape(alt.group(1)).strip() == unescape(card_title.group(1)).strip(), (rel, 'card alt should match its displayed title', pid, alt.group(1) if alt else None)
        img_src = re.search(r'<img[^>]+src="([^"]*)"', inner)
        assert img_src and (ROOT / unquote(img_src.group(1).split('?')[0]).lstrip('/')).is_file(), (rel, 'card image missing', img_src.group(1) if img_src else None)
        if en:
            assert href.startswith(('/en/places/', '/en/stays/')), href
    if en:
        for href, pid, inner in cards:
            text = unescape(inner)
            assert PLACE_INFO[pid]['country_en'] in text and PLACE_INFO[pid]['type_en'] in text, (rel, 'en card metadata', pid)
print('PASS homepages: shared cards and galleries are pre-rendered in static HTML with real links, names, alt text')
# ---------------------------------------------------------------- 8) audit diagnostic: generic placeholders across every bilingual place detail page
placeholder_patterns = (
    '待核实', '尚待核实', '具体可参观区域与体验项目',
    '建置年代、建筑沿革与人物故事', '资料尚未独立复核',
    'to be confirmed', 'to be verified',
    'What can be seen or experienced on site',
    'Founding date, architectural history and people',
    'This section will grow as reliable sources are added',
)
placeholder_hits = []
for zh_path in sorted(PLACE_PAGES.values()):
    for rel in (zh_path.lstrip('/'), 'en' + zh_path):
        page_html = read(rel)
        found = [phrase for phrase in placeholder_patterns if phrase in page_html]
        if found:
            placeholder_hits.append((rel, found))
print(f'AUDIT PLACEHOLDERS: {len(placeholder_hits)} / {len(PLACE_PAGES) * 2} bilingual detail pages contain generic placeholder wording')
for rel, found in placeholder_hits[:80]:
    print('AUDIT PLACEHOLDER PAGE:', rel, '|', ', '.join(found))
if len(placeholder_hits) > 80:
    print(f'... and {len(placeholder_hits) - 80} more placeholder pages')
print('SEO ALL PASSED')
