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


def _softmax(log_scores: dict) -> dict:
    top = max(log_scores.values())
    exps = {k: math.exp(v - top) for k, v in log_scores.items()}
    total = sum(exps.values()) or 1.0
    return {k: v / total for k, v in exps.items()}


def posterior(answers: dict, diseases: list, evidences_by_id: dict, likelihoods: dict,
              use_prior: bool = True) -> dict:
    """{disease_id: probability}, normalized to sum to 1.
    use_prior=False drops prevalence (PLAN's "match": how well symptoms fit, ignoring prevalence)."""
    log_scores = {}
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
        log_scores[did] = log_p
    return _softmax(log_scores)


def entropy(dist: dict) -> float:
    return -sum(p * math.log2(p) for p in dist.values() if p > 0)


def expected_info_gain(answers: dict, diseases: list, evidences_by_id: dict, likelihoods: dict,
                        evidence: dict) -> float:
    """How much asking `evidence` next is expected to shrink the posterior's entropy."""
    base_posterior = posterior(answers, diseases, evidences_by_id, likelihoods)
    base_entropy = entropy(base_posterior)
    etype = evidence.get("type", "binary")
    if etype == "binary":
        values = [True, False]
    elif etype == "categorical":
        values = [o["value"] for o in evidence.get("options", [])] or [None]
    else:
        all_opts = [o["value"] for o in evidence.get("options", [])]
        values = [all_opts, []]

    expected_entropy = 0.0
    for value in values:
        p_value = sum(
            base_posterior.get(d["id"], 0.0) * evidence_prob(likelihoods.get(d["id"], {}), evidence, value)
            for d in diseases
        )
        if p_value <= 0:
            continue
        new_answers = dict(answers)
        new_answers[evidence["id"]] = value
        new_post = posterior(new_answers, diseases, evidences_by_id, likelihoods)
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
