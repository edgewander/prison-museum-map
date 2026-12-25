"""Normalise JSON-LD for the bilingual structure (Chinese root + English /en/).

Every indexable top-level page gets one @graph with the nodes Google reads for
rich results:

  * WebSite      - language-specific site node (/ #website or /en/ #website)
  * Organization - publisher (狱望 PRISON ART), shared @id across languages
  * WebPage / CollectionPage - the page itself, with its own language and URL
  * BreadcrumbList - home in the page's own language, then the page

The two stays listing pages additionally carry an ItemList of the 24 lodging
detail pages (which themselves expose Hotel/Hostel JSON-LD, built by
tools/build_stay_pages.py).

Run from the repository root:  python tools/build_schema.py
"""
import html as html_lib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_stay_pages import ROOT, SITE, SLUGS, parse_cards  # noqa: E402

ORG_ID = SITE + '/#organization'
ORG = {
    '@type': 'Organization',
    '@id': ORG_ID,
    'name': '狱望 PRISON ART',
    'alternateName': 'Prison Planet',
    'url': 'https://prison-art.cn/',
    'logo': {'@type': 'ImageObject', 'url': SITE + '/prison-planet-logo.webp'},
}

PAGES = {
    'index.html': {
        'lang': 'zh-CN', 'kind': 'home', 'url': SITE + '/', 'site': SITE + '/',
        'name': '玩转监狱 · Prison Planet｜发现世界的另一面',
        'about': '监狱主题旅行', 'image': 'assets/share/home.jpg',
    },
    'en/index.html': {
        'lang': 'en', 'kind': 'home', 'url': SITE + '/en/', 'site': SITE + '/en/',
        'name': 'Prison Planet | Explore the unexpected',
        'about': 'Prison museums and prison-themed travel', 'image': 'assets/share/home.jpg',
    },
    'atlas.html': {
        'lang': 'zh-CN', 'kind': 'collection', 'url': SITE + '/atlas.html', 'site': SITE + '/',
        'name': '世界监狱博物馆地图', 'image': 'assets/share/atlas.jpg', 'about': '世界监狱博物馆',
    },
    'en/atlas.html': {
        'lang': 'en', 'kind': 'collection', 'url': SITE + '/en/atlas.html', 'site': SITE + '/en/',
        'name': 'World Prison Museums Map', 'image': 'assets/share/atlas.jpg',
        'about': 'Prison museums around the world',
    },
    'stays.html': {
        'lang': 'zh-CN', 'kind': 'collection', 'url': SITE + '/stays.html', 'site': SITE + '/',
        'name': '住在监狱｜24 处由旧监狱改造的住宿', 'image': 'assets/share/stays.jpg',
        'stays': True,
    },
    'en/stays.html': {
        'lang': 'en', 'kind': 'collection', 'url': SITE + '/en/stays.html', 'site': SITE + '/en/',
        'name': 'A Night Behind Bars｜Stays in former prisons', 'image': 'assets/share/stays-en.jpg',
        'stays': True,
    },
    'stories.html': {
        'lang': 'zh-CN', 'kind': 'collection', 'url': SITE + '/stories.html', 'site': SITE + '/',
        'name': '旅途与建筑｜世界监狱博物馆', 'image': 'assets/share/stories.jpg',
    },
    'en/stories.html': {
        'lang': 'en', 'kind': 'collection', 'url': SITE + '/en/stories.html', 'site': SITE + '/en/',
        'name': 'Field Notes and Prison Architecture | World Prison Museums', 'image': 'assets/share/stories.jpg',
    },
    'routes.html': {
        'lang': 'zh-CN', 'kind': 'collection', 'url': SITE + '/routes.html', 'site': SITE + '/',
        'name': '监狱旅行线路｜世界监狱博物馆', 'image': 'assets/share/routes.jpg',
    },
    'en/routes.html': {
        'lang': 'en', 'kind': 'collection', 'url': SITE + '/en/routes.html', 'site': SITE + '/en/',
        'name': 'Prison Travel Itineraries | World Prison Museums', 'image': 'assets/share/routes.jpg',
    },
}

SITE_NAMES = {
    'zh-CN': ('玩转监狱 · Prison Planet', SITE + '/'),
    'en': ('Prison Planet', SITE + '/en/'),
}


