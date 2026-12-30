"""Apply a CMS change request (cms/inbox/<id>.json) to the catalogue and rebuild the site.

Run from the repository root:  python tools/cms_apply.py cms/inbox/<id>.json

The admin UI never rewrites source files itself: it commits a small JSON change request and
GitHub Actions runs this script. Ops are applied in memory, written back in canonical form
(cms_store), then only the derived static outputs are regenerated (no test suite, no AI).

Supported ops (see docs/cms.md):
  update, create, hide, delete, restore, move, reorder_gallery, rollback
"""
import copy
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cms_store as S  # noqa: E402

PURPOSE_IDS = ['museum', 'heritage', 'merch', 'stay', 'eat', 'other']
VENUE_STATUS = {'open', 'reservation', 'specific-days', 'exterior-only', 'unverified', 'closed', 'demolished'}
ZH_FIELDS = ('name', 'region', 'country', 'lat', 'lng', 'address', 'ticket', 'hours', 'desc', 'website',
             'verifiedAt', 'category', 'image', 'imageCredit', 'imageCreditEn', 'imageCreditUrl', 'sources')
EN_FIELDS = ('name', 'location', 'desc', 'travel', 'visitChecked', 'visitSource', 'visitSourceLabel')
ENRICH_FIELDS = ('status', 'checked', 'source', 'sourceLabel')
DATE_RE = re.compile(r'^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$')
DATE_LABELS = {'verifiedAt': '条目核验日期（verifiedAt）', 'visitChecked': 'Visit checked (EN)', 'checked': '核对日期（checked）'}
SHA_RE = re.compile(r'^[0-9a-f]{7,40}$')
# Photos uploaded by the admin UI are stored in the repository root under this name pattern.
CMS_UPLOAD_RE = re.compile(r'^cms-(?:\d+|new)-\d+\.jpg$')
BUILD_STEPS = [
    ('build_en.py', []),
    ('build_schema.py', []),
    ('build_places.py', []),
    ('build_stay_pages.py', []),
    ('build_topics.py', []),
    ('prerender_home.py', []),
    ('build_search_index.py', []),
    ('build_sitemap.py', []),
]


class CmsError(Exception):
    pass


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def today():
    return datetime.date.today().isoformat()


# ------------------------------------------------------------------ validation helpers

def _date(value, field):
    value = '' if value is None else str(value).strip()
    if not value:
        return ''
    m = DATE_RE.match(value)
    label = DATE_LABELS.get(field, field)
    if not m:
        raise CmsError(f'{label} 需要 YYYY-MM-DD 格式，收到 {value!r}')
    year, month, day = (int(g) for g in m.groups())
    try:
        canonical = datetime.date(year, month, day).isoformat()
    except ValueError:
        raise CmsError(f'{label} 日期不存在，收到 {value!r}')
    return canonical


def _number(value, field, lo, hi):
    if value is None or value == '':
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise CmsError(f'{field} 必须是数字，收到 {value!r}')
    if num != num or num < lo or num > hi:
        raise CmsError(f'{field} 超出范围（{lo}..{hi}）：{num}')
    return num


def _sources(value):
    if not isinstance(value, list):
        raise CmsError('sources 必须是数组 [{label,url}]')
    out = []
    for item in value:
        if isinstance(item, dict):
            label, url = str(item.get('label') or '').strip(), str(item.get('url') or '').strip()
        else:
            raise CmsError('sources 每项必须是 {label,url}')
        if not label and not url:
            continue
        if url and not url.startswith('http'):
            raise CmsError(f'来源链接需以 http 开头：{url!r}')
        out.append({'label': label, 'url': url})
    return out


