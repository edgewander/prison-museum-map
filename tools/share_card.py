"""Typographic 1200x630 share cards in the site's cream / ink palette (Pillow)."""
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER, INK, ACCENT, MUTED = (246, 243, 235), (36, 59, 50), (194, 84, 42), (93, 111, 102)
W, H = 1200, 630
SANS_BOLD = (r'C:/Windows/Fonts/msyhbd.ttc', r'C:/Windows/Fonts/msyh.ttc',
             '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
             '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
SERIF = (r'C:/Windows/Fonts/georgiab.ttf', r'C:/Windows/Fonts/georgia.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')


def keep_existing(out_path, key=None):
    """Incremental CMS rebuilds keep committed share cards unless the card's key is forced.

    Share-card text uses platform fonts (Windows vs Linux runners differ), so regenerating
    an unchanged card would only add binary noise. CMS_SHARE_KEYS lists the keys to redraw.
    """
    import os
    if os.environ.get('CMS_INCREMENTAL') != '1':
        return False
    if not Path(out_path).exists():
        return False
    if key is None:
        return True
    forced = {x.strip() for x in os.environ.get('CMS_SHARE_KEYS', '').split(',') if x.strip()}
    return str(key) not in forced


@lru_cache(maxsize=None)
def font(candidates, size):
    from PIL import ImageFont
    for cand in candidates:
        try:
            return ImageFont.truetype(cand, size)
        except Exception:
            continue
    return ImageFont.load_default()


def text_width(draw, text, f):
    box = draw.textbbox((0, 0), text, font=f)
    return box[2] - box[0]


def wrap(draw, text, f, max_width):
    tokens = re.findall(r'[A-Za-z0-9][A-Za-z0-9.\'’\-]*|\s+|.', text)
    lines, line = [], ''
    for tok in tokens:
        if tok.isspace():
            if line:
                line += ' '
            continue
        if text_width(draw, line + tok, f) <= max_width:
            line += tok
        else:
            if line.strip():
                lines.append(line.rstrip())
            line = tok
    if line.strip():
        lines.append(line.rstrip())
    return lines


def make_card(out_path, eyebrow, title, subtitle, footer_left='map.prison-art.cn', title_font=None):
    """Draw one share card; returns True on success."""
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return False
    title_font = tuple(title_font or SERIF)
    img = Image.new('RGB', (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    draw.rectangle([48, 48, W - 48, H - 48], outline=(214, 207, 192), width=2)
    draw.rectangle([96, 112, 152, 118], fill=ACCENT)
    draw.text((96, 136), eyebrow, font=font(SANS_BOLD, 23), fill=ACCENT)
    title = re.sub(r'\s+', ' ', title).strip()
    max_width = W - 192
    chosen = None
    for size in (66, 58, 52, 46, 40, 36):
        f = font(title_font, size)
        lines = wrap(draw, title, f, max_width)
        if len(lines) <= 4 and all(text_width(draw, ln, f) <= max_width for ln in lines):
            chosen = (f, lines, size)
            break
    if chosen is None:
        f = font(title_font, 34)
        chosen = (f, wrap(draw, title, f, max_width)[:4], 34)
    f, lines, size = chosen
    y = 194
    for ln in lines:
        draw.text((96, y), ln, font=f, fill=INK)
        y += round(size * 1.34)
    if subtitle:
        draw.text((96, H - 152), subtitle, font=font(SANS_BOLD, 25), fill=MUTED)
    try:
        logo = Image.open(ROOT / 'prison-planet-logo.webp').convert('RGBA')
        lh = 72
        lw = round(logo.width * lh / logo.height)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        img.paste(logo, (W - 96 - lw, H - 96 - lh), logo)
    except Exception:
        pass
    af = font(SERIF, 22)
    draw.text((W - 96 - text_width(draw, footer_left, af), H - 152), footer_left, font=af, fill=MUTED)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, 'JPEG', quality=88, optimize=True, progressive=True)
    return True
