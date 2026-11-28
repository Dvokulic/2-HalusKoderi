"""Meranie presnosti: konzílium vs. jeden model (baseline) na všetkých prípadoch.

    python -m konzilium.eval            # všetky prípady v data/cases
    python -m konzilium.eval --bez-baseline

Zhoda sa určuje kľúčovými slovami z pripad["pravda"]["kluc_slova"]
a navyše LLM sudcom (ak nie je mock režim). Toto je číslo do prezentácie
(35 % hodnotenia = presnosť v hľadaní skrytej príčiny).
"""

from __future__ import annotations

import argparse
import json
import unicodedata

from . import agents
from .llm import LLM
from .pipeline import baseline, konzilium, pripady


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def zhoda(pripad: dict, pricina: str, llm: LLM) -> bool:
    p = _norm(pricina or "")
    klucove = any(_norm(k) in p for k in pripad["pravda"]["kluc_slova"])
    if llm.mock:
        return klucove
    sudca = llm.json("sudca", agents.SUDCA,
                     f"Skutočná príčina: {pripad['pravda']['pricina']}\nNavrhnutá príčina: {pricina}")
    return bool(sudca.get("zhoda")) or klucove


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--priecinok", default="data/cases")
    ap.add_argument("--bez-baseline", action="store_true")
    a = ap.parse_args()

    llm = LLM()
    if llm.mock:
        print("⚠️  MOCK režim (chýba LLM_API_KEY) – čísla nič neznamenajú.\n")
    vysledky = []
    for p in pripady(a.priecinok):
        k = konzilium(p, llm)["verdikt"].get("pricina", "")
        r = {"id": p["id"], "konzilium": zhoda(p, k, llm), "konzilium_pricina": k}
        if not a.bez_baseline:
            b = baseline(p, llm).get("pricina", "")
            r.update({"baseline": zhoda(p, b, llm), "baseline_pricina": b})
        vysledky.append(r)
        print(f"{p['id']:<28} konzílium {'✅' if r['konzilium'] else '❌'}"
              + ("" if a.bez_baseline else f"   baseline {'✅' if r['baseline'] else '❌'}"))

    n = len(vysledky)
    print(f"\nKonzílium: {sum(r['konzilium'] for r in vysledky)}/{n}")
    if not a.bez_baseline:
        print(f"Baseline:  {sum(r['baseline'] for r in vysledky)}/{n}")
    with open("eval_vysledky.json", "w", encoding="utf-8") as f:
        json.dump(vysledky, f, ensure_ascii=False, indent=2)
    print("Detail: eval_vysledky.json")


if __name__ == "__main__":
    main()
