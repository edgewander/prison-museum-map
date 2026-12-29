"""Build standalone stay pages (zh + en) and link the listing cards to them.

Sources of truth:
- stays.html / en/stays.html: the 25 reviewed accommodation cards (photo, lead, source, date).
- atlas.html runtime data: name, address, coordinates, price snapshot, description, English copy.

Outputs:
- stays/<slug>.html and en/stays/<slug>.html (Hotel/Hostel JSON-LD, WebPage, BreadcrumbList)
- assets/share/stay-<slug>.jpg (1200x630 typographic share cards)
- detail links injected into the listing cards (idempotent).

Run from the repository root:  python tools/build_stay_pages.py
"""
import html
import json
import re
import urllib.parse
from pathlib import Path

from atlas_runtime import ROOT, read_atlas
from v17_place import (
    depth_blocks, essay_links, experience_links, links_block, rec_for,
    same_stay_block, shared_sections, stay_block, visit_block, visit_info,
)

SITE = 'https://map.prison-art.cn'

SLUGS = {
    219: 'the-liberty-hotel',
    226: 'jailhouse-inn',
    204: 'saintlo-ottawa-jail-hostel',
    173: 'malmaison-oxford',
    175: 'courthouse-hotel-london',
    174: 'clink-78',
    183: 'bodmin-jail-hotel',
    106: 'wilmina',
    112: 'alcatraz-hotel',
    143: 'barabas-hotel-luzern',
    140: 'langholmen-hotell-vandrarhem',
    78: 'sleepin-faengslet',
    148: 'home-hotel-katajanokka',
    185: 'the-fallon-hotel',
    192: 'het-arresthuis',
    187: 'huis-van-bewaring',
    184: 'alibi-hostel',
    74: 'four-seasons-sultanahmet',
    120: 'hostel-celica',
    118: 'karosta-prison-hotel',
    280: 'pentridge-the-interlude-adina',
    273: 'fremantle-prison-yha',
    282: 'old-mount-gambier-gaol',
    267: 'jailhouse-accommodation',
    28: 'hoshinoya-nara-prison',
}

CLOSED_IDS = {62, 268, 174, 295, 178, 203, 404, 414}

TRUST = {
    'verified': ('已核', 'Verified'),
    'unconfirmed': ('待核', 'To confirm'),
    'closed': ('暂停开放', 'Closed'),
}
TRUST_LONG = {
    'verified': (
        '已核：参观信息经官方或实地来源核对并标注日期。',
        'Verified: visitor information checked against an official or field source, with a date.',
    ),
    'unconfirmed': (
        '待核：原目录资料尚未独立复核，出行前请再次确认。',
        'To confirm: the catalogue record has not been independently rechecked. Reconfirm before travel.',
    ),
    'closed': (
        '暂停开放：已知关闭、施工或建筑不存。',
        'Closed: known to be closed, under construction, or no longer standing.',
    ),
}

CURRENCY_EN = [
    ('美元', '$'), ('欧元', '€'), ('英镑', '£'), ('澳元', 'A$'), ('加元', 'C$'),
    ('丹麦克朗', 'DKK '), ('瑞典克朗', 'SEK '), ('纽币', 'NZ$'), ('瑞士法郎', 'CHF '),
    ('日元', '¥'), ('人民币', 'RMB '),
]


def strip_tags(value):
    return re.sub(r'<[^>]+>', '', value)


def clean(value):
    return re.sub(r'\s+', ' ', html.unescape(strip_tags(value))).strip()


def price_en(ticket):
    m = re.search(r'([\d,]+)\s*([^\d/]+?)(?:起)?/晚', ticket.strip())
    if not m:
        return ticket.strip()
    num, cur = m.group(1), m.group(2).strip()
    for needle, symbol in CURRENCY_EN:
        if needle in cur:
            return f'From {symbol}{num} per night'
    return f'From {num} {cur} per night'


