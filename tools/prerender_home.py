"""Pre-render the JavaScript-built homepage cards and photo galleries into static HTML.

home-sections.js fills [data-shared-cards] and [data-shared-gallery] containers from
data/shared-content.js in the browser. This script writes the same markup into
index.html and en/index.html so the core content is in the HTML source (crawlers,
readers without JavaScript), and the browser script simply refreshes it on load.

English galleries use window.PLACE_INFO names/countries and link to /en/ place pages.

Run from the repository root:  python tools/prerender_home.py
"""
import html
import json
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MAP_ICON = ('<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" focusable="false">'
            '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
            '<path d="M9 4v14M15 6v14" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>')


def esc(text):
    return html.escape(str(text or ''), quote=True)


def img_src(file):
    if not file:
        return ''
    if re.match(r'^(https?:)?//', file):
        return file
    return '/' + '/'.join(urllib.parse.quote(seg, safe='-_.~') for seg in str(file).lstrip('/').split('/'))


OPT_MAP = {
    'rodeo-hero.webp': 'assets/responsive/hero0-760.webp',
    'cebu-jail.webp': 'cebu-jail-opt.webp',
    '泰国女子监狱按摩.jpg': 'assets/responsive/hero2-480.webp',
    '4. 牛津马尔梅森监狱（Malmaison Oxford）.webp': 'malmaison-oxford-opt.webp',
    'assets/heritage/pudu-2011.jpg': 'assets/heritage/pudu-2011.webp',
}
SMALL_IDS = {25,26,34,55,119,120,173,174,183,226,233,263,296}


def thumb_src(file, place_id):
    if file:
        key = str(file).lstrip('/')
        if key in OPT_MAP:
            return '/' + OPT_MAP[key]
    if place_id is not None:
        pid = str(place_id)
        return '/assets/places/' + pid + ('-sm.webp' if int(pid) in SMALL_IDS else '.webp')
    return img_src(file)


OPT_DIMS = {
    'rodeo-hero-opt.webp': (1200, 816),
    'cebu-jail-opt.webp': (1080, 590),
    'chiang-mai-massage-opt.webp': (600, 419),
    'malmaison-oxford-opt.webp': (1200, 812),
    'assets/heritage/pudu-2011.webp': (900, 600),
}
PLACE_IMAGES = json.loads((ROOT / 'data' / 'place-images.json').read_text(encoding='utf-8')) \
    if (ROOT / 'data' / 'place-images.json').exists() else {}


def img_dims(file, place_id):
    if file and str(file).lstrip('/') in OPT_DIMS:
        w, h = OPT_DIMS[str(file).lstrip('/')]
    elif place_id is not None and str(place_id) in PLACE_IMAGES:
        w, h = PLACE_IMAGES[str(place_id)]
    else:
        return ''
    return f' width="{w}" height="{h}"'


def localize_href(href, en):
    if not href or re.match(r'^(https?:|mailto:|tel:|#|//)', href):
        return href
    path = href if href.startswith('/') else '/' + href
    if en:
        path = re.sub(r'^/atlas\.html', '/en/atlas.html', path)
        path = re.sub(r'^/stays\.html', '/en/stays.html', path)
        path = re.sub(r'^/stories\.html', '/en/stories.html', path)
        path = re.sub(r'^/routes\.html', '/en/routes.html', path)
    return path


def load_shared():
    text = (ROOT / 'data' / 'shared-content.js').read_text(encoding='utf-8')
    start = text.index('{', text.index('window.PRISON_SHARED'))
    end = text.rindex('};') + 1
    return json.loads(text[start:end])


def load_js_object(text, marker):
    start = text.index('{', text.index(marker))
    return json.JSONDecoder().raw_decode(text, start)[0]


def load_responsive():
    p = ROOT / 'data' / 'home-responsive.js'
    if not p.exists():
        return {}
    return load_js_object(p.read_text(encoding='utf-8'), 'window.HOME_RESPONSIVE')


