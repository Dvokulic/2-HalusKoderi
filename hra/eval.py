"""System accuracy (35% of scoring): the AI rival solves all patients blind.

    python -m hra.eval            # 1 run
    python -m hra.eval --behy 3   # average over 3 runs (for pitch numbers)

Measures: how many patients the AI solved, in how many steps and for how much money vs. the
optimum, and whether it fell for a false lead. Plus player stats from vysledky/hraci.jsonl.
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
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console (cp1252) would otherwise crash on ✅/❌/⚠️
    ap = argparse.ArgumentParser()
    ap.add_argument("--behy", type=int, default=1)
    a = ap.parse_args()
    llm = LLM()
    if llm.mock:
        print("⚠️  MOCK mode: evaluating the manually-set rival paths, not a live AI.\n")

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
            print(f"{pid:<22} {'✅' if r['spravne'] else '❌'}  steps {r['kroky']}/{r['opt_kroky']} opt"
                  f"  cost {r['cena']}/{r['opt_cena']} €  false leads: {r['falosne_stopy']}")

    n = len(riadky)
    ok = sum(r["spravne"] for r in riadky)
    print(f"\nAI rival: {ok}/{n} correct ({100 * ok // max(n, 1)} %)")
    print(f"Average steps: {sum(r['kroky'] for r in riadky) / n:.1f} (optimum {sum(r['opt_kroky'] for r in riadky) / n:.1f})")

    s = statistiky()
    f = lambda x: "–" if x is None else f"{x} %"  # noqa: E731
    if s["hier"]:
        print(f"\nPlayers: {s['hier']} games, correct {f(s['spravne_pct'])}, "
              f"with team {f(s['s_timom_pct'])} vs. without team {f(s['bez_timu_pct'])}, "
              f"fell for the false lead {f(s['falosna_stopa_pct'])}")

    VYSLEDKY.mkdir(exist_ok=True)
    out = VYSLEDKY / f"eval-{datetime.now():%H%M}.json"
    out.write_text(json.dumps({"ai": riadky, "hraci": s}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved: {out.relative_to(VYSLEDKY.parent)}")


if __name__ == "__main__":
    main()
