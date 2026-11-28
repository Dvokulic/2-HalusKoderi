"""AI rival (the other hospital) and the AI-proposed optimal approach.

    python -m hra.autopilot              # recomputes both the rival's paths and the optimal approaches
    python -m hra.autopilot --len-super  # only the rival's paths

The result is saved to data/ai/<id>.json (superova_cesta, optimalny_postup), not to data/pacienti/ -
Patrik's files stay untouched and conflict-free. hra/pripady.py uses these values when loading a
patient if data/ai/<id>.json exists for it, otherwise it uses what's in the patient file.
Without an API key, nothing gets overwritten.

- The RIVAL doesn't know the truth: it proceeds step by step like the player (question / exam / archive)
  and decides on its own when to make a diagnosis. This measures the system's accuracy (35%).
- OPTIMUM knows the truth (it's the "case author"): it picks the smallest and cheapest set of actions
  that's enough to tell the real cause apart from the false lead. It's then VERIFIED: the rival gets
  only these results and must land on the correct diagnosis.
"""

from __future__ import annotations

import argparse
import json
import sys

from .ai import _zistene, posud_diagnozu
from .llm import LLM
from .pripady import PRIECINOK_AI, akcia, popis_akcie, vsetky

MAX_KROKOV = 8

SUPER_SYSTEM = """You are the head doctor of the rival hospital in a diagnostic game. The patient can be human,
a server, a switchboard, or anything else. You proceed step by step: take ONE action per step.
Save steps and money, but don't fall for the obvious explanation (the patient's escort is often wrong).
Once you're sure, make a diagnosis (a specific mechanism for the cause).
Return JSON: {"akcia": "otazka|vysetrenie|archiv|diagnoza", "id": "action id or null",
"hypoteza": "your current most likely cause", "istota": 0.0-1.0,
"diagnoza": "diagnosis text, only if akcia=diagnoza", "popis": "briefly what you're doing, 3rd person, e.g. The rival runs a thermal scan"}"""
# Note: the model's "popis" is NOT used in the game (see _popis_kroku) - it goes to the player
# BEFORE they examine anything, and free-form model text could accidentally reveal the cause.
# The field stays in the response for information / future use only.

OPTIMUM_SYSTEM = """You are the author of the diagnostic case and you know the true cause. Propose the FASTEST
approach by which an excellent diagnostician would arrive at the truth: the smallest number of actions
(and, for a tie, the cheapest) that's enough to clearly tell the true cause apart from the false lead.
Return JSON: {"postup": ["id", ...], "zdovodnenie": "why exactly these steps, 2 sentences"}"""


def _ponuka(p: dict, videne: list[str]) -> str:
    riadky = []
    for o in p["otazky"]:
        if o["id"] not in videne:
            riadky.append(f"- question [{o['id']}] {o['otazka']}")
    for v in p["vysetrenia"]:
        if v["id"] not in videne:
            typ = "archiv" if v["miestnost"] == "archiv" else "vysetrenie"
            riadky.append(f"- {typ} [{v['id']}] {v['nazov']} ({v['cena']} €): {v['popis']}")
    return "\n".join(riadky)


def _popis_kroku(p: dict, aid: str) -> str:
    """Step description shown to the player's public view BEFORE they examine anything.
    Deliberately does NOT use the model's free-form text (it could accidentally reveal the
    cause) - it's built only from the action's already-public data (question/exam name), nothing more."""
    return f"Rival: {popis_akcie(p, aid)}"


def _uvod(p: dict) -> str:
    pac = p["pacient"]
    return (f"PATIENT: {pac['meno']} ({pac['typ']})\nINTRO: {pac['uvod']}\nCHART: {'; '.join(pac['karta'])}\n"
            f"ESCORT: {pac.get('sprievod', '')}")


