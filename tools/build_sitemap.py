"""Generate robots.txt and sitemap.xml for https://map.prison-art.cn.

The sitemap lists every indexable page the site actually serves:
- bilingual pairs (zh + en) with zh-CN / en / x-default alternates:
  home, atlas, stays, stories, routes, places directories, the vanished-prisons feature,
  25 stay detail pages and 270 place detail pages (295 places in total);
- Chinese-only essays (44): hreflang zh-CN + x-default -> itself;
- English-only guides (index + 7), 19 country hubs and 11 city hubs:
  hreflang en + x-default -> itself.

Noindex redirect stubs (en.html, stays-en.html, stories-en.html, routes-en.html)
and query-string map URLs are never listed.

Run from the repository root:  python tools/build_sitemap.py
"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_runtime import ROOT, read_atlas  # noqa: E402
from build_stay_pages import SITE  # noqa: E402
from place_registry import build_registry  # noqa: E402

LASTMOD = datetime.date.today().isoformat()

BASE_PAIRS = [
    ('/routes/spain-prison-travel/', '/en/routes/spain-prison-travel/'),
    ('/merch/santa-fu/', '/en/merch/santa-fu/'),
    ('/', '/en/'),
    ('/atlas.html', '/en/atlas.html'),
    ('/architecture.html', '/en/architecture.html'),
    ('/stays.html', '/en/stays.html'),
    ('/stories.html', '/en/stories.html'),
    ('/routes.html', '/en/routes.html'),
    ('/essays.html', '/en/essays.html'),
    ('/journey.html', '/en/journey.html'),
    ('/eat.html', '/en/eat.html'),
    ('/experiences.html', '/en/experiences.html'),
    ('/merch.html', '/en/merch.html'),
    ('/routes/japan-prison-travel/', '/en/routes/japan-prison-travel/'),
    ('/routes/germany-prison-travel/', '/en/routes/germany-prison-travel/'),
    ('/routes/canada-prison-travel/', '/en/routes/canada-prison-travel/'),
    ('/routes/netherlands-prison-travel/', '/en/routes/netherlands-prison-travel/'),
    ('/routes/italy-15-days/', '/en/routes/italy-15-days/'),
    ('/routes/usa-prison-travel/', '/en/routes/usa-prison-travel/'),
    ('/routes/russia-prison-travel/', '/en/routes/russia-prison-travel/'),
    ('/routes/france-15-days/', '/en/routes/france-15-days/'),
    ('/routes/uk-15-days/', '/en/routes/uk-15-days/'),
    ('/routes/australia-15-days/', '/en/routes/australia-15-days/'),
    ('/places.html', '/en/places.html'),
    ('/vanished.html', '/en/vanished.html'),
]


def local_file(path):
    """Map a site path to the file that serves it (for existence checks)."""
    if path == '/':
        return ROOT / 'index.html'
    if path.endswith('/'):
        return ROOT / path.strip('/') / 'index.html'
    return ROOT / path.lstrip('/')


def html_names(directory):
    return sorted(p.name for p in (ROOT / directory).glob('*.html'))


def collect():
    data = read_atlas()
    entries, _ = build_registry(data)
    pairs = list(BASE_PAIRS) + [(e['zh_path'], e['en_path']) for e in entries]
    essays_zh = [f'/essays/{name}' for name in html_names('essays')]
    guides_en = ['/en/guides.html'] + [f'/en/guides/{name}' for name in html_names('en/guides')]
    countries_en = [f'/en/countries/{name}' for name in html_names('en/countries')]
    cities_en = [f'/en/cities/{name}' for name in html_names('en/cities')]
    return pairs, essays_zh, guides_en, countries_en, cities_en


def url_xml(loc, lastmod, alternates):
    lines = ['<url>', f'<loc>{loc}</loc>', f'<lastmod>{lastmod}</lastmod>']
    for hreflang, href in alternates:
        lines.append(f'<xhtml:link rel="alternate" hreflang="{hreflang}" href="{href}"/>')
    lines.append('</url>')
    return '\n'.join(lines)


def build():
    pairs, essays_zh, guides_en, countries_en, cities_en = collect()
    abs_url = lambda p: SITE + p  # noqa: E731
    blocks = []
    for zh, en in pairs:
        for path in (zh, en):
            blocks.append(url_xml(abs_url(path), LASTMOD, [
                ('zh-CN', abs_url(zh)), ('en', abs_url(en)), ('x-default', abs_url(zh)),
            ]))
    for path in essays_zh:
        blocks.append(url_xml(abs_url(path), LASTMOD, [
            ('zh-CN', abs_url(path)), ('x-default', abs_url(path)),
        ]))
    for path in guides_en + countries_en + cities_en:
        blocks.append(url_xml(abs_url(path), LASTMOD, [
            ('en', abs_url(path)), ('x-default', abs_url(path)),
        ]))

    missing = []
    for path in [p for pair in pairs for p in pair] + essays_zh + guides_en + countries_en + cities_en:
        if not local_file(path).is_file():
            missing.append(path)
    if missing:
        raise SystemExit(f'sitemap references missing files: {missing[:10]} (total {len(missing)})')

    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
               '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
               + '\n'.join(blocks) + '\n</urlset>\n')
    (ROOT / 'sitemap.xml').write_text(sitemap, encoding='utf-8', newline='\n')

    robots = ('User-agent: *\n'
              'Allow: /\n'
              'Disallow: /admin/\n'
              '\n'
              f'Sitemap: {SITE}/sitemap.xml\n')
    (ROOT / 'robots.txt').write_text(robots, encoding='utf-8', newline='\n')

    total = len(pairs) * 2 + len(essays_zh) + len(guides_en) + len(countries_en) + len(cities_en)
    print(f'sitemap urls={total}: pairs={len(pairs)}x2 essays={len(essays_zh)} '
          f'guides={len(guides_en)} countries={len(countries_en)} cities={len(cities_en)}; robots.txt written')


if __name__ == '__main__':
    build()
