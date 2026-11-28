"""Plays one test patient against the real engine, answering every question the engine picks
from that patient's known evidences (PLAN.md 5.1 data/test_patients.jsonl shape):
    {age, sex, evidences: [str, ...], initial_evidence: str, pathology: str, differential: [...]}

`evidences` holds the ids that are true/present for this patient; for a categorical or multi
evidence, the present option is written as "evidence_id=value" (matching likelihoods.json's
own key convention, so the same patient file works unchanged once Patrik's real evidences.json
lands - no eval-only patient format to keep in sync).
"""

from __future__ import annotations

from engine import bayes
from engine import core as engine
from engine.model_data import ModelData


def _t(item: dict, field: str, lang: str) -> str:
    return item.get(f"{field}_{lang}") or item.get(f"{field}_en", "")


def _known_evidences(patient: dict) -> set:
    known = set(patient.get("evidences", []))
    if patient.get("initial_evidence"):
        known.add(patient["initial_evidence"])
    return known


def _resolve_value(evidence: dict, known: set):
    eid = evidence["id"]
    etype = evidence.get("type", "binary")
    if etype == "binary":
        return eid in known
    options = [o["value"] for o in evidence.get("options", [])]
    if etype == "multi":
        return [opt for opt in options if f"{eid}={opt}" in known]
    for opt in options:
        if f"{eid}={opt}" in known:
            return opt
    return options[0] if options else None  # unresolved categorical: documented approximation


def match_disease_id(pathology, diseases: list) -> str | None:
    if not pathology:
        return None
    low = str(pathology).strip().lower()
    for d in diseases:
        if low in (d["id"].lower(), d.get("name_en", "").lower(), d.get("name_sk", "").lower()):
            return d["id"]
    return None


def patient_symptom_text(patient: dict, model: ModelData, lang: str = "en") -> str:
    """Plain-language symptom summary, for the plain-LLM baseline (it never sees the engine math)."""
    known = _known_evidences(patient)
    parts = []
    for evidence in model.evidences:
        eid = evidence["id"]
        if evidence.get("type", "binary") == "binary":
            if eid in known:
                parts.append(_t(evidence, "question", lang))
        else:
            for opt in evidence.get("options", []):
                if f"{eid}={opt['value']}" in known:
                    parts.append(f"{_t(evidence, 'question', lang)} {opt['value']}")
    return "; ".join(parts) or "No reported symptoms."


def simulate_patient(patient: dict, model: ModelData, lang: str = "en", max_questions: int = 20) -> dict:
    known = _known_evidences(patient)
    s = engine.new_session({"age": patient.get("age"), "sex": patient.get("sex")}, lang)
    asked = 0
    while asked < max_questions:
        q = engine.next_question(s)
        if q is None:
            break
        evidence = model.evidences_by_id[q["id"]]
        value = _resolve_value(evidence, known)
        s = engine.answer(s, q["id"], value)
        asked += 1

    full_posterior = bayes.posterior(s["answers"], model.diseases, model.evidences_by_id, model.likelihoods)
    ranked_ids = sorted(full_posterior, key=lambda did: full_posterior[did], reverse=True)
    r = engine.result(s)
    return {
        "true_id": match_disease_id(patient.get("pathology"), model.diseases),
        "ranked_ids": ranked_ids,
        "questions_asked": asked,
        "triage": r["triage"],
        "confidence": r["confidence"],
    }
