"""V17 shared place-page helpers: visit status, curated depth blocks, related experiences,
related essays and same-type destinations. Used by build_places.py and build_stay_pages.py.

All content comes from one shared enrichment file (data/v17-enrich.json) plus existing data
(shared-content.js sections, essays.js titles). Missing information is rendered as "待核实",
never invented.
"""
import html
import json
import math
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_runtime import ROOT  # noqa: E402

ENRICH_PATH = ROOT / 'data' / 'v17-enrich.json'
SITE = 'https://map.prison-art.cn'

SECTION_META = {
    'discover': ('首页 · 监狱可以这么玩', 'Homepage · Ways to play', '/#discover', '/en/#discover'),
    'museums': ('首页 · 博物馆与文化空间', 'Homepage · Museums & cultural spaces', '/#museums', '/en/#museums'),
    'stay': ('首页 · 住在监狱', 'Homepage · Staying in prison', '/#stay', '/en/#stay'),
    'eat': ('首页 · 吃在监狱', 'Homepage · Eating in prison', '/#eat', '/en/#eat'),
    'routes': ('首页 · 跟着监狱去旅行', 'Homepage · Journeys', '/#routes', '/en/#routes'),
    'heritage': ('首页 · 消失的监狱', 'Homepage · Vanished prisons', '/#heritage', '/en/#heritage'),
    'stories': ('首页 · 高墙内外的故事', 'Homepage · Stories behind the walls', '/#stories', '/en/#stories'),
    'map': ('首页 · 世界监狱博物馆地图', 'Homepage · World map', '/#map', '/en/#map'),
    'merch': ('首页 · 监狱文创&纪念品', 'Homepage · Creative goods', '/#merch', '/en/#merch'),
}
TYPE_MORE = {'hotel': ('更多监狱住宿', 'More prison stays'),
             'museum': ('更多监狱博物馆', 'More prison museums'),
             'site': ('更多监狱旧址', 'More former prison sites')}
BADGE_TONE = {'open': 'verified', 'reservation': 'verified', 'specific-days': 'verified',
              'exterior-only': 'unconfirmed', 'unverified': 'unconfirmed',
              'closed': 'closed', 'demolished': 'closed'}

_cache = {}


def _load_js_object(rel, marker):
    text = (ROOT / rel).read_text(encoding='utf-8')
    start = text.index('{', text.index(marker))
    return json.JSONDecoder().raw_decode(text, start)[0]


def enrich():
    if 'enrich' not in _cache:
        _cache['enrich'] = json.loads(ENRICH_PATH.read_text(encoding='utf-8'))
    return _cache['enrich']


def shared():
    if 'shared' not in _cache:
        _cache['shared'] = _load_js_object('data/shared-content.js', 'window.PRISON_SHARED')
    return _cache['shared']


def essays():
    if 'essays' not in _cache:
        _cache['essays'] = _load_js_object('data/essays.js', 'window.PRISON_ESSAYS')
    return _cache['essays']


def esc(v):
    return html.escape(str(v or ''), quote=True)


def rec_for(entry_id):
    return enrich()['places'].get(str(entry_id)) or {}


def visit_info(entry_id, base_status, entry=None):
    """Resolve the V17 seven-way visit status for a place."""
    rec = rec_for(entry_id)
    key = rec.get('status')
    if not key:
        if entry_id == 178:
            key = 'demolished'
        elif base_status == 'closed':
            key = 'closed'
        elif base_status == 'verified':
            key = 'open'
        else:
            key = 'unverified'
    checked = rec.get('checked') or (entry or {}).get('visit_checked') or (entry or {}).get('verified_at') or ''
    source = rec.get('source') or (entry or {}).get('visit_source') or ''
    label = rec.get('sourceLabel') or {}
    if not label and source:
        fallback = (entry or {}).get('visit_source_label') or re.sub(r'^www\.', '', urllib.parse.urlparse(source).netloc)
        label = {'zh': fallback, 'en': fallback}
    return {'id': entry_id, 'key': key, 'checked': checked, 'source': source, 'label': label}


def status_label(key, lang):
    s = enrich()['status'][key]
    return s['zh'] if lang == 'zh' else s['en']