def _clean_zh(patch, root, is_news=False):
    if not isinstance(patch, dict):
        raise CmsError('zh 必须是对象')
    out = {}
    for key, value in patch.items():
        if key not in ZH_FIELDS:
            raise CmsError(f'未知中文字段：{key}')
        if key in ('lat', 'lng'):
            out[key] = _number(value, key, -90 if key == 'lat' else -180, 90 if key == 'lat' else 180)
        elif key in ('verifiedAt',):
            out[key] = _date(value, key)
        elif key == 'category':
            value = '' if value is None else str(value).strip()
            if value not in ('', 'hotel'):
                raise CmsError('category 只能是空或 hotel')
            out[key] = value
        elif key in ('name', 'region', 'country'):
            out[key] = str(value or '').strip()
        elif key == 'image':
            value = str(value or '').strip()
            if value and not value.startswith('http'):
                raise CmsError('image 需为空或图片 URL')
            if value and S.is_repo_image(value):
                fname = S.image_filename(value)
                if not (root / fname).exists():
                    raise CmsError(f'图片文件尚未上传或已被清理：{fname}，请重新选择图片后再保存')
            out[key] = value
        elif key == 'sources':
            out[key] = _sources(value)
        else:
            out[key] = str(value if value is not None else '').strip()
    return out


def _clean_en(patch):
    if not isinstance(patch, dict):
        raise CmsError('en 必须是对象')
    out = {}
    for key, value in patch.items():
        if key not in EN_FIELDS:
            raise CmsError(f'未知英文字段：{key}')
        if key == 'visitChecked':
            out[key] = _date(value, key)
        else:
            out[key] = str(value if value is not None else '').strip()
    return out


def _clean_enrich(patch):
    if not isinstance(patch, dict):
        raise CmsError('enrich 必须是对象')
    out = {}
    for key, value in patch.items():
        if key not in ENRICH_FIELDS:
            raise CmsError(f'未知核验字段：{key}')
        if key == 'status':
            value = str(value or '').strip()
            if value and value not in VENUE_STATUS:
                raise CmsError(f'status 取值无效：{value}')
            out[key] = value
        elif key == 'checked':
            out[key] = _date(value, key)
        elif key == 'sourceLabel':
            if not isinstance(value, dict):
                raise CmsError('sourceLabel 需为 {zh,en}')
            out[key] = {'zh': str(value.get('zh') or '').strip(), 'en': str(value.get('en') or '').strip()}
        else:
            out[key] = str(value or '').strip()
    return out


def _list(value, name, allowed):
    if value is None:
        return []
    if not isinstance(value, list):
        raise CmsError(f'{name} 必须是数组')
    items = [str(x) for x in value]
    bad = [x for x in items if x not in allowed]
    if bad:
        raise CmsError(f'{name} 含无效取值：{bad}')
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


# ------------------------------------------------------------------ state

def load_state(root=None, data=None):
    root = Path(root or ROOT)
    if data is None:
        from atlas_runtime import read_atlas
        data = read_atlas()
    return {
        'root': root,
        'museums': data['museums'],
        'ens': S.load_atlas_en(root),
        'enrich': S.load_enrich(root),
        'shared': S.load_shared(root),
        'archive': S.load_archive(root),
    }


def _find(museums, mid):
    for i, m in enumerate(museums):
        if m['id'] == mid:
            return i
    return -1


def _require_id(op):
    try:
        mid = int(op.get('id'))
    except (TypeError, ValueError):
        raise CmsError('缺少有效的条目 id')
    return mid


def _next_id(state):
    ids = [m['id'] for m in state['museums']]
    for bucket in ('hidden', 'deleted'):
        ids += [int(x['id']) for x in state['archive'].get(bucket) or []]
    return max(ids) + 1 if ids else 1


# ------------------------------------------------------------------ ops

def _cms_upload_refs(state):
    """Names of admin-uploaded photos currently referenced by catalogue data."""
    names = set()

    def add(url):
        if url:
            name = S.image_filename(url)
            if CMS_UPLOAD_RE.match(name):
                names.add(name)

    for m in state['museums']:
        add(m.get('image'))
    for items in (state['shared'].get('galleries') or {}).values():
        for it in items or []:
            if isinstance(it, dict):
                add(it.get('image'))
    # Hidden/deleted records remain restorable, including their original uploads.
    for bucket in ('hidden', 'deleted'):
        for item in state['archive'].get(bucket) or []:
            add(((item.get('record') or {}).get('zh') or {}).get('image'))
            for gallery in item.get('galleries') or []:
                add((gallery.get('item') or {}).get('image'))
    return names


