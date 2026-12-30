"""Generate bilingual static place pages and the browsable place directories.

Every catalogue entry in atlas.html gets a stable, indexable URL:
- the 25 reviewed stays keep /stays/<slug>.html and /en/stays/<slug>.html (already built);
- the other 271 entries get /places/<slug>.html (zh) and /en/places/<slug>.html (en);
- /places.html and /en/places.html list all 295 entries grouped by region and country;
- data/place-pages.js maps id -> zh path so the atlas popup can link to the full page.

Outputs: 542 place pages, 2 directory pages, 1 JS map.
Run from the repository root:  python tools/build_places.py
"""
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_runtime import ROOT, read_atlas  # noqa: E402
from build_stay_pages import SITE, TRUST, TRUST_LONG  # noqa: E402
from place_registry import (  # noqa: E402
    GUIDE_TITLES, GUIDE_ORDER, REGION_ORDER, TYPE_GUIDES,
    build_registry, city_hubs, country_groups, country_hubs,
)
from build_stay_pages import SLUGS as STAY_SLUGS  # noqa: E402
from v17_place import (  # noqa: E402
    depth_blocks, essay_links, experience_links, links_block, rec_for,
    same_type_block, shared_sections, stay_block, visit_block, visit_info,
)

THE_COUNTRIES = {'United States', 'United Kingdom', 'Netherlands', 'Philippines'}
REGION_ZH = {'Europe': '欧洲', 'North America': '北美', 'East Asia': '东亚', 'Southeast Asia': '东南亚',
             'Oceania': '大洋洲', 'West Asia': '西亚', 'South Asia': '南亚', 'South America': '南美洲',
             'Africa': '非洲', 'Central Asia': '中亚'}
IMAGE_MANIFEST = ROOT / 'data' / 'place-images.json'


def esc(value):
    return html.escape(str(value or ''), quote=True)


