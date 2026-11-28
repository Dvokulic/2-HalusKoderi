"""AI súper (druhá nemocnica) a AI návrh optimálneho postupu.

    python -m hra.autopilot              # prepočíta súperove cesty aj optimálne postupy
    python -m hra.autopilot --len-super  # len súperove cesty

Výsledok sa uloží do data/ai/<id>.json (superova_cesta, optimalny_postup), nie do data/pacienti/ –
Patrikove súbory tak zostávajú nedotknuté a bez konfliktov. hra/pripady.py pri načítaní pacienta
tieto hodnoty použije, ak pre neho data/ai/<id>.json existuje, inak použije to, čo je v pacientovi.
Bez API kľúča sa nič neprepíše.

- SÚPER nepozná pravdu: postupuje krok po kroku ako hráč (otázka / vyšetrenie / archív)
  a sám rozhodne, kedy stanoviť diagnózu. Toto je meranie presnosti systému (35 %).
- OPTIMUM pozná pravdu (je to "autor prípadu"): vyberie najmenší a najlacnejší súbor akcií,
  ktorý stačí na odlíšenie skutočnej príčiny od falošnej stopy. Potom sa OVERÍ: súper dostane
  iba tieto výsledky a musí trafiť správnu diagnózu.
"""

from __future__ import annotations

import argparse
import json
import sys

from .ai import _zistene, posud_diagnozu
from .llm import LLM
from .pripady import PRIECINOK_AI, akcia, popis_akcie, vsetky

MAX_KROKOV = 8

SUPER_SYSTEM = """Si primár súperovej nemocnice v diagnostickej hre. Pacientom môže byť človek,
server, rozvádzač alebo čokoľvek. Postupuješ po krokoch: v každom kroku urob JEDNU akciu.
Šetri kroky aj peniaze, ale nenaleť na zrejmé vysvetlenie (sprievod pacienta sa často mýli).
Keď si si istý, stanov diagnózu (konkrétny mechanizmus príčiny).
Vráť JSON: {"akcia": "otazka|vysetrenie|archiv|diagnoza", "id": "id akcie alebo null",
"hypoteza": "tvoja aktuálna najpravdepodobnejšia príčina", "istota": 0.0-1.0,
"diagnoza": "text diagnózy, len ak akcia=diagnoza", "popis": "krátko čo robíš, 3. osoba, napr. Súper robí termovíziu"}"""
# Pozn.: "popis" od modelu sa do hry NEPOUŽÍVA (pozri _popis_kroku) – ide do hry PRED vyšetrením
# hráčom a voľný text modelu by mohol nechtiac prezradiť príčinu. Pole v odpovedi ostáva
# len informačné/pre ďalší vývoj.

OPTIMUM_SYSTEM = """Si autor diagnostického prípadu a poznáš skutočnú príčinu. Navrhni NAJRÝCHLEJŠÍ
postup, ktorým by excelentný diagnostik prišiel na pravdu: najmenší počet akcií (a pri rovnakom
počte najlacnejší), ktorý stačí na jednoznačné odlíšenie skutočnej príčiny od falošnej stopy.
Vráť JSON: {"postup": ["id", ...], "zdovodnenie": "prečo práve tieto kroky, 2 vety"}"""


def _ponuka(p: dict, videne: list[str]) -> str:
    riadky = []
    for o in p["otazky"]:
        if o["id"] not in videne:
            riadky.append(f"- otazka [{o['id']}] {o['otazka']}")
    for v in p["vysetrenia"]:
        if v["id"] not in videne:
            typ = "archiv" if v["miestnost"] == "archiv" else "vysetrenie"
            riadky.append(f"- {typ} [{v['id']}] {v['nazov']} ({v['cena']} €): {v['popis']}")
    return "\n".join(riadky)


def _popis_kroku(p: dict, aid: str) -> str:
    """Popis kroku, ktorý ide do verejného pohľadu PRED tým, ako hráč čokoľvek vyšetrí.
    Zámerne NEPOUŽÍVA voľný text modelu (ten môže nechtiac prezradiť príčinu) – vychádza
    len z už verejných dát akcie (názov otázky/vyšetrenia), nič viac."""
    return f"Súper: {popis_akcie(p, aid)}"


def _uvod(p: dict) -> str:
    pac = p["pacient"]
    return (f"PACIENT: {pac['meno']} ({pac['typ']})\nÚVOD: {pac['uvod']}\nKARTA: {'; '.join(pac['karta'])}\n"
            f"SPRIEVOD: {pac.get('sprievod', '')}")


