"""Offline regression tests for the lightweight CMS (no browser, no network).

Run from the repository root:  python tests/test_cms.py
Uses a temporary copy of the source files plus a small synthetic catalogue, so the working tree
of the repository is never touched.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))

import cms_counts  # noqa: E402
import cms_store as S  # noqa: E402

ATLAS_STUB = '''<!DOCTYPE html>
<html lang="zh-CN">
<head><meta name="description" content="世界监狱博物馆地图：收录 295 处监狱博物馆、旧址、艺术空间与监狱改造住宿"></head>
<body>
<script>
// ============================================================
// DATA: 世界监狱博物馆完整数据集
// ============================================================
const MUSEUMS = [{id:1, name:"测试监狱博物馆", region:"东亚", country:"中国", lat:31.2, lng:121.5, address:"测试路 1 号", ticket:"免费", hours:"9:00-17:00", image:"", desc:"旧监狱改成的博物馆。"}];

// ============================================================
// STATE
// ============================================================
let currentRegion = '全部';
</script>
</body>
</html>
'''

EN_STUB = {
    '1': {'name': 'Test Prison Museum', 'location': '1 Test Road', 'desc': 'A museum in a former prison.', 'travel': 'Free; 09:00-17:00'},
}
ENRICH_STUB = {
    'meta': {'updated': '2026-12-27'},
    'status': {
        'open': {'zh': '正常开放', 'en': 'Open to visitors'},
        'closed': {'zh': '暂停开放', 'en': 'Closed to visitors'},
        'unverified': {'zh': '待核实', 'en': 'Unverified'},
    },
    'places': {'1': {'status': 'unverified', 'checked': '2026-12-01', 'see': {'zh': ['能看到牢房。'], 'en': ['Cells.']},
                     'history': {'zh': ['建于 1900 年。'], 'en': ['Built in 1900.']}}},
}
SHARED_STUB = {
    'sections': {'discover': '监狱可以这么玩', 'museums': '博物馆与文化空间', 'stay': '住在监狱', 'eat': '吃在监狱'},
    'sectionsEn': {'discover': 'Ways to play', 'museums': 'Museums', 'stay': 'Staying in prison', 'eat': 'Eating'},
    'places': {'1': {'sections': ['museums']}},
    'placeTags': {'1': ['prison-museum']},
    'filters': {
        'museums': [{'id': 'all', 'zh': '全部', 'en': 'All'}, {'id': 'prison-museum', 'zh': '监狱博物馆', 'en': 'Prison museums'}],
        'eat': [{'id': 'all', 'zh': '全部', 'en': 'All'}, {'id': 'heritage-eatery', 'zh': '旧监狱遗址餐饮', 'en': 'On a former prison site'}],
    },
    'cards': {}, 'articles': {},
    'galleries': {'museums': [{'placeId': 1, 'image': 'assets/places/1.webp', 'name': '测试监狱博物馆', 'country': '中国', 'hint': '旧监狱'}],
                  'eat': [{'placeId': 55, 'image': 'assets/places/55.webp', 'name': 'A', 'country': '中国', 'hint': 'h'},
                          {'placeId': 296, 'image': 'assets/places/296.webp', 'name': 'B', 'country': '中国', 'hint': 'h'}]},
    'featured': [], 'merchCats': [],
}
DATA = {'museums': [
    {'id': 1, 'name': '测试监狱博物馆', 'region': '东亚', 'country': '中国', 'lat': 31.2, 'lng': 121.5,
     'address': '测试路 1 号', 'ticket': '免费', 'hours': '9:00-17:00', 'image': '', 'desc': '旧监狱改成的博物馆。'},
], 'en': {
    '1': {'name': 'Test Prison Museum', 'location': '1 Test Road', 'desc': 'A museum in a former prison.', 'travel': 'Free; 09:00-17:00'},
}}


def make_root(tmp):
    root = Path(tmp)
    (root / 'tools').mkdir(parents=True, exist_ok=True)
    (root / 'data').mkdir(parents=True, exist_ok=True)
    (root / 'en').mkdir(parents=True, exist_ok=True)
    (root / 'atlas.html').write_text(ATLAS_STUB, encoding='utf-8', newline='\n')
    (root / 'atlas-en.js').write_text(
        '/* stub */\nwindow.ATLAS_EN = Object.freeze(' + json.dumps(EN_STUB, ensure_ascii=False, indent=1) + ');\n',
        encoding='utf-8', newline='\n')
    (root / 'data/v17-enrich.json').write_text(json.dumps(ENRICH_STUB, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (root / 'data/shared-content.js').write_text(
        '/* stub */\nwindow.PRISON_SHARED = ' + json.dumps(SHARED_STUB, ensure_ascii=False, indent=1) + ';\n',
        encoding='utf-8', newline='\n')
    (root / 'index.html').write_text('<a href="/places.html">全部 295 处地点目录 ↗</a><a href="places.html">全部地点目录（295 处）</a>\n', encoding='utf-8')
    (root / 'en/index.html').write_text('<a href="/en/places.html">All 295 places ↗</a> <a>All 295 places</a>\n', encoding='utf-8')
    (root / 'atlas-ui.js').write_text("note.textContent='295 places · English summaries and visitor notes.';\nconstruction:[174,295],\n'a':295,\n", encoding='utf-8')
    (root / 'home-search.js').write_text("idle: '295 places. Search a country, region or city, or choose a purpose above.',\n", encoding='utf-8')
    (root / 'tools/build_en.py').write_text(
        "EN_DESCRIPTION = ('An interactive atlas of 295 prison museums, former prisons')\n"
        "EN_OG_TITLE = 'World Prison Museums｜295 museums, sites and stays'\n", encoding='utf-8')
    (root / 'tools/build_topics.py').write_text(
        "a = f'{link(\"/en/places.html\", \"All 295 places by country\")}'\n"
        "b = 'Browse all 295 places by region and country'\n"
        "c = 'Former Prisons You Can Visit: 295 Sites Around the World'\n"
        "d = 'each built on the same 295-place catalogue'\n"
        "e = 'from the 295-place atlas'\n"
        "pick = ctx.pick([295, 99])\n", encoding='utf-8')
    (root / 'tools/v17_place.py').write_text(
        "out.append(('全部 295 处地点目录' if is_zh else 'All 295 places', '/places.html'))\n", encoding='utf-8')
    return root


def fresh(tmp):
    """(Re)create a temp root and return (root, data copy)."""
    shutil.rmtree(tmp, ignore_errors=True)
    root = make_root(tmp)
    return root, json.loads(json.dumps(DATA, ensure_ascii=False))


def read_atlas_json(root):
    text = (root / 'atlas.html').read_text(encoding='utf-8')
    start = text.index('const MUSEUMS = [')
    end = text.index('\n\n// ============================================================\n// STATE')
    block = text[start:end]
    return json.loads(block[block.index('['):block.rindex(']') + 1])


def run(root, data, ops=None, sha=None):
    import cms_apply
    if isinstance(data, list):
        data = {'museums': data, 'en': S.load_atlas_en(root)}
    res = cms_apply.apply_request(root=root, ops=ops or [], data=data, run_build=False, sha=sha)
    return res


def test_roundtrip_and_idempotency(tmp):
    root, data = fresh(tmp)
    import cms_apply
    res = run(root, data)
    assert res['ok'] and res['stats']['places'] == 1, res
    # canonical block + second run changes nothing in the source files
    first = (root / 'atlas.html').read_bytes()
    res2 = run(root, read_atlas_json(root))
    assert res2['changed'] == [], res2['changed']
    assert (root / 'atlas.html').read_bytes() == first
    assert '// STATE' in first.decode('utf-8')
    print('PASS canonical store round-trip is idempotent')


def test_update_fields_and_categories(tmp):
    root, data = fresh(tmp)
    res = run(root, data, [{
        'op': 'update', 'id': 1,
        'zh': {'ticket': '20 元', 'hours': '10:00-16:00', 'imageCredit': '作者自摄', 'imageCreditEn': 'Author photo',
               'lat': 31.25},
        'en': {'travel': 'CNY 20; 10:00-16:00', 'visitChecked': '2026-12-27'},
        'enrich': {'status': 'open', 'checked': '2026-12-27', 'source': 'https://example.com/v', 'sourceLabel': {'zh': '官网', 'en': 'Official'}},
        'purposes': ['museum', 'heritage'], 'sections': ['museums', 'eat'], 'tags': ['heritage-eatery'],
    }])
    assert res['ok']
    m = read_atlas_json(root)[0]
    assert m['ticket'] == '20 元' and m['lat'] == 31.25 and m['imageCredit'] == '作者自摄'
    assert m['purpose'] == ['museum', 'heritage'], m.get('purpose')
    assert 'slug' not in m, 'slug is only pinned when the English name actually changes'
    ens = S.load_atlas_en(root)
    assert ens['1']['travel'] == 'CNY 20; 10:00-16:00' and ens['1']['visitChecked'] == '2026-12-27'
    enrich = S.load_enrich(root)
    assert enrich['places']['1']['status'] == 'open' and enrich['places']['1']['sourceLabel'] == {'zh': '官网', 'en': 'Official'}
    assert enrich['places']['1']['see']['zh'] == ['能看到牢房。'], 'curated depth content must survive edits'
    shared = S.load_shared(root)
    assert shared['places']['1']['sections'] == ['museums', 'eat']
    assert shared['placeTags']['1'] == ['heritage-eatery']
    # renaming the English name pins the existing URL so the page does not move
    run(root, read_atlas_json(root), [{'op': 'update', 'id': 1, 'en': {'name': 'Renamed Prison Museum'}}])
    m = read_atlas_json(root)[0]
    assert m['slug'] == 'test-prison-museum' and S.load_atlas_en(root)['1']['name'] == 'Renamed Prison Museum', m.get('slug')
    # resetting purposes to the automatic classification removes the override
    res = run(root, read_atlas_json(root), [{'op': 'update', 'id': 1, 'purposes': ['museum']}])
    assert 'purpose' not in read_atlas_json(root)[0], 'auto classification should not store an override'
    print('PASS update: zh/en fields, enrich status, multi-purpose / sections / tags, slug pinned')


def test_update_validation(tmp):
    import cms_apply
    root, data = fresh(tmp)
    for bad, needle in [
        ({'zh': {'lat': 'abc'}}, 'lat'),
        ({'zh': {'region': '火星'}}, '地区'),
        ({'en': {'name': ''}}, 'name'),
        ({'enrich': {'status': 'weird'}}, 'status'),
        ({'purposes': ['nope']}, 'purposes'),
        ({'zh': {'image': 'https://raw.githubusercontent.com/edgewander/prison-museum-map/main/missing.jpg'}}, '尚未上传'),
    ]:
        op = {'op': 'update', 'id': 1}
        op.update(bad)
        try:
            run(root, data, [op])
            raise AssertionError('expected CmsError for ' + json.dumps(bad, ensure_ascii=False))
        except cms_apply.CmsError as exc:
            assert needle in str(exc), (needle, str(exc))
    print('PASS validation rejects bad coordinates, regions, empty English fields, unknown status/tags, missing uploads')


def test_date_normalization_and_upload_ref(tmp):
    """Regression for Niš Fortress: loose dates like 2026-9-29 must not reject a save."""
    import cms_apply
    root, data = fresh(tmp)
    raw = S.RAW_BASE
    (root / 'cms-1-999.jpg').write_bytes(b'jpeg')
    res = run(root, data, [{
        'op': 'update', 'id': 1,
        'zh': {'verifiedAt': '2026.9.1', 'image': raw + 'cms-1-999.jpg', 'imageCredit': '作者自摄'},
        'en': {'visitChecked': '2026/9/5'},
        'enrich': {'status': 'exterior-only', 'checked': '2026-9-29'},
    }])
    assert res['ok']
    m = read_atlas_json(root)[0]
    assert m['verifiedAt'] == '2026-09-01' and m['image'] == raw + 'cms-1-999.jpg' and m['imageCredit'] == '作者自摄'
    assert S.load_atlas_en(root)['1']['visitChecked'] == '2026-09-05'
    assert S.load_enrich(root)['places']['1']['checked'] == '2026-09-29'
    cat = json.loads((root / 'data/cms-catalogue.json').read_text(encoding='utf-8'))
    entry = next(e for e in cat['entries'] if e['id'] == 1)
    assert entry['zh']['image'] == raw + 'cms-1-999.jpg' and entry['enrich']['checked'] == '2026-09-29'
    # impossible dates and non-date strings still fail with a clear field label
    for bad, needle in [('2026-02-30', '核对日期'), ('2026-13-01', '核对日期'), ('2026-9-xx', '核对日期')]:
        try:
            run(root, {'museums': read_atlas_json(root), 'en': S.load_atlas_en(root)},
                [{'op': 'update', 'id': 1, 'enrich': {'checked': bad}}])
            raise AssertionError('expected CmsError for ' + bad)
        except cms_apply.CmsError as exc:
            assert needle in str(exc), (bad, str(exc))
    print('PASS loose dates canonicalised; invalid dates rejected with clear label; upload ref exported')


def test_create_move_and_restore(tmp):
    root, data = fresh(tmp)
    res = run(root, data, [
        {'op': 'create', 'zh': {'name': '新监狱旧址', 'region': '东亚', 'country': '中国', 'lat': 30.1, 'lng': 120.2,
                                'address': '新路 2 号', 'desc': '一处旧监狱。', 'imageCredit': 'CC BY-SA'},
         'en': {'name': 'New Prison Site', 'location': '2 New Road', 'desc': 'A former prison.', 'travel': 'Free'},
         'purposes': ['heritage'], 'sections': ['museums'], 'tags': ['prison-museum']},
    ])
    assert res['created'] == [2], res
    ms = read_atlas_json(root)
    assert [m['id'] for m in ms] == [1, 2] and ms[1]['slug'] == 'new-prison-site'
    ens = S.load_atlas_en(root)
    assert ens['2']['travel'] == 'Free'
    enrich = S.load_enrich(root)
    assert enrich['places']['2']['status'] == 'unverified'
    shared = S.load_shared(root)
    assert shared['places']['2']['sections'] == ['museums'] and shared['placeTags']['2'] == ['prison-museum']
    # the new place is not a stay, and the 25-stay list is untouched
    assert 'stay' not in shared['places']['2']
    # move #2 before #1
    run(root, {'museums': ms, 'en': ens}, [{'op': 'move', 'id': 2, 'before': 1}])
    assert [m['id'] for m in read_atlas_json(root)] == [2, 1]
    assert list(S.load_atlas_en(root).keys()) == ['2', '1']
    # hide -> archive -> restore keeps everything
    run(root, {'museums': read_atlas_json(root), 'en': S.load_atlas_en(root)}, [{'op': 'hide', 'id': 2}])
    assert [m['id'] for m in read_atlas_json(root)] == [1]
    assert '2' not in S.load_atlas_en(root)
    assert '2' not in (S.load_shared(root)['places'] or {})
    archive = S.load_archive(root)
    assert len(archive['hidden']) == 1 and archive['hidden'][0]['shared']['tags'] == ['prison-museum']
    res = run(root, {'museums': read_atlas_json(root), 'en': S.load_atlas_en(root)}, [{'op': 'restore', 'id': 2}])
    assert res['restored'] == [2]
    assert [m['id'] for m in read_atlas_json(root)] == [1, 2]
    assert S.load_shared(root)['places']['2']['sections'] == ['museums']
    assert S.load_enrich(root)['places']['2']['status'] == 'unverified'
    # delete -> recycle bin -> restore
    run(root, {'museums': read_atlas_json(root), 'en': S.load_atlas_en(root)}, [{'op': 'delete', 'id': 2}])
    assert len(S.load_archive(root)['deleted']) == 1
    run(root, {'museums': read_atlas_json(root), 'en': S.load_atlas_en(root)}, [{'op': 'restore', 'id': 2}])
    assert [m['id'] for m in read_atlas_json(root)] == [1, 2]
    print('PASS create (id/slug/auto purpose), move before/after, hide/delete -> archive -> restore')


def test_stay_guards(tmp):
    import cms_apply
    root, data = fresh(tmp)
    data['museums'].append({'id': 28, 'category': 'hotel', 'name': '奈良酒店', 'region': '东亚', 'country': '日本',
                            'lat': 34.6, 'lng': 135.8, 'address': '奈良', 'ticket': '高价', 'hours': '', 'image': '', 'desc': '旧监狱酒店'})
    data['en']['28'] = {'name': 'Nara Hotel', 'location': 'Nara', 'desc': 'Hotel.', 'travel': 'Pricey'}
    S.write_atlas_en(root, data['en'])
    for ops, needle in [
        ([{'op': 'hide', 'id': 28}], '住宿'),
        ([{'op': 'update', 'id': 28, 'zh': {'image': 'https://example.com/a.jpg'}}], 'stays.html'),
        ([{'op': 'update', 'id': 28, 'zh': {'name': '奈良酒店（改）'}}], None),
    ]:
        try:
            run(root, json.loads(json.dumps(data)), ops)
            assert needle is None, 'expected rejection'
        except cms_apply.CmsError as exc:
            assert needle and needle in str(exc), (needle, str(exc))
    print('PASS stays cannot be hidden or get card images replaced; text fields remain editable')


def test_gallery_reorder_and_counts(tmp):
    root, data = fresh(tmp)
    import cms_apply
    run(root, data, [{'op': 'reorder_gallery', 'section': 'eat', 'order': [296, 55]}])
    assert [g['placeId'] for g in S.load_shared(root)['galleries']['eat']] == [296, 55]
    try:
        run(root, data, [{'op': 'reorder_gallery', 'section': 'eat', 'order': [296]}])
        raise AssertionError('partial order must be rejected')
    except cms_apply.CmsError:
        pass
    # adding entries syncs the hand-written count phrases without touching ids or coordinates
    run(root, data, [{'op': 'create', 'zh': {'name': '二号馆', 'region': '东亚', 'country': '中国', 'lat': 30, 'lng': 120},
                      'en': {'name': 'Second Museum', 'location': 'X', 'desc': 'Y.', 'travel': 'Z'}}])
    idx = (root / 'index.html').read_text(encoding='utf-8')
    assert '全部 2 处地点目录' in idx and '全部地点目录（2 处）' in idx, idx
    assert 'All 2 places' in (root / 'en/index.html').read_text(encoding='utf-8')
    ui = (root / 'atlas-ui.js').read_text(encoding='utf-8')
    assert "'2 places · English summaries" in ui and 'construction:[174,295]' in ui and "'a':295" in ui, ui
    topics = (root / 'tools/build_topics.py').read_text(encoding='utf-8')
    assert 'All 2 places' in topics and '2 Sites Around the World' in topics and '2-place catalogue' in topics
    assert 'ctx.pick([295, 99])' in topics, 'ids in code must never be rewritten'
    en_py = (root / 'tools/build_en.py').read_text(encoding='utf-8')
    assert 'atlas of 2 prison museums' in en_py and '｜2 museums, sites and stays' in en_py
    assert 'All 2 places' in (root / 'tools/v17_place.py').read_text(encoding='utf-8')
    meta = (root / 'atlas.html').read_text(encoding='utf-8')
    assert '收录 2 处监狱博物馆' in meta, meta[:200]
    print('PASS gallery reorder validation + count sync for 2 places (ids untouched)')


def test_rollback(tmp):
    root, data = fresh(tmp)
    env = {'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t'}
    import os
    e = dict(os.environ, **env)
    subprocess.run(['git', 'init', '-q'], cwd=root, check=True, env=e)
    subprocess.run(['git', 'add', '-A'], cwd=root, check=True, env=e)
    subprocess.run(['git', 'commit', '-qm', 'v1'], cwd=root, check=True, env=e)
    v1 = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    run(root, data, [{'op': 'update', 'id': 1, 'zh': {'ticket': '30 元'}}])
    assert read_atlas_json(root)[0]['ticket'] == '30 元'
    res = run(root, json.loads(json.dumps(DATA)), sha=v1[:7])
    assert res['ok']
    # ticket restored to v1 value; archive/sources rewritten canonically
    assert read_atlas_json(root)[0]['ticket'] == '免费'
    print('PASS rollback restores data files from an older commit')


def test_upload_pruning(tmp):
    root, data = fresh(tmp)
    raw = S.RAW_BASE
    for n in ('cms-1-111.jpg', 'cms-1-222.jpg', 'cms-9-333.jpg', 'keep-me.jpg'):
        (root / n).write_bytes(b'jpeg')
    run(root, data, [{'op': 'update', 'id': 1, 'zh': {'image': raw + 'cms-1-111.jpg'}}])
    assert read_atlas_json(root)[0]['image'] == raw + 'cms-1-111.jpg'
    res = run(root, read_atlas_json(root), [{'op': 'update', 'id': 1, 'zh': {'image': raw + 'cms-1-222.jpg'}}])
    assert (root / 'cms-1-222.jpg').exists() and not (root / 'cms-1-111.jpg').exists(), res.get('log')
    assert any('pruned replaced uploads: cms-1-111.jpg' in l for l in res.get('log', [])), res.get('log')
    assert (root / 'cms-9-333.jpg').exists(), 'other admin uploads must not be touched'
    run(root, read_atlas_json(root), [{'op': 'update', 'id': 1, 'zh': {'image': ''}}])
    assert not (root / 'cms-1-222.jpg').exists(), 'clearing the image prunes the upload'
    assert (root / 'keep-me.jpg').exists(), 'non-admin uploads are never pruned'
    # a gallery reference keeps an upload alive
    (root / 'cms-9-444.jpg').write_bytes(b'jpeg')
    shared = S.load_shared(root)
    shared['galleries']['museums'].append({'placeId': 1, 'image': raw + 'cms-9-444.jpg', 'name': 'X', 'country': '中国', 'hint': 'h'})
    S.write_shared(root, shared)
    res = run(root, read_atlas_json(root), [{'op': 'update', 'id': 1, 'zh': {'ticket': '10 元'}}])
    assert (root / 'cms-9-444.jpg').exists(), 'uploads referenced by galleries must survive other edits'
    print('PASS replaced/cleared admin uploads are pruned; gallery refs and other files are kept')


def test_worker_orphan_cleanup(tmp):
    root, data = fresh(tmp)
    import cms_worker
    raw = 'https://raw.githubusercontent.com/edgewander/prison-museum-map/main/'
    (root / 'atlas.html').write_text(ATLAS_STUB.replace('image:""', 'image:"' + raw + 'cms-5-100.jpg"'), encoding='utf-8')
    (root / 'cms/failed').mkdir(parents=True, exist_ok=True)
    (root / 'cms/failed/bad.json').write_text('{"ops":[{"zh":{"image":"' + raw + 'cms-7-100.jpg"}}]}', encoding='utf-8')
    for n in ('cms-5-100.jpg', 'cms-7-100.jpg', 'cms-new-999.jpg', 'cms-3-777.jpg', 'au-photo.jpg'):
        (root / n).write_bytes(b'jpeg')
    old = (cms_worker.ROOT, cms_worker.INBOX, cms_worker.FAILED)
    try:
        cms_worker.ROOT = root
        cms_worker.INBOX = root / 'cms/inbox'
        cms_worker.FAILED = root / 'cms/failed'
        removed = cms_worker.prune_orphan_uploads()
    finally:
        cms_worker.ROOT, cms_worker.INBOX, cms_worker.FAILED = old
    assert removed == ['cms-3-777.jpg', 'cms-new-999.jpg'], removed
    assert (root / 'cms-5-100.jpg').exists() and (root / 'cms-7-100.jpg').exists()
    assert (root / 'au-photo.jpg').exists(), 'non cms-* files are out of scope'
    print('PASS worker prunes only unreferenced cms-*.jpg uploads; data and failed-request refs are kept')


def test_place_schema_types():
    from build_places import schema_graph
    from place_registry import TYPE_ZH, TYPE_EN, build_registry
    # Exercise every supported classification, using the real special-case IDs.
    cases = [(1, 'museum', 'Museum'), (2, 'site', 'TouristAttraction'),
             (3, 'hotel', 'Hotel'), (253, 'experience', 'TouristAttraction'),
             (313, 'pub', 'TouristAttraction'), (334, 'restaurant', 'TouristAttraction')]
    assert {kind for _, kind, _ in cases} == set(TYPE_ZH) == set(TYPE_EN)
    import copy
    data = {'museums': [], 'en': {}}
    for mid, kind, expected in cases:
        m = copy.deepcopy(DATA['museums'][0])
        en = copy.deepcopy(DATA['en']['1'])
        m.update(id=mid, name='测试场所')
        en['name'] = 'Test Prison Site'
        if kind == 'museum':
            m['name'] = '测试监狱博物馆'
            en['name'] = 'Test Prison Museum'
        elif kind == 'hotel':
            m['category'] = 'hotel'
        data['museums'].append(m)
        data['en'][str(mid)] = en
    entries, _ = build_registry(data)
    for entry, (_, kind, expected) in zip(entries, cases):
        assert entry['type'] == kind, entry
        for lang in ('zh', 'en'):
            graph = schema_graph(entry, lang, {}, set())['@graph']
            place = next(n for n in graph if n['@id'].endswith('#place'))
            assert place['@type'] == expected, (entry['id'], lang, place)
    print('PASS all six place classifications generate bilingual schema')


def test_archived_uploads_survive(tmp):
    root, data = fresh(tmp)
    import cms_worker
    raw = S.RAW_BASE
    name = 'cms-1-888.jpg'
    (root / name).write_bytes(b'jpeg')
    run(root, data, [{'op': 'update', 'id': 1, 'zh': {'image': raw + name}}])
    run(root, read_atlas_json(root), [{'op': 'delete', 'id': 1}])
    assert (root / name).exists(), 'archived upload must survive deletion'
    old = (cms_worker.ROOT, cms_worker.INBOX, cms_worker.FAILED)
    try:
        cms_worker.ROOT = root
        cms_worker.INBOX = root / 'cms/inbox'
        cms_worker.FAILED = root / 'cms/failed'
        assert name not in cms_worker.prune_orphan_uploads()
    finally:
        cms_worker.ROOT, cms_worker.INBOX, cms_worker.FAILED = old
    run(root, read_atlas_json(root), [{'op': 'restore', 'id': 1}])
    assert read_atlas_json(root)[0]['image'] == raw + name
    assert (root / name).exists()
    print('PASS archive keeps admin uploads through delete and restore')


def main():
    test_place_schema_types()
    with tempfile.TemporaryDirectory() as tmp:
        for fn in (test_roundtrip_and_idempotency, test_update_fields_and_categories, test_update_validation,
                   test_date_normalization_and_upload_ref, test_create_move_and_restore, test_stay_guards,
                   test_gallery_reorder_and_counts, test_rollback, test_upload_pruning, test_worker_orphan_cleanup,
                   test_archived_uploads_survive):
            fn(tmp)
    print('CMS tests: all passed')


if __name__ == '__main__':
    main()
