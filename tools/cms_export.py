"""Export the catalogue for the CMS admin UI (data/cms-catalogue.json).

Generated from the same sources the site is built from, so the admin always edits what the
build reads. Contains only editorial fields + options; no secrets.
"""
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cms_store as S  # noqa: E402
from place_registry import COUNTRIES, REGIONS_EN, build_registry  # noqa: E402

OUT = 'data/cms-catalogue.json'

PURPOSES = [
    ('museum', '博物馆', 'Museums'),
    ('heritage', '遗址', 'Sites'),
    ('merch', '文创', 'Creative & shops'),
    ('stay', '住宿', 'Stays'),
    ('eat', '餐饮', 'Food'),
    ('other', '其他', 'Other'),
]
REGION_ORDER = ['东亚', '东南亚', '南亚', '中亚', '西亚', '欧洲', '北美', '南美洲', '非洲', '大洋洲']


def _enrich_view(rec):
    rec = rec or {}
    label = rec.get('sourceLabel') or {}
    return {
        'status': rec.get('status') or '',
        'checked': rec.get('checked') or '',
        'source': rec.get('source') or '',
        'sourceLabel': {'zh': label.get('zh') or '', 'en': label.get('en') or ''},
        'hasSee': bool((rec.get('see') or {}).get('zh') or (rec.get('see') or {}).get('en')),
        'hasHistory': bool((rec.get('history') or {}).get('zh') or (rec.get('history') or {}).get('en')),
        'hasStay': bool(rec.get('stay')),
    }


def _view(mid, zh, en, enrich, shared, entry, auto_purposes):
    nid = str(mid)
    rec = (enrich.get('places') or {}).get(nid) or {}
    sections = ((shared.get('places') or {}).get(nid) or {}).get('sections') or []
    tags = (shared.get('placeTags') or {}).get(nid) or []
    return {
        'id': mid,
        'slug': entry.get('slug') if entry else '',
        'stay': bool(entry.get('stay')) if entry else False,
        'type': entry.get('type') if entry else '',
        'type_zh': entry.get('type_zh') if entry else '',
        'zh': {
            'name': zh.get('name', ''), 'region': zh.get('region', ''), 'country': zh.get('country', ''),
            'lat': zh.get('lat'), 'lng': zh.get('lng'), 'address': zh.get('address', ''),
            'ticket': zh.get('ticket', ''), 'hours': zh.get('hours', ''), 'desc': zh.get('desc', ''),
            'website': zh.get('website', ''), 'verifiedAt': zh.get('verifiedAt', ''),
            'category': zh.get('category', ''), 'image': zh.get('image', ''),
            'imageCredit': zh.get('imageCredit', ''), 'imageCreditEn': zh.get('imageCreditEn', ''),
            'imageCreditUrl': zh.get('imageCreditUrl', ''),
            'sources': zh.get('sources') or [],
            'slug_pinned': zh.get('slug', ''),
        },
        'en': {
            'name': en.get('name', ''), 'location': en.get('location', ''), 'desc': en.get('desc', ''),
            'travel': en.get('travel', ''), 'visitChecked': en.get('visitChecked', ''),
            'visitSource': en.get('visitSource', ''), 'visitSourceLabel': en.get('visitSourceLabel', ''),
        },
        'enrich': _enrich_view(rec),
        'purposes': zh.get('purpose') if isinstance(zh.get('purpose'), list) and zh.get('purpose') else auto_purposes,
        'autoPurposes': auto_purposes,
        'purposeOverridden': bool(isinstance(zh.get('purpose'), list) and zh.get('purpose')),
        'sections': sections,
        'tags': tags,
        'zh_path': entry.get('zh_path') if entry else '',
        'en_path': entry.get('en_path') if entry else '',
    }


def _archived_view(item, enrich):
    zh = (item.get('record') or {}).get('zh') or {}
    en = (item.get('record') or {}).get('en') or {}
    rec = item.get('enrich') or {}
    nid = str(item.get('id'))
    return {
        'id': item.get('id'), 'at': item.get('at') or '', 'stay': bool(item.get('stay')),
        'zh': {'name': zh.get('name', ''), 'region': zh.get('region', ''), 'country': zh.get('country', ''),
               'lat': zh.get('lat'), 'lng': zh.get('lng'), 'address': zh.get('address', ''),
               'ticket': zh.get('ticket', ''), 'hours': zh.get('hours', ''), 'desc': zh.get('desc', ''),
               'website': zh.get('website', ''), 'verifiedAt': zh.get('verifiedAt', ''),
               'category': zh.get('category', ''), 'image': zh.get('image', ''),
               'imageCredit': zh.get('imageCredit', ''), 'imageCreditEn': zh.get('imageCreditEn', ''),
               'imageCreditUrl': zh.get('imageCreditUrl', ''), 'sources': zh.get('sources') or []},
        'en': {'name': en.get('name', ''), 'location': en.get('location', ''), 'desc': en.get('desc', ''),
               'travel': en.get('travel', ''), 'visitChecked': en.get('visitChecked', ''),
               'visitSource': en.get('visitSource', ''), 'visitSourceLabel': en.get('visitSourceLabel', '')},
        'enrich': _enrich_view(rec),
        'purposes': zh.get('purpose') if isinstance(zh.get('purpose'), list) and zh.get('purpose') else [],
        'sections': ((item.get('shared') or {}).get('place') or {}).get('sections') or [],
        'tags': (item.get('shared') or {}).get('tags') or [],
    }


