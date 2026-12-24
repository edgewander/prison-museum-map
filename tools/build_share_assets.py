"""Generate 1200x630 share images for Open Graph / Twitter cards.

- Photo crops for the main pages.
- Typographic cards per essay (cream paper, ink title, orange section label).

Run from the repository root:  python tools/build_share_assets.py
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from atlas_runtime import ROOT, read_atlas

OUT = ROOT / 'assets' / 'share'
PAPER = (246, 243, 235)
INK = (36, 59, 50)
TEAL = (31, 92, 102)
ACCENT = (194, 84, 42)
MUTED = (93, 111, 102)
W, H = 1200, 630

FONT_BOLD = r'C:\Windows\Fonts\msyhbd.ttc'
FONT_REGULAR = r'C:\Windows\Fonts\msyh.ttc'
FONT_SERIF = r'C:\Windows\Fonts\georgiab.ttf'

PHOTO_SOURCES = {
    'home.jpg': 'rodeo-hero.webp',
    'atlas.jpg': '十字监狱（kresty）.jpg',
    'stays.jpg': 'assets/stays/liberty-boston-lobby.jpg',
    'stays-en.jpg': 'assets/stays/oxford-maison.jpg' if (ROOT / 'assets/stays/oxford-maison.jpg').exists() else 'assets/stays/oxford-malmaison.jpg',
    'stories.jpg': 'stories-media/solovetsky.webp',
    'routes.jpg': '瓦尔帕莱索文化公园.jpg',
}


def font(path, size):
    return ImageFont.truetype(path, size)


def crop_photo(src, dst, target=(W, H)):
    im = Image.open(src).convert('RGB')
    sw, sh = im.size
    tw, th = target
    scale = max(tw / sw, th / sh)
    nw, nh = round(sw * scale), round(sh * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2
    im.crop((left, top, left + tw, top + th)).save(dst, 'JPEG', quality=86, optimize=True, progressive=True)


def text_width(draw, text, f):
    box = draw.textbbox((0, 0), text, font=f)
    return box[2] - box[0]


def wrap_title(draw, title, f, max_width):
    # Keep Latin words together where possible; CJK breaks per character.
    tokens = re.findall(r'[A-Za-z0-9][A-Za-z0-9.\'’\-]*|\s+|.', title)
    lines, line = [], ''
    for token in tokens:
        if token.isspace():
            if line:
                line += ' '
            continue
        if text_width(draw, line + token, f) <= max_width:
            line += token
        else:
            if line.strip():
                lines.append(line.rstrip())
            line = token
    if line.strip():
        lines.append(line.rstrip())
    return lines


def clean_title(title):
    return re.sub(r'\s+', ' ', title.replace('\u200b', '')).strip()


def essay_card(title, section, dst):
    img = Image.new('RGB', (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    label = '钩沉述往 · 历史资料' if section == 'history' else '亲历游记 · 旅途记录'

    # Frame: thin paper margin with an orange rule above the title.
    draw.rectangle([48, 48, W - 48, H - 48], outline=(214, 207, 192), width=2)
    draw.rectangle([96, 112, 152, 118], fill=ACCENT)

    draw.text((96, 138), label, font=font(FONT_BOLD, 26), fill=ACCENT)

    max_width = W - 192
    title = clean_title(title)
    chosen = None
    for size in (68, 60, 54, 48, 42, 38):
        f = font(FONT_BOLD, size)
        lines = wrap_title(draw, title, f, max_width)
        if len(lines) <= 4 and all(text_width(draw, ln, f) <= max_width for ln in lines):
            chosen = (f, lines, size)
            break
    f, lines, size = chosen
    line_height = round(size * 1.36)
    y = 200
    for ln in lines:
        draw.text((96, y), ln, font=f, fill=INK)
        y += line_height

    # Footer: brand + address.
    try:
        logo = Image.open(ROOT / 'prison-planet-logo.webp').convert('RGBA')
        lh = 86
        lw = round(logo.width * lh / logo.height)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        img.paste(logo, (92, H - 70 - lh), logo)
        tx = 92 + lw + 20
    except Exception:
        tx = 96
    draw.text((tx, H - 156), '玩转监狱', font=font(FONT_BOLD, 30), fill=INK)
    draw.text((tx, H - 116), 'PRISON PLANET', font=font(FONT_BOLD, 16), fill=MUTED)
    addr = 'map.prison-art.cn'
    af = font(FONT_SERIF, 22)
    draw.text((W - 96 - text_width(draw, addr, af), H - 116), addr, font=af, fill=MUTED)
    img.save(dst, 'JPEG', quality=88, optimize=True, progressive=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, src in PHOTO_SOURCES.items():
        path = ROOT / src
        if path.exists():
            crop_photo(path, OUT / name)
            print('photo', name, '<-', src)
    data = read_atlas()
    for section, key in (('history', 'history'), ('travel', 'travel')):
        for a in data[key]:
            essay_card(a['title'], section, OUT / f'essay-{section}-{a["id"]}.jpg')
    print('essay cards', len(data['history']) + len(data['travel']))


if __name__ == '__main__':
    main()
