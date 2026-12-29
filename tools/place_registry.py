"""Shared registry for static place pages, topic hubs, the atlas deep-link map and sitemap.

Single source of truth: atlas.html runtime data (read via atlas_runtime.read_atlas()).
The 25 reviewed stays keep their /stays/<slug>.html pages as their canonical place page;
every other catalogue entry gets /places/<slug>.html (zh) and /en/places/<slug>.html (en).

Run from the repository root.
"""
import re
import unicodedata
import urllib.parse

from build_stay_pages import SITE, SLUGS as STAY_SLUGS, TRUST, TRUST_LONG, price_en

# zh country name (as used in atlas data) -> (English name, slug, English region)
COUNTRIES = {
    '美国': ('United States', 'united-states', 'North America'),
    '英国': ('United Kingdom', 'united-kingdom', 'Europe'),
    '中国': ('China', 'china', 'East Asia'),
    '澳大利亚': ('Australia', 'australia', 'Oceania'),
    '俄罗斯': ('Russia', 'russia', 'Europe'),
    '德国': ('Germany', 'germany', 'Europe'),
    '荷兰': ('Netherlands', 'netherlands', 'Europe'),
    '日本': ('Japan', 'japan', 'East Asia'),
    '波兰': ('Poland', 'poland', 'Europe'),
    '加拿大': ('Canada', 'canada', 'North America'),
    '印度尼西亚': ('Indonesia', 'indonesia', 'Southeast Asia'),
    '印尼': ('Indonesia', 'indonesia', 'Southeast Asia'),
    '菲律宾': ('Philippines', 'philippines', 'Southeast Asia'),
    '法国': ('France', 'france', 'Europe'),
    '韩国': ('South Korea', 'south-korea', 'East Asia'),
    '印度': ('India', 'india', 'South Asia'),
    '斯里兰卡': ('Sri Lanka', 'sri-lanka', 'South Asia'),
    '塞尔维亚': ('Serbia', 'serbia', 'Europe'),
    '意大利': ('Italy', 'italy', 'Europe'),
    '立陶宛': ('Lithuania', 'lithuania', 'Europe'),
    '中国台湾': ('Taiwan, China', 'taiwan-china', 'East Asia'),
    '马来西亚': ('Malaysia', 'malaysia', 'Southeast Asia'),
    '土耳其': ('Türkiye', 'turkiye', 'West Asia'),
    '瑞典': ('Sweden', 'sweden', 'Europe'),
    '阿尔巴尼亚': ('Albania', 'albania', 'Europe'),
    '柬埔寨': ('Cambodia', 'cambodia', 'Southeast Asia'),
    '泰国': ('Thailand', 'thailand', 'Southeast Asia'),
    '越南': ('Vietnam', 'vietnam', 'Southeast Asia'),
    '哈萨克斯坦': ('Kazakhstan', 'kazakhstan', 'Central Asia'),
    '阿塞拜疆': ('Azerbaijan', 'azerbaijan', 'West Asia'),
    '伊朗': ('Iran', 'iran', 'West Asia'),
    '格鲁吉亚': ('Georgia', 'georgia', 'West Asia'),
    '丹麦': ('Denmark', 'denmark', 'Europe'),
    '拉脱维亚': ('Latvia', 'latvia', 'Europe'),
    '斯洛文尼亚': ('Slovenia', 'slovenia', 'Europe'),
    '比利时': ('Belgium', 'belgium', 'Europe'),
    '芬兰': ('Finland', 'finland', 'Europe'),
    '尼日利亚': ('Nigeria', 'nigeria', 'Africa'),
    '哥伦比亚': ('Colombia', 'colombia', 'South America'),
    '智利': ('Chile', 'chile', 'South America'),
    '阿根廷': ('Argentina', 'argentina', 'South America'),
    '新西兰': ('New Zealand', 'new-zealand', 'Oceania'),
    '中国香港': ('Hong Kong, China', 'hong-kong-china', 'East Asia'),
    '新加坡': ('Singapore', 'singapore', 'Southeast Asia'),
    '缅甸': ('Myanmar', 'myanmar', 'Southeast Asia'),
    '乌兹别克斯坦': ('Uzbekistan', 'uzbekistan', 'Central Asia'),
    '以色列': ('Israel', 'israel', 'West Asia'),
    '伊拉克': ('Iraq', 'iraq', 'West Asia'),
    '乌克兰': ('Ukraine', 'ukraine', 'Europe'),
    '保加利亚': ('Bulgaria', 'bulgaria', 'Europe'),
    '克罗地亚': ('Croatia', 'croatia', 'Europe'),
    '冰岛': ('Iceland', 'iceland', 'Europe'),
    '匈牙利': ('Hungary', 'hungary', 'Europe'),
    '奥地利': ('Austria', 'austria', 'Europe'),
    '法国（新喀里多尼亚）': ('New Caledonia (France)', 'new-caledonia', 'Oceania'),
    '法国（法属圭亚那）': ('French Guiana (France)', 'french-guiana', 'South America'),
    '爱尔兰': ('Ireland', 'ireland', 'Europe'),
    '爱沙尼亚': ('Estonia', 'estonia', 'Europe'),
    '瑞士': ('Switzerland', 'switzerland', 'Europe'),
    '葡萄牙': ('Portugal', 'portugal', 'Europe'),
    '西班牙': ('Spain', 'spain', 'Europe'),
    '加纳': ('Ghana', 'ghana', 'Africa'),
    '南非': ('South Africa', 'south-africa', 'Africa'),
    '塞内加尔': ('Senegal', 'senegal', 'Africa'),
    '摩洛哥': ('Morocco', 'morocco', 'Africa'),
    '古巴': ('Cuba', 'cuba', 'North America'),
    '墨西哥': ('Mexico', 'mexico', 'North America'),
    '尼加拉瓜': ('Nicaragua', 'nicaragua', 'North America'),
    '巴西': ('Brazil', 'brazil', 'South America'),
    '约旦': ('Jordan', 'jordan', 'West Asia'),
    '黑山': ('Montenegro', 'montenegro', 'Europe'),
}

