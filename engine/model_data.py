"""Loads the model tables from data/model/*.json (PLAN.md section 5.1, owned by Patrik).

Until those files exist (or for unit tests), falls back to a tiny hand-made model with
the same shape, so engine/core.py never has to special-case "no data yet".
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "model"

FALLBACK_DISEASES = [
    {"id": "influenza", "name_en": "Influenza", "name_sk": "Chrípka", "prior": 0.50, "severity": 2,
     "triage_default": "home", "checkback_days": 3,
     "advice_en": ["Rest and drink plenty of fluids.", "For fever, paracetamol as directed on the label."],
     "advice_sk": ["Oddychujte a pite veľa tekutín.", "Pri horúčke paracetamol podľa príbalového letáku."],
     "source_url": "https://medlineplus.gov/flu.html", "sk_reviewed": True},
    {"id": "urti", "name_en": "Upper respiratory tract infection", "name_sk": "Infekcia horných dýchacích ciest",
     "prior": 0.40, "severity": 1, "triage_default": "home", "checkback_days": 5,
     "advice_en": ["Rest, fluids, warm tea with honey.", "Over-the-counter cold remedies as needed."],
     "advice_sk": ["Oddych, tekutiny, teplý čaj s medom.", "Voľnopredajné prípravky na nachladnutie podľa potreby."],
     "source_url": "https://medlineplus.gov/commoncold.html", "sk_reviewed": True},
    {"id": "pneumonia", "name_en": "Pneumonia", "name_sk": "Zápal pľúc", "prior": 0.08, "severity": 4,
     "triage_default": "doctor", "checkback_days": 1,
     "advice_en": ["See a doctor soon for a chest exam.", "Watch breathing rate and oxygen levels."],
     "advice_sk": ["Čo najskôr vyšetrenie u lekára (hrudník).", "Sledujte dýchanie a prípadnú dýchavicu."],
     "source_url": "https://medlineplus.gov/pneumonia.html", "sk_reviewed": True},
    {"id": "sarcoidosis", "name_en": "Sarcoidosis", "name_sk": "Sarkoidóza", "prior": 0.02, "severity": 3,
     "triage_default": "doctor", "checkback_days": 7,
     "advice_en": ["Persistent dry cough with no clear cause should be checked by a doctor."],
     "advice_sk": ["Pretrvávajúci suchý kašeľ bez jasnej príčiny patrí k lekárovi."],
     "rule_out_en": "chest X-ray", "rule_out_sk": "RTG hrudníka",
     "source_url": "https://medlineplus.gov/sarcoidosis.html", "sk_reviewed": True},
]

FALLBACK_EVIDENCES = [
    {"id": "fever", "type": "binary", "options": [], "parent": None,
     "question_en": "Do you have a fever (38 °C or more)?", "question_sk": "Máte horúčku (38 °C alebo viac)?",
     "sk_reviewed": True},
    {"id": "cough", "type": "binary", "options": [], "parent": None,
     "question_en": "Do you have a cough?", "question_sk": "Kašlete?", "sk_reviewed": True},
    {"id": "chest_pain", "type": "binary", "options": [], "parent": None,
     "question_en": "Do you have pain in your chest?", "question_sk": "Bolí vás na hrudi?", "sk_reviewed": True},
    {"id": "shortness_of_breath", "type": "binary", "options": [], "parent": None,
     "question_en": "Are you short of breath?", "question_sk": "Máte dýchavicu (ťažko sa vám dýcha)?",
     "sk_reviewed": True},
    {"id": "onset", "type": "categorical", "parent": None,
     "options": [{"value": "sudden", "label_en": "Suddenly", "label_sk": "Náhle"},
                 {"value": "gradual", "label_en": "Gradually", "label_sk": "Postupne"}],
     "question_en": "Did it start suddenly or gradually?", "question_sk": "Začalo to náhle alebo postupne?",
     "sk_reviewed": True},
    {"id": "duration", "type": "categorical", "parent": None,
     "options": [{"value": "short", "label_en": "Less than 3 days", "label_sk": "Menej ako 3 dni"},
                 {"value": "long", "label_en": "3 days or more", "label_sk": "3 dni alebo viac"}],
     "question_en": "How long have you had these symptoms?", "question_sk": "Ako dlho máte tieto príznaky?",
     "sk_reviewed": True},
]

FALLBACK_LIKELIHOODS = {
    "influenza": {"fever": 0.85, "cough": 0.70, "chest_pain": 0.05, "shortness_of_breath": 0.10,
                  "onset=sudden": 0.80, "onset=gradual": 0.20, "duration=short": 0.70, "duration=long": 0.30},
    "urti": {"fever": 0.30, "cough": 0.60, "chest_pain": 0.02, "shortness_of_breath": 0.02,
             "onset=sudden": 0.30, "onset=gradual": 0.70, "duration=short": 0.60, "duration=long": 0.40},
    "pneumonia": {"fever": 0.80, "cough": 0.85, "chest_pain": 0.40, "shortness_of_breath": 0.60,
                  "onset=sudden": 0.50, "onset=gradual": 0.50, "duration=short": 0.30, "duration=long": 0.70},
    "sarcoidosis": {"fever": 0.20, "cough": 0.60, "chest_pain": 0.15, "shortness_of_breath": 0.50,
                    "onset=sudden": 0.05, "onset=gradual": 0.95, "duration=short": 0.05, "duration=long": 0.95},
}

FALLBACK_RED_FLAGS = [
    {"if_all": ["chest_pain", "shortness_of_breath"], "then": "112",
     "message_en": "Chest pain together with shortness of breath: call 112.",
     "message_sk": "Bolesť na hrudi spolu s dýchavicou: volajte 112.",
     "source_url": "https://medlineplus.gov/ency/article/003078.htm"},
    {"if_all": ["chest_pain", "onset=sudden"], "then": "112",
     "message_en": "Chest pain that started suddenly: call 112.",
     "message_sk": "Bolesť na hrudi, ktorá začala náhle: volajte 112.",
     "source_url": "https://medlineplus.gov/ency/article/003078.htm"},
]


DISEASE_REQUIRED = ("id", "name_en", "name_sk", "prior", "severity", "triage_default",
                    "checkback_days", "advice_en", "advice_sk", "source_url")
EVIDENCE_REQUIRED = ("id", "type", "question_en", "question_sk")
RED_FLAG_REQUIRED = ("if_all", "then", "message_en", "message_sk", "source_url")


class ModelDataError(ValueError):
    """Patrik's data/model/*.json is missing a required field. Raised at load time, on purpose,
    so this fails fast with a clear message instead of a KeyError deep inside engine/bayes.py."""


def _validate(diseases: list, evidences: list, red_flags: list) -> None:
    for i, d in enumerate(diseases):
        for field in DISEASE_REQUIRED:
            if field not in d:
                raise ModelDataError(f"data/model/diseases.json: entry {i} ({d.get('id', '?')}) missing '{field}'")
    for i, e in enumerate(evidences):
        for field in EVIDENCE_REQUIRED:
            if field not in e:
                raise ModelDataError(f"data/model/evidences.json: entry {i} ({e.get('id', '?')}) missing '{field}'")
        if e["type"] in ("categorical", "multi") and not e.get("options"):
            raise ModelDataError(f"data/model/evidences.json: entry {i} ({e['id']}) is {e['type']} but has no options")
    for i, r in enumerate(red_flags):
        for field in RED_FLAG_REQUIRED:
            if field not in r:
                raise ModelDataError(f"data/model/red_flags.json: entry {i} missing '{field}'")


@dataclass(frozen=True)
class ModelData:
    diseases: list
    evidences: list
    likelihoods: dict
    red_flags: list
    source: str  # "data" (Patrik's files) or "fallback" (tiny hand-made model)

    @cached_property
    def evidences_by_id(self) -> dict:
        return {e["id"]: e for e in self.evidences}

    @cached_property
    def diseases_by_id(self) -> dict:
        return {d["id"]: d for d in self.diseases}


FALLBACK = ModelData(FALLBACK_DISEASES, FALLBACK_EVIDENCES, FALLBACK_LIKELIHOODS, FALLBACK_RED_FLAGS,
                     source="fallback")
"""The tiny hand-made model as a ready `ModelData`, for tests to pin against explicitly
(`monkeypatch.setattr(engine, "load_model", lambda: model_data.FALLBACK)`) instead of relying on
data/model/*.json not existing on disk - which stops being true the moment Patrik commits his real
data (ziadosti/2235-patrik-pre-david-real-data-tests-and-speed.md)."""


def _files():
    return {
        "diseases": DATA_DIR / "diseases.json",
        "evidences": DATA_DIR / "evidences.json",
        "likelihoods": DATA_DIR / "likelihoods.json",
        "red_flags": DATA_DIR / "red_flags.json",
    }


def _mtime_key() -> float:
    total = 0.0
    for path in _files().values():
        if path.exists():
            total += path.stat().st_mtime
    return total


@lru_cache(maxsize=4)
def _load_cached(_cache_key: float) -> ModelData:
    paths = _files()
    if all(p.exists() for p in paths.values()):
        with open(paths["diseases"], encoding="utf-8") as f:
            diseases = json.load(f)
        with open(paths["evidences"], encoding="utf-8") as f:
            evidences = json.load(f)
        with open(paths["likelihoods"], encoding="utf-8") as f:
            likelihoods = json.load(f)
        with open(paths["red_flags"], encoding="utf-8") as f:
            red_flags = json.load(f)
        _validate(diseases, evidences, red_flags)
        return ModelData(diseases, evidences, likelihoods, red_flags, source="data")
    return FALLBACK


def load_model() -> ModelData:
    """Patrik's files win once all four exist; otherwise the tiny built-in model.
    Re-reads automatically whenever the data files change (cached by their combined mtime)."""
    return _load_cached(_mtime_key())