def op_update(state, op, ctx):
    root = state['root']
    mid = _require_id(op)
    idx = _find(state['museums'], mid)
    if idx < 0:
        raise CmsError(f'条目 {mid} 不存在（可能已被隐藏或删除）')
    entry = state['museums'][idx]
    en = state['ens'].setdefault(str(mid), {})
    stay = bool(ctx['old_by_id'].get(mid, {}).get('stay'))
    if stay and ('image' in (op.get('zh') or {})):
        raise CmsError(f'条目 {mid} 是住宿条目，卡片图片在 stays.html 中维护，后台暂不支持更换')
    if 'zh' in op:
        patch = _clean_zh(op['zh'], root)
        if stay and 'category' in patch:
            raise CmsError('住宿条目的 category 由 stays.html 决定')
        if 'name' in patch and not patch['name']:
            raise CmsError('中文名称不能为空')
        entry.update(patch)
        if patch.get('category', None) == '':
            entry.pop('category', None)
        for k in ('lat', 'lng'):
            if k in patch and patch[k] is None:
                entry.pop(k, None)
        ctx['display_ids'].add(mid)
        if 'lat' in patch or 'lng' in patch or 'address' in patch:
            ctx['display_ids'].add(mid)
        if 'image' in patch or 'imageCredit' in patch or 'imageCreditEn' in patch or 'imageCreditUrl' in patch:
            ctx['asset_ids'].add(mid)
        if 'category' in patch:
            ctx['asset_ids'].add(mid)
    if 'en' in op:
        patch = _clean_en(op['en'])
        had_slug = bool(entry.get('slug'))
        old_name = en.get('name', '')
        en.update(patch)
        if not stay and not had_slug and patch.get('name') and patch['name'] != old_name:
            # Pin the URL before an English rename so the existing page URL keeps working.
            old_slug = ctx['old_by_id'].get(mid, {}).get('slug')
            if old_slug:
                entry['slug'] = old_slug
        ctx['display_ids'].add(mid)
        if patch.get('name') != old_name:
            ctx['asset_ids'].add(mid)
    if 'enrich' in op:
        patch = _clean_enrich(op['enrich'])
        places = state['enrich'].setdefault('places', {})
        rec = places.setdefault(str(mid), {})
        for key, value in patch.items():
            if key == 'sourceLabel':
                merged = dict(rec.get('sourceLabel') or {})
                merged.update({k: v for k, v in value.items() if v})
                rec['sourceLabel'] = merged
            elif value == '' and key in ('status', 'checked', 'source'):
                rec.pop(key, None)
            else:
                rec[key] = value
        if not rec:
            places.pop(str(mid), None)
    if 'purposes' in op:
        wanted = _list(op.get('purposes'), 'purposes', PURPOSE_IDS)
        auto = ctx['auto_purposes'](entry, en)
        if wanted == auto:
            entry.pop('purpose', None)
        else:
            order = {p: i for i, p in enumerate(PURPOSE_IDS)}
            entry['purpose'] = sorted(wanted, key=lambda p: order[p])
    if 'sections' in op:
        allowed = set((state['shared'].get('sections') or {}).keys())
        wanted = _list(op.get('sections'), 'sections', allowed)
        nid = str(mid)
        places = state['shared'].setdefault('places', {})
        if wanted:
            cur = dict(places.get(nid) or {})
            cur['sections'] = wanted
            places[nid] = cur
        else:
            places.pop(nid, None)
    if 'tags' in op:
        allowed = {t['id'] for sec in (state['shared'].get('filters') or {}).values() for t in sec if t.get('id') != 'all'}
        wanted = _list(op.get('tags'), 'tags', allowed)
        tags_map = state['shared'].setdefault('placeTags', {})
        if wanted:
            tags_map[str(mid)] = wanted
        else:
            tags_map.pop(str(mid), None)


