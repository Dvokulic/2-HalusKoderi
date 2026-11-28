"""Konzílium: Diagnostik → (Detektív → Skeptik) × kolá → Rozhodca.

Použitie:
    from konzilium.pipeline import nacitaj_pripad, konzilium
    vysledok = konzilium(nacitaj_pripad("data/cases/elektro-istic.json"), on_event=print)

on_event(krok: str, data: dict) dostane každý krok – UI ho zobrazuje naživo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from . import agents
from .llm import LLM

MAX_KOL = 3


def nacitaj_pripad(cesta: str | Path) -> dict:
    return json.loads(Path(cesta).read_text(encoding="utf-8"))


def pripady(priecinok: str | Path = "data/cases") -> list[dict]:
    return [nacitaj_pripad(p) for p in sorted(Path(priecinok).glob("*.json"))]


def _katalog(pripad: dict) -> str:
    """Zoznam zdrojov BEZ obsahu – agenti si musia vybrať, čo čítať."""
    return "\n".join(f"- [zdroj:{z['id']}] {z['nazov']}: {z['popis']}" for z in pripad["zdroje"])


def _obsah(pripad: dict, ids: list[str]) -> str:
    podla_id = {z["id"]: z for z in pripad["zdroje"]}
    casti = []
    for i in ids:
        if i in podla_id:
            z = podla_id[i]
            casti.append(f"### [zdroj:{i}] {z['nazov']}\n{z['obsah']}")
    return "\n\n".join(casti) or "(žiadny platný zdroj)"


def _uvod(pripad: dict) -> str:
    # POZOR: nikdy sem nedávať pripad["pravda"]
    return f"# PROBLÉM\n{pripad['nazov']}\n\n# PRÍZNAKY\n{pripad['symptomy']}\n\n# DOSTUPNÉ ZDROJE\n{_katalog(pripad)}"


def konzilium(pripad: dict, llm: LLM | None = None, on_event: Callable[[str, dict], None] | None = None) -> dict:
    llm = llm or LLM()
    emit = on_event or (lambda krok, data: None)
    uvod = _uvod(pripad)
    vsetky_ids = [z["id"] for z in pripad["zdroje"]]
    precitane: list[str] = []
    zaznam: list[dict] = []

    def krok(rola: str, system: str, user: str) -> dict:
        out = llm.json(rola, system, user)
        zaznam.append({"rola": rola, "vystup": out})
        emit(rola, out)
        return out

    # 1. Diagnostik: hypotézy
    diag = krok("diagnostik", agents.DIAGNOSTIK, uvod)
    hypotezy = diag.get("hypotezy", [])
    na_citanie = [i for i in diag.get("zdroje", []) if i in vsetky_ids] or vsetky_ids[:2]
    fakty: list[dict] = []
    namietky: list[dict] = []

    for kolo in range(1, MAX_KOL + 1):
        emit("kolo", {"kolo": kolo, "citam": na_citanie})
        precitane += [i for i in na_citanie if i not in precitane]

        # 2. Detektív: fakty a prepojenia
        det = krok("detektiv", agents.DETEKTIV,
                   f"{uvod}\n\n# HYPOTÉZY\n{json.dumps(hypotezy, ensure_ascii=False)}"
                   f"\n\n# DOTERAJŠIE FAKTY\n{json.dumps(fakty, ensure_ascii=False)}"
                   f"\n\n# OBSAH ZDROJOV\n{_obsah(pripad, precitane)}")
        fakty += det.get("fakty", [])
        if det.get("nova_hypoteza"):
            hypotezy.append(det["nova_hypoteza"])

        # 3. Skeptik: útok na najpravdepodobnejšiu hypotézu
        sk = krok("skeptik", agents.SKEPTIK,
                  f"{uvod}\n\n# HYPOTÉZY\n{json.dumps(hypotezy, ensure_ascii=False)}"
                  f"\n\n# FAKTY\n{json.dumps(fakty, ensure_ascii=False)}"
                  f"\n\n# PREPOJENIA OD DETEKTÍVA\n{json.dumps(det.get('prepojenia', []), ensure_ascii=False)}"
                  f"\n\n# PREČÍTANÉ ZDROJE\n{', '.join(precitane)}")
        namietky += sk.get("namietky", [])
        vyvratene = set(sk.get("vyvratene", []))
        for h in hypotezy:
            if h.get("id") in vyvratene:
                h["vyvratena"] = True

        neprecitane = [i for i in vsetky_ids if i not in precitane]
        ziadost = [i for i in sk.get("overit_zdroje", []) if i in neprecitane]
        if sk.get("hotovo") and not ziadost:
            break
        # ak skeptik nič nežiada, prečítame ďalšie neprečítané zdroje
        na_citanie = ziadost or neprecitane[:2]
        if not na_citanie:
            break

    # 4. Rozhodca: verdikt a reťaz dôkazov
    verdikt = krok("rozhodca", agents.ROZHODCA,
                   f"{uvod}\n\n# HYPOTÉZY\n{json.dumps(hypotezy, ensure_ascii=False)}"
                   f"\n\n# FAKTY\n{json.dumps(fakty, ensure_ascii=False)}"
                   f"\n\n# NÁMIETKY SKEPTIKA\n{json.dumps(namietky, ensure_ascii=False)}")
    return {"verdikt": verdikt, "hypotezy": hypotezy, "fakty": fakty,
            "precitane": precitane, "zaznam": zaznam}


def baseline(pripad: dict, llm: LLM | None = None) -> dict:
    """Jeden model, všetky dáta naraz – na porovnanie s konzíliom."""
    llm = llm or LLM()
    return llm.json("baseline", agents.BASELINE,
                    f"{_uvod(pripad)}\n\n# OBSAH ZDROJOV\n{_obsah(pripad, [z['id'] for z in pripad['zdroje']])}")
