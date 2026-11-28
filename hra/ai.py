"""AI postavy v hre: pacient, tím doktorov a sudca diagnózy.

Pravidlo: pacient ani tím NIKDY nedostanú p["pravda"] (kontroluje test).
Bez API kľúča (mock) beží deterministická náhradná logika.
"""

from __future__ import annotations

import json
import random
from functools import lru_cache
from pathlib import Path

from .llm import LLM
from .pripady import akcia, norm

HLASKY = Path(__file__).resolve().parent.parent / "web" / "texty" / "hlasky.json"


@lru_cache(maxsize=1)
def _hlasky() -> dict:
    return json.loads(HLASKY.read_text(encoding="utf-8")) if HLASKY.exists() else {}

# ------------------------------------------------------------------ pacient

PACIENT_SYSTEM = """Hráš pacienta v hre o diagnostike. Pacientom môže byť človek, server,
elektrický rozvádzač, bankový účet... Hovor v prvej osobe, v štýle svojej postavy,
po slovensky, najviac 2 vety.
Vieš IBA to, čo je v tvojej karte a v tvojich odpovediach nižšie. Ak sa ťa pýtajú
na niečo, čo tam nie je, povedz, že nevieš alebo si nepamätáš. Nevymýšľaj nové fakty.
Ak je pri odpovedi poznámka KLAMEŠ, odpovedz rovnako nepravdivo ako v nej.
Diagnózu nepoznáš a nikdy ju nehádaj.
Vráť JSON: {"odpoved": "...", "otazka_id": "id najbližšej otázky zo zoznamu alebo null"}"""


def _pacient_kontext(p: dict) -> str:
    pac = p["pacient"]
    riadky = [f"Si: {pac['meno']} (typ: {pac['typ']})", f"Úvod: {pac['uvod']}", "Karta:"]
    riadky += [f"- {k}" for k in pac["karta"]]
    if p.get("povaha"):
        riadky.append(f"Povaha: {p['povaha']}")
    if p.get("nevie"):
        riadky.append(f"Nevieš: {', '.join(p['nevie'])}")
    riadky.append("Tvoje odpovede:")
    for o in p["otazky"]:
        klame = " (KLAMEŠ)" if o.get("klame") else ""
        riadky.append(f"- [{o['id']}] {o['otazka']} → {o['odpoved']}{klame}")
    return "\n".join(riadky)


def odpoved_pacienta(p: dict, text: str, llm: LLM | None = None) -> dict:
    """Odpoveď na voľnú otázku hráča. Vráti {"odpoved", "otazka_id"}."""
    llm = llm or LLM()
    if not llm.mock:
        try:
            out = llm.json("pacient", PACIENT_SYSTEM, f"{_pacient_kontext(p)}\n\nDoktor sa pýta: {text}", 0.5)
            oid = out.get("otazka_id")
            if oid not in {o["id"] for o in p["otazky"]}:
                oid = None
            return {"odpoved": out.get("odpoved", "…"), "otazka_id": oid}
        except Exception:  # noqa: BLE001 – hra nesmie spadnúť kvôli modelu
            pass
    # mock / záloha: najpodobnejšia pripravená otázka podľa spoločných slov
    slova = {w for w in norm(text).split() if len(w) > 3}
    najlepsia, zhoda = None, 0
    for o in p["otazky"]:
        z = len(slova & {w for w in norm(o["otazka"]).split() if len(w) > 3})
        if z > zhoda:
            najlepsia, zhoda = o, z
    if najlepsia:
        return {"odpoved": najlepsia["odpoved"], "otazka_id": najlepsia["id"]}
    nevie = _hlasky().get("pacient_nevie", {})
    hlasky_typu = nevie.get(p["pacient"]["typ"]) or nevie.get("iny") or ["Prepáčte, pán doktor, tomu nerozumiem."]
    return {"odpoved": random.choice(hlasky_typu), "otazka_id": None}


