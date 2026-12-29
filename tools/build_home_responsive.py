"""Generate responsive WebP variants for homepage images and wire srcset/sizes.

Run from the repository root:
    python tools/build_home_responsive.py

Idempotent and content-addressed: regenerates missing/changed variants, refreshes
assets/responsive/manifest.json and data/home-responsive.js, and injects
srcset/sizes/width/height/loading into index.html, en/index.html (plus the hero
preload hints). Original images and their crop/aspect ratio are never modified.
"""
import hashlib
import html
import io
import json
import re
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'responsive'
WIDTHS = (96, 160, 240, 320, 480, 640, 800, 960, 1024, 1200)
QUALITY = 77
METHOD = 6

# sizes expressions derived from actual rendered widths on desktop (1440px) and mobile (390px)
SIZES = {
    'brand-logo': '(max-width: 700px) 51px, 81px',
    'hero-slider': '(max-width: 700px) 94vw, 600px',
    'brief-photo': '(max-width: 700px) 44vw, (max-width: 1100px) 30vw, 285px',
    'photo-card': '(max-width: 700px) 40vw, (max-width: 1100px) 28vw, 273px',
    'exp-media': '(max-width: 700px) 44vw, (max-width: 1100px) 30vw, 488px',
    'exp-media-big': '(max-width: 700px) 44vw, (max-width: 1100px) 48vw, 691px',
    'merch-entry-thumbs': '88px',
    'merch-cat-card': '(max-width: 700px) 44vw, 285px',
    'merch-thumb': '(max-width: 700px) 35px, 64px',
    'gone-frame': '(max-width: 700px) 90vw, 723px',
}
DEFAULT_SIZES = '(max-width: 700px) 44vw, (max-width: 1100px) 28vw, 285px'
CONTEXT_ORDER = ('brand-logo', 'brief-photo', 'merch-thumb', 'merch-entry-thumbs',
                 'gone-frame', 'photo-card', 'exp-media-big', 'exp-media',
                 'merch-cat-card', 'hero-slider')
HERO_SOURCES = ('rodeo-hero-opt.webp', 'cebu-jail-opt.webp', 'chiang-mai-massage-opt.webp')

OPT_MAP = {
    'rodeo-hero.webp': 'assets/responsive/hero0-760.webp',
    'cebu-jail.webp': 'cebu-jail-opt.webp',
    '泰国女子监狱按摩.jpg': 'assets/responsive/hero2-480.webp',
    '4. 牛津马尔梅森监狱（Malmaison Oxford）.webp': 'malmaison-oxford-opt.webp',
    'assets/heritage/pudu-2011.jpg': 'assets/heritage/pudu-2011.webp',
}
SMALL_IDS = {25, 26, 34, 55, 119, 120, 173, 174, 183, 226, 233, 263, 296}


def norm(src):
    if not src:
        return ''
    s = urllib.parse.unquote(src.strip())
    s = s.split('?', 1)[0].split('#', 1)[0]
    if s.startswith('/'):
        return s
    return '/' + s


def local_path(key):
    return ROOT / key.lstrip('/')


def stem_for(data):
    """Content-addressed stem: any source edit produces new filenames (safe for immutable cache)."""
    return 'h-' + hashlib.md5(data).hexdigest()[:12]


def load_js_object(text, marker):
    return json.JSONDecoder().raw_decode(text, text.index('{', text.index(marker)))[0]


def load_shared():
    return load_js_object((ROOT / 'data' / 'shared-content.js').read_text(encoding='utf-8'),
                          'window.PRISON_SHARED')


def img_src(file):
    if not file or re.match(r'^(https?:)?//', str(file)):
        return ''
    return '/' + '/'.join(urllib.parse.quote(seg, safe='-_.~') for seg in str(file).lstrip('/').split('/'))


