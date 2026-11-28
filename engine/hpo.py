"""Layer 2 (PLAN.md section 10): surfaces rare diseases beyond the 49 DDXPlus ones into
rare_watch, computed from HPO/Orphanet data via engine/bayes.py's existing math - no new
statistics code, just the same disease+evidence+likelihood shape on a different table.

Only translates the patient's *already-answered* evidences (via the static DDXPlus-to-HP id
mapping, data/hpo/ddxplus_to_hpo.json) - free-text-to-HP-id matching via embeddings is a further
stretch, not built yet. Contributes nothing (silently) when there's no overlap, e.g. while the
engine still runs on the fallback model (whose evidence ids like "fever" aren't DDXPlus codes).
"""

from __future__ import annotations

from engine import bayes
from engine.hpo_data import load_hpo

MATCH_THRESHOLD = 0.2  # keep in sync with engine/core.py's RARE_WATCH_MATCH_THRESHOLD (same bar)
MAX_ENTRIES = 2

_GENERIC_RULE_OUT = {"sk": "ďalšie vyšetrenie u lekára", "en": "further evaluation by a doctor"}


def hpo_rare_watch(answers: dict, lang: str) -> list[dict]:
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
        out.append({
            "id": did, "name": disease.get("name_sk") or disease["name_en"],  # English-only for now (4 355 names)
            "probability": round(probability[did], 6), "match": round(match[did], 4),
            "why": why, "source_url": disease["source_url"],
            "rule_out_by": _GENERIC_RULE_OUT[lang],
            "source": "hpo", "ai_summary": None,  # layer 3 (cited AI summary) not built yet
        })
    return out