def clip(text, limit):
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if ' ' in cut[limit // 2:]:
        cut = cut[:cut.rfind(' ')]
    cut = cut.rstrip(' ,;:.-–—(')
    return cut + '…'


def first_sentence(text, limit=190):
    text = re.sub(r'\s+', ' ', text or '').strip()
    m = re.search(r'^(.+?[.!?。！？])(\s|$)', text)
    if m and len(m.group(1)) <= limit:
        return m.group(1), text[m.end():].strip()
    return clip(text, limit), ''


def meta_desc_zh(e):
    if e['desc_zh']:
        base = clip(e['desc_zh'], 86)
        if not re.search(r'[。！？…]$', base):
            base += '。'
    else:
        base = f"{e['name_zh']}位于{e['country_zh']}，是一处{e['type_zh']}。"
    extra = ''
    if e['address_zh'] and len(base) + len(e['address_zh']) < 128:
        extra = f"地址：{clip(e['address_zh'], 36)}。"
    elif e['ticket_zh'] and len(base) < 128:
        extra = f"参观信息：{clip(e['ticket_zh'], 30)}。"
    return clip(base + extra, 160)


def meta_desc_en(e):
    base = clip(e['desc_en'], 112)
    if not re.search(r'[.!?…]$', base):
        base = base.rstrip(',;:') + '.'
    travel = e['travel_en']
    if travel and len(base) < 128:
        extra = clip(travel, max(24, 156 - len(base) - 1))
        if not re.search(r'[.!?…]$', extra):
            extra += '.'
        base = base + ' ' + extra
    return clip(base, 160)


def title_zh(e):
    full = f"{e['name_zh']}｜{e['country_zh']} · {e['type_zh']}｜玩转监狱"
    return full if len(full) <= 54 else f"{e['name_zh']}｜{e['type_zh']}｜玩转监狱"


def title_en(e):
    name, typ = e['name_en'], e['type_en']
    country = ('the ' if e['country_en'] in THE_COUNTRIES else '') + e['country_en']
    # Keep the visible part of the title short; long official names drop the country/brand first.
    for candidate in (
        f"{name} — {typ} in {country} | Prison Planet",
        f"{name} — {typ} | Prison Planet",
        f"{name} — {typ}",
        f"{name} | Prison Planet",
    ):
        if len(candidate) <= 62:
            return candidate
    return name


def share_url(e, lang):
    return f"{SITE}/{e['share_zh'] if lang == 'zh' else e['share_en']}"


def hero_url(e, manifest):
    return f"{SITE}/assets/places/{e['id']}.webp" if str(e['id']) in manifest else None


def header_html(lang, e=None, active='places'):
    is_zh = lang == 'zh'
    home = '/' if is_zh else '/en/'
    brand = ('<strong>玩转监狱</strong><small>PRISON PLANET</small>' if is_zh
             else '<strong>Prison Planet</strong><small>PLACES · STORIES · EXPERIENCES</small>')
    logo_alt = '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet'
    if is_zh:
        atlas = f'/atlas.html?museum={e["id"]}' if e else '/atlas.html'
        nav = (f'<a href="/places.html">地点目录</a><a href="/stays.html">住在监狱</a>'
               f'<a href="{atlas}">地图 ↗</a>')
        if e:
            nav += f'<a href="{e["en_path"]}" lang="en" hreflang="en">English</a>'
        else:
            nav += '<a href="/en/places.html" lang="en" hreflang="en">English</a>'
        aria = '站点导航'
    else:
        atlas = f'/en/atlas.html?museum={e["id"]}' if e else '/en/atlas.html'
        nav = (f'<a href="/en/places.html">All places</a><a href="/en/guides/prison-tourism-guide.html">Travel guide</a>'
               f'<a href="/stays.html" hreflang="zh-CN" lang="zh-CN">中文</a><a href="{atlas}">Atlas ↗</a>')
        if e:
            nav = (f'<a href="/en/places.html">All places</a><a href="/en/guides/prison-tourism-guide.html">Travel guide</a>'
                   f'<a href="{e["zh_path"]}" lang="zh-CN" hreflang="zh-CN">中文</a>'
                   f'<a href="/en/stays.html">Stays</a><a href="{atlas}">Atlas ↗</a>')
        else:
            nav = (f'<a href="/en/places.html">All places</a><a href="/en/guides/prison-tourism-guide.html">Travel guide</a>'
                   f'<a href="/stays.html" lang="zh-CN" hreflang="zh-CN">中文</a><a href="/en/atlas.html">Atlas ↗</a>')
        aria = 'Site navigation'
    return (f'<header class="stay-header"><div class="stay-header-inner">'
            f'<a class="stay-brand" href="{home}"><img src="/prison-planet-logo.webp" alt="{logo_alt}" width="1536" height="1024">'
            f'<span>{brand}</span></a><nav aria-label="{aria}">{nav}</nav></div></header>')


def footer_html(lang):
    is_zh = lang == 'zh'
    if is_zh:
        text = '玩转监狱 · Prison Planet 由狱望 PRISON ART 发起；地点条目为编辑整理，参观前请向场所或官方渠道确认。'
        links = ('<a href="/places.html">地点目录</a><a href="/atlas.html">世界监狱博物馆地图</a>'
                 '<a href="/stays.html">住在监狱</a><a href="/stories.html">旅途与建筑</a>')
    else:
        text = ('Prison Planet is an independent prison-travel project by PRISON ART. Catalogue entries are '
                'editorially compiled; confirm access and opening times with the site or official source before travelling.')
        links = ''.join(f'<a href="/en/guides/{g}.html">{esc(GUIDE_TITLES[g][0])}</a>' for g in GUIDE_ORDER)
        links += '<a href="/en/places.html">All places</a>'
    return f'<footer class="stay-footer"><p>{esc(text)}</p><nav aria-label="{"更多栏目" if is_zh else "Explore"}">{links}</nav></footer>'


def schema_graph(e, lang, manifest, hub_slugs):
    is_zh = lang == 'zh'
    url = e['zh_url'] if is_zh else e['en_url']
    home = SITE + ('/' if is_zh else '/en/')
    site = home + '#website'
    dir_url = SITE + ('/places.html' if is_zh else '/en/places.html')
    share = share_url(e, lang)
    hero = hero_url(e, manifest)
    name = e['name_zh'] if is_zh else e['name_en']
    alt = e['name_en'] if is_zh else e['name_zh']
    desc = e['desc_zh'] if is_zh else e['desc_en']
    if not desc:
        desc = f"{name}位于{e['country_zh']}，是一处{e['type_zh']}。" if is_zh else e['travel_en']
    page_title = title_zh(e) if is_zh else title_en(e)
    meta = meta_desc_zh(e) if is_zh else meta_desc_en(e)
    images = ([hero] if hero else []) + [share]
    schema_type = {'museum': 'Museum', 'site': 'TouristAttraction', 'hotel': 'Hotel',
                   'experience': 'TouristAttraction', 'pub': 'TouristAttraction', 'restaurant': 'TouristAttraction'}[e['type']]
    place = {
        '@type': schema_type,
        '@id': url + '#place',
        'name': name,
        'alternateName': alt,
        'description': desc,
        'url': url,
        'image': images,
        'isPartOf': {'@id': site},
    }
    addr = e['address_zh'] if is_zh else e['address_en']
    # Country is always known; street address only for entries whose address was recorded.
    place['address'] = {
        '@type': 'PostalAddress',
        'addressCountry': e['country_zh'] if is_zh else e['country_en'],
    }
    if addr:
        place['address']['streetAddress'] = addr
    if e['lat'] is not None and e['lng'] is not None:
        place['geo'] = {'@type': 'GeoCoordinates', 'latitude': e['lat'], 'longitude': e['lng']}
    if e['website'].startswith('http'):
        place['sameAs'] = e['website']
    if e['type'] == 'hotel' and 'hostel' in e['name_en'].lower():
        place['additionalType'] = 'https://schema.org/Hostel'

    crumbs = [
        {'@type': 'ListItem', 'position': 1, 'name': '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet', 'item': home},
        {'@type': 'ListItem', 'position': 2, 'name': '地点目录' if is_zh else 'All places', 'item': dir_url},
    ]
    if not is_zh and e['country_slug'] in hub_slugs:
        crumbs.append({'@type': 'ListItem', 'position': 3, 'name': e['country_en'],
                       'item': f"{SITE}/en/countries/{e['country_slug']}.html"})
    crumbs.append({'@type': 'ListItem', 'position': len(crumbs) + 1, 'name': name, 'item': url})

    return {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#webpage',
                'url': url,
                'name': page_title,
                'description': meta,
                'inLanguage': 'zh-CN' if is_zh else 'en',
                'isPartOf': {'@id': site},
                'breadcrumb': {'@id': url + '#breadcrumb'},
                'primaryImageOfPage': images[0],
                'mainEntity': {'@id': url + '#place'},
                'publisher': {'@id': SITE + '/#organization'},
            },
            {
                '@type': 'BreadcrumbList',
                '@id': url + '#breadcrumb',
                'itemListElement': crumbs,
            },
            place,
        ],
    }