def parse_cards(path):
    src = path.read_text(encoding='utf-8')
    cards = []
    for idx, m in enumerate(re.finditer(r'<article\b([^>]*)>(.*?)</article>', src, re.S)):
        attrs, body = m.group(1), m.group(2)
        mid_match = re.search(r'museum=(\d+)', body)
        assert mid_match, (path, idx)
        mid = int(mid_match.group(1))
        meta = clean(re.search(r'<p class="meta">(.*?)</p>', body, re.S).group(1))
        parts = [p.strip() for p in meta.split('·')]
        assert len(parts) >= 3, (path, mid, meta)
        city, country_label, cat_label = parts[0], parts[1], '·'.join(parts[2:]).strip()
        name = clean(re.search(r'<h2[^>]*>(.*?)</h2>', body, re.S).group(1))
        lead_match = re.search(r'</h2>\s*<p>(.*?)</p>', body, re.S)
        lead = clean(lead_match.group(1)) if lead_match else ''
        img = re.search(r'<img[^>]+src="([^"]+)"', body)
        assert img, (path, mid, 'img')
        responsive = re.search(r'<img[^>]+srcset="(/assets/responsive/stay-[a-f0-9]+\.webp)"', body)
        hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', body)]
        source = next((h for h in hrefs if h.startswith('http') and 'creativecommons.org' not in h), '')
        date_match = re.search(r'(?:资料日期|Research date):\s*([0-9-]+)', body)
        date = date_match.group(1) if date_match else ''
        cards.append({
            'id': mid,
            'country_code': re.search(r'data-country="([^"]+)"', attrs).group(1),
            'category': int(re.search(r'data-category="([^"]+)"', attrs).group(1)),
            'city': city,
            'country_label': country_label,
            'cat_label': cat_label,
            'card_name': name,
            'lead': lead,
            'img_src': img.group(1),
            'mobile_image': responsive.group(1) if responsive else '',
            'source': source,
            'date': date,
        })
    return cards


def update_listing(path, lang):
    src = path.read_text(encoding='utf-8')

    def repl(m):
        full = m.group(0)
        mid_match = re.search(r'museum=(\d+)', full)
        if not mid_match:
            return full
        mid = int(mid_match.group(1))
        slug = SLUGS[mid]
        detail = f'/stays/{slug}.html' if lang == 'zh' else f'/en/stays/{slug}.html'
        cut = full.find('>')
        open_tag = full[:cut]
        if 'data-stay-slug' not in open_tag:
            open_tag += f' data-stay-slug="{slug}"'
            full = open_tag + full[cut:]
        if 'stay-photo-link' not in full:
            im = re.search(r'<img\b[^>]*>', full)
            if im:
                full = full[:im.start()] + f'<a class="stay-photo-link" href="{detail}">' + im.group(0) + '</a>' + full[im.end():]
        if not re.search(r'<h2[^>]*>\s*<a\b', full):
            hm = re.search(r'(<h2[^>]*>)(.*?)(</h2>)', full, re.S)
            if hm:
                full = full[:hm.start()] + hm.group(1) + f'<a href="{detail}">' + hm.group(2) + '</a>' + hm.group(3) + full[hm.end():]
        if 'stay-detail-link' not in full:
            am = re.search(r'<a\b[^>]*href="[^"]*museum=' + str(mid) + r'[^"]*"[^>]*>[^<]*</a>', full)
            if am:
                label = '详情' if lang == 'zh' else 'Details'
                full = full[:am.end()] + f' · <a class="stay-detail-link" href="{detail}">{label}</a>' + full[am.end():]
        return full

    new = re.sub(r'<article\b[^>]*>.*?</article>', repl, src, flags=re.S)
    if new != src:
        path.write_text(new, encoding='utf-8')
    return len(re.findall(r'<article\b', new))


def trust_status(museum, en):
    if museum['id'] in CLOSED_IDS:
        return 'closed'
    if museum.get('verifiedAt') or (en or {}).get('visitChecked'):
        return 'verified'
    return 'unconfirmed'