def thumb_src(file, place_id):
    if file:
        key = str(file).lstrip('/')
        if key in OPT_MAP:
            return '/' + OPT_MAP[key]
    if place_id is not None:
        pid = str(place_id)
        return '/assets/places/' + pid + ('-sm.webp' if int(pid) in SMALL_IDS else '.webp')
    return img_src(file)


def eval_sizes(expr, vw):
    """Evaluate our own sizes expressions at a given viewport width."""
    total = 0.0
    for part in expr.split(','):
        part = part.strip()
        m = re.match(r'\(max-width:\s*(\d+)px\)\s*([\d.]+)(vw|px)', part)
        if m:
            if vw <= int(m.group(1)):
                return float(m.group(2)) * (vw / 100 if m.group(3) == 'vw' else 1)
            continue
        m = re.match(r'([\d.]+)(vw|px)', part)
        if m:
            return float(m.group(1)) * (vw / 100 if m.group(2) == 'vw' else 1)
    return total or 600.0


def widths_for_sizes(expressions):
    """Pick the smallest set of widths covering 390px@1-3x and 1440px@1-2x."""
    targets = set()
    for expr in expressions:
        for vw, dprs in ((390, (1, 2, 3)), (1440, (1, 2))):
            css = eval_sizes(expr, vw)
            for dpr in dprs:
                targets.add(css * dpr)
    widths = set()
    for t in targets:
        for w in WIDTHS:
            if w >= t - 1:
                widths.add(w)
                break
    return sorted(widths)


def collect_sources():
    """Return normalized homepage image sources mapped to the sizes expressions they need."""
    sizes_by_key = {}
    for src in HERO_SOURCES:
        sizes_by_key.setdefault('/' + src, set()).add(SIZES['hero-slider'])
    for page in ('index.html', 'en/index.html'):
        p = ROOT / page
        if not p.exists():
            continue
        text = p.read_text(encoding='utf-8')
        parser = TagRewriter(text)
        parser.feed(text)
        for start, end, stack, attrs in parser.spans:
            src = norm(attrs.get('src', ''))
            if src:
                sizes_by_key.setdefault(src, set()).add(sizes_for_context((attrs.get('class') or '',) + stack))
    shared = load_shared()
    for group in ('cards', 'galleries', 'featured'):
        items = shared.get(group) or {}
        entries = items if isinstance(items, list) else [it for lst in items.values() for it in lst]
        for it in entries:
            if isinstance(it, dict) and (it.get('image') or it.get('placeId') is not None):
                src = thumb_src(it.get('image'), it.get('placeId'))
                if src:
                    wanted = {SIZES['brief-photo'] if group == 'cards'
                              else SIZES['photo-card'] if group == 'galleries'
                              else SIZES['exp-media-big']}
                    sizes_by_key.setdefault(norm(src), set()).update(wanted)
    return {k: v for k, v in sorted(sizes_by_key.items()) if k and k != '/' and local_path(k).is_file()}


def build_variants(sizes_by_key):
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {'version': 1, 'quality': QUALITY, 'items': {}}
    total_new = 0
    total_bytes = 0
    for key, expressions in sizes_by_key.items():
        src = local_path(key)
        data = src.read_bytes()
        try:
            with Image.open(io.BytesIO(data)) as raw:
                im = ImageOps.exif_transpose(raw)
                im.load()
        except Exception as exc:
            print('skip', key, exc)
            continue
        if im.mode == 'P':
            im = im.convert('RGBA') if 'transparency' in im.info else im.convert('RGB')
        elif im.mode not in ('RGB', 'RGBA'):
            im = im.convert('RGB')
        w0, h0 = im.size
        stem = stem_for(data)
        widths = [w for w in widths_for_sizes(expressions) if w < w0]
        if SIZES['hero-slider'] in expressions and 1024 < w0 and 1024 not in widths:
            widths.append(1024)
        if w0 <= 1200 and (w0 not in widths):
            widths.append(w0)
        if not widths:
            widths = [w0]
        variants = []
        for w in widths:
            h = max(1, round(h0 * w / w0))
            name = f'{stem}-{w}w.webp'
            dest = OUT / name
            resized = im if w == w0 else im.resize((w, h), Image.LANCZOS)
            buf = io.BytesIO()
            resized.save(buf, 'WEBP', quality=QUALITY, method=METHOD)
            out = buf.getvalue()
            if not dest.exists() or dest.read_bytes() != out:
                dest.write_bytes(out)
                total_new += 1
            variants.append({'w': w, 'h': h, 'file': name, 'bytes': len(out)})
            total_bytes += len(out)
        manifest['items'][key] = {'w': w0, 'h': h0, 'variants': variants}
    active = {v['file'] for item in manifest['items'].values() for v in item['variants']}
    removed = 0
    for stale in OUT.glob('h-*.webp'):
        if stale.name not in active:
            stale.unlink()
            removed += 1
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
    if removed:
        print(f'pruned {removed} stale generated variants')
    return manifest, total_new, total_bytes