def distance(a, b):
    if None in (a['lat'], a['lng'], b['lat'], b['lng']):
        return float('inf')
    dlat = math.radians(b['lat'] - a['lat'])
    dlng = math.radians(b['lng'] - a['lng'])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a['lat'])) * math.cos(math.radians(b['lat'])) * math.sin(dlng / 2) ** 2
    return h


def related_entries(e, entries):
    same = [o for o in entries if o['id'] != e['id'] and o['country_slug'] == e['country_slug']]
    if same:
        return 'same', sorted(same, key=lambda o: (distance(e, o), o['id']))[:6]
    near = [o for o in entries if o['id'] != e['id'] and o['region_en'] == e['region_en']]
    return 'region', sorted(near, key=lambda o: (distance(e, o), o['id']))[:5]


def place_html(e, lang, entries, manifest, hub_slugs, city_by_id):
    is_zh = lang == 'zh'
    url = e['zh_url'] if is_zh else e['en_url']
    alt_path = e['en_path'] if is_zh else e['zh_path']
    dir_url = '/places.html' if is_zh else '/en/places.html'
    name = e['name_zh'] if is_zh else e['name_en']
    alt_name = e['name_en'] if is_zh else e['name_zh']
    desc = e['desc_zh'] if is_zh else e['desc_en']
    travel = e['travel_en']
    hero = f"/assets/places/{e['id']}.webp" if str(e['id']) in manifest else None
    share = share_url(e, lang)
    title = title_zh(e) if is_zh else title_en(e)
    meta = meta_desc_zh(e) if is_zh else meta_desc_en(e)
    badge = TRUST[e['status']][0 if is_zh else 1]
    trust_long = TRUST_LONG[e['status']][0 if is_zh else 1]
    atlas_href = f'/atlas.html?museum={e["id"]}' if is_zh else f'/en/atlas.html?museum={e["id"]}'

    # Lead + about paragraphs
    if is_zh:
        if desc:
            lead, rest = first_sentence(desc, 150)
        else:
            lead = f"{e['name_zh']}位于{e['country_zh']}{e['region_zh']}，是一处{e['type_zh']}。"
            rest = ''
        about = []
        if rest:
            about.append(rest)
        if not desc:
            about.append('原始目录对这里的记载较简略，开放与参观安排尚未独立核对；把这里列入行程前，请先向当地或官方渠道确认。')
        about_h = '参观提示' if not desc else '关于这处地点'
        facts_h = '实用信息'
        rec = rec_for(e['id'])
        rows = [('类型', e['type_zh']), ('国家/地区', f"{e['country_zh']} · {e['region_zh']}")]
        rows.append(('地址', e['address_zh'] or '待核实'))
        rows.append(('交通', ((rec.get('transport') or {}).get('zh')) or '待核实'))
        rows.append(('开放时间', e['hours_zh'] or '待核实'))
        rows.append(('门票', e['ticket_zh'] or '待核实'))
        rows.append(('预约与参观方式', ((rec.get('booking') or {}).get('zh')) or '待核实'))
        if e['lat'] is not None and e['lng'] is not None:
            rows.append(('坐标', f"{e['lat']:.4f}, {e['lng']:.4f}"))
        crumb_tail = [('地点目录', dir_url)]
        eyebrow = f"{e['type_zh']} · {e['country_zh']} · {e['region_zh']}"
        meta_line = f"<span>{e['country_zh']} · {e['region_zh']}</span>"
        alt_line = f'英文名称：{alt_name}' if alt_name.strip() != name.strip() else ''
        rel_h_default = '同一国家的其他地点'
        view_label = '在地图中查看 ↗'
    else:
        lead, rest = first_sentence(desc, 170)
        about = []
        if rest:
            about.append(rest)
        if not about:
            about.append('Practical arrangements can change; confirm current visiting details with the site or official source before travelling.')
        about_h = 'About this place'
        facts_h = 'Visitor facts'
        rec = rec_for(e['id'])
        rows = [('Type', e['type_en']), ('Country', f"{e['country_en']} · {e['region_en']}")]
        city = city_by_id.get(e['id'])
        if city:
            rows.append(('City', city['name']))
        rows.append(('Address', e['address_en'] or 'To be confirmed'))
        rows.append(('Getting there', ((rec.get('transport') or {}).get('en')) or 'To be confirmed'))
        rows.append(('Tickets & visiting', travel or 'To be confirmed'))
        rows.append(('Booking', ((rec.get('booking') or {}).get('en')) or 'To be confirmed'))
        if e['lat'] is not None and e['lng'] is not None:
            rows.append(('Coordinates', f"{e['lat']:.4f}, {e['lng']:.4f}"))
        crumb_tail = [('All places', dir_url)]
        if e['country_slug'] in hub_slugs:
            crumb_tail.append((e['country_en'], f"/en/countries/{e['country_slug']}.html"))
        eyebrow = f"{e['type_en']} · {e['country_en']} · {e['region_en']}"
        meta_line = f"<span>{e['country_en']} · {e['region_en']}</span>"
        alt_line = f'Chinese name: {alt_name}' if alt_name.strip() != name.strip() else ''
        rel_h_default = f"More places in {e['country_en']}" if related_entries(e, entries)[0] == 'same' else f"More places in {e['region_en']}"
        view_label = 'View in the atlas ↗'

    # breadcrumb html
    crumbs_html = ['<a href="/">首页</a>' if is_zh else '<a href="/en/">Prison Planet</a>']
    for label, href in crumb_tail:
        crumbs_html.append(f'<a href="{href}">{esc(label)}</a>')
    crumbs_html.append(f'<span aria-current="page">{esc(name)}</span>')

    # facts
    facts = ''.join(f'<dt>{esc(k)}</dt><dd>{esc(v)}</dd>' for k, v in rows)
    extra_links = []
    if e['website'].startswith('http'):
        extra_links.append(f'<a href="{esc(e["website"])}" target="_blank" rel="noopener noreferrer">{"官方网站 ↗" if is_zh else "Official website ↗"}</a>')
    for src in (e['sources'] or [])[:4]:
        if isinstance(src, dict) and str(src.get('url', '')).startswith('http'):
            host = re.sub(r'^www\.', '', re.sub(r'^https?://', '', src['url']).split('/')[0])
            label = src.get('label') if is_zh and src.get('label') else host
            extra_links.append(f'<a href="{esc(src["url"])}" target="_blank" rel="noopener noreferrer">{esc(label)} ↗</a>')
    extra_links.append(f'<a href="{atlas_href}">{view_label}</a>')
    links_html = ''.join(extra_links)

    photo_html = ''
    if hero:
        w, h = manifest[str(e['id'])]
        if is_zh:
            alt = f"{e['name_zh']}（{e['country_zh']} · {e['type_zh']}）"
        else:
            alt = f"{e['name_en']} — {e['type_en'].lower()} in {e['country_en']}"
        credit_text = e.get('image_credit_zh' if is_zh else 'image_credit_en') or ''
        credit_html = ''
        if credit_text:
            credit_url = e.get('image_credit_url') or ''
            label = (f'图片来源：{esc(credit_text)}' if is_zh else f'Photo: {esc(credit_text)}')
            if credit_url.startswith('http'):
                label = (f'图片来源：<a href="{esc(credit_url)}" target="_blank" rel="noopener noreferrer">{esc(credit_text)} ↗</a>'
                         if is_zh else
                         f'Photo: <a href="{esc(credit_url)}" target="_blank" rel="noopener noreferrer">{esc(credit_text)} ↗</a>')
            credit_html = f'<figcaption class="photo-credit" style="font-size:12px;color:#6b7a72;margin-top:6px">{label}</figcaption>'
        responsive = ''
        small = ROOT / f"assets/responsive/place-{e['id']}-780.webp"
        if small.is_file():
            responsive = (f' srcset="/{small.relative_to(ROOT).as_posix()} 780w, {hero} {w}w" '
                          'sizes="(max-width: 700px) 96vw, 1200px"')
        photo_html = (f'<figure class="stay-photo"><img src="{hero}" alt="{esc(alt)}" width="{w}" height="{h}" '
                      f'loading="eager" decoding="async" fetchpriority="high"{responsive}>{credit_html}</figure>')

    # related
    rel_kind, rel = related_entries(e, entries)
    rel_items = ''
    for o in rel:
        href = o['zh_path'] if is_zh else o['en_path']
        label = o['name_zh'] if is_zh else o['name_en']
        small = o['type_zh'] if is_zh else o['type_en']
        rel_items += f'<li><a href="{href}"><span>{esc(label)}</span><small>{esc(small)}</small></a></li>'
    if rel_kind == 'same':
        rel_h = '同一国家的其他地点' if is_zh else f"More places in {e['country_en']}"
    else:
        rel_h = '同地区的其他地点' if is_zh else f"More places in {e['region_en']}"

    # chips
    chips = []
    if is_zh:
        chips.append(f'<li><a href="/places.html#country-{e["country_slug"]}">{esc(e["country_zh"])}其他地点</a></li>')
        chips.append('<li><a href="/places.html">全部地点</a></li>')
        if e['type'] == 'hotel':
            chips.append('<li><a href="/stays.html">住在监狱</a></li>')
        chips.append(f'<li><a href="{e["en_path"]}" hreflang="en" lang="en">English page</a></li>')
        chips_h = '继续浏览'
    else:
        if e['country_slug'] in hub_slugs:
            chips.append(f'<li><a href="/en/countries/{e["country_slug"]}.html">{esc(e["country_en"])} guide</a></li>')
        else:
            chips.append(f'<li><a href="/en/places.html#country-{e["country_slug"]}">More in {esc(e["country_en"])}</a></li>')
        city = city_by_id.get(e['id'])
        if city:
            chips.append(f'<li><a href="/en/cities/{city["slug"]}.html">{esc(city["name"])} guide</a></li>')
        for g in TYPE_GUIDES[e['type']]:
            chips.append(f'<li><a href="/en/guides/{g}.html">{esc(GUIDE_TITLES[g][0])}</a></li>')
        chips_h = 'Plan your visit'
    chips_html = ''.join(chips)

    visit_html = visit_block(visit_info(e['id'], e['status'], e), lang)
    depth_html = depth_blocks(e['id'], lang)
    stay_html = stay_block(e['id'], lang, e['website']) if rec.get('stay') else ''
    exp_html = links_block('相关体验' if is_zh else 'Related experiences',
                           experience_links(e, lang, shared_sections(e['id'])), 'place-experiences')
    essay_items = essay_links(e['id'], lang)
    essay_html = (links_block('关联原创文章' if is_zh else 'Related stories', essay_items, 'place-essays')
                  if essay_items else '')
    same_html = same_type_block(e, entries, lang, 6)
    graph = schema_graph(e, lang, manifest, hub_slugs)
    graph_json = json.dumps(graph, ensure_ascii=False, indent=1)
    html_lang = 'zh-CN' if is_zh else 'en'
    og_locale = 'zh_CN' if is_zh else 'en_US'
    site_name = '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet'
    og_alt = f"{name} — {e['type_zh'] if is_zh else e['type_en']}"
    about_html = ''.join(f'<p>{esc(p)}</p>' for p in about)
    alt_html = f'<p class="place-alt">{esc(alt_line)}</p>' if alt_line else ''
    status_line = (f'资料日期 {e["verified_at"]}。{trust_long}' if e['verified_at'] and is_zh else
                   (f'Record checked {e["verified_at"]}. {trust_long}' if e['verified_at'] else trust_long))
    skip = '跳到正文' if is_zh else 'Skip to content'
    back_label = '← 全部地点' if is_zh else '← All places'

    return f'''<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="zh-CN" href="{e['zh_url']}">
<link rel="alternate" hreflang="en" href="{e['en_url']}">
<link rel="alternate" hreflang="x-default" href="{e['zh_url']}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{site_name}">
<meta property="og:locale" content="{og_locale}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(meta)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{share}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(meta)}">
<meta name="twitter:image" content="{share}">
<script type="application/ld+json">
{graph_json}
</script>
<link rel="stylesheet" href="/places/place.css">
</head>
<body>
<a class="stay-skip" href="#place-main">{skip}</a>
{header_html(lang, e)}
<main id="place-main" class="stay">
<nav class="place-crumbs" aria-label="{"面包屑" if is_zh else "Breadcrumb"}">{' / '.join(crumbs_html)}</nav>
<p class="stay-eyebrow">{esc(eyebrow)}</p>
<h1>{esc(name)}</h1>
<p class="stay-meta">{meta_line}</p>
{photo_html}
<p class="stay-lead">{esc(lead)}</p>
{alt_html}
{visit_html}
{depth_html}
{stay_html}
<div class="stay-columns">
<section class="stay-about">
<h2>{about_h}</h2>
{about_html}
</section>
<aside class="stay-facts" aria-label="{facts_h}">
<h2>{facts_h}</h2>
<dl>{facts}</dl>
<p class="stay-verify"><span class="stay-badge" data-status="{e['status']}">{badge}</span>{esc(status_line)}</p>
<p class="stay-links">{links_html}</p>
</aside>
</div>
{exp_html}
{essay_html}
<nav class="place-related stay-related" aria-label="{esc(rel_h)}">
<h2>{esc(rel_h)}</h2>
<ul>{rel_items}</ul>
</nav>
{same_html}
<nav class="place-guides" aria-label="{chips_h}">
<h2>{chips_h}</h2>
<ul class="chip-row">{chips_html}</ul>
</nav>
<div class="stay-actions"><a href="{dir_url}">{back_label}</a><a href="{atlas_href}">{view_label}</a></div>
</main>
{footer_html(lang)}
</body>
</html>
'''