def load_entries():
    zh_cards = parse_cards(ROOT / 'stays.html')
    en_cards = parse_cards(ROOT / 'en' / 'stays.html')
    assert len(zh_cards) == len(en_cards) == 25, (len(zh_cards), len(en_cards))
    assert [c['id'] for c in zh_cards] == [c['id'] for c in en_cards]
    assert set(SLUGS) == {c['id'] for c in zh_cards}
    data = read_atlas()
    museums = {m['id']: m for m in data['museums']}
    atlas_en = data['en']
    entries = []
    for order, (zc, ec) in enumerate(zip(zh_cards, en_cards), start=1):
        mid = zc['id']
        m = museums[mid]
        er = atlas_en[str(mid)]
        name_zh = m['name'].strip()
        if '（' not in name_zh and zc['card_name'] not in name_zh:
            name_zh = f'{name_zh}（{zc["card_name"]}）'
        name_en = ec['card_name']
        status = trust_status(m, er)
        rec = rec_for(mid)
        if rec.get('status') in ('open', 'reservation', 'specific-days'):
            status = 'verified'
        elif rec.get('status') in ('closed', 'demolished'):
            status = 'closed'
        entries.append({
            'order': order,
            'id': mid,
            'slug': SLUGS[mid],
            'country_code': zc['country_code'],
            'category': zc['category'],
            'city_zh': zc['city'], 'country_zh': zc['country_label'], 'cat_zh': zc['cat_label'],
            'city_en': ec['city'], 'country_en': ec['country_label'], 'cat_en': ec['cat_label'],
            'name_zh': name_zh,
            'name_en': name_en,
            'card_name_zh': zc['card_name'],
            'card_name_en': ec['card_name'],
            'lead_zh': zc['lead'], 'lead_en': ec['lead'],
            'desc_zh': (m.get('desc') or '').strip() or zc['lead'],
            'desc_en': (er.get('desc') or '').strip() or ec['lead'],
            'address_zh': m.get('address', '').strip(),
            'address_en': er.get('location', '').strip() or m.get('address', '').strip(),
            'price_zh': m.get('ticket', '').strip(),
            'price_en': price_en(m.get('ticket', '')),
            'lat': m['lat'], 'lng': m['lng'],
            'status': status,
            'img_src': zc['img_src'],
            'mobile_image': zc['mobile_image'],
            'img_url': SITE + '/' + zc['img_src'].lstrip('/'),
            'share': f'assets/share/stay-{SLUGS[mid]}.jpg',
            'source': zc['source'] or ec['source'],
            'date': rec.get('checked') or zc['date'] or ec['date'],
            'zh_url': f'{SITE}/stays/{SLUGS[mid]}.html',
            'en_url': f'{SITE}/en/stays/{SLUGS[mid]}.html',
        })
    return entries


def esc(value):
    return html.escape(value or '', quote=True)


META_LIMIT = 158


def meta_from(lead, extras, limit=META_LIMIT):
    """Build a search-snippet description: the lead sentence first, then only the extras that fit."""
    out = re.sub(r'\s+', ' ', lead or '').strip()
    for extra in extras:
        extra = re.sub(r'\s+', ' ', extra or '').strip()
        if not extra:
            continue
        cjk_end = out and (ord(out[-1]) > 0x2E7F or out[-1] in '。！？…')
        cand = out + ('' if (not out or cjk_end) else ' ') + extra
        if len(cand) <= limit:
            out = cand
    if len(out) > limit:
        cut = out[:limit - 1]
        if re.match(r'[A-Za-z0-9]', cut[-1]) and ' ' in cut:
            cut = cut.rsplit(' ', 1)[0]
        out = cut.rstrip(' ,;:.-–，。、') + '…'
    return out


def related_entries(entry, entries):
    others = [e for e in entries if e['id'] != entry['id']]

    def score(other):
        return (
            0 if other['country_code'] == entry['country_code'] else 1,
            0 if other['category'] == entry['category'] else 1,
            abs(other['order'] - entry['order']),
        )
    return sorted(others, key=score)[:3]