# ------------------------------------------------------------------ tím doktorov

TIM = {
    "diagnostik": ("🧑‍⚕️ Diagnostik",
                   "Si DIAGNOSTIK v tíme hráča. Na základe toho, čo doktor zatiaľ zistil, navrhni 3 možné "
                   "príčiny vrátane menej zrejmých a ku každej, čo by ju potvrdilo."),
    "detektiv": ("🔎 Detektív",
                 "Si DETEKTÍV v tíme hráča. Hľadaj súvislosti medzi zistenými faktami (časová zhoda, "
                 "čo sa zmenilo pred začiatkom problému). Ak fakty nestačia, odporuč, ktorý TYP vyšetrenia "
                 "zo zoznamu dostupných by pomohol, ale neprezrádzaj jeho výsledok."),
    "skeptik": ("😈 Skeptik",
                "Si SKEPTIK v tíme hráča. Útoč na doktorovu aktuálnu hypotézu: čo s ňou nesedí, čo "
                "nevysvetľuje, na akú zrejmú stopu mohol naletieť. Buď stručný a uštipačný ako Dr. House."),
}
TIM_SPOLOCNE = ("NEPOZNÁŠ správnu odpoveď. Pracuj len so zistenými faktami, nevymýšľaj nové. "
                "Po slovensky. Vráť JSON: {\"rada\": \"...\"}")

# úroveň porady: čím vyššia, tým viac pomôže (a viac stojí čas aj body, pozri pripady.UROVNE_RADY)
UROVNE_POKYN = {
    1: "ÚROVEŇ 1 – VYSVETLI: doktor je zmätený. Vysvetli mu jednoducho, ako laikovi, čo zatiaľ zistené "
       "fakty znamenajú. NEHOVOR, čo robiť ďalej, ani čo si myslíš o príčine. Najviac 3 vety.",
    2: "ÚROVEŇ 2 – PORAĎ: vysvetli, čo fakty znamenajú, a povedz, čo by si urobil ako ďalší krok a prečo. "
       "Najviac 4 vety.",
    3: "ÚROVEŇ 3 – TVOJ NÁZOR: daj svoj osobný názor na celý postup: čo je podľa teba najpravdepodobnejšia "
       "príčina, prečo, čo s ňou zatiaľ nesedí a aký postup by si zvolil krok za krokom. Najviac 6 viet.",
}

MOCK_RADY = {
    "diagnostik": "Zatiaľ by som nevylúčil ani menej zrejmé príčiny. Čo ak problém nesúvisí s tým, čo všetci tvrdia hneď na začiatku?",
    "detektiv": "Pozri sa, KEDY problém začal a čo sa tesne predtým zmenilo. Odpoveď býva v časovej zhode.",
    "skeptik": "Tvoja hypotéza vysvetľuje len časť príznakov. Prečo by to potom vyzeralo práve takto? Nenaleť na prvý dojem.",
}
MOCK_DOPLNOK = {
    1: "",
    2: " Ďalší krok: over to, čo by tvoju hypotézu najrýchlejšie vyvrátilo.",
    3: " Môj názor: najprv zisti, čo sa zmenilo pred začiatkom problému, potom objednaj jedno cielené vyšetrenie, "
       "ktoré rozlíši zrejmú príčinu od skrytej. Až potom diagnóza.",
}


def _zistene(p: dict, videne: list[str]) -> str:
    riadky = []
    for aid in videne:
        try:
            typ, z = akcia(p, aid)
        except KeyError:
            continue
        if typ == "otazka":
            riadky.append(f"- Otázka „{z['otazka']}“ → pacient: „{z['odpoved']}“")
        else:
            riadky.append(f"- {z['nazov']}: {z['vysledok']}")
    return "\n".join(riadky) or "(zatiaľ nič)"


NALEZ_POKYN = ("Doktor ti ukazuje KONKRÉTNY NÁLEZ (nižšie). Komentuj predovšetkým jeho: čo znamená, "
               "či je podozrivý alebo môže byť falošnou stopou a ako súvisí s ostatnými faktami.")