def visit_block(info, lang):
    is_zh = lang == 'zh'
    s = enrich()['status'][info['key']]
    rec = rec_for(info.get('id'))
    label = (rec.get('badge') or {}).get(lang) or (s['zh'] if is_zh else s['en'])
    note = (rec.get('note') or {}).get(lang) or (s['noteZh'] if is_zh else s['noteEn'])
    tone = BADGE_TONE[info['key']]
    src = ''
    if str(info['source']).startswith('http'):
        lab = (info['label'] or {}).get('zh' if is_zh else 'en') or re.sub(r'^www\.', '', urllib.parse.urlparse(info['source']).netloc)
        src = f' · <a href="{esc(info["source"])}" target="_blank" rel="noopener noreferrer">{esc(lab)} ↗</a>'
    if info['checked']:
        checked_html = (f'资料核对于 {esc(info["checked"])}' if is_zh else f'Information checked {esc(info["checked"])}') + src
    else:
        checked_html = ('资料日期：待核实' if is_zh else 'Date checked: to be confirmed') + src
    return (f'<section class="visit-status" data-visit="{info["key"]}" aria-label="{"访问状态" if is_zh else "Visit status"}">'
            f'<p class="vs-head"><span class="vs-kicker">{"当前访问状态" if is_zh else "Current visit status"}</span>'
            f'<span class="stay-badge" data-visit="{info["key"]}" data-status="{tone}">{esc(label)}</span></p>'
            f'<p class="vs-note">{esc(note)}</p><p class="vs-meta">{checked_html}</p></section>')


def _paras(items):
    return ''.join(f'<p>{esc(x)}</p>' for x in items)


def depth_blocks(entry_id, lang):
    """Curated 'what you can see' and 'history' sections, with explicit pending copy when missing."""
    is_zh = lang == 'zh'
    rec = rec_for(entry_id)
    see = (rec.get('see') or {}).get(lang)
    hist = (rec.get('history') or {}).get(lang)
    if see:
        see_html = _paras(see)
    else:
        see_html = ('<p class="pending">具体可参观区域与体验项目：待核实。目录暂无更细的现场说明，'
                    '请先参考实用信息与地图定位，或向场所确认。</p>') if is_zh else (
                    '<p class="pending">What can be seen or experienced on site: to be confirmed. '
                    'The catalogue has no detailed description of open areas yet — check the practical facts and map, or ask the site.</p>')
    if hist:
        hist_html = _paras(hist)
    else:
        hist_html = ('<p class="pending">建置年代、建筑沿革与人物故事：待核实。收到可靠资料后会在此补充。</p>') if is_zh else (
                     '<p class="pending">Founding date, architectural history and people: to be confirmed. This section will grow as reliable sources are added.</p>')
    return (f'<section class="place-block" data-block="see"><h2>{"现在能看到什么" if is_zh else "What you can see"}</h2>{see_html}</section>\n'
            f'<section class="place-block" data-block="history"><h2>{"历史、建筑与人物" if is_zh else "History, architecture & people"}</h2>{hist_html}</section>')


def stay_block(entry_id, lang, booking_url='', official=''):
    """Hotel-only block: room types, preserved elements, non-guest access and booking entry."""
    is_zh = lang == 'zh'
    rec = rec_for(entry_id).get('stay') or {}
    pending = '待核实' if is_zh else 'To be confirmed'
    rows = []
    labels = [('rooms', '房型与牢房体验', 'Room types & cell experience'),
              ('preserved', '保留的监狱元素', 'Preserved prison elements'),
              ('nonGuest', '非住客能否进入', 'Access for non-guests')]
    for key, zh, en in labels:
        val = (rec.get(key) or {}).get(lang)
        rows.append(f'<dt>{zh if is_zh else en}</dt><dd>{esc(val) if val else pending}</dd>')
    url = rec.get('bookingUrl') or (official if str(official).startswith('http') else '')
    blabel = (rec.get('bookingLabel') or {}).get(lang)
    if url:
        blabel = blabel or ('官方预订入口' if is_zh else 'Official booking')
        book = f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(blabel)} ↗</a>'
    else:
        book = pending
    rows.append(f'<dt>{"预订入口" if is_zh else "Booking"}</dt><dd>{book}</dd>')
    return (f'<section class="place-block" data-block="stay"><h2>{"住在这里" if is_zh else "Staying here"}</h2>'
            f'<dl class="stay-detail">{"".join(rows)}</dl></section>')