def zahraj_supera(p: dict, llm: LLM, len_z: list[str] | None = None) -> list[dict]:
    """Súper rieši prípad krok po kroku. len_z = obmedzí dostupné akcie (na overenie optima)."""
    videne: list[str] = []
    cesta: list[dict] = []
    povolene = set(len_z) if len_z is not None else None
    for _ in range(MAX_KROKOV + 1):
        ponuka = _ponuka(p, videne) if povolene is None else "\n".join(
            r for r in _ponuka(p, videne).splitlines() if r.split("[")[1].split("]")[0] in povolene)
        posledny = len(cesta) >= MAX_KROKOV or not ponuka
        user = (f"{_uvod(p)}\n\nZISTENÉ:\n{_zistene(p, videne)}\n\nDOSTUPNÉ AKCIE:\n{ponuka or '(žiadne)'}"
                + ("\n\nUž nemáš ďalšie kroky: TERAZ stanov diagnózu." if posledny else ""))
        out = llm.json("super", SUPER_SYSTEM, user, 0.2)
        if out.get("akcia") == "diagnoza" or posledny:
            text = out.get("diagnoza") or out.get("hypoteza", "")
            spravne = posud_diagnozu(p, text, llm)["spravne"]
            cesta.append({"akcia": "diagnoza", "text": text, "spravne": spravne,
                          "istota": 1.0 if spravne else 0.3, "popis": "Súper stanovuje diagnózu"})
            return cesta
        aid = out.get("id")
        try:
            typ, _ = akcia(p, aid)
        except KeyError:
            continue  # neplatná akcia, model to skúsi znova
        if aid in videne:
            continue
        videne.append(aid)
        # istota smerom k PRAVDE (na ukazovateľ v hre): ak hypotéza sedí, berieme jeho istotu
        hyp_ok = posud_diagnozu(p, out.get("hypoteza", ""), llm)["spravne"]
        ist = float(out.get("istota", 0.3))
        cesta.append({"akcia": typ, "id": aid, "popis": _popis_kroku(p, aid),
                      "istota": round(ist if hyp_ok else min(ist, 0.3) * 0.5, 2)})
    return cesta


def navrhni_optimum(p: dict, llm: LLM) -> dict:
    vsetko = _zistene(p, [a["id"] for a in p["otazky"] + p["vysetrenia"]])
    ceny = "\n".join(f"- [{v['id']}] {v['nazov']}: {v['cena']} €" for v in p["vysetrenia"])
    otazky = "\n".join(f"- [{o['id']}] {o['otazka']} (zadarmo)" for o in p["otazky"])
    out = llm.json("optimum", OPTIMUM_SYSTEM,
                   f"{_uvod(p)}\n\nSKUTOČNÁ PRÍČINA: {p['pravda']['pricina']}\nFALOŠNÁ STOPA: {p['pravda']['falosna_stopa']}"
                   f"\n\nVŠETKY AKCIE A ICH VÝSLEDKY:\n{vsetko}\n\nOTÁZKY:\n{otazky}\nVYŠETRENIA:\n{ceny}", 0.0)
    platne = {a["id"] for a in p["otazky"] + p["vysetrenia"]}
    postup = [i for i in out.get("postup", []) if i in platne]
    # overenie: súper s prístupom IBA k týmto akciám musí trafiť
    overenie = zahraj_supera(p, llm, len_z=postup)
    return {"postup": postup, "zdovodnenie": out.get("zdovodnenie", ""), "overene": overenie[-1]["spravne"]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows konzola (cp1252) inak spadne na ✅/❌
    ap = argparse.ArgumentParser()
    ap.add_argument("--len-super", action="store_true")
    a = ap.parse_args()
    llm = LLM()
    if llm.mock:
        print("⚠️  MOCK režim (chýba LLM_API_KEY). Súbory nemením, v hre ostávajú ručne zadané cesty.")
        return
    PRIECINOK_AI.mkdir(parents=True, exist_ok=True)
    for pid, p in vsetky().items():
        print(f"\n=== {pid} ===")
        ai_subor = PRIECINOK_AI / f"{pid}.json"
        vysledok = json.loads(ai_subor.read_text(encoding="utf-8")) if ai_subor.exists() else {}
        if not a.len_super:
            opt = navrhni_optimum(p, llm)
            print(f"optimum: {opt['postup']} | overené: {'✅' if opt['overene'] else '❌'} | {opt['zdovodnenie']}")
            if opt["overene"] and opt["postup"]:
                vysledok["optimalny_postup"] = opt["postup"]
        cesta = zahraj_supera(p, llm)
        print(f"súper: {[c.get('id', 'DIAGNÓZA') for c in cesta]} | správne: {'✅' if cesta[-1]['spravne'] else '❌'}")
        vysledok["superova_cesta"] = cesta
        ai_subor.write_text(json.dumps(vysledok, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nUložené do data/ai/. Commitni zmeny.")


if __name__ == "__main__":
    main()