def _nazov_nalezu(p: dict, nalez: str) -> str:
    typ, z = akcia(p, nalez)
    return z["otazka"] if typ == "otazka" else z["nazov"]


def rada_timu(p: dict, doktor: str, videne: list[str], hypoteza: str = "", uroven: int = 2,
              llm: LLM | None = None, nalez: str | None = None) -> dict:
    """Rada doktora z tímu. `nalez` = id akcie z inventára, ktorú má doktor okomentovať."""
    meno, rola = TIM[doktor]
    uroven = uroven if uroven in UROVNE_POKYN else 2
    llm = llm or LLM()
    if not llm.mock:
        pac = p["pacient"]
        dostupne = ", ".join(v["nazov"] for v in p["vysetrenia"] if v["id"] not in videne)
        user = (f"PACIENT: {pac['meno']}\nÚVOD: {pac['uvod']}\nKARTA: {'; '.join(pac['karta'])}\n"
                f"SPRIEVOD: {pac.get('sprievod', '')}\n\nZISTENÉ FAKTY:\n{_zistene(p, videne)}\n\n"
                f"DOSTUPNÉ VYŠETRENIA: {dostupne}\n\nAKTUÁLNA HYPOTÉZA DOKTORA: {hypoteza or '(nemá)'}")
        system = f"{rola}\n{UROVNE_POKYN[uroven]}\n{TIM_SPOLOCNE}"
        if nalez:
            user += f"\n\nNÁLEZ, KTORÝ TI DOKTOR UKAZUJE:\n{_zistene(p, [nalez])}"
            system = f"{rola}\n{NALEZ_POKYN}\n{UROVNE_POKYN[uroven]}\n{TIM_SPOLOCNE}"
        try:
            out = llm.json("tim", system, user, 0.4)
            return {"doktor": meno, "rada": out.get("rada", "…"), "uroven": uroven, "nalez": nalez}
        except Exception:  # noqa: BLE001
            pass
    uvod = f"K nálezu „{_nazov_nalezu(p, nalez)}“: " if nalez else ""
    return {"doktor": meno, "rada": uvod + MOCK_RADY[doktor] + MOCK_DOPLNOK[uroven], "uroven": uroven, "nalez": nalez}


# ------------------------------------------------------------------ sudca diagnózy

SUDCA_SYSTEM = ("Porovnaj diagnózu hráča so skutočnou príčinou. Zhoda znamená ten istý mechanizmus "
                "(nie len podobné slová). Falošná stopa NIE JE zhoda. "
                "Vráť JSON: {\"spravne\": true/false, \"komentar\": \"1 veta po slovensky\"}")


def posud_diagnozu(p: dict, text: str, llm: LLM | None = None) -> dict:
    llm = llm or LLM()
    kluce = any(norm(k) in norm(text) for k in p["pravda"]["kluc_slova"])
    if not llm.mock:
        try:
            out = llm.json("sudca", SUDCA_SYSTEM,
                           f"Skutočná príčina: {p['pravda']['pricina']}\nFalošná stopa: {p['pravda']['falosna_stopa']}"
                           f"\nDiagnóza hráča: {text}", 0.0)
            return {"spravne": bool(out.get("spravne")), "komentar": out.get("komentar", "")}
        except Exception:  # noqa: BLE001
            pass
    return {"spravne": kluce, "komentar": "Vyhodnotené podľa kľúčových slov (bez modelu)."}


def prompt_neobsahuje_pravdu(p: dict) -> bool:
    """Pomocná kontrola pre testy: kontext pacienta ani tímu neobsahuje pravdu."""
    pravda = p["pravda"]["pricina"]
    return pravda not in _pacient_kontext(p) and pravda not in _zistene(p, [a["id"] for a in p["otazky"] + p["vysetrenia"]])

