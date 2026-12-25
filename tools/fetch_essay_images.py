"""Rebuild data/essay-images.json: map legacy essay image names to the hashed assets on prison-art.cn.

The standalone essays in /essays/ were migrated from the old site, where inline photos lived at
https://prison-art.cn/images/<name>. The current VitePress site serves the same photos as hashed
/assets/<name>.<hash>.<ext> files. This script scans the essay pages for legacy names, fetches the
matching article page on prison-art.cn for every chapter prefix (e.g. 2.24) and records the mapping.
Names that no longer exist on the main site are left out, so build_essays.py can drop those broken
<img> tags instead of shipping 404 images.

Run from the repository root (needs network access to prison-art.cn):
    python tools/fetch_essay_images.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = 'https://prison-art.cn'
PROXY = 'http://127.0.0.1:7890'
OUT = ROOT / 'data' / 'essay-images.json'
ASSET_RE = re.compile(r'/assets/([^"/]+?)\.([A-Za-z0-9_-]{6,12})\.(webp|jpe?g|png|gif|avif)')


def legacy_stem(name):
    return name.replace(' ', '').rsplit('.', 1)[0]


def collect_names():
    names = set()
    for f in sorted((ROOT / 'essays').glob('*.html')):
        h = f.read_text(encoding='utf-8')
        for m in re.finditer(r'<img [^>]*src="https://prison-art\.cn/images/([^"]+)"', h):
            names.add(m.group(1))
    return names


def fetch(prefix):
    cmd = ['curl', '-sL', '--max-time', '25', f'{MAIN}/{prefix}']
    for proxy in (['-x', PROXY], []):
        out = subprocess.run(cmd + proxy, capture_output=True).stdout
        if out and b'<img' in out:
            return out.decode('utf-8', 'replace')
    return ''


def main():
    names = collect_names()
    prefixes = sorted({legacy_stem(n).rsplit('.', 1)[0] for n in names})
    mapping = {}
    for prefix in prefixes:
        html = fetch(prefix)
        for stem, digest, ext in ASSET_RE.findall(html):
            mapping.setdefault(stem, f'{MAIN}/assets/{stem}.{digest}.{ext}')
    found = {legacy_stem(n) for n in names if legacy_stem(n) in mapping}
    missing = sorted(n for n in names if legacy_stem(n) not in mapping)
    OUT.write_text(json.dumps(dict(sorted(mapping.items())), ensure_ascii=False, indent=0) + '\n',
                   encoding='utf-8', newline='\n')
    print(f'essay images: {len(names)} legacy names, {len(found)} mapped, {len(missing)} missing on main site')
    if missing:
        print('missing:', ' '.join(missing))


if __name__ == '__main__':
    sys.exit(main())
