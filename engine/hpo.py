"""Layer 2 (PLAN.md section 10): surfaces rare diseases beyond the 49 DDXPlus ones into
rare_watch, computed from HPO/Orphanet data via engine/bayes.py's existing math - no new
statistics code, just the same disease+evidence+likelihood shape on a different table.

Only translates the patient's *already-answered* evidences (via the static DDXPlus-to-HP id
mapping, data/hpo/ddxplus_to_hpo.json) - free-text-to-HP-id matching via embeddings is a further
stretch, not built yet. Contributes nothing (silently) when there's no overlap, e.g. while the
engine still runs on the fallback model (whose evidence ids like "fever" aren't DDXPlus codes).
"""

from __future__ import annotations

import re

from engine import bayes
from engine.hpo_data import load_hpo
from engine.llm import LLM

MATCH_THRESHOLD = 0.2  # keep in sync with engine/core.py's RARE_WATCH_MATCH_THRESHOLD (same bar)
MAX_ENTRIES = 2

_GENERIC_RULE_OUT = {"sk": "ďalšie vyšetrenie u lekára", "en": "further evaluation by a doctor"}

_llm = None


def _get_llm() -> LLM:
    global _llm
    if _llm is None:
        _llm = LLM()
    return _llm


def _first_sentence(text: str) -> str:
    match = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return (match.group(1) if match else text).strip()


_SUMMARY_CACHE: dict = {}  # only successful LLM summaries; failures/mock are never cached


def _ai_summary(disease_id: str, definition_en: str, lang: str, source_url: str) -> dict:
    """Layer 3 (PLAN.md section 10): summarizes ONLY the given Orphanet definition - never adds
    outside facts - so every sentence traces back to source_url. Successful LLM results are cached
    per (disease, lang); an LLM failure returns the first-sentence fallback WITHOUT caching it, so
    a later call can retry. Mock/no key -> first sentence (must work without an API key)."""
    key = (disease_id, definition_en, lang, source_url)
    cached = _SUMMARY_CACHE.get(key)
    if cached is not None:
        return cached
    llm = _get_llm()
    if not llm.mock:
        system = (
            "Summarize the following medical definition in 1-2 short, plain sentences, written in "
            f"the language '{lang}' ('sk' = Slovak, 'en' = English). Use ONLY the facts stated in "
            "the text given - add nothing else, and give no medical advice, just what the condition is."
        )
        try:
            text = llm.chat("hpo_summary", system, definition_en).strip()
        except RuntimeError:
            text = ""
        if text:
            result = {"text": text, "source_url": source_url}
            if len(_SUMMARY_CACHE) >= 256:
                _SUMMARY_CACHE.clear()
            _SUMMARY_CACHE[key] = result
            return result
    return {"text": _first_sentence(definition_en), "source_url": source_url}


_ai_summary.cache_clear = _SUMMARY_CACHE.clear  # keeps the old lru_cache-style test hook


def hpo_rare_watch(answers: dict, lang: str, include_ai_summary: bool = True) -> list[dict]:
    """include_ai_summary=False skips the (possibly LLM) summary, e.g. when a red flag fired."""
    hpo = load_hpo()
    if not hpo.diseases:
        return []

    # Only plain True/False carries over - the mapping (data/hpo/ddxplus_to_hpo.json) is for
    # binary presence/absence symptoms. A categorical/multi DDXPlus value (a str or list) would
    # otherwise be silently misread as a negative finding by bayes.evidence_prob's binary branch.
    mapped = {hpo.ddxplus_to_hp[eid]: value for eid, value in answers.items()
              if eid in hpo.ddxplus_to_hp and isinstance(value, bool)}
    if not mapped:
        return []

    evidences_by_id = {hp_id: {"id": hp_id, "type": "binary"} for hp_id in mapped}
    probability = bayes.posterior(mapped, hpo.diseases, evidences_by_id, hpo.associations, use_prior=True)
    match = bayes.posterior(mapped, hpo.diseases, evidences_by_id, hpo.associations, use_prior=False)

    candidates = [d for d in hpo.diseases if match.get(d["id"], 0.0) >= MATCH_THRESHOLD]
    candidates.sort(key=lambda d: match[d["id"]], reverse=True)

    out = []
    for disease in candidates[:MAX_ENTRIES]:
        did = disease["id"]
        why = bayes.why_contributions(did, mapped, hpo.diseases, evidences_by_id, hpo.associations)
        summary_source = hpo.summaries_by_id.get(did) or {}
        definition_en, summary_url = summary_source.get("definition_en"), summary_source.get("source_url")
        ai_summary = _ai_summary(did, definition_en, lang, summary_url) if include_ai_summary and definition_en and summary_url else None
        out.append({
            "id": did, "name": disease.get("name_sk") or disease["name_en"],  # English-only for now (4 355 names)
            "probability": round(probability[did], 6), "match": round(match[did], 4),
            "why": why, "source_url": disease["source_url"],
            "rule_out_by": _GENERIC_RULE_OUT[lang],
            "source": "hpo", "ai_summary": ai_summary,
        })
    return out
