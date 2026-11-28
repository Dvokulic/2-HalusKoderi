"""Načítanie pacientov (data/pacienti/*.json) a ich verejný pohľad pre hráča."""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

PRIECINOK = Path(__file__).resolve().parent.parent / "data" / "pacienti"
PRIECINOK_AI = Path(__file__).resolve().parent.parent / "data" / "ai"
TYPY_AKCII = ("otazka", "vysetrenie", "archiv")
CAS_OTAZKA = 3  # minúty na jednu otázku pacientovi

# porada s tímom: úroveň → (názov, minúty, trestné body)
UROVNE_RADY = {
    1: ("Vysvetli mi to", 5, 10),
    2: ("Poraď mi, čo ďalej", 15, 20),
    3: ("Tvoj názor na celý postup", 30, 35),
}


def nacitaj(cesta: str | Path) -> dict:
    return json.loads(Path(cesta).read_text(encoding="utf-8"))


def _ai_subory() -> list[Path]:
    return sorted(PRIECINOK_AI.glob("*.json")) if PRIECINOK_AI.is_dir() else []


@lru_cache(maxsize=1)
def _vsetky_cache(mtime_sum: float) -> dict[str, dict]:
    pacienti = {p["id"]: p for p in (nacitaj(c) for c in sorted(PRIECINOK.glob("*.json")))}
    for c in _ai_subory():
        if c.stem in pacienti:
            pacienti[c.stem].update(nacitaj(c))  # data/ai/<id>.json má prednosť (superova_cesta, optimalny_postup)
    return pacienti


def vsetky() -> dict[str, dict]:
    """Všetci pacienti podľa id. Znovu načíta, keď sa súbor zmení."""
    mtime_sum = sum(c.stat().st_mtime for c in PRIECINOK.glob("*.json")) + sum(c.stat().st_mtime for c in _ai_subory())
    return _vsetky_cache(mtime_sum)


def pacient(pid: str) -> dict:
    p = vsetky().get(pid)
    if not p:
        raise KeyError(f"Neznámy pacient: {pid}")
    return p


def akcia(p: dict, aid: str) -> tuple[str, dict]:
    """Vráti (typ, záznam) pre id otázky alebo vyšetrenia."""
    for o in p["otazky"]:
        if o["id"] == aid:
            return "otazka", o
    for v in p["vysetrenia"]:
        if v["id"] == aid:
            return ("archiv" if v["miestnost"] == "archiv" else "vysetrenie"), v
    raise KeyError(f"Pacient {p['id']} nemá akciu {aid}")


def cena_postupu(p: dict, ids: list[str]) -> int:
    return sum(akcia(p, i)[1].get("cena", 0) for i in ids)


def cas_akcie(p: dict, aid: str) -> int:
    typ, z = akcia(p, aid)
    return CAS_OTAZKA if typ == "otazka" else z.get("cas", 5)


def cas_postupu(p: dict, ids: list[str]) -> int:
    return sum(cas_akcie(p, i) for i in ids)


def popis_akcie(p: dict, aid: str) -> str:
    typ, z = akcia(p, aid)
    return f"Otázka: {z['otazka']}" if typ == "otazka" else f"{'Archív' if typ == 'archiv' else 'Vyšetrenie'}: {z['nazov']}"


def verejny_pohlad(p: dict) -> dict:
    """Čo smie hráč vidieť na začiatku. Žiadne odpovede, výsledky ani pravda."""
    return {
        "id": p["id"],
        "nazov": p["nazov"],
        "domena": p["domena"],
        "cas_limit": p.get("cas_limit", 120),
        "cas_otazka": CAS_OTAZKA,
        "urovne_rady": {u: {"nazov": n, "cas": c, "body": b} for u, (n, c, b) in UROVNE_RADY.items()},
        "pacient": p["pacient"],
        "otazky": [{"id": o["id"], "otazka": o["otazka"]} for o in p["otazky"]],
        "vysetrenia": [
            {**{k: v[k] for k in ("id", "nazov", "miestnost", "cena", "popis")},
             "cas": v.get("cas", 5), **({"prop": v["prop"]} if "prop" in v else {})}
            for v in p["vysetrenia"]
        ],
        # súper: len čo robí a ako blízko je, nie jeho diagnóza
        "super": [
            {"akcia": s["akcia"], "popis": s.get("popis", "Súper stanovuje diagnózu"), "istota": s.get("istota", 0)}
            for s in p["superova_cesta"]
        ],
    }


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))
