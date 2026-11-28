"""The "vs. plain LLM baseline" comparison from PLAN.md section 6 point 4: how much does our
Bayesian engine add over just asking an LLM to guess from the disease list, with no math at all?
"""

from __future__ import annotations

from engine.llm import LLM


def majority_class_predict(diseases: list) -> str:
    """Deterministic baseline used whenever there is no LLM to compare against (llm.mock == True):
    always guess the single most common disease. Not a real baseline for grading - only keeps the
    eval pipeline runnable without an API key (CLAUDE.md non-negotiable)."""
    return max(diseases, key=lambda d: d["prior"])["id"]


def llm_baseline_predict(patient_text: str, diseases: list, llm: LLM) -> str | None:
    """Gives a plain LLM only the disease names and the patient's symptoms, no priors, no math.
    Returns None when the model is unreachable or mock (caller falls back to majority_class_predict)."""
    if llm.mock:
        return None
    names = [d.get("name_en", d["id"]) for d in diseases]
    system = ("You are given a list of possible diagnoses and a patient's symptoms. "
              f"Pick exactly one diagnosis from this list: {names}. "
              "Reply with JSON {\"diagnosis\": str} using one of the exact names from the list.")
    try:
        reply = llm.json("baseline", system, patient_text)
    except RuntimeError:
        return None
    guess = str(reply.get("diagnosis", "")).strip().lower()
    for d in diseases:
        if guess in (d["id"].lower(), d.get("name_en", "").lower()):
            return d["id"]
    return None