def resp_attrs(src, resp, big=False):
    e = resp.get('/' + str(src).lstrip('/'))
    if not e:
        return ''
    sizes = (e.get('sizesBig') or e['sizes']) if big else e['sizes']
    return f' srcset="{esc(e["srcset"])}" sizes="{esc(sizes)}"'


def render_cards(shared, key, en=False, pages=None, resp=None):
    out = []
    for item in (shared.get('cards') or {}).get(key, []):
        pid = item.get('placeId')
        aid = item.get('articleId')
        ident = str(pid) if pid is not None else ('a' + str(aid) if aid is not None else '')
        reg = (shared.get('places') or {}).get(str(pid)) if pid is not None else (shared.get('articles') or {}).get(str(aid))
        tags = (reg or {}).get('sections', [])
        path = (pages or {}).get(str(pid)) if pid is not None else None
        detail = ('/en' + path if en and path else path) if path else ''
        photo = ''
        if item.get('image'):
            src = thumb_src(item['image'], item.get('placeId'))
            img = f'<img class="brief-photo" src="{src}" alt="{esc(item.get("title"))}"{img_dims(item.get("image"), item.get("placeId"))}{resp_attrs(src, resp)} loading="lazy" decoding="async">'
            photo = (f'<a class="brief-detail" href="{esc(detail)}" tabindex="-1" aria-hidden="true">{img}</a>'
                     if detail else img)
        title_html = f'<a href="{esc(detail)}">{esc(item.get("title"))}</a>' if detail else esc(item.get("title"))
        links = []
        for link in item.get('links', []):
            if link.get('mapId') is not None:
                tip = '在地图中查看'
                links.append(f'<a class="map-link" href="{esc(localize_href(link.get("href"), False))}" aria-label="{tip}" title="{tip}">{MAP_ICON}</a>')
            else:
                ext = ' target="_blank" rel="noopener noreferrer"' if link.get('external') else ''
                links.append(f'<a href="{esc(localize_href(link.get("href"), False))}"{ext}>{esc(link.get("label"))}</a>')
        meta = ' · '.join(links)
        out.append(f'<article class="brief" data-shared-id="{esc(ident)}" data-shared-sections="{esc(",".join(tags))}">'
                   f'{photo}<p class="card-place">{esc(item.get("place"))}</p><h4>{title_html}</h4>'
                   f'<div class="card-meta">{meta}</div></article>')
    return ''.join(out)


def render_gallery(shared, key, limit, exclude, en, pages, info, resp=None):
    items = list((shared.get('galleries') or {}).get(key, []))
    if exclude:
        items = [it for it in items if str(it.get('placeId')) not in exclude]
    shown = min(limit, len(items)) if limit else len(items)
    place_tags = shared.get('placeTags') or {}
    out = []
    for item in items[:shown]:
        pid = str(item.get('placeId'))
        tags = item.get('tags') or place_tags.get(pid) or []
        pinfo = info.get(pid) or {}
        name = pinfo.get('en' if en else 'zh') or item.get('name')
        country = pinfo.get('country_en' if en else 'country_zh') or item.get('country')
        hint = (pinfo.get('type_en') if en else pinfo.get('type_zh')) or (item.get('hint') or '')
        path = pages.get(pid)
        href = ('/en' + path if en and path else path) if path else ((('/en/atlas.html?museum=' if en else '/atlas.html?museum=') + pid))
        span = country + (' · ' + hint if hint else '')
        image = item.get('image') or ''
        photo = (f'<img src="{thumb_src(image, item.get("placeId"))}" alt="{esc(name)}"{img_dims(image, item.get("placeId"))}{resp_attrs(thumb_src(image, item.get("placeId")), resp or {})} loading="lazy" decoding="async">'
                 if image else '')
        card_class = 'photo-card' if image else 'photo-card text-only-card'
        out.append(f'<a class="{card_class}" href="{esc(href)}" data-place-id="{esc(pid)}" data-shared-id="{esc(pid)}" data-tags="{esc(" ".join(tags))}" data-shared-sections="{esc(",".join(tags))}">'
                   f'{photo}<strong>{esc(name)}</strong><span>{esc(span)}</span></a>')
    return ''.join(out)


