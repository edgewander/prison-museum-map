"""Keep hand-written catalogue counts in sync after entries are added, hidden or removed.

Most numbers on the site are computed at build time (directory pages, ItemList, sitemap, search
index). A few sentences in static HTML/JS and generator constants still spell out the number of
places; this module rewrites exactly those known phrasings. Every pattern is anchored to its
surrounding words, so ids like `id:295` or coordinates are never touched.
"""
import re
from pathlib import Path

# (file, [(pattern, replacement template using {n})])
RULES = [
    ('index.html', [
        (r'全部 \d+ 处地点目录', '全部 {n} 处地点目录'),
        (r'全部地点目录（\d+ 处）', '全部地点目录（{n} 处）'),
    ]),
    ('en/index.html', [
        (r'All \d+ places', 'All {n} places'),
    ]),
    ('atlas.html', [
        (r'(收录 )\d+( 处监狱博物馆)', r'\g<1>{n}\g<2>'),
        (r'(世界监狱博物馆地图｜)\d+( 处监狱博物馆)', r'\g<1>{n}\g<2>'),
    ]),
    ('atlas-ui.js', [
        (r"'\d+ places · English summaries", "'{n} places · English summaries"),
    ]),
    ('home-search.js', [
        (r"'\d+ places\. Search a country", "'{n} places. Search a country"),
    ]),
    ('tools/build_en.py', [
        (r'(interactive atlas of )\d+( prison museums)', r'\g<1>{n}\g<2>'),
        (r'(World Prison Museums｜)\d+( museums, sites and stays)', r'\g<1>{n}\g<2>'),
    ]),
    ('tools/build_topics.py', [
        (r'\bAll \d+ places', 'All {n} places'),
        (r'\ball \d+ places', 'all {n} places'),
        (r'\d+ Sites Around the World', '{n} Sites Around the World'),
        (r'browse \d+ former prisons', 'browse {n} former prisons'),
        (r'\d+-place catalogue', '{n}-place catalogue'),
    ]),
    ('tools/v17_place.py', [
        (r'全部 \d+ 处地点目录', '全部 {n} 处地点目录'),
        (r'All \d+ places', 'All {n} places'),
    ]),
]

# atlas.html: only the <head> (meta/og/twitter) is rewritten; catalogue entries below stay untouched.
HEAD_ONLY = {'atlas.html'}


def _sub_file(path, rules, n, head_only=False):
    raw = path.read_bytes().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    text = raw.replace('\r\n', '\n')
    cut = len(text)
    if head_only:
        cut = text.index('const MUSEUMS = [')
    head, tail = text[:cut], text[cut:]
    hits = 0
    for pattern, repl in rules:
        rep = repl.replace('{n}', str(n))
        head, k = re.subn(pattern, rep, head)
        hits += k
    if not hits:
        return False, 0
    out = (head + tail).replace('\n', nl)
    if out == raw:
        return False, hits
    path.write_bytes(out.encode('utf-8'))
    return True, hits


def sync(root, n):
    """Rewrite known count phrasings to `n` places. Returns {relpath: replacements}."""
    root = Path(root)
    changed = {}
    for rel, rules in RULES:
        path = root / rel
        if not path.exists():
            continue
        did, hits = _sub_file(path, rules, n, rel in HEAD_ONLY)
        if did:
            changed[rel] = hits
    return changed