def build_catalogue(museums, ens, enrich, shared, archive):
    """Return the catalogue dict for the admin UI (also embedded in tests)."""
    import v17_place
    v17_place._cache.clear()
    data = {'museums': museums, 'en': ens}
    entries, by_id = build_registry(data)
    from build_search_index import classify
    rows = []
    for zh in museums:
        mid = zh['id']
        en = ens.get(str(mid), {})
        auto = classify({k: v for k, v in zh.items() if k != 'purpose'}, en)
        rows.append(_view(mid, zh, en, enrich, shared, by_id.get(mid), auto))
    used_countries = {r['zh']['country'] for r in rows}
    tags = []
    for sec, flt in (shared.get('filters') or {}).items():
        for f in flt:
            if f.get('id') != 'all':
                tags.append({'id': f['id'], 'zh': f.get('zh', ''), 'en': f.get('en', ''), 'section': sec})
    sections = [{'id': k, 'zh': v, 'en': (shared.get('sectionsEn') or {}).get(k, v)}
                for k, v in (shared.get('sections') or {}).items()]
    statuses = [{'id': k, 'zh': v.get('zh', ''), 'en': v.get('en', '')}
                for k, v in (enrich.get('status') or {}).items() if isinstance(v, dict) and 'zh' in v]
    countries_used = [{'zh': c, 'en': COUNTRIES[c][0], 'slug': COUNTRIES[c][1]}
                      for c in COUNTRIES if c in used_countries]
    return {
        'generatedAt': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'stats': {
            'places': len(rows),
            'stays': sum(1 for r in rows if r['stay']),
            'hidden': len(archive.get('hidden') or []),
            'deleted': len(archive.get('deleted') or []),
        },
        'options': {
            'regions': [r for r in REGION_ORDER if r in REGIONS_EN],
            'countries': countries_used,
            'countriesAll': [{'zh': c, 'en': COUNTRIES[c][0], 'slug': COUNTRIES[c][1]} for c in COUNTRIES],
            'purposes': [{'id': i, 'zh': z, 'en': e} for i, z, e in PURPOSES],
            'sections': sections,
            'tags': tags,
            'statuses': statuses,
            'gallerySections': [{'id': k, 'zh': (shared.get('sections') or {}).get(k, k),
                                 'en': (shared.get('sectionsEn') or {}).get(k, k)}
                                for k in (shared.get('galleries') or {})],
        },
        'entries': rows,
        'hidden': [_archived_view(x, enrich) for x in (archive.get('hidden') or [])],
        'deleted': [_archived_view(x, enrich) for x in (archive.get('deleted') or [])],
        'galleries': {k: [{'placeId': it.get('placeId'), 'name': it.get('name') or it.get('hookZh') or '',
                            'country': it.get('country') or '', 'image': it.get('image') or ''} for it in v]
                      for k, v in (shared.get('galleries') or {}).items()},
    }


def write(root, museums, ens, enrich, shared, archive, rel=OUT):
    path = Path(root) / rel
    payload = build_catalogue(museums, ens, enrich, shared, archive)
    text = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_bytes() if path.exists() else None
    raw = text.encode('utf-8')
    if old != raw:
        path.write_bytes(raw)
        return True
    return False


if __name__ == '__main__':
    # Standalone refresh from current files (needs no browser: reads atlas data block through parse).
    import re
    root = ROOT
    text = (root / S.ATLAS).read_text(encoding='utf-8')
    start = text.index('const MUSEUMS = [')
    m = re.search(r'\n\n// =+\n// STATE\n', text, re.S)
    block = text[start:m.start()]
    arr = block[block.index('['):block.rindex(']') + 1]
    museums = json.loads(arr)
    changed = write(root, museums, S.load_atlas_en(root), S.load_enrich(root),
                    S.load_shared(root), S.load_archive(root))
    print('cms catalogue updated' if changed else 'cms catalogue unchanged')