REGIONS_EN = {
    '东亚': 'East Asia', '东南亚': 'Southeast Asia', '南亚': 'South Asia', '中亚': 'Central Asia',
    '西亚': 'West Asia', '欧洲': 'Europe', '北美': 'North America', '南美洲': 'South America',
    '非洲': 'Africa', '大洋洲': 'Oceania',
}
REGION_ORDER = ['East Asia', 'Southeast Asia', 'South Asia', 'Central Asia', 'West Asia', 'Europe',
                'North America', 'South America', 'Africa', 'Oceania']

# Country hubs are generated only where the catalogue has enough substance (>= 4 entries).
COUNTRY_HUB_MIN = 4

# Curated city hubs: (slug, display name, [place ids]) - ids verified against the live catalogue.
# Only cities with at least two catalogue entries are promoted, so no page is a one-item shell.
CITY_HUBS = [
    ('london', 'London', 'united-kingdom', [174, 175, 176, 177, 178]),
    ('sydney', 'Sydney', 'australia', [276, 277, 281]),
    ('melbourne', 'Melbourne', 'australia', [272, 280]),
    ('warsaw', 'Warsaw', 'poland', [131, 133]),
    ('berlin', 'Berlin', 'germany', [104, 106]),
    ('stockholm', 'Stockholm', 'sweden', [140, 142]),
    ('tokyo', 'Tokyo', 'japan', [25, 26]),
    ('rome', 'Rome', 'italy', [113, 116]),
    ('vilnius', 'Vilnius', 'lithuania', [146, 147]),
    ('tbilisi', 'Tbilisi', 'georgia', [76, 121]),
    ('tehran', 'Tehran', 'iran', [71, 72]),
]

# English topic hubs generated by tools/build_topics.py (titles reused for internal links).
GUIDE_TITLES = {
    'prison-hotels': ('Prison Hotels Around the World', '全球监狱酒店'),
    'prison-museums': ('Prison Museums Around the World', '世界监狱博物馆'),
    'prison-tourism-guide': ('Prison Tourism Guide', '监狱旅行指南'),
    'former-prisons-you-can-visit': ('Former Prisons You Can Visit', '可参观的监狱旧址'),
    'prison-architecture': ('Prison Architecture', '监狱建筑'),
    'prison-experiences': ('Prison Experiences', '监狱体验'),
    'former-prisons-reimagined': ('Former Prisons Reimagined', '监狱改造新生'),
}
GUIDE_ORDER = list(GUIDE_TITLES)

