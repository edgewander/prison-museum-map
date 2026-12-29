"""Generate data/search-index.js for the homepage destination search.

Source of truth is atlas.html (MUSEUMS + ATLAS_EN + local visitor checks).
Run from the repository root:  python tools/build_search_index.py
"""
import datetime
import json
import re
from collections import Counter
from pathlib import Path

from atlas_runtime import ROOT, read_atlas

OUT = ROOT / 'data' / 'search-index.js'

COUNTRIES_EN = {
    '中国': 'China', '中国台湾': 'Taiwan, China', '中国香港': 'Hong Kong, China', '日本': 'Japan',
    '韩国': 'South Korea', '印尼': 'Indonesia', '印度尼西亚': 'Indonesia', '新加坡': 'Singapore',
    '柬埔寨': 'Cambodia', '泰国': 'Thailand', '缅甸': 'Myanmar', '菲律宾': 'Philippines',
    '越南': 'Vietnam', '马来西亚': 'Malaysia', '印度': 'India', '斯里兰卡': 'Sri Lanka',
    '乌兹别克斯坦': 'Uzbekistan', '哈萨克斯坦': 'Kazakhstan', '阿塞拜疆': 'Azerbaijan',
    '以色列': 'Israel', '伊拉克': 'Iraq', '伊朗': 'Iran', '土耳其': 'Türkiye', '格鲁吉亚': 'Georgia',
    '丹麦': 'Denmark', '乌克兰': 'Ukraine', '俄罗斯': 'Russia', '保加利亚': 'Bulgaria',
    '克罗地亚': 'Croatia', '冰岛': 'Iceland', '匈牙利': 'Hungary', '塞尔维亚': 'Serbia',
    '奥地利': 'Austria', '德国': 'Germany', '意大利': 'Italy', '拉脱维亚': 'Latvia',
    '斯洛文尼亚': 'Slovenia', '比利时': 'Belgium', '法国': 'France',
    '法国（新喀里多尼亚）': 'New Caledonia, France', '法国（法属圭亚那）': 'French Guiana, France',
    '波兰': 'Poland', '爱尔兰': 'Ireland', '爱沙尼亚': 'Estonia', '瑞典': 'Sweden', '瑞士': 'Switzerland',
    '立陶宛': 'Lithuania', '芬兰': 'Finland', '英国': 'United Kingdom', '荷兰': 'Netherlands',
    '葡萄牙': 'Portugal', '西班牙': 'Spain', '阿尔巴尼亚': 'Albania', '加纳': 'Ghana',
    '南非': 'South Africa', '塞内加尔': 'Senegal', '尼日利亚': 'Nigeria', '摩洛哥': 'Morocco',
    '加拿大': 'Canada', '古巴': 'Cuba', '墨西哥': 'Mexico', '尼加拉瓜': 'Nicaragua',
    '美国': 'United States', '哥伦比亚': 'Colombia', '巴西': 'Brazil', '智利': 'Chile',
    '阿根廷': 'Argentina', '新西兰': 'New Zealand', '澳大利亚': 'Australia', '黑山': 'Montenegro',
    '约旦': 'Jordan',
}
REGIONS_EN = {
    '东亚': 'East Asia', '东南亚': 'Southeast Asia', '南亚': 'South Asia', '西亚': 'West Asia',
    '中亚': 'Central Asia', '欧洲': 'Europe', '大洋洲': 'Oceania', '非洲': 'Africa',
    '北美': 'North America', '南美洲': 'South America',
}

# Editorial purpose taxonomy. A place may serve more than one purpose (e.g. a
# former prison gate that now houses a bakery is both heritage and food).
PURPOSES = [
    ('all', '全部', 'All'),
    ('museum', '博物馆', 'Museums'),
    ('heritage', '遗址', 'Sites'),
    ('merch', '文创', 'Creative & shops'),
    ('stay', '住宿', 'Stays'),
    ('eat', '餐饮', 'Food'),
    ('other', '其他', 'Other'),
]

# Shared registry: a former prison turned hotel with a restaurant is stay + eat.
EAT_PLACES = {55, 106, 140, 173, 185, 192, 219, 296}
MERCH_PLACES = {11, 23, 25}
EXTRA_MUSEUMS = {103, 132, 135, 136, 233, 272}
EXTRA_OTHER = {147}
EXTRA_HERITAGE = {11, 23}