def experience_links(entry, lang, shared_sections, extra=()):
    """Related experiences: homepage sections the place belongs to, plus type-based fallbacks."""
    is_zh = lang == 'zh'
    out = []
    for sec in shared_sections or []:
        meta = SECTION_META.get(sec)
        if meta:
            out.append((meta[0 if is_zh else 1], meta[2 if is_zh else 3]))
    for label, href in extra:
        out.append((label, href))
    if not out:
        if entry.get('type') == 'hotel':
            out.append(('住在监狱：全部 25 处住宿清单' if is_zh else 'Staying in prison: all 25 stays',
                        '/stays.html' if is_zh else '/en/stays.html'))
        out.append(('在首页看精选体验' if is_zh else 'Ways to play on the homepage',
                    '/#discover' if is_zh else '/en/#discover'))
        # Count-free label: adding or removing an entry must not rewrite every place page.
        out.append(('全部地点目录' if is_zh else 'All places',
                    '/places.html' if is_zh else '/en/places.html'))
    seen, uniq = set(), []
    for label, href in out:
        if href not in seen:
            seen.add(href)
            uniq.append((label, href))
    return uniq


def links_block(heading, items, cls=''):
    links = ''.join(f'<li><a href="{esc(href)}"><span>{esc(label)}</span><span aria-hidden="true">↗</span></a></li>' for label, href in items)
    return f'<nav class="place-block place-links {cls}" aria-label="{esc(heading)}"><h2>{esc(heading)}</h2><ul>{links}</ul></nav>'


def essay_links(entry_id, lang):
    is_zh = lang == 'zh'
    rec = rec_for(entry_id)
    data = essays()
    by_slug = {v['slug']: v for v in data.values()}
    out = []
    for slug in rec.get('essays') or []:
        item = by_slug.get(slug)
        if not item:
            continue
        path = item.get('file') or f'essays/{slug}.html'
        out.append((f'读《{item["title"]}》' if is_zh else f'Read “{item["title"]}” (in Chinese)', '/' + path.lstrip('/')))
    return out


def same_type_entries(entry, entries, n=6):
    others = [o for o in entries if o['id'] != entry['id'] and o['type'] == entry['type']]
    others.sort(key=lambda o: (o['country_slug'] != entry['country_slug'], o['region_en'] != entry['region_en'],
                               _dist(entry, o), o['id']))
    return others[:n]


def _dist(a, b):
    if None in (a.get('lat'), a.get('lng'), b.get('lat'), b.get('lng')):
        return float('inf')
    dlat = math.radians(b['lat'] - a['lat'])
    dlng = math.radians(b['lng'] - a['lng'])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a['lat'])) * math.cos(math.radians(b['lat'])) * math.sin(dlng / 2) ** 2
    return h


def same_type_block(entry, entries, lang, limit=6):
    is_zh = lang == 'zh'
    items = same_type_entries(entry, entries, limit)
    if not items:
        return ''
    heading = TYPE_MORE[entry['type']][0 if is_zh else 1]
    lis = ''
    for o in items:
        href = (o['zh_path'] if is_zh else o['en_path']) if 'zh_path' in o else (
            f'/stays/{o["slug"]}.html' if is_zh else f'/en/stays/{o["slug"]}.html')
        label = o['name_zh'] if is_zh else o['name_en']
        sub = (f'{o["country_zh"]} · {o["type_zh"]}' if is_zh else f'{o["country_en"]} · {o["type_en"]}')
        lis += f'<li><a href="{href}"><span>{esc(label)}</span><small>{esc(sub)}</small></a></li>'
    return f'<nav class="place-related stay-related place-sametype" aria-label="{esc(heading)}"><h2>{esc(heading)}</h2><ul>{lis}</ul></nav>'


def same_stay_block(entry, entries, lang, limit=6):
    """Same-type block for the 25 reviewed stay pages (entries built by load_entries)."""
    is_zh = lang == 'zh'
    cc = entry.get('country_code')
    others = [o for o in entries if o['id'] != entry['id']]
    others.sort(key=lambda o: (o.get('country_code') != cc, o.get('category') != entry.get('category'),
                               abs(o.get('order', 0) - entry.get('order', 0))))
    heading = '更多监狱住宿' if is_zh else 'More prison stays'
    lis = ''
    for o in others[:limit]:
        href = f'/stays/{o["slug"]}.html' if is_zh else f'/en/stays/{o["slug"]}.html'
        label = o['name_zh'] if is_zh else o['name_en']
        sub = (f'{o["city_zh"]} · {o["country_zh"]}' if is_zh else f'{o["city_en"]} · {o["country_en"]}')
        lis += f'<li><a href="{href}"><span>{esc(label)}</span><small>{esc(sub)}</small></a></li>'
    return f'<nav class="place-related stay-related place-sametype" aria-label="{esc(heading)}"><h2>{esc(heading)}</h2><ul>{lis}</ul></nav>'


def shared_sections(entry_id):
    return ((shared().get('places') or {}).get(str(entry_id)) or {}).get('sections') or []
