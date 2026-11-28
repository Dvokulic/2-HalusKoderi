"""Scoring: comparison against the optimal approach the AI came up with.

  correct diagnosis                        500
  steps vs. the optimal approach       up to 300   (same number of steps = 300, twice as many = 150)
  cost vs. the optimal approach        up to 200
  team advice                            -10 / -20 / -35 by level (explain / advise / opinion)
Efficiency doesn't count on a wrong diagnosis (fast and wrong = 0).
"""

from __future__ import annotations

from .pripady import cena_postupu


def znamka(body: int) -> str:
    for hranica, z in ((900, "S"), (750, "A"), (600, "B"), (400, "C")):
        if body >= hranica:
            return z
    return "D"


def vypocitaj(spravne: bool, kroky: int, cena: int, trest_rad: int, opt_kroky: int, opt_cena: int) -> dict:
    """trest_rad = sum of penalty points for all consultations (by level)."""
    zaklad = 500 if spravne else 0
    krokove = round(300 * min(1.0, opt_kroky / max(kroky, 1))) if spravne else 0
    cenove = (200 if cena <= opt_cena else round(200 * opt_cena / cena)) if spravne else 0
    trest = trest_rad
    body = max(0, zaklad + krokove + cenove - trest)
    return {"body": body, "znamka": znamka(body), "rozpis": {
        "diagnoza": zaklad, "kroky": krokove, "cena": cenove, "rady": -trest}}


def skore_postupu(p: dict, ids: list[str], spravne: bool, trest_rad: int = 0) -> dict:
    """Score for a list of actions (excluding the diagnosis itself)."""
    opt = p["optimalny_postup"]
    return vypocitaj(spravne, len(ids), cena_postupu(p, ids), trest_rad, len(opt), cena_postupu(p, opt))
