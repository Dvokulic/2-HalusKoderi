"""AI characters in the game: the patient, the team of doctors, and the diagnosis judge.

Rule: neither the patient nor the team EVER receive p["pravda"] (checked by a test).
Without an API key (mock), a deterministic fallback runs instead.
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

# ------------------------------------------------------------------ patient

PACIENT_SYSTEM = """You are playing the patient in a diagnostic game. The patient can be a human, a server,
an electrical switchboard, a bank account... Speak in the first person, in your character's style,
in English, at most 2 sentences.
You know ONLY what is in your chart and in your answers below. If asked about
something not there, say you don't know or don't remember. Never invent new facts.
If an answer has a LIE note, answer just as falsely as it says.
You don't know the diagnosis and never guess it.
Return JSON: {"odpoved": "...", "otazka_id": "id of the closest matching question from the list, or null"}"""


def _pacient_kontext(p: dict) -> str:
    pac = p["pacient"]
    riadky = [f"You are: {pac['meno']} (type: {pac['typ']})", f"Intro: {pac['uvod']}", "Chart:"]
    riadky += [f"- {k}" for k in pac["karta"]]
    if p.get("povaha"):
        riadky.append(f"Personality: {p['povaha']}")
    if p.get("nevie"):
        riadky.append(f"You don't know: {', '.join(p['nevie'])}")
    riadky.append("Your answers:")
    for o in p["otazky"]:
        klame = " (LIE)" if o.get("klame") else ""
        riadky.append(f"- [{o['id']}] {o['otazka']} -> {o['odpoved']}{klame}")
    return "\n".join(riadky)


def odpoved_pacienta(p: dict, text: str, llm: LLM | None = None) -> dict:
    """Answer to the player's free-text question. Returns {"odpoved", "otazka_id"}."""
    llm = llm or LLM()
    if not llm.mock:
        try:
            out = llm.json("pacient", PACIENT_SYSTEM, f"{_pacient_kontext(p)}\n\nThe doctor asks: {text}", 0.5)
            oid = out.get("otazka_id")
            if oid not in {o["id"] for o in p["otazky"]}:
                oid = None
            return {"odpoved": out.get("odpoved", "…"), "otazka_id": oid}
        except Exception:  # noqa: BLE001 - the game must not crash because of the model
            pass
    # mock / fallback: closest prepared question by shared words
    slova = {w for w in norm(text).split() if len(w) > 3}
    najlepsia, zhoda = None, 0
    for o in p["otazky"]:
        z = len(slova & {w for w in norm(o["otazka"]).split() if len(w) > 3})
        if z > zhoda:
            najlepsia, zhoda = o, z
    if najlepsia:
        return {"odpoved": najlepsia["odpoved"], "otazka_id": najlepsia["id"]}
    nevie = _hlasky().get("pacient_nevie", {})
    hlasky_typu = nevie.get(p["pacient"]["typ"]) or nevie.get("iny") or ["Sorry, doctor, I don't understand that."]
    return {"odpoved": random.choice(hlasky_typu), "otazka_id": None}


# ------------------------------------------------------------------ team of doctors

TIM = {
    "diagnostik": ("🧑‍⚕️ Diagnostician",
                   "You are the DIAGNOSTICIAN on the player's team. Based on what the doctor has found so far, "
                   "suggest 3 possible causes, including less obvious ones, and for each what would confirm it."),
    "detektiv": ("🔎 Detective",
                 "You are the DETECTIVE on the player's team. Look for connections between the facts found so far "
                 "(timing, what changed right before the problem started). If the facts aren't enough, recommend "
                 "which TYPE of exam from the available list would help, but don't reveal its result."),
    "skeptik": ("😈 Skeptic",
                "You are the SKEPTIC on the player's team. Attack the doctor's current hypothesis: what doesn't "
                "fit, what it doesn't explain, what obvious lead they might have fallen for. Be brief and sharp, like Dr. House."),
}
TIM_SPOLOCNE = ("You DON'T KNOW the right answer. Work only with the facts found so far, don't invent new ones. "
                "In English. Return JSON: {\"rada\": \"...\"}")

# consultation level: the higher it is, the more it helps (and the more time/points it costs, see pripady.UROVNE_RADY)
UROVNE_POKYN = {
    1: "LEVEL 1 - EXPLAIN: the doctor is confused. Explain simply, like to a layperson, what the facts found so far "
       "mean. DO NOT say what to do next, or what you think the cause is. At most 3 sentences.",
    2: "LEVEL 2 - ADVISE: explain what the facts mean, and say what you would do as the next step and why. "
       "At most 4 sentences.",
    3: "LEVEL 3 - YOUR OPINION: give your personal opinion on the whole approach: what you think the most likely "
       "cause is, why, what still doesn't fit, and what approach you'd take step by step. At most 6 sentences.",
}