def json_ld_script(graph):
    return '<script type="application/ld+json">\n' + json.dumps(graph, ensure_ascii=False, indent=1) + '\n</script>'


def detail_graph(entry, lang):
    is_zh = lang == 'zh'
    url = entry['zh_url'] if is_zh else entry['en_url']
    alt_url = entry['en_url'] if is_zh else entry['zh_url']
    list_url = f'{SITE}/stays.html' if is_zh else f'{SITE}/en/stays.html'
    name = entry['name_zh'] if is_zh else entry['name_en']
    alt_name = entry['name_en'] if is_zh else entry['name_zh']
    lead = entry['lead_zh'] if is_zh else entry['lead_en']
    desc = entry['desc_zh'] if is_zh else entry['desc_en']
    address = entry['address_zh'] if is_zh else entry['address_en']
    city = entry['city_zh'] if is_zh else entry['city_en']
    price = entry['price_zh'] if is_zh else entry['price_en']
    if is_zh:
        page_name = f'{name}｜住在监狱'
        meta_desc = meta_from(lead, [f'地址：{address}。', f'价格参考：{price}。', TRUST_LONG[entry["status"]][0]])
        in_lang = 'zh-CN'
        crumb_home = '玩转监狱 · Prison Planet'
        crumb_section = '住在监狱'
    else:
        page_name = f'{name}｜Staying in Prison'
        meta_desc = meta_from(lead, [f'Price guide: {price}.', f'Address: {address}.', TRUST_LONG[entry["status"]][1]])
        in_lang = 'en'
        crumb_home = 'Prison Planet'
        crumb_section = 'Staying in prison'
    lodging = {
        '@type': 'Hotel',
        '@id': url + '#lodging',
        'name': name,
        'alternateName': alt_name,
        'description': desc,
        'url': url,
        'image': [entry['img_url'], f'{SITE}/{entry["share"]}'],
        'address': {
            '@type': 'PostalAddress',
            'streetAddress': address,
            'addressLocality': city,
            'addressCountry': entry['country_code'],
        },
        'geo': {'@type': 'GeoCoordinates', 'latitude': entry['lat'], 'longitude': entry['lng']},
        'priceRange': price,
        'sameAs': entry['source'],
        'isPartOf': {'@id': list_url + '#webpage'},
    }
    if entry['category'] == 2:
        lodging['additionalType'] = 'https://schema.org/Hostel'
    return {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebPage',
                '@id': url + '#webpage',
                'url': url,
                'name': page_name,
                'description': meta_desc,
                'inLanguage': in_lang,
                'isPartOf': {'@id': (f'{SITE}/#website' if is_zh else f'{SITE}/en/#website')},
                'breadcrumb': {'@id': url + '#breadcrumb'},
                'primaryImageOfPage': f'{SITE}/{entry["share"]}',
                'mainEntity': {'@id': url + '#lodging'},
                'publisher': {'@id': f'{SITE}/#organization'},
            },
            {
                '@type': 'BreadcrumbList',
                '@id': url + '#breadcrumb',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': crumb_home, 'item': f'{SITE}/' if is_zh else f'{SITE}/en/'},
                    {'@type': 'ListItem', 'position': 2, 'name': crumb_section, 'item': list_url},
                    {'@type': 'ListItem', 'position': 3, 'name': name, 'item': url},
                ],
            },
            lodging,
        ],
    }