def zahraj_supera(p: dict, llm: LLM, len_z: list[str] | None = None) -> list[dict]:
    """The rival solves the case step by step. len_z = restricts the available actions (used to verify the optimum)."""
    videne: list[str] = []
    cesta: list[dict] = []
    povolene = set(len_z) if len_z is not None else None
    for _ in range(MAX_KROKOV + 1):
        ponuka = _ponuka(p, videne) if povolene is None else "\n".join(
            r for r in _ponuka(p, videne).splitlines() if r.split("[")[1].split("]")[0] in povolene)
        posledny = len(cesta) >= MAX_KROKOV or not ponuka
        user = (f"{_uvod(p)}\n\nFOUND SO FAR:\n{_zistene(p, videne)}\n\nAVAILABLE ACTIONS:\n{ponuka or '(none)'}"
                + ("\n\nYou have no more steps left: make a diagnosis NOW." if posledny else ""))
        out = llm.json("super", SUPER_SYSTEM, user, 0.2)
        if out.get("akcia") == "diagnoza" or posledny:
            text = out.get("diagnoza") or out.get("hypoteza", "")
            spravne = posud_diagnozu(p, text, llm)["spravne"]
            cesta.append({"akcia": "diagnoza", "text": text, "spravne": spravne,
                          "istota": 1.0 if spravne else 0.3, "popis": "The rival is making a diagnosis"})
            return cesta
        aid = out.get("id")
        try:
            typ, _ = akcia(p, aid)
        except KeyError:
            continue  # invalid action, the model will try again
        if aid in videne:
            continue
        videne.append(aid)
        # confidence toward the TRUTH (for the in-game indicator): if the hypothesis is right, use its confidence
        hyp_ok = posud_diagnozu(p, out.get("hypoteza", ""), llm)["spravne"]
        ist = float(out.get("istota", 0.3))
        cesta.append({"akcia": typ, "id": aid, "popis": _popis_kroku(p, aid),
                      "istota": round(ist if hyp_ok else min(ist, 0.3) * 0.5, 2)})
    return cesta


def navrhni_optimum(p: dict, llm: LLM) -> dict:
    vsetko = _zistene(p, [a["id"] for a in p["otazky"] + p["vysetrenia"]])
    ceny = "\n".join(f"- [{v['id']}] {v['nazov']}: {v['cena']} €" for v in p["vysetrenia"])
    otazky = "\n".join(f"- [{o['id']}] {o['otazka']} (free)" for o in p["otazky"])
    out = llm.json("optimum", OPTIMUM_SYSTEM,
                   f"{_uvod(p)}\n\nTRUE CAUSE: {p['pravda']['pricina']}\nFALSE LEAD: {p['pravda']['falosna_stopa']}"
                   f"\n\nALL ACTIONS AND THEIR RESULTS:\n{vsetko}\n\nQUESTIONS:\n{otazky}\nEXAMS:\n{ceny}", 0.0)
    platne = {a["id"] for a in p["otazky"] + p["vysetrenia"]}
    postup = [i for i in out.get("postup", []) if i in platne]
    # verification: a rival with access ONLY to these actions must get it right
    overenie = zahraj_supera(p, llm, len_z=postup)
    return {"postup": postup, "zdovodnenie": out.get("zdovodnenie", ""), "overene": overenie[-1]["spravne"]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows konzola (cp1252) inak spadne na ✅/❌
    ap = argparse.ArgumentParser()
    ap.add_argument("--len-super", action="store_true")
    a = ap.parse_args()
    llm = LLM()
    if llm.mock:
        print("⚠️  MOCK mode (LLM_API_KEY missing). Not touching any files, the game keeps the manually-set paths.")
        return
    PRIECINOK_AI.mkdir(parents=True, exist_ok=True)
    for pid, p in vsetky().items():
        print(f"\n=== {pid} ===")
        ai_subor = PRIECINOK_AI / f"{pid}.json"
        vysledok = json.loads(ai_subor.read_text(encoding="utf-8")) if ai_subor.exists() else {}
        if not a.len_super:
            opt = navrhni_optimum(p, llm)
            print(f"optimum: {opt['postup']} | verified: {'✅' if opt['overene'] else '❌'} | {opt['zdovodnenie']}")
            if opt["overene"] and opt["postup"]:
                vysledok["optimalny_postup"] = opt["postup"]
        cesta = zahraj_supera(p, llm)
        print(f"rival: {[c.get('id', 'DIAGNOSIS') for c in cesta]} | correct: {'✅' if cesta[-1]['spravne'] else '❌'}")
        vysledok["superova_cesta"] = cesta
        ai_subor.write_text(json.dumps(vysledok, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nSaved to data/ai/. Commit the changes.")


if __name__ == "__main__":
    main()
