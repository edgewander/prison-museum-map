"""Re-encode oversized root photos in place (same filenames, smaller payloads).

- strips EXIF / orientation metadata, normalises the real format to the file extension
- caps the long edge at 1600px (logo at 600px)
- only replaces a file when the new bytes are smaller
Run from the repository root:  python tools/optimize_images.py
"""
import io
import os
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
EXTS = ('.jpg', '.jpeg', '.png', '.webp')
MAX_EDGE = 1600
SPECIAL = {'prison-planet-logo.webp': 600}


def target_fmt(ext):
    return {'.jpg': 'JPEG', '.jpeg': 'JPEG', '.png': 'PNG', '.webp': 'WEBP'}[ext]


def main():
    before = after = 0
    changed = []
    for path in sorted(ROOT.iterdir()):
        if not path.is_file() or path.suffix.lower() not in EXTS:
            continue
        size = path.stat().st_size
        before += size
        try:
            with Image.open(path) as raw:
                im = ImageOps.exif_transpose(raw)
                im.load()
            fmt = target_fmt(path.suffix.lower())
            limit = SPECIAL.get(path.name, MAX_EDGE)
            if max(im.size) > limit:
                scale = limit / max(im.size)
                im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
            buf = io.BytesIO()
            if fmt == 'JPEG':
                if im.mode != 'RGB':
                    bg = Image.new('RGB', im.size, (255, 255, 255))
                    rgba = im.convert('RGBA')
                    bg.paste(rgba, mask=rgba.split()[-1])
                    im = bg
                im.save(buf, 'JPEG', quality=82, optimize=True, progressive=True)
            elif fmt == 'WEBP':
                if im.mode == 'P':
                    im = im.convert('RGBA')
                im.save(buf, 'WEBP', quality=80, method=6)
            else:
                if im.mode == 'P':
                    im = im.convert('RGBA') if 'transparency' in im.info else im.convert('RGB')
                im.save(buf, 'PNG', optimize=True)
            new = buf.getvalue()
            if len(new) < size * 0.92:
                path.write_bytes(new)
                changed.append((path.name, size // 1024, len(new) // 1024, im.size))
                size = len(new)
        except Exception as exc:
            print('skip', path.name, exc)
        after += size
    print(f'optimized {len(changed)} files: {before // 1024} KB -> {after // 1024} KB')
    for row in sorted(changed, key=lambda r: r[1] - r[2], reverse=True)[:12]:
        print('  ', row)


if __name__ == '__main__':
    main()