def page_html(entry, lang, entries):
    is_zh = lang == 'zh'
    url = entry['zh_url'] if is_zh else entry['en_url']
    alt_url = entry['en_url'] if is_zh else entry['zh_url']
    name = entry['name_zh'] if is_zh else entry['name_en']
    lead = entry['lead_zh'] if is_zh else entry['lead_en']
    desc = entry['desc_zh'] if is_zh else entry['desc_en']
    address = entry['address_zh'] if is_zh else entry['address_en']
    city = entry['city_zh'] if is_zh else entry['city_en']
    country = entry['country_zh'] if is_zh else entry['country_en']
    cat = entry['cat_zh'] if is_zh else entry['cat_en']
    price = entry['price_zh'] if is_zh else entry['price_en']
    badge = TRUST[entry['status']][0 if is_zh else 1]
    trust_long = TRUST_LONG[entry['status']][0 if is_zh else 1]
    home_href = '/' if is_zh else '/en/'
    list_href = '/stays.html' if is_zh else '/en/stays.html'
    atlas_href = (f'/atlas.html?museum={entry["id"]}' if is_zh else f'/en/atlas.html?museum={entry["id"]}')
    lang_href = alt_url.replace(SITE, '')
    if is_zh:
        title = f'{name}｜住在监狱 · 玩转监狱'
        meta_desc = meta_from(lead, [f'地址：{address}。', f'价格参考：{price}。', trust_long])
        page_name = f'{name}｜住在监狱'
        eyebrow = f'住在监狱 · {cat} · {country}'
        meta = f'<span>{city} · {country}</span><span class="stay-badge" data-status="{entry["status"]}">{badge}</span><span>资料日期 {entry["date"]}</span>'
        about_h = '关于这座建筑'
        facts_h = '实用信息'
        dt = ['类型', '城市', '地址', '价格参考']
        dd = [cat, f'{city} · {country}', address, price]
        source_label = '经营方或旅行资料 ↗'
        atlas_label = '在地图中查看 ↗'
        note = f'资料为阶段性整理（{entry["date"]}），价格、房型与开放安排以经营方实时信息为准。'
        related_h = '更多住在监狱'
        back_label = '← 住在监狱'
        footer = '狱望发起的监狱主题旅行项目。条目为编辑整理，参观与入住前请向经营方确认。'
        lang_label = 'English'
        html_lang, og_locale = 'zh-CN', 'zh_CN'
        og_image_alt = f'{name} — 监狱改造住宿'
        brand_html = '<strong>玩转监狱</strong><small>PRISON PLANET</small>'
        nav_aria = '站点导航'
        related_label = '住宿'
    else:
        title = f'{name}｜Staying in Prison · Prison Planet'
        meta_desc = meta_from(lead, [f'Price guide: {price}.', f'Address: {address}.', trust_long])
        page_name = f'{name}｜Staying in Prison'
        eyebrow = f'Staying in prison · {cat} · {country}'
        meta = f'<span>{city} · {country}</span><span class="stay-badge" data-status="{entry["status"]}">{badge}</span><span>Research date {entry["date"]}</span>'
        about_h = 'About the building'
        facts_h = 'Visitor facts'
        dt = ['Type', 'City', 'Address', 'Price guide']
        dd = [cat, f'{city} · {country}', address, price]
        source_label = 'Operator / visitor source ↗'
        atlas_label = 'View in atlas ↗'
        note = f'Information is a research snapshot ({entry["date"]}). Confirm current rates, room types and access with the operator before booking.'
        related_h = 'More stays'
        back_label = '← Staying in prison'
        footer = 'An independent prison-themed travel project by PRISON ART. Entries are editorially compiled; confirm visits and stays with the operator.'
        lang_label = '中文'
        html_lang, og_locale = 'en', 'en_US'
        og_image_alt = f'{name} — stay in a former prison'
        brand_html = '<strong>Prison Planet</strong><small>PLACES · STORIES · EXPERIENCES</small>'
        nav_aria = 'Site navigation'
        related_label = 'Stays'
    rec = rec_for(entry['id'])
    tr = (rec.get('transport') or {}).get(lang) or ''
    if tr:
        dt.insert(3, '交通' if is_zh else 'Getting there')
        dd.insert(3, tr)
    facts = ''.join(f'<dt>{esc(k)}</dt><dd>{esc(v)}</dd>' for k, v in zip(dt, dd))
    info = visit_info(entry['id'], entry['status'], {'visit_checked': entry['date'], 'visit_source': entry['source']})
    visit_html = visit_block(info, lang)
    depth_html = depth_blocks(entry['id'], lang)
    stay_html = stay_block(entry['id'], lang, entry['source']) if rec.get('stay') else ''
    exp_html = links_block('相关体验' if is_zh else 'Related experiences',
                           experience_links({'type': 'hotel'}, lang, shared_sections(entry['id'])), 'place-experiences')
    essay_items = essay_links(entry['id'], lang)
    essay_html = (links_block('关联原创文章' if is_zh else 'Related stories', essay_items, 'place-essays')
                  if essay_items else '')
    same_html = same_stay_block(entry, entries, lang, 6)
    graph = detail_graph(entry, lang)
    img_alt = f'{name} · {city}'
    attrs = ''
    mobile = entry.get('mobile_image')
    if mobile:
        from urllib.parse import unquote
        from PIL import Image
        with Image.open(ROOT / unquote(entry['img_src'].lstrip('/'))) as original:
            attrs = f' width="{original.width}" height="{original.height}"'
    photo = f"""<img src="/{entry['img_src']}"{attrs} alt="{esc(img_alt)}" loading="eager" decoding="async">"""
    if mobile:
        photo = f'<picture><source media="(max-width: 700px)" srcset="{mobile}">{photo}</picture>'
    return f'''<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(meta_desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="zh-CN" href="{entry['zh_url']}">
<link rel="alternate" hreflang="en" href="{entry['en_url']}">
<link rel="alternate" hreflang="x-default" href="{entry['zh_url']}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{'玩转监狱 · Prison Planet' if is_zh else 'Prison Planet'}">
<meta property="og:locale" content="{og_locale}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(meta_desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/{entry['share']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_image_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(meta_desc)}">
<meta name="twitter:image" content="{SITE}/{entry['share']}">
{json_ld_script(graph)}
<link rel="stylesheet" href="/stays/stay.css">
</head>
<body>
<a class="stay-skip" href="#stay-main">{'跳到正文' if is_zh else 'Skip to content'}</a>
<header class="stay-header"><div class="stay-header-inner">
<a class="stay-brand" href="{home_href}"><img src="/prison-planet-logo.webp" alt="{'玩转监狱 · Prison Planet' if is_zh else 'Prison Planet'}" width="1536" height="1024"><span>{brand_html}</span></a>
<nav aria-label="{nav_aria}">
<a href="{list_href}">{'住在监狱' if is_zh else 'Staying in prison'}</a>
<a href="{lang_href}" lang="{'en' if is_zh else 'zh-CN'}" hreflang="{'en' if is_zh else 'zh-CN'}">{lang_label}</a>
<a href="{atlas_href}">{'地图' if is_zh else 'Atlas'} ↗</a>
</nav>
</div></header>
<main id="stay-main" class="stay">
<p class="stay-eyebrow">{esc(eyebrow)}</p>
<h1>{esc(name)}</h1>
<p class="stay-meta">{meta}</p>
<figure class="stay-photo">{photo}</figure>
<p class="stay-lead">{esc(lead)}</p>
{visit_html}
{depth_html}
{stay_html}
<div class="stay-columns">
<section class="stay-about">
<h2>{about_h}</h2>
<p>{esc(desc)}</p>
</section>
<aside class="stay-facts" aria-label="{facts_h}">
<h2>{facts_h}</h2>
<dl>{facts}</dl>
<p class="stay-verify"><span class="stay-badge" data-status="{entry['status']}">{badge}</span>{esc(trust_long)}</p>
<p class="stay-links"><a href="{esc(entry['source'])}" target="_blank" rel="noopener noreferrer">{source_label}</a><a href="{atlas_href}">{atlas_label}</a></p>
</aside>
</div>
<p class="stay-note">{esc(note)}</p>
{essay_html}
{exp_html}
{same_html}
<div class="stay-actions"><a href="{list_href}">{back_label}</a><a href="{atlas_href}">{atlas_label}</a></div>
</main>
<footer class="stay-footer"><p>{esc(footer)}</p></footer>
</body>
</html>
'''


