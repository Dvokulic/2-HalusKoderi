"""Performance regression guard at roughly DDXPlus scale (ziadosti/2235-patrik-pre-david-
real-data-tests-and-speed.md: 49 diseases, 223 evidences, ~27s/patient before the fix because
expected_info_gain recomputed posterior() from scratch per candidate evidence).

Synthetic, not Patrik's real data (not available yet) - just structurally the same shape,
including the expensive ~100-option "multi" evidence he flagged (pain location), so a future
regression that reintroduces the O(candidates * diseases * answered) blowup gets caught here
before it ever reaches his real model.
"""

from __future__ import annotations

import random
import time

from engine import bayes
from engine import core as engine
from engine.model_data import ModelData

N_DISEASES = 49
N_BINARY_EVIDENCES = 200
N_CATEGORICAL_EVIDENCES = 20
N_MULTI_OPTIONS = 100


def _build_large_model() -> ModelData:
    rng = random.Random(42)
    disease_template = {"name_en": "D", "name_sk": "D", "severity": 1, "triage_default": "home",
                         "checkback_days": 3, "advice_en": [], "advice_sk": [], "source_url": "https://example.com"}
    diseases = [{**disease_template, "id": f"d{i}", "prior": rng.uniform(0.001, 0.2)} for i in range(N_DISEASES)]

    evidences = []
    for i in range(N_BINARY_EVIDENCES):
        evidences.append({"id": f"e{i}", "type": "binary", "options": []})
    for i in range(N_CATEGORICAL_EVIDENCES):
        evidences.append({"id": f"c{i}", "type": "categorical",
                           "options": [{"value": f"v{j}"} for j in range(5)]})
    evidences.append({"id": "pain_location", "type": "multi",
                       "options": [{"value": f"loc{j}"} for j in range(N_MULTI_OPTIONS)]})

    likelihoods = {}
    for d in diseases:
        table = {}
        for e in evidences:
            if e["type"] == "binary":
                table[e["id"]] = rng.uniform(0.01, 0.99)
            else:
                for opt in e["options"]:
                    table[f"{e['id']}={opt['value']}"] = rng.uniform(0.01, 0.99)
        likelihoods[d["id"]] = table

    return ModelData(diseases, evidences, likelihoods, red_flags=[], source="fallback")


def test_next_question_stays_fast_at_ddxplus_scale(monkeypatch):
    model = _build_large_model()
    monkeypatch.setattr(engine, "load_model", lambda: model)

    s = engine.new_session({}, "en")
    rng = random.Random(7)
    start = time.perf_counter()
    for _ in range(10):
        q = engine.next_question(s)
        if q is None:
            break
        value = rng.choice([True, False]) if q["type"] == "binary" else (
            [rng.choice(["loc0", "loc1"])] if q["type"] == "multi" else q["options"][0]["value"])
        s = engine.answer(s, q["id"], value)
    elapsed = time.perf_counter() - start

    assert elapsed < 2.0, f"10 next_question calls took {elapsed:.2f}s at ~{N_DISEASES} diseases / " \
                          f"{len(model.evidences)} evidences - the old code took ~27s/patient here"


def test_expected_info_gain_cost_does_not_grow_with_answers_already_given():
    # The whole point of the base_posterior/base_log_scores refactor: evaluating one candidate
    # costs the same whether 0 or 100 evidences were already answered.
    model = _build_large_model()
    candidate = model.evidences_by_id["e150"]

    def time_one_candidate(n_answered: int) -> float:
        answers = {f"e{i}": True for i in range(n_answered)}
        base_scores = bayes.log_scores(answers, model.diseases, model.evidences_by_id, model.likelihoods)
        base_post = bayes.normalize(base_scores)
        start = time.perf_counter()
        bayes.expected_info_gain(base_post, base_scores, model.diseases, model.likelihoods, candidate)
        return time.perf_counter() - start

    time_one_candidate(0)  # warm up (import/attribute lookups)
    few = min(time_one_candidate(1) for _ in range(5))
    many = min(time_one_candidate(100) for _ in range(5))
    assert many < few * 10 + 0.01  # generous bound - must not scale linearly with answers_so_far