# Place-type -> related guides shown on English place pages.
TYPE_GUIDES = {
    'hotel': ['prison-hotels', 'former-prisons-reimagined', 'prison-experiences'],
    'museum': ['prison-museums', 'former-prisons-you-can-visit', 'prison-tourism-guide'],
    'site': ['former-prisons-you-can-visit', 'prison-tourism-guide', 'prison-architecture'],
    'experience': ['prison-experiences', 'prison-tourism-guide'],
    'pub': ['prison-experiences'],
    'restaurant': ['prison-experiences'],
}

TYPE_ZH = {'hotel': '监狱住宿', 'museum': '监狱博物馆', 'site': '监狱旧址',
           'experience': '现役监狱公众活动', 'pub': '旧警察拘留所改造酒馆', 'restaurant': '现役监狱内部餐厅'}
TYPE_EN = {'hotel': 'Prison hotel & stay', 'museum': 'Prison museum', 'site': 'Former prison site',
           'experience': 'Public event at an active prison', 'pub': 'Pub in a former police lock-up', 'restaurant': 'Restaurant inside an active prison'}

MUSEUM_RE = re.compile(
    r'博物馆|纪念馆|陈列馆|展览馆|博物院|纪念园|纪念公园|历史馆|展示馆|陈列室|'
    r'Museum|Memorial|Exhibition|Interpretive|Heritage Cent|History Hall|Gallery',
    re.I,
)