def sizes_for_context(stack):
    joined = '/'.join(s[1] if isinstance(s, tuple) else s for s in stack)
    if 'exp-card-big' in joined and 'exp-media' in joined:
        return SIZES['exp-media-big']
    for token in CONTEXT_ORDER:
        if token in joined:
            return SIZES[token]
    return DEFAULT_SIZES


def srcset_for(item, cap=1200):
    return ', '.join(f'/assets/responsive/{v["file"]} {v["w"]}w'
                     for v in item['variants'] if v['w'] <= cap)


class TagRewriter(HTMLParser):
    """Collect img tag attribute spans and their ancestor context."""
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.stack = []
        self.spans = []
        self._lines = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'img':
            line, col = self.getpos()
            pos = self._offset(line, col)
            end = self.text.find('>', pos)
            if end != -1:
                self.spans.append((pos, end + 1, tuple(s for s in self.stack), d))
        if tag not in ('img', 'br', 'meta', 'link', 'input', 'source', 'hr', 'area', 'base', 'col', 'embed', 'param', 'track', 'wbr'):
            label = d.get('id') or d.get('class') or tag
            self.stack.append((tag, label))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def _offset(self, line, col):
        if self._lines is None:
            self._lines = self.text.splitlines(keepends=True)
        return sum(len(p) for p in self._lines[:line - 1]) + col