def directory_graph(lang, entries, meta, title):
    is_zh = lang == 'zh'
    url = SITE + ('/places.html' if is_zh else '/en/places.html')
    home = SITE + ('/' if is_zh else '/en/')
    base = f'{SITE}/places/' if is_zh else f'{SITE}/en/places/'
    items = []
    for i, e in enumerate(entries, start=1):
        path = (e['zh_path'] if is_zh else e['en_path'])
        items.append({'@type': 'ListItem', 'position': i, 'url': SITE + path,
                      'name': e['name_zh'] if is_zh else e['name_en']})
    return {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'CollectionPage',
                '@id': url + '#webpage',
                'url': url,
                'name': title,
                'description': meta,
                'inLanguage': 'zh-CN' if is_zh else 'en',
                'isPartOf': {'@id': home + '#website'},
                'breadcrumb': {'@id': url + '#breadcrumb'},
                'mainEntity': {'@type': 'ItemList', 'name': title, 'numberOfItems': len(items), 'itemListElement': items},
                'publisher': {'@id': SITE + '/#organization'},
            },
            {
                '@type': 'BreadcrumbList',
                '@id': url + '#breadcrumb',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet', 'item': home},
                    {'@type': 'ListItem', 'position': 2, 'name': '地点目录' if is_zh else 'All places', 'item': url},
                ],
            },
        ],
    }


