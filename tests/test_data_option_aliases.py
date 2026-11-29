"""Slovak left/right aliases for answer options (data/curated/option_aliases_sk.json, Patrik)."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALIASES = json.loads((ROOT / "data" / "curated" / "option_aliases_sk.json").read_text(encoding="utf-8"))


def test_adjectives_agree_with_gender():
    assert "pravé rameno" in ALIASES["V_194"]
    assert "pravá lopatka" in ALIASES["V_127"]
    assert "pravý členok" in ALIASES["V_34"]
    assert "ľavá dlaň" in ALIASES["V_143"]
    assert "pravá oblasť obličky" in ALIASES["V_113"]


def test_aliases_are_unique_across_options():
    counts = Counter(a for values in ALIASES.values() for a in values)
    assert [a for a, n in counts.items() if n > 1] == []
