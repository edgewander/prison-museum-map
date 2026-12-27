"""Optimise place photos and draw 1200x630 share cards for the static place pages.

Sources:
- local root photos when atlas image URL filename matches a file in the repo root;
- otherwise the same photo from the public edgewander/prison-museum-photos repo
  (cached under .tmp/photos_cache/, never committed).

Outputs:
- assets/places/<id>.webp   (max 1200px wide, WebP q78, stripped metadata)
- assets/share/place-<id>.jpg / place-<id>-en.jpg for entries without a /stays/ page
- data/place-images.json    (id -> [width, height] for layout-stable <img>)

Run from the repository root:  python tools/build_place_assets.py
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_runtime import ROOT, read_atlas  # noqa: E402
from place_registry import build_registry  # noqa: E402
from share_card import make_card  # noqa: E402

PLACES_DIR = ROOT / 'assets' / 'places'
SHARE_DIR = ROOT / 'assets' / 'share'
CACHE_DIR = ROOT / '.tmp' / 'photos_cache'
MANIFEST = ROOT / 'data' / 'place-images.json'
PROXIES = [os.environ.get('HTTPS_PROXY'), 'http://127.0.0.1:7890', None]


def download(entry):
    """Make sure the source photo is available locally; return Path or None."""
    fname = entry['image_file']
    if not fname:
        return None
    local = ROOT / fname
    if local.exists():
        return local
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f'{entry["id"]}_{fname}'
    if cached.exists() and cached.stat().st_size > 1024:
        return cached
    url = urllib.parse.quote(entry['image_url'], safe=':/%?=&')
    for proxy in PROXIES:
        cmd = ['curl', '-fsSL', '--max-time', '90', '-o', str(cached), url]
        if proxy:
            cmd[1:1] = ['-x', proxy]
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode == 0 and cached.exists() and cached.stat().st_size > 1024:
            return cached
    return None


def make_webp(entry, src):
    from PIL import Image, ImageOps
    try:
        im = Image.open(src)
        im = ImageOps.exif_transpose(im)
        if im.mode in ('RGBA', 'LA', 'P'):
            im = im.convert('RGBA')
            bg = Image.new('RGB', im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert('RGB')
        if im.width > 1200:
            h = round(im.height * 1200 / im.width)
            im = im.resize((1200, h), Image.LANCZOS)
        out = PLACES_DIR / f'{entry["id"]}.webp'
        PLACES_DIR.mkdir(parents=True, exist_ok=True)
        im.save(out, 'WEBP', quality=78, method=4)
        return [im.width, im.height]
    except Exception as exc:
        print('  webp failed', entry['id'], exc)
        return None


def refresh_entry(entry, manifest):
    """(Re)build or remove the webp/share cards for one entry; returns 'ok' | 'missing' | 'cleared'."""
    mid = str(entry['id'])
    webp = PLACES_DIR / f'{entry["id"]}.webp'
    src = download(entry) if entry['image_url'] else None
    if not src:
        for p in (webp, SHARE_DIR / f'place-{entry["id"]}.jpg', SHARE_DIR / f'place-{entry["id"]}-en.jpg'):
            if p.exists():
                p.unlink()
        manifest.pop(mid, None)
        return 'cleared' if not entry['image_url'] else 'missing'
    dims = make_webp(entry, src)
    if dims:
        manifest[mid] = dims
    if entry['stay']:
        return 'ok'
    eyebrow_zh = f'{entry["type_zh"]} · PRISON PLANET'
    eyebrow_en = {
        'hotel': 'PRISON HOTEL & STAY · PRISON PLANET',
        'museum': 'PRISON MUSEUM · PRISON PLANET',
        'site': 'FORMER PRISON · PRISON PLANET',
    }[entry['type']]
    make_card(SHARE_DIR / f'place-{entry["id"]}.jpg', eyebrow_zh, entry['name_zh'],
              f'{entry["country_zh"]} · {entry["region_zh"]}')
    make_card(SHARE_DIR / f'place-{entry["id"]}-en.jpg', eyebrow_en, entry['name_en'],
              f'{entry["country_en"]} · {entry["region_en"]}')
    return 'ok'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--ids', default='', help='comma separated ids to refresh incrementally (CMS mode)')
    args = ap.parse_args(argv)
    wanted = {int(x) for x in args.ids.split(',') if x.strip()}
    data = read_atlas()
    entries, _ = build_registry(data)
    if wanted:
        manifest = json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else {}
        results = {}
        for entry in entries:
            if entry['id'] in wanted:
                results[entry['id']] = refresh_entry(entry, manifest)
        # Manifest keys are kept in catalogue order for stable diffs.
        ordered = {str(e['id']): manifest[str(e['id'])] for e in entries if str(e['id']) in manifest}
        MANIFEST.write_text(json.dumps(ordered, ensure_ascii=False, indent=0), encoding='utf-8')
        print('incremental assets', results, 'manifest entries', len(ordered))
        return
    with_image = [e for e in entries if e['image_url']]
    print('entries', len(entries), 'with image', len(with_image))

    with ThreadPoolExecutor(6) as ex:
        sources = list(ex.map(download, with_image))
    manifest = {}
    missing = []
    for entry, src in zip(with_image, sources):
        if not src:
            missing.append(entry['id'])
            continue
        dims = make_webp(entry, src)
        if dims:
            manifest[str(entry['id'])] = dims
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=0), encoding='utf-8')
    print('webp made', len(manifest), 'missing source', len(missing), missing[:12])

    made = 0
    for entry in entries:
        if entry['stay']:
            continue
        eyebrow_zh = f'{entry["type_zh"]} · PRISON PLANET'
        eyebrow_en = {
            'hotel': 'PRISON HOTEL & STAY · PRISON PLANET',
            'museum': 'PRISON MUSEUM · PRISON PLANET',
            'site': 'FORMER PRISON · PRISON PLANET',
        }[entry['type']]
        if make_card(SHARE_DIR / f'place-{entry["id"]}.jpg', eyebrow_zh, entry['name_zh'],
                     f'{entry["country_zh"]} · {entry["region_zh"]}'):
            made += 1
        if make_card(SHARE_DIR / f'place-{entry["id"]}-en.jpg', eyebrow_en, entry['name_en'],
                     f'{entry["country_en"]} · {entry["region_en"]}'):
            made += 1
    print('share cards', made)


if __name__ == '__main__':
    main()
