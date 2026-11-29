"""Slovak aliases for left/right answer options, so typed answers like "pravé rameno" match "rameno (vpravo)" (Patrik).

Tomas's typed-answer matcher (app/main.py match_option_labels) already turns English "shoulder(R)" into "right shoulder",
but Slovak adjectives agree with the noun's gender (pravé rameno, pravá lopatka, pravý členok), so we list them as data.
Writes data/curated/option_aliases_sk.json: {"V_194": ["pravé rameno", "rameno vpravo", "vpravo rameno"], ...}
Run: python scripts/data_option_aliases.py
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "curated" / "translations_sk.json"
OUT = ROOT / "data" / "curated" / "option_aliases_sk.json"

SIDES = {"(vpravo)": {"f": "pravá", "m": "pravý", "n": "pravé", "word": "vpravo"},
         "(vľavo)": {"f": "ľavá", "m": "ľavý", "n": "ľavé", "word": "vľavo"}}
# nouns whose gender the ending rule gets wrong
GENDER = {"dlaň": "f", "oblasť": "f", "červeň": "f", "lakeť": "m", "prs": "m", "palec": "m", "spánok": "m", "zadok": "m", "bok": "m",
          "semenník": "m", "kútik": "m", "prst": "m", "prstenník": "m", "malíček": "m", "ukazovák": "m",
          "prostredník": "m", "biceps": "m", "triceps": "m", "členok": "m", "priehlavok": "m", "chrbát": "m"}


def gender(phrase: str) -> str:
    first = phrase.split()[0]
    if first in GENDER:
        return GENDER[first]
    if first.endswith("á"):
        return "f"
    if first.endswith("ý"):
        return "m"
    if first.endswith("é"):
        return "n"  # also plural (dolné zuby, malé pysky): the plural adjective "pravé" has the same form
    if first.endswith("a"):
        return "f"
    if first.endswith(("o", "e")):
        return "n"
    return "m"


def main() -> None:
    values = json.loads(SRC.read_text(encoding="utf-8"))["values"]
    out = {}
    for vid, label in values.items():
        for marker, forms in SIDES.items():
            if label.endswith(marker):
                base = label[: -len(marker)].strip()
                adj = forms[gender(base)]
                out[vid] = [f"{adj} {base}", f"{base} {forms['word']}", f"{forms['word']} {base}"]
    dup = [a for a, n in Counter(a for v in out.values() for a in v).items() if n > 1]
    assert not dup, dup
    data = dict(sorted(out.items(), key=lambda kv: int(kv[0].split("_")[1])))
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(data)} options")


if __name__ == "__main__":
    main()