def share_card(entry, out_dir):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:  # pragma: no cover
        print('PIL unavailable, skipping share cards:', exc)
        return False
    PAPER, INK, ACCENT, MUTED = (246, 243, 235), (36, 59, 50), (194, 84, 42), (93, 111, 102)
    W, H = 1200, 630
    fonts = [
        r'C:/Windows/Fonts/msyhbd.ttc', r'C:/Windows/Fonts/msyh.ttc',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ]
    serif = r'C:/Windows/Fonts/georgiab.ttf'

    def font(path, size):
        for cand in (path, fonts[0], fonts[1], fonts[2]):
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                continue
        return ImageFont.load_default()

    def width(draw, text, f):
        box = draw.textbbox((0, 0), text, font=f)
        return box[2] - box[0]

    def wrap(draw, text, f, max_width):
        tokens = re.findall(r'[A-Za-z0-9][A-Za-z0-9.\'’\-]*|\s+|.', text)
        lines, line = [], ''
        for tok in tokens:
            if tok.isspace():
                if line:
                    line += ' '
                continue
            if width(draw, line + tok, f) <= max_width:
                line += tok
            else:
                if line.strip():
                    lines.append(line.rstrip())
                line = tok
        if line.strip():
            lines.append(line.rstrip())
        return lines

    img = Image.new('RGB', (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    draw.rectangle([48, 48, W - 48, H - 48], outline=(214, 207, 192), width=2)
    draw.rectangle([96, 112, 152, 118], fill=ACCENT)
    draw.text((96, 138), '住在监狱 · STAYS · PRISON PLANET', font=font(fonts[0], 24), fill=ACCENT)
    title = re.sub(r'\s+', ' ', entry['name_en']).strip()
    max_width = W - 192
    chosen = None
    for size in (68, 60, 54, 48, 42, 36):
        f = font(serif, size)
        lines = wrap(draw, title, f, max_width)
        if len(lines) <= 4 and all(width(draw, ln, f) <= max_width for ln in lines):
            chosen = (f, lines, size)
            break
    if chosen is None:
        chosen = (font(serif, 34), wrap(draw, title, font(serif, 34), max_width)[:4], 34)
    f, lines, size = chosen
    y = 196
    for ln in lines:
        draw.text((96, y), ln, font=f, fill=INK)
        y += round(size * 1.36)
    place = f'{entry["city_en"]} · {entry["country_en"]}'
    draw.text((96, H - 156), place, font=font(fonts[0], 26), fill=MUTED)
    try:
        logo = Image.open(ROOT / 'prison-planet-logo.webp').convert('RGBA')
        lh = 72
        lw = round(logo.width * lh / logo.height)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        img.paste(logo, (W - 96 - lw, H - 96 - lh), logo)
    except Exception:
        pass
    addr = 'map.prison-art.cn'
    af = font(serif, 22)
    draw.text((W - 96 - width(draw, addr, af), H - 156), addr, font=af, fill=MUTED)
    out_dir.mkdir(parents=True, exist_ok=True)
    img.save(out_dir / f'stay-{entry["slug"]}.jpg', 'JPEG', quality=88, optimize=True, progressive=True)
    return True


def main():
    n_zh = update_listing(ROOT / 'stays.html', 'zh')
    n_en = update_listing(ROOT / 'en' / 'stays.html', 'en')
    entries = load_entries()
    for entry in entries:
        for lang, base in (('zh', ROOT / 'stays'), ('en', ROOT / 'en' / 'stays')):
            out = base / f'{entry["slug"]}.html'
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page_html(entry, lang, entries), encoding='utf-8', newline='\n')
    from share_card import keep_existing
    made = sum(1 for e in entries
              if not keep_existing(ROOT / 'assets' / 'share' / f'stay-{e["slug"]}.jpg', f'stay:{e["id"]}')
              and share_card(e, ROOT / 'assets' / 'share'))
    print(f'cards zh={n_zh} en={n_en}; detail pages={len(entries) * 2}; share cards={made}')


if __name__ == '__main__':
    main()