def op_create(state, op, ctx):
    root = state['root']
    zh_in = op.get('zh') or {}
    en_in = op.get('en') or {}
    mid = _next_id(state)
    patch_zh = _clean_zh({k: v for k, v in zh_in.items() if k != 'id'}, root, is_news=True)
    patch_en = _clean_en(en_in)
    for key, label in (('name', '中文名称'), ('region', '地区'), ('country', '国家')):
        if not patch_zh.get(key):
            raise CmsError(f'新增条目缺少{label}')
    for key, label in (('name', '英文名称'), ('location', '英文地址'), ('desc', '英文简介'), ('travel', '英文参观信息')):
        if not patch_en.get(key):
            raise CmsError(f'新增条目缺少{label}')
    if patch_zh.get('lat') is None or patch_zh.get('lng') is None:
        raise CmsError('新增条目需要经纬度坐标')
    from place_registry import REGIONS_EN
    if patch_zh['region'] not in REGIONS_EN:
        raise CmsError(f"地区需为以下之一：{'、'.join(REGIONS_EN.keys())}")
    as_stay = patch_zh.get('category') == 'hotel'
    if as_stay:
        patch_zh.pop('category', None)  # new hotels are hotel-type places, not /stays/ cards
    from place_registry import slugify
    entry = {'id': mid, 'name': patch_zh.pop('name'), 'region': patch_zh.pop('region'),
             'country': patch_zh.pop('country')}
    entry.update(patch_zh)
    entry['slug'] = slugify(patch_en['name']) or f'place-{mid}'
    entry.pop('category', None)
    en = {'name': patch_en.pop('name'), 'location': patch_en.pop('location'),
          'desc': patch_en.pop('desc'), 'travel': patch_en.pop('travel')}
    en.update(patch_en)
    state['museums'].append(entry)
    state['ens'][str(mid)] = en
    if 'enrich' in op and op['enrich']:
        rec = _clean_enrich(op['enrich'])
    else:
        rec = {'status': 'unverified'}
    rec.setdefault('status', 'unverified')
    if not rec.get('checked'):
        rec['checked'] = today()
    state['enrich'].setdefault('places', {})[str(mid)] = rec
    # purposes / sections / tags reuse the update logic
    sub = {'op': 'update', 'id': mid}
    for key in ('purposes', 'sections', 'tags'):
        if key in op:
            sub[key] = op[key]
    ctx['created_ids'].append(mid)
    ctx['display_ids'].add(mid)
    ctx['asset_ids'].add(mid)
    if len(sub) > 2:
        op_update(state, sub, ctx)


def _archive(state, mid, bucket, ctx):
    idx = _find(state['museums'], mid)
    if idx < 0:
        raise CmsError(f'条目 {mid} 不存在于公开目录')
    if ctx['old_by_id'].get(mid, {}).get('stay'):
        raise CmsError(f'条目 {mid} 是住宿条目（/stays/ 页面），后台暂不支持隐藏或删除，请人工处理 stays.html')
    entry = state['museums'].pop(idx)
    en = state['ens'].pop(str(mid), {})
    rec = (state['enrich'].get('places') or {}).pop(str(mid), None)
    shared = state['shared']
    place = (shared.get('places') or {}).pop(str(mid), None)
    tags = (shared.get('placeTags') or {}).pop(str(mid), None)
    gallery_items = []
    for sec, items in (shared.get('galleries') or {}).items():
        keep = []
        for i, it in enumerate(items):
            if str(it.get('placeId')) == str(mid):
                gallery_items.append({'section': sec, 'index': len(keep), 'item': it})
            else:
                keep.append(it)
        items[:] = keep
    record = {
        'id': mid, 'at': now_iso(), 'stay': False, 'state': bucket,
        'record': {'zh': entry, 'en': en},
        'enrich': rec,
        'shared': {'place': place, 'tags': tags},
        'galleries': gallery_items,
    }
    state['archive'].setdefault(bucket, []).append(record)
    ctx['display_ids'].add(mid)


def op_hide(state, op, ctx):
    _archive(state, _require_id(op), 'hidden', ctx)


def op_delete(state, op, ctx):
    _archive(state, _require_id(op), 'deleted', ctx)


def op_restore(state, op, ctx):
    mid = _require_id(op)
    found = None
    for bucket in ('deleted', 'hidden'):
        for i, item in enumerate(state['archive'].get(bucket) or []):
            if int(item['id']) == mid:
                found = (bucket, i)
                break
        if found:
            break
    if not found:
        raise CmsError(f'回收站中没有条目 {mid}')
    bucket, i = found
    item = state['archive'][bucket].pop(i)
    zh = copy.deepcopy((item.get('record') or {}).get('zh') or {})
    en = copy.deepcopy((item.get('record') or {}).get('en') or {})
    state['museums'].append(zh)
    state['ens'][str(mid)] = en
    if item.get('enrich'):
        state['enrich'].setdefault('places', {})[str(mid)] = item['enrich']
    shared = state['shared']
    if (item.get('shared') or {}).get('place'):
        shared.setdefault('places', {})[str(mid)] = item['shared']['place']
    if (item.get('shared') or {}).get('tags'):
        shared.setdefault('placeTags', {})[str(mid)] = item['shared']['tags']
    for g in sorted(item.get('galleries') or [], key=lambda x: x['index']):
        arr = (shared.get('galleries') or {}).get(g['section'])
        if arr is not None:
            arr.insert(min(g['index'], len(arr)), g['item'])
    ctx['display_ids'].add(mid)
    ctx['restored_ids'].append(mid)