def esc(value):
    return (value or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def slugify(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-zA-Z0-9]+', '-', text).strip('-').lower()


def place_type(museum, en):
    # These are genuine dining venues, not generic former-prison sites.
    if museum['id'] == 253:
        return 'experience'
    if museum['id'] == 313:
        return 'pub'
    if museum['id'] == 334:
        return 'restaurant'
    if museum.get('category') == 'hotel':
        return 'hotel'
    hay = f"{museum['name']} {en['name']}"
    if MUSEUM_RE.search(hay):
        return 'museum'
    return 'site'


def trust_status(museum, en):
    from build_stay_pages import CLOSED_IDS
    from v17_place import rec_for
    rec = rec_for(museum['id'])
    level = {'open': 'verified', 'reservation': 'verified', 'specific-days': 'verified',
             'closed': 'closed', 'demolished': 'closed'}.get(rec.get('status') or '')
    # A demolished building can still have a verified publicly visible gate or marker.
    if rec.get('status') == 'demolished' and museum['id'] in {55, 311, 317, 341}:
        return 'verified'
    if level:
        return level
    if museum['id'] in CLOSED_IDS:
        return 'closed'
    if museum.get('verifiedAt') or (en or {}).get('visitChecked'):
        return 'verified'
    return 'unconfirmed'


def image_filename(url):
    return urllib.parse.unquote(url.rsplit('/', 1)[-1]) if url else ''


def build_registry(data):
    """Return (entries, by_id) covering all 295 catalogue entries."""
    museums = data['museums']
    atlas_en = data['en']
    used = set(STAY_SLUGS.values())
    entries = []
    for m in museums:
        mid = m['id']
        en = atlas_en[str(mid)]
        stay_slug = STAY_SLUGS.get(mid)
        pinned = str(m.get('slug') or '').strip()
        if stay_slug:
            slug = stay_slug
        elif pinned and pinned not in used:
            # Slugs are pinned on first edit / creation so an English rename never moves the URL.
            slug = pinned
            used.add(slug)
        else:
            base = slugify(en['name']) or f'place-{mid}'
            slug = base
            n = 2
            while slug in used:
                slug = f'{base}-{n}'
                n += 1
            used.add(slug)
        country_zh = m['country']
        if country_zh not in COUNTRIES:
            raise KeyError(f'country not mapped: {country_zh!r} (id {mid})')
        country_en, country_slug, region_en = COUNTRIES[country_zh]
        kind = place_type(m, en)
        status = trust_status(m, en)
        from v17_place import rec_for
        rec = rec_for(mid)
        verified_at = ((rec.get('checked') or '') if status == 'verified' else '') or (m.get('verifiedAt') or '').strip()
        zh_path = f'/stays/{slug}.html' if stay_slug else f'/places/{slug}.html'
        en_path = f'/en/stays/{slug}.html' if stay_slug else f'/en/places/{slug}.html'
        entries.append({
            'id': mid,
            'slug': slug,
            'stay': bool(stay_slug),
            'type': kind,
            'type_zh': TYPE_ZH[kind],
            'type_en': TYPE_EN[kind],
            'name_zh': m['name'].strip(),
            'name_en': en['name'].strip(),
            'country_zh': country_zh,
            'country_en': country_en,
            'country_slug': country_slug,
            'region_zh': m['region'],
            'region_en': region_en,
            'desc_zh': (m.get('desc') or '').strip(),
            'desc_en': (en.get('desc') or '').strip(),
            'travel_en': (en.get('travel') or '').strip(),
            'ticket_zh': re.sub(r'^(?:门票|票价|参观费用)(?:为|是)?\s*[:：]?\s*', '', (m.get('ticket') or '').strip()),
            'hours_zh': re.sub(r'^开放时间(?:为|是)?\s*[:：]?\s*', '', (m.get('hours') or '').strip()),
            'address_zh': (m.get('address') or '').strip(),
            'address_en': (en.get('location') or '').strip(),
            'lat': m.get('lat') if m.get('lat') else None,
            'lng': m.get('lng') if m.get('lng') else None,
            'website': (m.get('website') or '').strip(),
            'verified_at': verified_at,
            'sources': m.get('sources') or [],
            'status': status,
            'image_url': (m.get('image') or '').strip(),
            'image_file': image_filename(m.get('image') or ''),
            'image_credit_zh': str(m.get('imageCredit') or '').strip(),
            'image_credit_en': str(m.get('imageCreditEn') or '').strip(),
            'image_credit_url': str(m.get('imageCreditUrl') or '').strip(),
            'visit_checked': (en.get('visitChecked') or '').strip(),
            'visit_source': (en.get('visitSource') or '').strip(),
            'visit_source_label': (en.get('visitSourceLabel') or '').strip(),
            'zh_path': zh_path,
            'en_path': en_path,
            'zh_url': SITE + zh_path,
            'en_url': SITE + en_path,
            'share_zh': f'assets/share/place-{mid}.jpg' if (m.get('image') or '').strip() else 'assets/share/places.jpg',
            'share_en': f'assets/share/place-{mid}-en.jpg' if (m.get('image') or '').strip() else 'assets/share/places-en.jpg',
        })
    return entries, {e['id']: e for e in entries}


def country_groups(entries):
    """Ordered list of dicts {zh, en, slug, region_en, region_zh, entries[]} (only merged countries)."""
    groups = {}
    for e in entries:
        g = groups.setdefault(e['country_slug'], {
            'slug': e['country_slug'], 'en': e['country_en'],
            'region_en': e['region_en'], 'region_zh': e['region_zh'],
            'zh': e['country_zh'], 'entries': [],
        })
        g['entries'].append(e)
        if len(e['country_zh']) < len(g['zh']):
            g['zh'] = e['country_zh']
    rows = list(groups.values())
    for g in rows:
        g['entries'].sort(key=lambda x: x['name_en'].lower())
        g['count'] = len(g['entries'])
    rows.sort(key=lambda g: (-g['count'], g['en']))
    return rows


def country_hubs(entries):
    return [g for g in country_groups(entries) if g['count'] >= COUNTRY_HUB_MIN]


def city_hubs(entries, by_id):
    out = []
    for slug, name, country_slug, ids in CITY_HUBS:
        items = [by_id[i] for i in ids if i in by_id]
        if len(items) >= 2:
            out.append({'slug': slug, 'name': name, 'country_slug': country_slug, 'entries': items})
    return out
