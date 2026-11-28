"""Pre-fetched source corpus for HPO-only rare diseases (Patrik, role data). PLAN.md section 10, layer 3.

The LLM may write a short summary for a rare_watch entry with source "hpo" ONLY from this stored, cited text,
never from a live web call or from memory. Every entry keeps its Orphanet source_url.

Input (git-ignored): data/ddxplus/raw/hpo/en_product1.xml
  https://www.orphadata.com/data/xml/en_product1.xml  (Orphanet "Rare diseases and alignment with terminologies",
  includes the disease definitions; CC BY 4.0)
Output: data/hpo/summaries.json
  {"_meta": {source, license, orphadata_date, attribution},
   "ORPHA:<code>": {"definition_en": str, "source_url": str}}
Only diseases present in data/hpo/diseases.json are kept.
Run: python scripts/data_hpo_summaries.py   (after scripts/data_hpo.py)
"""

from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "ddxplus" / "raw" / "hpo" / "en_product1.xml"
HPO = ROOT / "data" / "hpo"


def clean(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", "", text)  # Orphanet marks Latin terms with <i>…</i>
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    wanted = {d["id"] for d in json.loads((HPO / "diseases.json").read_text(encoding="utf-8"))}
    root = ET.parse(RAW).getroot()
    out = {}
    for d in root.iter("Disorder"):
        code = d.findtext("OrphaCode")
        did = f"ORPHA:{code}"
        if did not in wanted:
            continue
        for section in d.iter("TextSection"):
            if section.findtext("TextSectionType/Name") == "Definition":
                text = clean(section.findtext("Contents"))
                if text:
                    out[did] = {"definition_en": text,
                                "source_url": f"https://www.orpha.net/en/disease/detail/{code}"}
                break
    meta = {"source": "Orphanet, Orphadata en_product1.xml (disease definitions)",
            "license": "CC BY 4.0, https://creativecommons.org/licenses/by/4.0/",
            "orphadata_date": root.get("date"),
            "attribution": "Orphanet: an online rare disease and orphan drug data base. © INSERM 1999. "
                           "Available on https://www.orpha.net",
            "use": "Layer 3 (PLAN.md section 10): the LLM may summarise ONLY this text, keep source_url, "
                   "label it 'AI summary from Orphanet - for your doctor to confirm'."}
    data = {"_meta": meta, **dict(sorted(out.items(), key=lambda kv: int(kv[0].split(":")[1])))}
    (HPO / "summaries.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"definitions for {len(out)} of {len(wanted)} HPO diseases (orphadata {root.get('date')})")


if __name__ == "__main__":
    main()
