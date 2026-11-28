"""Bodovanie: porovnanie s optimálnym postupom, ktorý vymyslelo AI.

  správna diagnóza                         500
  kroky oproti optimálnemu postupu     až  300   (rovnako krokov = 300, dvakrát viac = 150)
  cena oproti optimálnemu postupu      až  200
  rada od tímu doktorov                  −10 / −20 / −35 podľa úrovne (vysvetli / poraď / názor)
Pri nesprávnej diagnóze sa efektivita nepočíta (rýchlo a zle = 0).
"""

from __future__ import annotations

from .pripady import cena_postupu


def znamka(body: int) -> str:
    for hranica, z in ((900, "S"), (750, "A"), (600, "B"), (400, "C")):
        if body >= hranica:
            return z
    return "D"


def vypocitaj(spravne: bool, kroky: int, cena: int, trest_rad: int, opt_kroky: int, opt_cena: int) -> dict:
    """trest_rad = súčet trestných bodov za všetky porady (podľa úrovne)."""
    zaklad = 500 if spravne else 0
    krokove = round(300 * min(1.0, opt_kroky / max(kroky, 1))) if spravne else 0
    cenove = (200 if cena <= opt_cena else round(200 * opt_cena / cena)) if spravne else 0
    trest = trest_rad
    body = max(0, zaklad + krokove + cenove - trest)
    return {"body": body, "znamka": znamka(body), "rozpis": {
        "diagnoza": zaklad, "kroky": krokove, "cena": cenove, "rady": -trest}}


def skore_postupu(p: dict, ids: list[str], spravne: bool, trest_rad: int = 0) -> dict:
    """Skóre pre zoznam akcií (bez samotnej diagnózy)."""
    opt = p["optimalny_postup"]
    return vypocitaj(spravne, len(ids), cena_postupu(p, ids), trest_rad, len(opt), cena_postupu(p, opt))
