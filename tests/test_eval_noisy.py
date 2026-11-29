"""eval/noisy.py (ziadosti/0318): the noisy-patient rare-disease eval. Pinned to the tiny
fallback model (same reasoning as tests/test_eval.py), plus pure-function tests that need no model."""

import random

import pytest

from engine import core as engine_core
from engine.model_data import FALLBACK
from eval import noisy
from eval.run import _SYNTHETIC_SAMPLE
from eval.simulate import simulate_patient


class _MockLLM:
    mock = True


@pytest.fixture(autouse=True)
def _pin_fallback_model(monkeypatch):
    monkeypatch.setattr(engine_core, "load_model", lambda: FALLBACK)
    monkeypatch.setattr(engine_core, "_get_llm", lambda: _MockLLM())


def test_clean_mode_ranks_exactly_like_the_existing_clean_eval():
    for patient in _SYNTHETIC_SAMPLE:
        old = simulate_patient(patient, FALLBACK)
        new = noisy.play_patient(patient, FALLBACK, mode="clean")
        assert new["ranked_ids"] == old["ranked_ids"]
        assert new["questions_asked"] == old["questions_asked"]
        assert new["triage"] == old["triage"]
        assert all(t["noise"] == "exact" and t["given"] == t["true"] for t in new["transcript"])


def test_noisy_mode_is_reproducible_with_the_same_seed():
    patient = _SYNTHETIC_SAMPLE[2]
    a = noisy.play_patient(patient, FALLBACK, mode="noisy", seed=7, patient_key="x")
    b = noisy.play_patient(patient, FALLBACK, mode="noisy", seed=7, patient_key="x")
    assert a["transcript"] == b["transcript"] and a["ranked_ids"] == b["ranked_ids"]


def test_noisy_value_binary_rates():
    rng = random.Random(1)
    ev = {"id": "x", "type": "binary"}
    kinds = [noisy.noisy_value(ev, True, rng)[1] for _ in range(4000)]
    assert 0.12 < kinds.count("dont_know") / 4000 < 0.18
    assert 0.06 < kinds.count("flipped") / 4000 < 0.12
    assert set(kinds) <= {"exact", "dont_know", "flipped"}


def test_noisy_value_scale_stays_in_range_and_never_reports_shift_without_change():
    rng = random.Random(2)
    ev = {"id": "s", "type": "categorical", "options": [{"value": str(i)} for i in range(11)]}
    for true in ("0", "5", "10"):
        for _ in range(300):
            value, kind = noisy.noisy_value(ev, true, rng)
            if kind == "shifted":
                assert value != true and 0 <= int(value) <= 10 and abs(int(value) - int(true)) <= 2
            elif kind == "exact":
                assert value == true


def test_noisy_value_multi_drops_and_adds_only_valid_options():
    rng = random.Random(3)
    ev = {"id": "m", "type": "multi", "options": [{"value": v} for v in "abcdef"]}
    for _ in range(300):
        value, kind = noisy.noisy_value(ev, ["a", "b", "c"], rng)
        if value is not None:
            assert set(value) <= set("abcdef")
            if "added" not in kind:
                assert set(value) <= {"a", "b", "c"}


def test_opening_text_uses_only_true_symptoms_and_always_the_chief_complaint():
    keywords = {"_meta": {}, "E_1": {"evidence_id": "E_1", "value": True, "keywords_en": ["fever"], "keywords_sk": []},
                "E_2": {"evidence_id": "E_2", "value": True, "keywords_en": ["cough"], "keywords_sk": []},
                "E_3": {"evidence_id": "E_3", "value": True, "keywords_en": ["rash"], "keywords_sk": []}}
    patient = {"evidences": ["E_1", "E_2"], "initial_evidence": "E_2"}
    for seed in range(20):
        text, mentioned, left_out = noisy.opening_text(patient, keywords, random.Random(seed))
        assert "E_2" in mentioned and "E_3" not in mentioned and "rash" not in text
        assert set(mentioned) | set(left_out) == {"E_1", "E_2"}


def test_differential_scores():
    assert noisy.differential_scores({"a", "b"}, {"a", "c", "d", "e"}) == (0.25, 0.5, pytest.approx(1 / 3))
    assert noisy.differential_scores(set(), {"a"}) == (0.0, 0.0, 0.0)
    assert noisy.differential_scores({"z"}, {"a"}) == (0.0, 0.0, 0.0)


def test_ddx_metrics_threshold_and_top_k():
    evals = [{"probs": {"a": 0.9, "b": 0.06, "c": 0.04}, "ranked_ids": ["a", "b", "c"]}]
    pats = [{"differential": [["a", 0.5], ["b", 0.3]]}]
    assert noisy.ddx_metrics(evals, pats, threshold=0.05)["DDF1"] == 1.0
    assert noisy.ddx_metrics(evals, pats, threshold=0.5)["DDR"] == 0.5
    assert noisy.ddx_metrics(evals, pats, threshold=None, top_k=3)["DDP"] == pytest.approx(0.6667, abs=1e-3)
    assert noisy.ddx_metrics(evals, [{"differential": []}])["n"] == 0


def test_rare_cohort_is_balanced_seeded_and_only_rare():
    diseases = [{"id": f"d{i}", "prior": i / 100} for i in range(1, 6)]
    patients = [{"pathology": f"d{i}"} for i in range(1, 6) for _ in range(10)]
    ids = noisy.rare_disease_ids(patients, diseases, n_diseases=3, min_patients=4)
    assert ids == ["d1", "d2", "d3"]
    cohort = noisy.rare_cohort(patients, diseases, size=9, seed=1, n_diseases=3, min_patients=4)
    assert cohort == noisy.rare_cohort(patients, diseases, size=9, seed=1, n_diseases=3, min_patients=4)
    assert sorted(patients[i]["pathology"] for i in cohort) == ["d1"] * 3 + ["d2"] * 3 + ["d3"] * 3


def test_red_flag_safety_counts():
    oracle = [["r"], [], ["r"]]
    clean = [{"red_flags": ["r"], "triage": "112"}, {"red_flags": [], "triage": "home"},
             {"red_flags": [], "triage": "doctor"}]
    noisy_evals = [{"red_flags": [], "triage": "doctor"}, {"red_flags": ["r"], "triage": "112"},
                   {"red_flags": ["r"], "triage": "112"}]
    out = noisy.red_flag_safety(oracle, clean, noisy_evals)
    assert out["true_red_flag_patients"] == {"n": 2, "noisy_red_flag": 1, "noisy_emergency_triage": 1,
                                             "clean_red_flag": 1, "clean_emergency_triage": 1}
    assert out["clean_flagged_patients"]["noisy_red_flag"] == 0
    assert out["false_alarms"] == {"n_without_true_red_flag": 1, "clean_red_flag": 0, "noisy_red_flag": 1}
