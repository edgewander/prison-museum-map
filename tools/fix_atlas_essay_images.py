"""Patch the inline essay articles stored in atlas.html / en/atlas.html.

They are template literals inside the inline MUSEUMS script block. This script:
- rewrites legacy https://prison-art.cn/images/<name> URLs to the current hashed assets on the main site
  (data/essay-images.json, produced by tools/fetch_essay_images.py);
- removes photos that no longer exist anywhere (instead of leaving broken <img> tags);
- fills empty alt attributes with "article title (figure N)".

Idempotent: running it again changes nothing. Run from the repository root:
    python tools/fix_atlas_essay_images.py
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_FILE = ROOT / 'data' / 'essay-images.json'
IMG_TAG_RE = re.compile(r'<img\b[^>]*>')
ARTICLE_RE = re.compile(r"(title: '([^']*)',\s*\n\s*date: '[^']*',\s*\n\s*content: `)(.*?)(`)", re.S)


def patch_content(content, title, image_map):
    count = 0

    def repl(m):
        nonlocal count
        tag = m.group(0)
        src_m = re.search(r'\bsrc="([^"]*)"', tag)
        src = src_m.group(1) if src_m else ''
        new_src = src
        if src.startswith('https://prison-art.cn/images/'):
            stem = src.rsplit('/', 1)[1].replace(' ', '').rsplit('.', 1)[0]
            new_src = image_map.get(stem)
            if not new_src:
                return ''
        count += 1
        out = tag
        if src_m and new_src != src:
            out = out.replace(src_m.group(0), f'src="{new_src}"', 1)
        alt_m = re.search(r'\balt="([^"]*)"', out)
        if alt_m and not alt_m.group(1).strip():
            label = html.escape(f'{title}（配图 {count}）', quote=True)
            out = out.replace(alt_m.group(0), f'alt="{label}"', 1)
        return out

    out = IMG_TAG_RE.sub(repl, content)
    out = re.sub(r'<p>\s*</p>\s*', '', out)
    return out


def patch_file(path, image_map):
    raw = path.read_bytes()
    crlf = b'\r\n' in raw
    text = raw.decode('utf-8').replace('\r\n', '\n')
    before = len(re.findall(r'prison-art\.cn/images/', text))
    if not before:
        return 0, 0

    def repl(m):
        return m.group(1) + patch_content(m.group(3), m.group(2), image_map) + m.group(4)

    new = ARTICLE_RE.sub(repl, text)
    # Any legacy image left outside the article blocks should not exist; report if it does.
    left = len(re.findall(r'prison-art\.cn/images/', new))
    if crlf:
        new = new.replace('\n', '\r\n')
    path.write_bytes(new.encode('utf-8'))
    return before, left


def main():
    image_map = json.loads(MAP_FILE.read_text(encoding='utf-8'))
    for rel in ('atlas.html', 'en/atlas.html'):
        before, left = patch_file(ROOT / rel, image_map)
        print(f'{rel}: legacy refs {before} -> {left}')


if __name__ == '__main__':
    main()