MUSEUM_ZH = re.compile(r'博物馆|博物院|陈列馆|纪念馆|展览馆|历史馆|纪念园|文化馆|美术馆|博览|蜡像馆|纪念和教育中心')
MUSEUM_EN = re.compile(r'\bMuseum\b|\bMemorial Museum\b|\bExhibition Hall\b')
OTHER_KW = re.compile(r'按摩|牛仔竞技|拍摄基地|外墙壁画|尸骨之路|保育|礼拜堂')
STAY_KW = re.compile(r'酒店|旅舍|青旅|旅馆|民宿|公寓|住宿|Hostel|Hotel|Accommodation', re.I)


def classify(museum, en):
    pid = museum['id']
    order = [p[0] for p in PURPOSES]
    # Editorial override written by the CMS: an explicit multi-purpose list wins over the keyword rules.
    explicit = museum.get('purpose')
    if isinstance(explicit, list) and explicit:
        return sorted({p for p in explicit if p in order and p != 'all'}, key=order.index)
    name = museum['name']
    en_name = (en or {}).get('name', '')
    purposes = []
    if museum.get('category') == 'hotel' or STAY_KW.search(name + ' ' + en_name):
        purposes.append('stay')
    if pid in EAT_PLACES:
        purposes.append('eat')
    if pid in MERCH_PLACES:
        purposes.append('merch')
    if pid in EXTRA_HERITAGE:
        purposes.append('heritage')
    if pid not in MERCH_PLACES and pid not in EXTRA_OTHER and (
        pid in EXTRA_MUSEUMS or MUSEUM_ZH.search(name) or MUSEUM_EN.search(en_name)
    ):
        purposes.append('museum')
    if not purposes:
        if pid in EXTRA_OTHER or OTHER_KW.search(name):
            purposes.append('other')
        else:
            purposes.append('heritage')
    # Closed sites stay in their thematic purpose; the status carries the access caveat.
    return sorted(set(purposes), key=order.index)


from place_registry import trust_status


def main():
    data = read_atlas()
    places = []
    for museum in data['museums']:
        en = data['en'].get(str(museum['id']), {})
        places.append({
            'id': museum['id'],
            'name': museum['name'],
            'en': en.get('name', ''),
            'country': museum['country'],
            'countryEn': COUNTRIES_EN.get(museum['country'], museum['country']),
            'region': museum['region'],
            'regionEn': REGIONS_EN.get(museum['region'], museum['region']),
            'location': en.get('location', ''),
            'address': museum.get('address', ''),
            'purpose': classify(museum, en),
            'status': trust_status(museum, en),
        })
    counts = Counter(p for place in places for p in place['purpose'])
    payload = {
        'generated': datetime.date.today().isoformat(),
        'purposes': [{'id': pid, 'zh': zh, 'en': en, 'count': len(places) if pid == 'all' else counts.get(pid, 0)}
                     for pid, zh, en in PURPOSES],
        'places': places,
        'routes': [
            {
                "zh": "透过监狱看西班牙",
                "en": "Spain Beyond the Walls",
                "zhPath": "/routes/spain-prison-travel/",
                "enPath": "/en/routes/spain-prison-travel/",
                "keywords": "西班牙 Spain 西班牙监狱 巴塞罗那 Barcelona 赫罗纳 Girona 菲格雷斯 Figueres 达利 Dalí Dali 塞万提斯 Cervantes 塞哥维亚 Segovia 佩德拉萨 Pedraza 塞普尔韦达 Sepúlveda 索尔特 Sort 穆尔西亚 Murcia 莫雷利亚 Morella 拉弗雷斯内达 La Fresneda 塞维利亚 Sevilla Seville 哈罗 Haro 圣西蒙岛 San Simón 加利西亚 Galicia 宗教裁判所 Inquisition"
            }
        ],
    }
    OUT.write_text(
        '/* 首页检索索引：由 tools/build_search_index.py 从 atlas.html 自动生成，请勿手改。\n'
        ' * 字段 purpose 为可多选的访问目的；status 为编辑核验状态（verified / unconfirmed / closed）。\n'
        ' */\n'
        'window.PRISON_SEARCH = ' + json.dumps(payload, ensure_ascii=False, indent=1) + ';\n',
        encoding='utf-8',
    )
    print('wrote', OUT.relative_to(ROOT), 'places', len(places), 'purposes', dict(counts))
    print('status', dict(Counter(p['status'] for p in places)))


if __name__ == '__main__':
    main()