def rewrite_html(path, manifest):
    text = path.read_text(encoding='utf-8')
    parser = TagRewriter(text)
    parser.feed(text)
    replacements = []
    touched = 0
    for start, end, stack, attrs in parser.spans:
        raw = text[start:end]
        src = norm(attrs.get('src', ''))
        item = manifest['items'].get(src)
        if not item:
            continue
        in_hero = any('hero-slider' == (s[1] if isinstance(s, tuple) else s) for s in stack)
        if in_hero:
            # Cap hero candidates at 1024w: 390px @3x needs ~1100px, 1024w is visually equivalent
            # and avoids transferring the 1200w full-resolution hero on high-DPR phones.
            sizes = SIZES['hero-slider']
            new_tag = re.sub(r'\s+srcset="[^"]*"',
                             f' srcset="{html.escape(srcset_for(item, cap=1024), quote=True)}"', raw, count=1)
            new_tag = re.sub(r'\s+sizes="[^"]*"', f' sizes="{html.escape(sizes, quote=True)}"', new_tag, count=1)
            replacements.append((start, end, new_tag))
            touched += 1
            continue
        sizes = sizes_for_context((attrs.get('class') or '',) + stack)
        srcset_attr = f' srcset="{html.escape(srcset_for(item), quote=True)}"'
        sizes_attr = f' sizes="{html.escape(sizes, quote=True)}"'
        new_tag = raw
        if re.search(r'\s+srcset="[^"]*"', new_tag):
            new_tag = re.sub(r'\s+srcset="[^"]*"', srcset_attr, new_tag, count=1)
        else:
            close = '/>' if new_tag.rstrip().endswith('/>') else '>'
            idx = new_tag.rfind(close)
            new_tag = new_tag[:idx] + srcset_attr + new_tag[idx:]
        if re.search(r'\s+sizes="[^"]*"', new_tag):
            new_tag = re.sub(r'\s+sizes="[^"]*"', sizes_attr, new_tag, count=1)
        else:
            close = '/>' if new_tag.rstrip().endswith('/>') else '>'
            idx = new_tag.rfind(close)
            new_tag = new_tag[:idx] + sizes_attr + new_tag[idx:]
        new_attrs = ''
        if not attrs.get('width'):
            new_attrs += f' width="{item["w"]}" height="{item["h"]}"'
        if 'loading=' not in raw and 'fetchpriority=' not in raw:
            new_attrs += ' loading="lazy"'
        if 'decoding=' not in raw:
            new_attrs += ' decoding="async"'
        if new_attrs:
            close = '/>' if new_tag.rstrip().endswith('/>') else '>'
            idx = new_tag.rfind(close)
            new_tag = new_tag[:idx] + new_attrs + new_tag[idx:]
        replacements.append((start, end, new_tag))
        touched += 1
    for start, end, new_tag in reversed(replacements):
        text = text[:start] + new_tag + text[end:]
    # Keep the hero preload hint in sync with the hero img srcset/sizes
    hero = manifest['items'].get('/rodeo-hero-opt.webp')
    if hero:
        text = re.sub(r'(<link rel="preload" as="image"\s+imagesrcset=")[^"]*(")',
                      lambda m: m.group(1) + html.escape(srcset_for(hero, cap=1024), quote=True) + m.group(2),
                      text, count=1)
        text = re.sub(r'(<link rel="preload" as="image"[^>]*\s+imagesizes=")[^"]*(")',
                      lambda m: m.group(1) + SIZES['hero-slider'] + m.group(2),
                      text, count=1)
    # Load the responsive lookup table before home-sections.js
    if 'data/home-responsive.js' not in text:
        anchor = '/home-sections.js' if '/home-sections.js' in text else 'home-sections.js'
        tag = '<script src="/data/home-responsive.js" defer></script>\n'
        idx = text.rfind(anchor)
        line_start = text.rfind('\n', 0, idx) + 1
        text = text[:line_start] + tag + text[line_start:]
    path.write_text(text, encoding='utf-8', newline='\n')
    return touched


def write_js_data(manifest):
    data = {}
    for key, item in manifest['items'].items():
        if '/merch/' in key:
            sizes = SIZES['merch-cat-card']
        elif key in HERO_SOURCES:
            sizes = SIZES['hero-slider']
        else:
            sizes = DEFAULT_SIZES
        data[key] = {
            'srcset': srcset_for(item),
            'sizes': sizes,
            'sizesBig': SIZES['exp-media-big'],
            'w': item['w'], 'h': item['h'],
        }
    out = ROOT / 'data' / 'home-responsive.js'
    out.write_text('/* Generated by tools/build_home_responsive.py — do not edit by hand */\n'
                   'window.HOME_RESPONSIVE = ' + json.dumps(data, ensure_ascii=False, indent=1) + ';\n',
                   encoding='utf-8', newline='\n')
    return out


def main():
    sizes_by_key = collect_sources()
    manifest, created, total_bytes = build_variants(sizes_by_key)
    n_zh = rewrite_html(ROOT / 'index.html', manifest)
    n_en = rewrite_html(ROOT / 'en/index.html', manifest)
    write_js_data(manifest)
    print(f'sources={len(sizes_by_key)} variants_created={created} variant_bytes={total_bytes // 1024} KB')
    print(f'HTML tags updated: index.html={n_zh}, en/index.html={n_en}')


if __name__ == '__main__':
    main()
