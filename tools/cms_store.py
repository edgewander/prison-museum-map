"""Read and write the catalogue's source-of-truth files in a canonical form.

Source of truth for the CMS (and for every existing build script):
- atlas.html              -> `const MUSEUMS = [...]` block (zh entries, ids, image, sources)
- atlas-en.js             -> window.ATLAS_EN (English overlay keyed by id)
- data/v17-enrich.json    -> place-page enrichment (visit status, see/history/stay blocks)
- data/shared-content.js  -> window.PRISON_SHARED (homepage sections, tags, galleries)
- cms/archive.json        -> hidden / deleted records kept for one-click restore

The writers normalise only those blocks (one JSON object per line) so that every
later CMS edit produces a one-line diff per entry. Everything else in atlas.html
(UI, essays, meta head) is left byte-for-byte untouched.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_BASE = 'https://raw.githubusercontent.com/edgewander/prison-museum-map/main/'

ATLAS = 'atlas.html'
ATLAS_EN = 'atlas-en.js'
ENRICH = 'data/v17-enrich.json'
SHARED = 'data/shared-content.js'
ARCHIVE = 'cms/archive.json'

_EN_HEAD = 'window.ATLAS_EN = Object.freeze({\n'
_SH_HEAD = 'window.PRISON_SHARED = '
_STATE_RE = re.compile(r'\n\n// =+\n// STATE\n')


def canon(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def _read_text(path):
    # Normalise CRLF so the readers behave the same on Windows checkouts and Linux CI.
    return path.read_bytes().decode('utf-8').replace('\r\n', '\n')


def _write_if_changed(path, text, newline):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.replace('\r\n', '\n')
    if newline == '\r\n':
        data = data.replace('\n', '\r\n')
    raw = data.encode('utf-8')
    if path.exists() and path.read_bytes() == raw:
        return False
    path.write_bytes(raw)
    return True


# ---------------------------------------------------------------- readers

def load_atlas_en(root=ROOT):
    text = _read_text(root / ATLAS_EN)
    start = text.index('{', text.index(_EN_HEAD))
    obj, _ = json.JSONDecoder().raw_decode(text, start)
    return obj


def load_enrich(root=ROOT):
    return json.loads(_read_text(root / ENRICH))


def load_shared(root=ROOT):
    text = _read_text(root / SHARED)
    start = text.index('{', text.index('window.PRISON_SHARED'))
    obj, _ = json.JSONDecoder().raw_decode(text, start)
    return obj


def load_archive(root=ROOT):
    path = root / ARCHIVE
    if not path.exists():
        return {'hidden': [], 'deleted': []}
    data = json.loads(_read_text(path))
    data.setdefault('hidden', [])
    data.setdefault('deleted', [])
    return data


# ---------------------------------------------------------------- writers

def write_atlas(root, museums):
    path = root / ATLAS
    raw = path.read_bytes().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    text = raw.replace('\r\n', '\n')
    start = text.index('const MUSEUMS = [')
    m = _STATE_RE.search(text, start)
    if not m:
        raise SystemExit('atlas.html: STATE marker not found')
    block = text[start:m.start()]
    if not block.rstrip().endswith(('});', '];')):
        raise SystemExit('atlas.html: unexpected data block ending: %r' % block[-40:])
    lines = ',\n'.join('  ' + canon(entry) for entry in museums)
    new_block = 'const MUSEUMS = [\n' + lines + '\n];'
    return _write_if_changed(path, text[:start] + new_block + text[m.start():], nl)


def write_atlas_en(root, ens):
    path = root / ATLAS_EN
    text = _read_text(path).replace('\r\n', '\n')
    head_at = text.index(_EN_HEAD)
    end = text.rindex('});')
    body = ',\n'.join('  ' + canon(k) + ': ' + canon(v) for k, v in ens.items())
    new = text[:head_at] + _EN_HEAD + body + '\n});\n'
    return _write_if_changed(path, new, '\n')


def write_enrich(root, enrich):
    path = root / ENRICH
    text = json.dumps(enrich, ensure_ascii=False, indent=1) + '\n'
    return _write_if_changed(path, text, '\n')


def write_shared(root, shared):
    path = root / SHARED
    text = _read_text(path).replace('\r\n', '\n')
    head = text[:text.index(_SH_HEAD)]
    new = head + _SH_HEAD + json.dumps(shared, ensure_ascii=False, indent=1) + ';\n'
    return _write_if_changed(path, new, '\n')


def write_archive(root, archive):
    path = root / ARCHIVE
    text = json.dumps(archive, ensure_ascii=False, indent=1) + '\n'
    return _write_if_changed(path, text, '\n')


# ---------------------------------------------------------------- helpers

def raw_url_for(filename):
    """Public raw URL for a file stored in the repository root (photo uploads)."""
    import urllib.parse
    return RAW_BASE + urllib.parse.quote(filename)


def image_filename(url):
    import urllib.parse
    return urllib.parse.unquote(str(url or '').rsplit('/', 1)[-1])


def is_repo_image(url):
    return str(url or '').startswith(RAW_BASE)