def meta_description(src, path):
    m = re.search(r'<meta name="description" content="([^"]*)">', src)
    assert m, (path, 'meta description')
    return html_lib.unescape(m.group(1))


SITE_INFO = {
    'zh-CN': {
        'name': '玩转监狱 · Prison Planet', 'alt': 'Prison Planet', 'url': SITE + '/',
        'desc': '从监狱博物馆、旧址、艺术空间到旅宿与城市历史，换一个角度认识世界。',
    },
    'en': {
        'name': 'Prison Planet', 'alt': '玩转监狱', 'url': SITE + '/en/',
        'desc': 'An independent guide to former prisons, unusual cultural spaces, prison museums and journeys through history.',
    },
}


def website_node(spec):
    info = SITE_INFO[spec['lang']]
    node = {
        '@type': 'WebSite',
        '@id': spec['site'] + '#website',
        'name': info['name'],
        'alternateName': info['alt'],
        'url': spec['site'],
        'inLanguage': spec['lang'],
        'description': info['desc'],
        'publisher': {'@id': ORG_ID},
    }
    if spec['kind'] == 'home':
        node['potentialAction'] = {
            '@type': 'SearchAction',
            'target': {'@type': 'EntryPoint', 'urlTemplate': spec['site'] + '?q={search_term_string}'},
            'query-input': 'required name=search_term_string',
        }
    return node


def stay_items(lang):
    path = ROOT / ('stays.html' if lang == 'zh-CN' else 'en/stays.html')
    cards = parse_cards(path)
    assert len(cards) == 24, (path, len(cards))
    base = f'{SITE}/stays/' if lang == 'zh-CN' else f'{SITE}/en/stays/'
    return [
        {'@type': 'ListItem', 'position': i, 'url': base + SLUGS[c['id']] + '.html', 'name': c['card_name']}
        for i, c in enumerate(cards, start=1)
    ]


def build_graph(spec, description):
    home_name, home_url = SITE_NAMES[spec['lang']]
    graph = [website_node(spec), dict(ORG)]
    if spec['kind'] == 'home':
        graph[0]['publisher'] = {'@id': ORG_ID}
        graph.append({
            '@type': 'WebPage',
            '@id': spec['url'] + '#webpage',
            'url': spec['url'],
            'name': spec['name'],
            'description': description,
            'inLanguage': spec['lang'],
            'isPartOf': {'@id': spec['site'] + '#website'},
            'about': {'@type': 'Thing', 'name': spec['about']},
            'primaryImageOfPage': {'@type': 'ImageObject', 'url': f"{SITE}/{spec['image']}"},
            'publisher': {'@id': ORG_ID},
        })
        return graph

    page = {
        '@type': 'CollectionPage',
        '@id': spec['url'] + '#webpage',
        'url': spec['url'],
        'name': spec['name'],
        'description': description,
        'inLanguage': spec['lang'],
        'isPartOf': {'@id': spec['site'] + '#website'},
        'primaryImageOfPage': {'@type': 'ImageObject', 'url': f"{SITE}/{spec['image']}"},
        'publisher': {'@id': ORG_ID},
    }
    if spec.get('about'):
        page['about'] = {'@type': 'Thing', 'name': spec['about']}
    if spec.get('stays'):
        page['mainEntity'] = {
            '@type': 'ItemList',
            'name': spec['name'],
            'numberOfItems': 24,
            'itemListElement': stay_items(spec['lang']),
        }
    graph.append(page)
    graph.append({
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': home_name, 'item': home_url},
            {'@type': 'ListItem', 'position': 2, 'name': spec['name'], 'item': spec['url']},
        ],
    })
    return graph


LD_RE = re.compile(r'<script type="application/ld\+json">.*?</script>', re.S)


def rewrite(page, spec):
    path = ROOT / page
    src = path.read_text(encoding='utf-8')
    assert len(LD_RE.findall(src)) == 1, (page, 'expected exactly one JSON-LD block')
    description = meta_description(src, page)
    graph = build_graph(spec, description)
    block = '<script type="application/ld+json">\n' + json.dumps(
        {'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=1) + '\n</script>'
    out = LD_RE.sub(lambda _m: block, src, count=1)
    if out != src:
        path.write_text(out, encoding='utf-8')
    return len(graph)


def main():
    for page, spec in PAGES.items():
        n = rewrite(page, spec)
        print(f'schema {page}: {n} nodes')


if __name__ == '__main__':
    main()