MOCK_RADY = {
    "diagnostik": "I wouldn't rule out the less obvious causes yet. What if the problem is unrelated to what everyone claims right from the start?",
    "detektiv": "Look at WHEN the problem started and what changed right before it. The answer is usually in that timing.",
    "skeptik": "Your hypothesis only explains part of the symptoms. Why would it look exactly like this, then? Don't fall for the first impression.",
}
MOCK_DOPLNOK = {
    1: "",
    2: " Next step: check whatever would most quickly disprove your hypothesis.",
    3: " My opinion: first find out what changed before the problem started, then order one targeted exam "
       "that tells the obvious cause apart from the hidden one. Only then diagnose.",
}


def _zistene(p: dict, videne: list[str]) -> str:
    riadky = []
    for aid in videne:
        try:
            typ, z = akcia(p, aid)
        except KeyError:
            continue
        if typ == "otazka":
            riadky.append(f"- Question \"{z['otazka']}\" -> patient: \"{z['odpoved']}\"")
        else:
            riadky.append(f"- {z['nazov']}: {z['vysledok']}")
    return "\n".join(riadky) or "(nothing yet)"


NALEZ_POKYN = ("The doctor is showing you a SPECIFIC FINDING (below). Comment mainly on it: what it means, "
               "whether it's suspicious or could be a false lead, and how it relates to the other facts.")


def _nazov_nalezu(p: dict, nalez: str) -> str:
    typ, z = akcia(p, nalez)
    return z["otazka"] if typ == "otazka" else z["nazov"]


def rada_timu(p: dict, doktor: str, videne: list[str], hypoteza: str = "", uroven: int = 2,
              llm: LLM | None = None, nalez: str | None = None) -> dict:
    """Advice from a team doctor. `nalez` = id of an inventory action the doctor should comment on."""
    meno, rola = TIM[doktor]
    uroven = uroven if uroven in UROVNE_POKYN else 2
    llm = llm or LLM()
    if not llm.mock:
        pac = p["pacient"]
        dostupne = ", ".join(v["nazov"] for v in p["vysetrenia"] if v["id"] not in videne)
        user = (f"PATIENT: {pac['meno']}\nINTRO: {pac['uvod']}\nCHART: {'; '.join(pac['karta'])}\n"
                f"ESCORT: {pac.get('sprievod', '')}\n\nFACTS FOUND:\n{_zistene(p, videne)}\n\n"
                f"AVAILABLE EXAMS: {dostupne}\n\nDOCTOR'S CURRENT HYPOTHESIS: {hypoteza or '(none)'}")
        system = f"{rola}\n{UROVNE_POKYN[uroven]}\n{TIM_SPOLOCNE}"
        if nalez:
            user += f"\n\nFINDING THE DOCTOR IS SHOWING YOU:\n{_zistene(p, [nalez])}"
            system = f"{rola}\n{NALEZ_POKYN}\n{UROVNE_POKYN[uroven]}\n{TIM_SPOLOCNE}"
        try:
            out = llm.json("tim", system, user, 0.4)
            return {"doktor": meno, "rada": out.get("rada", "…"), "uroven": uroven, "nalez": nalez}
        except Exception:  # noqa: BLE001
            pass
    uvod = f"On the finding \"{_nazov_nalezu(p, nalez)}\": " if nalez else ""
    return {"doktor": meno, "rada": uvod + MOCK_RADY[doktor] + MOCK_DOPLNOK[uroven], "uroven": uroven, "nalez": nalez}


# ------------------------------------------------------------------ diagnosis judge

SUDCA_SYSTEM = ("Compare the player's diagnosis with the true cause. A match means the same mechanism "
                "(not just similar words). A false lead is NOT a match. "
                "Return JSON: {\"spravne\": true/false, \"komentar\": \"1 sentence in English\"}")


def posud_diagnozu(p: dict, text: str, llm: LLM | None = None) -> dict:
    llm = llm or LLM()
    kluce = any(norm(k) in norm(text) for k in p["pravda"]["kluc_slova"])
    if not llm.mock:
        try:
            out = llm.json("sudca", SUDCA_SYSTEM,
                           f"True cause: {p['pravda']['pricina']}\nFalse lead: {p['pravda']['falosna_stopa']}"
                           f"\nPlayer's diagnosis: {text}", 0.0)
            return {"spravne": bool(out.get("spravne")), "komentar": out.get("komentar", "")}
        except Exception:  # noqa: BLE001
            pass
    return {"spravne": kluce, "komentar": "Evaluated by keyword match (no model)."}


def prompt_neobsahuje_pravdu(p: dict) -> bool:
    """Test helper: neither the patient's nor the team's context contains the truth."""
    pravda = p["pravda"]["pricina"]
    return pravda not in _pacient_kontext(p) and pravda not in _zistene(p, [a["id"] for a in p["otazky"] + p["vysetrenia"]])

