"""Pure Bayesian math over the model tables (PLAN.md principle 2: the algorithm computes,
the LLM only talks). No I/O, no LLM here - only arithmetic, so it's easy to unit-test on a
tiny hand-made model before trusting it on Patrik's real data.
"""

from __future__ import annotations

import math

_EPS = 1e-6


def evidence_prob(disease_likelihoods: dict, evidence: dict, value) -> float:
    """P(evidence = value | disease), read from that disease's likelihood table."""
    eid = evidence["id"]
    etype = evidence.get("type", "binary")
    if etype == "binary":
        p_true = disease_likelihoods.get(eid, 0.5)
        return p_true if value is True else (1.0 - p_true)
    options = [o["value"] for o in evidence.get("options", [])]
    if etype == "categorical":
        p = disease_likelihoods.get(f"{eid}={value}")
        return p if p is not None else (1.0 / len(options) if options else 0.5)
    # "multi": value is a list of selected option values (a lone string is treated as one selection)
    if isinstance(value, str):
        value = [value]
    selected = set(value or [])
    prob = 1.0
    for opt in options:
        p_opt = disease_likelihoods.get(f"{eid}={opt}", 0.5)
        prob *= p_opt if opt in selected else (1.0 - p_opt)
    return prob


def normalize(log_scores: dict) -> dict:
    top = max(log_scores.values())
    exps = {k: math.exp(v - top) for k, v in log_scores.items()}
    total = sum(exps.values()) or 1.0
    return {k: v / total for k, v in exps.items()}


def log_scores(answers: dict, diseases: list, evidences_by_id: dict, likelihoods: dict,
               use_prior: bool = True) -> dict:
    """{disease_id: unnormalized log score} - the expensive part of `posterior`, exposed so
    callers that evaluate many *candidate* evidences (next-question selection) can compute it
    once and add one evidence's contribution at a time, instead of re-scanning every already
    -answered evidence for every candidate (that re-scan is what made next_question slow on the
    real ~220-evidence DDXPlus model - see ziadosti/2235-patrik-pre-david-real-data-tests-and-speed.md)."""
    scores = {}
    for disease in diseases:
        did = disease["id"]
        log_p = math.log(max(disease["prior"], _EPS)) if use_prior else 0.0
        dl = likelihoods.get(did, {})
        for eid, value in answers.items():
            if value is None:
                continue  # "I don't know" - missing information, not a disguised "no"
            evidence = evidences_by_id.get(eid)
            if evidence is None:
                continue
            p = min(max(evidence_prob(dl, evidence, value), _EPS), 1 - _EPS)
            log_p += math.log(p)
        scores[did] = log_p
    return scores


def posterior(answers: dict, diseases: list, evidences_by_id: dict, likelihoods: dict,
              use_prior: bool = True) -> dict:
    """{disease_id: probability}, normalized to sum to 1.
    use_prior=False drops prevalence (PLAN's "match": how well symptoms fit, ignoring prevalence)."""
    return normalize(log_scores(answers, diseases, evidences_by_id, likelihoods, use_prior))


def entropy(dist: dict) -> float:
    return -sum(p * math.log2(p) for p in dist.values() if p > 0)


def _add_evidence(base_log_scores: dict, diseases: list, likelihoods: dict, evidence: dict, value) -> dict:
    """base_log_scores plus one more evidence's contribution - O(diseases), not O(diseases * answers)."""
    out = {}
    for disease in diseases:
        did = disease["id"]
        p = min(max(evidence_prob(likelihoods.get(did, {}), evidence, value), _EPS), 1 - _EPS)
        out[did] = base_log_scores[did] + math.log(p)
    return out


def expected_info_gain(base_posterior: dict, base_log_scores: dict, diseases: list, likelihoods: dict,
                        evidence: dict) -> float:
    """How much asking `evidence` next is expected to shrink the posterior's entropy.
    Takes the *current* posterior/log_scores (computed once by the caller for all candidate
    evidences, see `log_scores`) rather than the raw answers dict, so evaluating N candidate
    evidences costs O(N * diseases), not O(N * diseases * answers_so_far)."""
    base_entropy = entropy(base_posterior)
    etype = evidence.get("type", "binary")
    if etype == "binary":
        values = [True, False]
    elif etype == "categorical":
        values = [o["value"] for o in evidence.get("options", [])] or [None]
    else:
        # "all options selected" / "none selected" as the only two branches breaks down once an
        # evidence has more than a handful of options: P(all simultaneously) and P(none at all)
        # both underflow to ~0 for every disease (real DDXPlus evidences like "where is the pain",
        # E_55/E_57/E_133/E_152, have 100+ location options), silently returning base_entropy
        # itself - "this one question tells us everything", backwards. Approximate instead via
        # each option's own independent binary info gain (evidence_prob's multi branch already
        # treats options as independent) and take the best - a lower bound, not combinatorial.
        all_opts = [o["value"] for o in evidence.get("options", [])]
        if not all_opts:
            return 0.0
        return max(
            expected_info_gain(base_posterior, base_log_scores, diseases, likelihoods,
                                {"id": f"{evidence['id']}={opt}", "type": "binary"})
            for opt in all_opts
        )

    expected_entropy = 0.0
    for value in values:
        p_value = sum(
            base_posterior.get(d["id"], 0.0) * evidence_prob(likelihoods.get(d["id"], {}), evidence, value)
            for d in diseases
        )
        if p_value <= 0:
            continue
        new_post = normalize(_add_evidence(base_log_scores, diseases, likelihoods, evidence, value))
        expected_entropy += p_value * entropy(new_post)
    return base_entropy - expected_entropy


def why_contributions(disease_id: str, answers: dict, diseases: list, evidences_by_id: dict,
                       likelihoods: dict) -> list:
    """Per answered evidence, how many bits it moved this disease vs. the average (prior-weighted) disease.
    Positive = evidence pointed towards this disease; negative = away from it."""
    dl = likelihoods.get(disease_id, {})
    out = []
    for eid, value in answers.items():
        if value is None:
            continue  # "I don't know" - nothing to explain
        evidence = evidences_by_id.get(eid)
        if evidence is None:
            continue
        p_disease = min(max(evidence_prob(dl, evidence, value), _EPS), 1 - _EPS)
        marginal = sum(
            d["prior"] * evidence_prob(likelihoods.get(d["id"], {}), evidence, value) for d in diseases
        )
        marginal = min(max(marginal, _EPS), 1 - _EPS)
        effect = round(math.log2(p_disease) - math.log2(marginal), 3)
        out.append({"evidence": eid, "effect": effect})
    out.sort(key=lambda w: -abs(w["effect"]))
    return out
