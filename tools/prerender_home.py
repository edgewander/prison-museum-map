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
    return '/' + urllib.parse.quote(file, safe='-_.~')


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


def render_cards(shared, key):
    out = []
    for item in (shared.get('cards') or {}).get(key, []):
        pid = item.get('placeId')
        aid = item.get('articleId')
        ident = str(pid) if pid is not None else ('a' + str(aid) if aid is not None else '')
        reg = (shared.get('places') or {}).get(str(pid)) if pid is not None else (shared.get('articles') or {}).get(str(aid))
        tags = (reg or {}).get('sections', [])
        photo = ''
        if item.get('image'):
            photo = f'<img class="brief-photo" src="{img_src(item["image"])}" alt="{esc(item.get("title"))}" loading="lazy" decoding="async">'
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
                   f'{photo}<p class="card-place">{esc(item.get("place"))}</p><h4>{esc(item.get("title"))}</h4>'
                   f'<p>{esc(item.get("text"))}</p><div class="card-meta">{meta}</div></article>')
    return ''.join(out)


def render_gallery(shared, key, limit, exclude, en, pages, info):
    items = list((shared.get('galleries') or {}).get(key, []))
    if exclude:
        items = [it for it in items if str(it.get('placeId')) not in exclude]
    shown = min(limit, len(items)) if limit else len(items)
    out = []
    for item in items[:shown]:
        pid = str(item.get('placeId'))
        tags = ((shared.get('places') or {}).get(pid) or {}).get('sections', [])
        pinfo = info.get(pid)
        name = pinfo['en'] if (en and pinfo) else item.get('name')
        country = pinfo['country_en'] if (en and pinfo) else item.get('country')
        hint = pinfo['type_en'] if (en and pinfo) else (item.get('hint') or '')
        path = pages.get(pid)
        href = ('/en' + path if en and path else path) if path else ((('/en/atlas.html?museum=' if en else '/atlas.html?museum=') + pid))
        span = country + (' · ' + hint if hint else '')
        out.append(f'<a class="photo-card" href="{esc(href)}" data-place-id="{esc(pid)}" data-shared-sections="{esc(",".join(tags))}">'
                   f'<img src="{img_src(item["image"])}" alt="{esc(name)}" loading="lazy" decoding="async">'
                   f'<strong>{esc(name)}</strong><span>{esc(span)}</span></a>')
    return ''.join(out)


def fill(path, shared, en, pages, info):
    src = path.read_text(encoding='utf-8')

    def cards_repl(m):
        open_tag, key = m.group(1), m.group(2)
        return open_tag + render_cards(shared, key) + '</div>'

    def gallery_repl(m):
        open_tag, key = m.group(1), m.group(2)
        limit = re.search(r'data-limit="(\d+)"', open_tag)
        excl = re.search(r'data-exclude="([^"]*)"', open_tag)
        exclude = set(filter(None, excl.group(1).split(','))) if excl else set()
        return open_tag + render_gallery(shared, key, int(limit.group(1)) if limit else 0, exclude, en, pages, info) + '</div>'

    src = re.sub(r'(<div[^>]*data-shared-cards="([^"]+)"[^>]*>).*?</div>', cards_repl, src, flags=re.S)
    src = re.sub(r'(<div[^>]*data-shared-gallery="([^"]+)"[^>]*>).*?</div>', gallery_repl, src, flags=re.S)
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
    fill(ROOT / 'index.html', shared, False, place_js, info)
    fill(ROOT / 'en' / 'index.html', shared, True, place_js, info)
    print('pre-rendered shared cards + galleries into index.html and en/index.html')


if __name__ == '__main__':
    main()
