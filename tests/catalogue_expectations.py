"""Expected catalogue membership and verification totals from canonical source files."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from cms_store import load_atlas_en
from place_registry import trust_status

html = (ROOT / 'atlas.html').read_text(encoding='utf-8')
marker = 'const MUSEUMS = '
MUSEUMS = json.JSONDecoder().raw_decode(html, html.index(marker) + len(marker))[0]
IDS = {m['id'] for m in MUSEUMS}
TOTAL = len(MUSEUMS)
assert len(IDS) == TOTAL
_EN = load_atlas_en(ROOT)
assert set(_EN) == {str(i) for i in IDS}
STATUS = {m['id']: trust_status(m, _EN[str(m['id'])]) for m in MUSEUMS}
COUNTS = {kind: sum(v == kind for v in STATUS.values())
          for kind in ('verified', 'unconfirmed', 'closed')}