def directory_html(lang, entries, manifest, hub_slugs):
    is_zh = lang == 'zh'
    groups = country_groups(entries)
    hubs = {g['slug'] for g in country_hubs(entries)}
    n_countries = len(groups)
    n_with_img = len([1 for e in entries if str(e['id']) in manifest])
    if is_zh:
        title = f'世界监狱博物馆与旧址目录：{len(entries)} 处地点（按国家）｜玩转监狱'
        meta = f'按地区和国家整理的 {len(entries)} 处监狱博物馆、监狱旧址与监狱改造住宿，覆盖 {n_countries} 个国家和地区；每条包含简介、参观信息、坐标与地图入口。'
        h1 = '世界监狱博物馆与旧址目录'
        lead = (f'这里按地区和国家列出全部 {len(entries)} 处收录地点：监狱博物馆、可参观的旧址、纪念地以及由旧监狱改造的住宿。'
                '每条记录都来自同一份地点档案，点开即可看到简介、地址、开放信息与地图入口。')
        meta_line = f'共 {len(entries)} 处地点 · {n_countries} 个国家和地区 · {n_with_img} 处配有照片'
    else:
        title = f'All Prison Museums & Former Prisons: {len(entries)} Places to Visit | Prison Planet'
        meta = (f'Browse {len(entries)} prison museums, former prisons, memorial sites and prison stays in {n_countries} countries and regions, '
                'grouped by region and country with visitor details, maps and photo guides.')
        h1 = 'All Prison Museums & Former Prisons'
        lead = (f'Every place in the Prison Planet atlas, grouped by region and country: {len(entries)} prison museums, '
                'visitable former prisons, memorial sites and stays converted from old cell blocks. Each entry links to its own '
                'guide with visiting details, coordinates and a map link.')
        meta_line = f'{len(entries)} places · {n_countries} countries and regions · {n_with_img} with photos'

    # group by region
    by_region = {}
    for g in groups:
        by_region.setdefault(g['region_en'], []).append(g)
    region_ids = {r: 'region-' + re.sub(r'[^a-z]+', '-', r.lower()).strip('-') for r in by_region}
    ordered_regions = [r for r in REGION_ORDER if r in by_region]

    toc = []
    for r in ordered_regions:
        count = sum(g['count'] for g in by_region[r])
        label = r if not is_zh else REGION_ZH[r]
        toc.append(f'<li><a href="#{region_ids[r]}">{esc(label)} {count}</a></li>')

    sections = ''
    for r in ordered_regions:
        sections += f'<h2 id="{region_ids[r]}">{esc(r if not is_zh else REGION_ZH[r])}<a class="region-return" href="#region-index">↑ {"地区索引" if is_zh else "Regions"}</a></h2>'
        for g in by_region[r]:
            cname = g['zh'] if is_zh else g['en']
            unit = '处' if is_zh else ('place' if g['count'] == 1 else 'places')
            extra = ''
            if not is_zh and g['slug'] in hubs:
                extra = f' · <a href="/en/countries/{g["slug"]}.html">country guide ↗</a>'
            sections += f'<h3 id="country-{g["slug"]}">{esc(cname)}</h3><p class="meta-line">{g["count"]} {unit}{extra}</p><ul class="dir-list">'
            for e in g['entries']:
                href = e['zh_path'] if is_zh else e['en_path']
                name = e['name_zh'] if is_zh else e['name_en']
                kind = e['type_zh'] if is_zh else e['type_en']
                if is_zh:
                    place_meta = f'{kind}' + (f' · {e["address_zh"]}' if e['address_zh'] else '')
                else:
                    place_meta = f'{kind}' + (f' · {e["address_en"]}' if e['address_en'] else '')
                desc_src = e['desc_zh'] if is_zh else e['desc_en']
                desc_p = f'<p class="dir-desc">{esc(clip(desc_src, 110))}</p>' if desc_src else ''
                sections += (f'<li><a class="dir-name" href="{href}">{esc(name)}</a>'
                             f'<span class="dir-meta">{esc(clip(place_meta, 96))}</span>{desc_p}</li>')
            sections += '</ul>'

    chips = ''
    if is_zh:
        chips = (f'<li><a href="/atlas.html">打开互动地图</a></li><li><a href="/stays.html">住在监狱：{len(STAY_SLUGS)} 处住宿</a></li>'
                 '<li><a href="/routes.html">推荐线路</a></li><li><a href="/stories.html">旅途与建筑</a></li>')
        chips_h = '换个方式逛'
    else:
        chips = ''.join(f'<li><a href="/en/guides/{g}.html">{esc(GUIDE_TITLES[g][0])}</a></li>' for g in GUIDE_ORDER)
        chips = chips + '<li><a href="/en/stays.html">Prison stays</a></li><li><a href="/en/routes.html">Itineraries</a></li><li><a href="/en/atlas.html">Open the map</a></li>'
        chips_h = 'Theme guides'
    graph = directory_graph(lang, entries, meta, title)
    url = SITE + ('/places.html' if is_zh else '/en/places.html')
    html_lang = 'zh-CN' if is_zh else 'en'
    og_locale = 'zh_CN' if is_zh else 'en_US'
    site_name = '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet'
    share = SITE + ('/assets/share/places.jpg' if is_zh else '/assets/share/places-en.jpg')
    og_alt = '世界监狱博物馆与旧址目录' if is_zh else 'All prison museums and former prisons'
    hreflang = (f'<link rel="alternate" hreflang="zh-CN" href="{SITE}/places.html">\n'
                f'<link rel="alternate" hreflang="en" href="{SITE}/en/places.html">\n'
                f'<link rel="alternate" hreflang="x-default" href="{SITE}/places.html">')
    return f'''<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{url}">
{hreflang}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{site_name}">
<meta property="og:locale" content="{og_locale}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(meta)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{share}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(meta)}">
<meta name="twitter:image" content="{share}">
<script type="application/ld+json">
{json.dumps(graph, ensure_ascii=False, indent=1)}
</script>
<link rel="stylesheet" href="/places/place.css">
</head>
<body>
<a class="stay-skip" href="#hub-main">{'跳到正文' if is_zh else 'Skip to content'}</a>
{header_html(lang, None, 'places')}
<main id="hub-main" class="hub">
<nav class="place-crumbs" aria-label="{"面包屑" if is_zh else "Breadcrumb"}"><a href="{"/" if is_zh else "/en/"}">{"首页" if is_zh else "Prison Planet"}</a> / <span aria-current="page">{"地点目录" if is_zh else "All places"}</span></nav>
<h1>{esc(h1)}</h1>
<p class="hub-lead">{esc(lead)}</p>
<p class="meta-line">{esc(meta_line)}</p>
<ul class="toc" id="region-index" aria-label="{"按地区跳转" if is_zh else "Jump to region"}">{''.join(toc)}</ul>
<nav aria-label="{chips_h}"><ul class="chip-row">{chips}</ul></nav>
{sections}
<div class="stay-actions"><a href="{"/atlas.html" if is_zh else "/en/atlas.html"}">{"← 打开世界监狱博物馆地图" if is_zh else "← Open the world map"}</a><a href="{"/stays.html" if is_zh else "/en/stays.html"}">{"住在监狱" if is_zh else "Staying in prison"}</a></div>
</main>
{footer_html(lang)}
</body>
</html>
'''