def render_featured(shared, en, pages, info, resp=None):
    out = []
    for idx, item in enumerate(shared.get('featured') or []):
        pid = str(item.get('placeId'))
        pinfo = info.get(pid) or {}
        where = item.get('whereEn') if en and item.get('whereEn') else item.get('whereZh', pinfo.get('country_zh', ''))
        title = item.get('en') if en else item.get('zh')
        path = pages.get(pid)
        href = ('/en' + path if en and path else path) if path else ((('/en/atlas.html?museum=' if en else '/atlas.html?museum=') + pid))
        big = ' exp-card-big' if idx < 2 else ''
        src = thumb_src(item.get('image'), item.get('placeId'))
        out.append(f'<a class="exp-card{big}" href="{esc(href)}" data-place-id="{esc(pid)}" data-shared-id="{esc(pid)}">'
                   f'<span class="exp-media"><img src="{src}" alt="{esc(title)}"{img_dims(item.get("image"), item.get("placeId"))}{resp_attrs(src, resp or {}, idx < 2)} loading="lazy" decoding="async"></span>'
                   f'<span class="exp-body"><span class="exp-where">{esc(where)}</span>'
                   f'<strong>{esc(title)}</strong></span></a>')
    return ''.join(out)


def fill(path, shared, en, pages, info, resp=None):
    src = path.read_text(encoding='utf-8')

    def cards_repl(m):
        open_tag, key = m.group(1), m.group(2)
        return open_tag + render_cards(shared, key, en, pages, resp) + '</div>'

    def gallery_repl(m):
        open_tag, key = m.group(1), m.group(2)
        limit = re.search(r'data-limit="(\d+)"', open_tag)
        excl = re.search(r'data-exclude="([^"]*)"', open_tag)
        exclude = set(filter(None, excl.group(1).split(','))) if excl else set()
        return open_tag + render_gallery(shared, key, int(limit.group(1)) if limit else 0, exclude, en, pages, info, resp) + '</div>'

    def featured_repl(m):
        return m.group(1) + render_featured(shared, en, pages, info, resp) + '</div>'

    # Brief cards contain a nested <div class="card-meta">, so match whole <article> children instead of .*?</div>.
    src = re.sub(r'(<div[^>]*data-shared-cards="([^"]+)"[^>]*>)(?:\s*<article\b.*?</article>)*\s*</div>', cards_repl, src, flags=re.S)
    src = re.sub(r'(<div[^>]*data-shared-gallery="([^"]+)"[^>]*>).*?</div>', gallery_repl, src, flags=re.S)
    src = re.sub(r'(<div[^>]*data-v17-featured[^>]*>).*?</div>', featured_repl, src, flags=re.S)
    tag = '<script src="/data/place-pages.js" defer></script>' if en else '<script src="data/place-pages.js" defer></script>'
    if 'place-pages.js' not in src:
        anchor = '/data/shared-content.js" defer></script>' if en else 'data/shared-content.js" defer></script>'
        assert anchor in src, (path.name, 'shared-content script not found')
        src = src.replace(anchor, anchor + (' ' if en else ' ') + tag, 1)
    path.write_text(src, encoding='utf-8', newline='\n')


def main():
    shared = load_shared()
    text = (ROOT / 'data' / 'place-pages.js').read_text(encoding='utf-8')
    place_js = load_js_object(text, 'window.PLACE_PAGES')
    info = load_js_object(text, 'window.PLACE_INFO')
    resp = load_responsive()
    fill(ROOT / 'index.html', shared, False, place_js, info, resp)
    fill(ROOT / 'en' / 'index.html', shared, True, place_js, info, resp)
    print('pre-rendered shared cards + galleries into index.html and en/index.html')


if __name__ == '__main__':
    main()