def op_move(state, op, ctx):
    mid = _require_id(op)
    museums = state['museums']
    idx = _find(museums, mid)
    if idx < 0:
        raise CmsError(f'条目 {mid} 不存在')
    entry = museums.pop(idx)
    anchor = op.get('before', op.get('after'))
    if anchor is None:
        museums.append(entry)
    else:
        anchor = int(anchor)
        at = _find(museums, anchor)
        if at < 0:
            raise CmsError(f'定位条目 {anchor} 不存在')
        if 'before' in op:
            museums.insert(at, entry)
        else:
            museums.insert(at + 1, entry)


def op_reorder_gallery(state, op, ctx):
    section = op.get('section')
    galleries = state['shared'].get('galleries') or {}
    if section not in galleries:
        raise CmsError(f'未知首页图集：{section}')
    items = galleries[section]
    by_id = {}
    for it in items:
        by_id.setdefault(str(it.get('placeId')), it)
    order = [str(x) for x in (op.get('order') or [])]
    if set(order) != set(by_id):
        raise CmsError('图集顺序列表必须恰好包含当前图集全部条目')
    new_items = [by_id[pid] for pid in order]
    rest = [it for it in items if str(it.get('placeId')) not in set(order)]
    items[:] = new_items + rest


OPS = {
    'update': op_update, 'create': op_create, 'hide': op_hide, 'delete': op_delete,
    'restore': op_restore, 'move': op_move, 'reorder_gallery': op_reorder_gallery,
}


# ------------------------------------------------------------------ validation / build

def check_hubs(state, ctx):
    """Reject changes that would create a country hub without editorial copy."""
    import v17_place
    v17_place._cache.clear()
    from place_registry import build_registry, country_hubs, city_hubs
    from build_topics import COUNTRY_COPY
    entries, by_id = build_registry({'museums': state['museums'], 'en': state['ens']})
    missing = [g['slug'] for g in country_hubs(entries) if g['slug'] not in COUNTRY_COPY]
    if missing:
        raise CmsError('以下国家/地区因条目数量达到国家页门槛但缺少国家页文案，请先补充 tools/build_topics.py 的 COUNTRY_COPY：'
                       + ', '.join(missing))
    return entries, by_id


