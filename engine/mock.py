"""MOCK engine with the exact API from PLAN.md section 5.2.

Returns fixed questions and a fixed result so the app (Tomáš) and the doctor page (Martin)
can be built before the real engine exists. All texts in Slovak and English (PLAN.md 2.1).
The state is a plain dict (JSON-serializable) so the app can store it in SQLite.
"""

from __future__ import annotations

import copy

QUESTIONS = [
    {"id": "fever", "type": "binary", "options": [],
     "text_en": "Do you have a fever (38 °C or more)?", "text_sk": "Máte horúčku (38 °C alebo viac)?"},
    {"id": "cough", "type": "binary", "options": [],
     "text_en": "Do you have a cough?", "text_sk": "Kašlete?"},
    {"id": "chest_pain", "type": "binary", "options": [],
     "text_en": "Do you have pain in your chest?", "text_sk": "Bolí vás na hrudi?"},
    {"id": "onset", "type": "categorical",
     "options": [{"value": "sudden", "label_en": "Suddenly", "label_sk": "Náhle"},
                 {"value": "gradual", "label_en": "Gradually", "label_sk": "Postupne"}],
     "text_en": "Did it start suddenly or gradually?", "text_sk": "Začalo to náhle alebo postupne?"},
]

DISEASES = {
    "influenza": {"name_en": "Influenza", "name_sk": "Chrípka",
                  "source_url": "https://medlineplus.gov/flu.html"},
    "urti": {"name_en": "Upper respiratory tract infection", "name_sk": "Infekcia horných dýchacích ciest",
             "source_url": "https://medlineplus.gov/commoncold.html"},
    "pneumonia": {"name_en": "Pneumonia", "name_sk": "Zápal pľúc",
                  "source_url": "https://medlineplus.gov/pneumonia.html"},
    "sarcoidosis": {"name_en": "Sarcoidosis", "name_sk": "Sarkoidóza",
                    "source_url": "https://medlineplus.gov/sarcoidosis.html"},
}

LANGS = ("sk", "en")


def _t(item: dict, field: str, lang: str) -> str:
    return item.get(f"{field}_{lang}") or item.get(f"{field}_en", "")


def new_session(profile: dict, lang: str = "sk") -> dict:
    return {"mock": True, "profile": dict(profile or {}), "lang": lang if lang in LANGS else "sk",
            "answers": {}, "free_text": [], "updates": []}


def next_question(state: dict) -> dict | None:
    for q in QUESTIONS:
        if q["id"] not in state["answers"]:
            lang = state["lang"]
            return {"id": q["id"], "type": q["type"], "text": _t(q, "text", lang),
                    "options": [{"value": o["value"], "label": _t(o, "label", lang)} for o in q["options"]]}
    return None


def answer(state: dict, evidence_id: str, value) -> dict:
    s = copy.deepcopy(state)
    s["answers"][evidence_id] = value
    return s


def free_text(state: dict, text: str) -> dict:
    s = copy.deepcopy(state)
    s["free_text"].append(text)
    # real engine: LLM maps text -> evidence ids; mock: "cough"/"kašeľ" counts as cough = yes
    low = text.lower()
    if "cough" in low or "kaš" in low:
        s["answers"]["cough"] = True
    return s


def update(state: dict, change) -> dict:
    """Check-back ("something changed") text or doctor findings dict."""
    s = copy.deepcopy(state)
    s["updates"].append(change)
    return s


def result(state: dict) -> dict:
    lang = state["lang"]
    a = state["answers"]
    red = a.get("chest_pain") is True and a.get("onset") == "sudden"

    def d(did, p, m, why):
        x = DISEASES[did]
        return {"id": did, "name": _t(x, "name", lang), "probability": p, "match": m,
                "why": why, "source_url": x["source_url"]}

    why_fever = {"evidence": "fever", "effect": 0.25}
    top = [d("influenza", 0.72, 0.81, [why_fever, {"evidence": "cough", "effect": 0.12}]),
           d("urti", 0.18, 0.55, [{"evidence": "cough", "effect": 0.08}]),
           d("pneumonia", 0.07, 0.60, [why_fever])]
    rare = [{**d("sarcoidosis", 0.01, 0.42, [{"evidence": "cough", "effect": 0.05}]),
             "rule_out_by": {"sk": "RTG hrudníka", "en": "chest X-ray"}[lang]}]
    texts = {
        "sk": {"red": "Bolesť na hrudi, ktorá začala náhle: volajte 112.",
               "advice": ["Oddychujte a pite veľa tekutín.", "Pri horúčke paracetamol podľa príbalového letáku."],
               "summary": "Najpravdepodobnejšie ide o chrípku. Ak sa do 3 dní nezlepšíte alebo sa stav zhorší, ozvite sa."},
        "en": {"red": "Chest pain that started suddenly: call 112.",
               "advice": ["Rest and drink plenty of fluids.", "For fever, paracetamol as directed on the label."],
               "summary": "Most likely this is influenza. If you are not better within 3 days or you get worse, check back."},
    }[lang]
    return {
        "mock": True,
        "triage": "112" if red else "home",
        "red_flag": texts["red"] if red else None,
        "top": top,
        "rare_watch": rare,
        "confidence": 0.72,
        "missing": [q["id"] for q in QUESTIONS if q["id"] not in a][:3],
        "checkback_days": 3,
        "advice": texts["advice"],
        "summary": texts["summary"],
    }
