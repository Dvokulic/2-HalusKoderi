"""Loads patients (data/pacienti/*.json) and builds their public view for the player."""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

PRIECINOK = Path(__file__).resolve().parent.parent / "data" / "pacienti"
PRIECINOK_AI = Path(__file__).resolve().parent.parent / "data" / "ai"
TYPY_AKCII = ("otazka", "vysetrenie", "archiv")
CAS_OTAZKA = 3  # minutes per question asked to the patient

# team consultation: level -> (name, minutes, penalty points)
UROVNE_RADY = {
    1: ("Explain it to me", 5, 10),
    2: ("Advise me what to do next", 15, 20),
    3: ("Your opinion on the whole approach", 30, 35),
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
            pacienti[c.stem].update(nacitaj(c))  # data/ai/<id>.json takes priority (superova_cesta, optimalny_postup)
    return pacienti


def vsetky() -> dict[str, dict]:
    """All patients by id. Reloads whenever a file changes."""
    mtime_sum = sum(c.stat().st_mtime for c in PRIECINOK.glob("*.json")) + sum(c.stat().st_mtime for c in _ai_subory())
    return _vsetky_cache(mtime_sum)


def pacient(pid: str) -> dict:
    p = vsetky().get(pid)
    if not p:
        raise KeyError(f"Unknown patient: {pid}")
    return p


def akcia(p: dict, aid: str) -> tuple[str, dict]:
    """Returns (type, record) for a question or exam id."""
    for o in p["otazky"]:
        if o["id"] == aid:
            return "otazka", o
    for v in p["vysetrenia"]:
        if v["id"] == aid:
            return ("archiv" if v["miestnost"] == "archiv" else "vysetrenie"), v
    raise KeyError(f"Patient {p['id']} has no action {aid}")


def cena_postupu(p: dict, ids: list[str]) -> int:
    return sum(akcia(p, i)[1].get("cena", 0) for i in ids)


def cas_akcie(p: dict, aid: str) -> int:
    typ, z = akcia(p, aid)
    return CAS_OTAZKA if typ == "otazka" else z.get("cas", 5)


def cas_postupu(p: dict, ids: list[str]) -> int:
    return sum(cas_akcie(p, i) for i in ids)


def popis_akcie(p: dict, aid: str) -> str:
    typ, z = akcia(p, aid)
    return f"Question: {z['otazka']}" if typ == "otazka" else f"{'Archive' if typ == 'archiv' else 'Exam'}: {z['nazov']}"


def verejny_pohlad(p: dict) -> dict:
    """What the player may see from the start. No answers, results or truth."""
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
        # rival: only what they're doing and how close they are, not their diagnosis
        "super": [
            {"akcia": s["akcia"], "popis": s.get("popis", "The rival is making a diagnosis"), "istota": s.get("istota", 0)}
            for s in p["superova_cesta"]
        ],
    }


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))
