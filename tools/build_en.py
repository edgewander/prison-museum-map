"""Build the English edition of the atlas at /en/atlas.html from atlas.html.

atlas.html stays the single source of truth for data and layout. The English
copy gets a root <base>, English metadata and reciprocal hreflang links; the
shared scripts switch language from <html lang> and /en/ paths.

Run from the repository root:  python tools/build_en.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://map.prison-art.cn'

EN_TITLE = 'World Prison Museums | Atlas'


def catalogue_count():
    """Read the live MUSEUMS count from atlas.html so metadata stays in sync."""
    raw = (ROOT / 'atlas.html').read_text(encoding='utf-8')
    import json
    start = raw.index('const MUSEUMS = [') + len('const MUSEUMS = ')
    museums, _ = json.JSONDecoder().raw_decode(raw, start)
    return len(museums)


EN_DESCRIPTION = ('An interactive atlas of {n} prison museums, former prisons, cultural spaces '
                  'and stays around the world, with region, purpose and editorial verification filters.')
EN_OG_TITLE = 'World Prison Museums｜{n} museums, sites and stays'
EN_IMAGE_ALT = 'Kresty Prison in St Petersburg, brick cell blocks'


def set_meta(html, attr, key, content):
    pat = re.compile(r'<meta ' + attr + r'="' + re.escape(key) + r'" content="[^"]*">')
    assert pat.search(html), key
    return pat.sub(lambda m: f'<meta {attr}="{key}" content="{content}">', html, count=1)


def build_atlas_en():
    n = catalogue_count()
    description = EN_DESCRIPTION.format(n=n)
    og_title = EN_OG_TITLE.format(n=n)
    raw = (ROOT / 'atlas.html').read_text(encoding='utf-8')
    s = raw.replace('<html lang="zh-CN">', '<html lang="en">', 1)
    assert '<html lang="en">' in s
    assert '<head>\n' in s
    if '<base href="/">' not in s:
        s = s.replace('<head>\n', '<head>\n<base href="/">\n', 1)

    s = re.sub(r'<title>.*?</title>', f'<title>{EN_TITLE}</title>', s, count=1)
    s = set_meta(s, 'name', 'description', description)
    s = re.sub(r'<link rel="canonical" href="[^"]*">',
               f'<link rel="canonical" href="{SITE}/en/atlas.html">', s, count=1)
    s = set_meta(s, 'property', 'og:locale', 'en_US')
    s = set_meta(s, 'property', 'og:site_name', 'Prison Planet')
    s = set_meta(s, 'property', 'og:title', og_title)
    s = set_meta(s, 'property', 'og:description', description)
    s = set_meta(s, 'property', 'og:url', f'{SITE}/en/atlas.html')
    s = set_meta(s, 'property', 'og:image:alt', EN_IMAGE_ALT)
    s = set_meta(s, 'name', 'twitter:title', og_title)
    s = set_meta(s, 'name', 'twitter:description', description)

    s = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n?', '', s)
    canonical = f'<link rel="canonical" href="{SITE}/en/atlas.html">'
    trio = (canonical + '\n'
            f'<link rel="alternate" hreflang="zh-CN" href="{SITE}/atlas.html">\n'
            f'<link rel="alternate" hreflang="en" href="{SITE}/en/atlas.html">\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}/atlas.html">')
    assert canonical in s
    s = s.replace(canonical, trio, 1)

    # The JSON-LD block is rewritten per language by tools/build_schema.py.
    out = ROOT / 'en' / 'atlas.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding='utf-8', newline='\n')
    return out


def main():
    out = build_atlas_en()
    print('built', out.relative_to(ROOT), out.stat().st_size, 'bytes')
    # atlas.html carries the Chinese JSON-LD; rewrite it for /en/ right away.
    from build_schema import PAGES, rewrite
    rewrite('en/atlas.html', PAGES['en/atlas.html'])
    print('schema en/atlas.html: English WebSite/CollectionPage/BreadcrumbList')


if __name__ == '__main__':
    main()