def main():
    data = read_atlas()
    entries, by_id = build_registry(data)
    manifest = json.loads(IMAGE_MANIFEST.read_text(encoding='utf-8')) if IMAGE_MANIFEST.exists() else {}
    hub_slugs = {g['slug'] for g in country_hubs(entries)}
    city_by_id = {}
    for c in city_hubs(entries, by_id):
        for item in c['entries']:
            city_by_id[item['id']] = c
    n = 0
    for e in entries:
        if e['stay']:
            continue
        for lang, base in (('zh', ROOT / 'places'), ('en', ROOT / 'en' / 'places')):
            out = base / f"{e['slug']}.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(place_html(e, lang, entries, manifest, hub_slugs, city_by_id), encoding='utf-8', newline='\n')
            n += 1
    (ROOT / 'places.html').write_text(directory_html('zh', entries, manifest, hub_slugs), encoding='utf-8', newline='\n')
    (ROOT / 'en' / 'places.html').write_text(directory_html('en', entries, manifest, hub_slugs), encoding='utf-8', newline='\n')
    # Drop pages of entries that were hidden, deleted or merged into a stay (slugs are pinned, so only removals happen).
    keep_names = {f"{e['slug']}.html" for e in entries if not e['stay']}
    # Permanent redirect pages for retired duplicate IDs: never prune old URLs.
    keep_names |= {'old-st-johns-county-jail.html'}
    pruned = 0
    for base in (ROOT / 'places', ROOT / 'en' / 'places'):
        if base.is_dir():
            for p in base.glob('*.html'):
                if p.name not in keep_names:
                    p.unlink()
                    pruned += 1
    # id -> zh path map for the atlas popup
    mapping = {str(e['id']): e['zh_path'] for e in entries}
    info = {str(e['id']): {
        'zh': e['name_zh'], 'en': e['name_en'], 'country_zh': e['country_zh'], 'country_en': e['country_en'],
        'type_zh': e['type_zh'], 'type_en': e['type_en'], 'status': e['status'],
    } for e in entries}
    js = ('/* 地点静态页面映射（id → 中文站路径；英文站加 /en 前缀）与中英文名称。由 tools/build_places.py 生成，请勿手改。 */\n'
          'window.PLACE_PAGES = ' + json.dumps(mapping, ensure_ascii=False, indent=0) + ';\n'
          'window.PLACE_INFO = ' + json.dumps(info, ensure_ascii=False, indent=0) + ';\n')
    (ROOT / 'data' / 'place-pages.js').write_text(js, encoding='utf-8', newline='\n')
    print(f'place pages={n}; directories=2; place map={len(mapping)}; country hubs={len(hub_slugs)}; city hubs={len({c["slug"] for c in city_by_id.values()})}; pruned={pruned}')


if __name__ == '__main__':
    main()