def _run(cmd, root, env=None):
    full_env = dict(os.environ)
    full_env['PYTHONIOENCODING'] = 'utf-8'
    if env:
        full_env.update(env)
    proc = subprocess.run([sys.executable] + cmd, cwd=str(root), env=full_env,
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    if proc.returncode != 0:
        tail = (proc.stdout or '')[-1200:] + '\n' + (proc.stderr or '')[-2500:]
        raise CmsError(f'构建步骤 {cmd[0]} 失败：\n{tail}')
    return (proc.stdout or '').strip().splitlines()[-1:] or ['']


def _share_keys(old_entries, new_entries, ctx):
    keys = set()
    old_by = {e['id']: e for e in old_entries}
    new_by = {e['id']: e for e in new_entries}
    for mid in ctx['display_ids'] | set(ctx['asset_ids']):
        if mid in new_by and new_by[mid]['stay']:
            keys.add(f'stay:{mid}')
    # country hubs whose membership or count changed
    def country_counts(entries):
        out = {}
        for e in entries:
            out.setdefault(e['country_slug'], set()).add(e['id'])
        return out
    oc, nc = country_counts(old_entries), country_counts(new_entries)
    for slug in set(oc) | set(nc):
        if oc.get(slug, set()) != nc.get(slug, set()):
            keys.add(f'country:{slug}')
            if slug in oc:
                keys.add(f'country-old:{slug}')
    from place_registry import city_hubs, CITY_HUBS
    def city_sets(entries, by_id):
        out = {}
        for slug, name, cslug, ids in CITY_HUBS:
            items = [by_id[i] for i in ids if i in by_id]
            if len(items) >= 2:
                out[slug] = {i['id'] for i in items}
        return out
    oc2, nc2 = city_sets(old_entries, old_by), city_sets(new_entries, new_by)
    for slug in set(oc2) | set(nc2):
        if oc2.get(slug) != nc2.get(slug):
            keys.add(f'city:{slug}')
    return keys


# ------------------------------------------------------------------ rollback

def rollback_files(root, sha):
    if not SHA_RE.match(str(sha or '')):
        raise CmsError(f'回退版本号无效：{sha!r}')
    restored = []
    for rel in (S.ATLAS, S.ATLAS_EN, S.ENRICH, S.SHARED, S.ARCHIVE):
        r = subprocess.run(['git', 'show', f'{sha}:{rel}'], cwd=str(root), capture_output=True)
        if r.returncode != 0:
            continue
        (Path(root) / rel).write_bytes(r.stdout)
        restored.append(rel)
    if not restored:
        raise CmsError(f'该版本不包含可回退的数据文件：{sha}')
    return restored


# ------------------------------------------------------------------ main entry

def apply_request(root=None, ops=None, data=None, run_build=True, sha=None):
    root = Path(root or ROOT)
    ops = ops or []
    log = []
    restored = []
    if sha:
        restored = rollback_files(root, sha)
        log.append('rolled back: ' + ', '.join(restored))
    state = load_state(root, data)
    if restored:
        state['archive'] = S.load_archive(root)

    import v17_place
    v17_place._cache.clear()
    from place_registry import build_registry, country_hubs, city_hubs
    from build_search_index import classify
    old_entries, old_by_id = build_registry({'museums': state['museums'], 'en': state['ens']})
    ctx = {
        'old_by_id': old_by_id, 'old_entries': old_entries,
        'display_ids': set(), 'asset_ids': set(), 'created_ids': [], 'restored_ids': [],
        'auto_purposes': lambda entry, en: classify({k: v for k, v in entry.items() if k != 'purpose'}, en),
    }

    old_uploads = _cms_upload_refs(state)

    if sha and not ops:
        pass  # pure rollback: files restored above, rebuild below
    else:
        for i, op in enumerate(ops):
            if not isinstance(op, dict) or op.get('op') not in OPS:
                raise CmsError(f'第 {i + 1} 个操作无效：{op!r}')
            if op['op'] == 'rollback':
                raise CmsError('rollback 需单独提交')
            OPS[op['op']](state, op, ctx)

    # ---- validate
    museums = state['museums']
    ens = state['ens']
    from place_registry import COUNTRIES, REGIONS_EN
    ids = [m.get('id') for m in museums]
    if len(ids) != len(set(ids)):
        raise CmsError('条目 id 出现重复')
    ordered_ens = {}
    for m in museums:
        mid = m['id']
        en = ens.get(str(mid))
        if not en:
            raise CmsError(f'条目 {mid} 缺少英文记录')
        for key in ('name', 'region', 'country'):
            if not str(m.get(key) or '').strip():
                raise CmsError(f'条目 {mid} 缺少 {key}')
        for key in ('name', 'location', 'desc', 'travel'):
            if not str(en.get(key) or '').strip():
                raise CmsError(f'条目 {mid} 的英文 {key} 不能为空')
        if m['region'] not in REGIONS_EN:
            raise CmsError(f"条目 {mid} 的地区无效：{m['region']!r}")
        if m['country'] not in COUNTRIES:
            raise CmsError(f"条目 {mid} 的国家未映射：{m['country']!r}")
        for k in ('lat', 'lng'):
            if k in m and m[k] is not None and not isinstance(m[k], (int, float)):
                raise CmsError(f'条目 {mid} 的 {k} 不是数字')
        ordered_ens[str(mid)] = en
    extra = set(ens) - set(ordered_ens)
    if extra:
        raise CmsError(f'存在无对应条目的英文记录：{sorted(extra)[:5]}')
    state['ens'] = ordered_ens

    # ---- hubs copy guard + prune planning
    v17_place._cache.clear()
    new_entries, new_by_id = check_hubs(state, ctx)
    old_hubs = {g['slug'] for g in country_hubs(old_entries)}
    new_hubs = {g['slug'] for g in country_hubs(new_entries)}
    old_cities = {c['slug'] for c in city_hubs(old_entries, old_by_id)}
    new_cities = {c['slug'] for c in city_hubs(new_entries, new_by_id)}

    # ---- write canonical sources
    changed = []
    if S.write_atlas(root, museums):
        changed.append(S.ATLAS)
    if S.write_atlas_en(root, ordered_ens):
        changed.append(S.ATLAS_EN)
    if S.write_enrich(root, state['enrich']):
        changed.append(S.ENRICH)
    if S.write_shared(root, state['shared']):
        changed.append(S.SHARED)
    if S.write_archive(root, state['archive']):
        changed.append(S.ARCHIVE)
    log.append('sources: ' + (', '.join(changed) if changed else 'unchanged'))

    # ---- drop admin-uploaded photos that were replaced or cleared by this change
    new_uploads = _cms_upload_refs(state)
    pruned_uploads = []
    for name in sorted(old_uploads - new_uploads):
        p = root / name
        if p.exists():
            p.unlink()
            pruned_uploads.append(name)
    if pruned_uploads:
        log.append('pruned replaced uploads: ' + ', '.join(pruned_uploads))

    # ---- count tokens on static pages / generator constants
    import cms_counts
    counted = cms_counts.sync(root, len(museums))
    if counted:
        log.append('counts synced: ' + ', '.join(f'{k}({v})' for k, v in counted.items()))

    # ---- remove stale hub pages for countries/cities that dropped below the threshold
    for slug in old_hubs - new_hubs:
        for rel in (f'en/countries/{slug}.html', f'assets/share/country-{slug}.jpg'):
            p = root / rel
            if p.exists():
                p.unlink()
                log.append('pruned ' + rel)
    for slug in old_cities - new_cities:
        for rel in (f'en/cities/{slug}.html', f'assets/share/city-{slug}.jpg'):
            p = root / rel
            if p.exists():
                p.unlink()
                log.append('pruned ' + rel)

    # ---- rebuild derived outputs
    asset_ids = sorted(i for i in ctx['asset_ids'] if i in new_by_id)
    asset_step = False
    if run_build:
        if asset_ids:
            _run(['tools/build_place_assets.py', '--ids', ','.join(map(str, asset_ids))], root)
            log.append('assets refreshed: ' + ','.join(map(str, asset_ids)))
            asset_step = True
        keys = _share_keys(old_entries, [e for e in new_entries], ctx)
        env = {'CMS_INCREMENTAL': '1', 'CMS_SHARE_KEYS': ','.join(sorted(keys))}
        for script, args in BUILD_STEPS:
            last = _run([f'tools/{script}'] + args, root, env)
            log.append(f'{script}: {last[0] if last else "ok"}')

    # ---- export catalogue for the admin UI
    import cms_export
    if cms_export.write(root, museums, ordered_ens, state['enrich'], state['shared'], state['archive']):
        log.append('data/cms-catalogue.json updated')

    stats = {'places': len(museums), 'hidden': len(state['archive'].get('hidden') or []),
             'deleted': len(state['archive'].get('deleted') or [])}
    return {'ok': True, 'created': ctx['created_ids'], 'restored': ctx['restored_ids'],
            'assets': asset_ids, 'changed': changed, 'stats': stats, 'log': log}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        raise SystemExit('usage: python tools/cms_apply.py cms/inbox/<file>.json')
    inbox = Path(argv[0])
    try:
        try:
            request = json.loads(inbox.read_text(encoding='utf-8'))
        except Exception as exc:
            raise CmsError(f'变更单不是有效 JSON：{exc}')
        ops = request.get('ops') or []
        sha = None
        if request.get('op') == 'rollback':
            sha, ops = request.get('sha'), []
        if not ops and not sha:
            raise CmsError('变更单没有任何操作')
        result = apply_request(ops=ops, sha=sha)
    except CmsError as exc:
        print('CMS_ERROR: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
    finally:
        # A request file is single-use: drop it even on failure so it never blocks the next save.
        try:
            inbox.unlink()
        except OSError:
            pass
    result['summary'] = request.get('summary', '')
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
