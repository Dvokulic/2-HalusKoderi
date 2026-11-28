"""Presnosť systému (35 % hodnotenia): AI súper rieši všetkých pacientov naslepo.

    python -m hra.eval            # 1 beh
    python -m hra.eval --behy 3   # priemer z 3 behov (na čísla do pitchu)

Meria: koľko pacientov AI vyriešilo, za koľko krokov a za koľko € oproti optimu,
a či naletelo na falošnú stopu. K tomu štatistiky hráčov z vysledky/hraci.jsonl.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .autopilot import zahraj_supera
from .llm import LLM
from .pripady import cena_postupu, vsetky
from .server import statistiky

VYSLEDKY = Path(__file__).resolve().parent.parent / "vysledky"


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows konzola (cp1252) inak spadne na ✅/❌/⚠️
    ap = argparse.ArgumentParser()
    ap.add_argument("--behy", type=int, default=1)
    a = ap.parse_args()
    llm = LLM()
    if llm.mock:
        print("⚠️  MOCK režim: hodnotím ručne zadané súperove cesty, nie živé AI.\n")

    riadky = []
    for beh in range(a.behy):
        for pid, p in vsetky().items():
            cesta = p["superova_cesta"] if llm.mock else zahraj_supera(p, llm)
            akcie = [c["id"] for c in cesta if c["akcia"] != "diagnoza"]
            falosne = {v["id"] for v in p["vysetrenia"] if v.get("falosna_stopa")}
            riadky.append({
                "beh": beh, "id": pid, "spravne": bool(cesta[-1].get("spravne")),
                "kroky": len(akcie), "opt_kroky": len(p["optimalny_postup"]),
                "cena": cena_postupu(p, akcie), "opt_cena": cena_postupu(p, p["optimalny_postup"]),
                "falosne_stopy": len(falosne & set(akcie)),
            })
            r = riadky[-1]
            print(f"{pid:<22} {'✅' if r['spravne'] else '❌'}  kroky {r['kroky']}/{r['opt_kroky']} opt"
                  f"  cena {r['cena']}/{r['opt_cena']} €  falošné stopy: {r['falosne_stopy']}")

    n = len(riadky)
    ok = sum(r["spravne"] for r in riadky)
    print(f"\nAI súper: {ok}/{n} správne ({100 * ok // max(n, 1)} %)")
    print(f"Priemerne krokov: {sum(r['kroky'] for r in riadky) / n:.1f} (optimum {sum(r['opt_kroky'] for r in riadky) / n:.1f})")

    s = statistiky()
    f = lambda x: "–" if x is None else f"{x} %"  # noqa: E731
    if s["hier"]:
        print(f"\nHráči: {s['hier']} hier, správne {f(s['spravne_pct'])}, "
              f"s tímom {f(s['s_timom_pct'])} vs. bez tímu {f(s['bez_timu_pct'])}, "
              f"naleteli na falošnú stopu {f(s['falosna_stopa_pct'])}")

    VYSLEDKY.mkdir(exist_ok=True)
    out = VYSLEDKY / f"eval-{datetime.now():%H%M}.json"
    out.write_text(json.dumps({"ai": riadky, "hraci": s}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nUložené: {out.relative_to(VYSLEDKY.parent)}")


if __name__ == "__main__":
    main()
