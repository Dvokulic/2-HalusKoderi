"""eval/ must work on the fallback model too (no API key, no data/test_patients.jsonl yet) -
CLAUDE.md: without LLM_API_KEY everything must still work. These tests force mock mode via a
stub instead of relying on the real environment, so they stay deterministic and never hit the
network even on a machine (like this one) that does have LLM_API_KEY configured. They also pin
the fallback model explicitly (engine.model_data.FALLBACK), rather than relying on
data/model/*.json not existing on disk, so they stay correct once Patrik's real data is committed
(ziadosti/2235-patrik-pre-david-real-data-tests-and-speed.md).

simulate_patient(patient, FALLBACK) only uses that `model` argument for its own bookkeeping
(evidence lookups, scoring) - the actual engine.next_question/answer/result calls inside it go
through engine.core's own module-level load_model(), so that must be pinned too, or a real
data/model/*.json on disk makes next_question return real DDXPlus ids that don't exist in the
fallback model's evidences_by_id (found by Patrik, ziadosti/2335)."""

import pytest

from engine import core as engine_core
from engine.model_data import FALLBACK
from eval import metrics
from eval.baseline import llm_baseline_predict, majority_class_predict
from eval.run import _SYNTHETIC_SAMPLE, run
from eval.simulate import match_disease_id, patient_symptom_text, simulate_patient


class _MockLLM:
    mock = True


@pytest.fixture(autouse=True)
def _pin_fallback_model(monkeypatch):
    monkeypatch.setattr(engine_core, "load_model", lambda: FALLBACK)


def test_top_k_accuracy():
    evals = [{"true_id": "a", "ranked_ids": ["a", "b"]}, {"true_id": "b", "ranked_ids": ["a", "b"]}]
    assert metrics.top_k_accuracy(evals, 1) == 0.5
    assert metrics.top_k_accuracy(evals, 2) == 1.0
    assert metrics.top_k_accuracy([], 1) == 0.0


def test_rare_recall_none_without_rare_patients():
    evals = [{"true_id": "a", "ranked_ids": ["a"]}]
    assert metrics.rare_recall(evals, rare_ids={"zebra"}) is None


def test_rare_recall_counts_hits_within_k():
    evals = [{"true_id": "rare", "ranked_ids": ["a", "b", "rare"]},
             {"true_id": "rare", "ranked_ids": ["a", "b", "c", "d", "e", "rare"]}]
    assert metrics.rare_recall(evals, rare_ids={"rare"}, k=3) == 0.5


def test_match_disease_id_is_case_insensitive_on_id_or_name():
    diseases = [{"id": "influenza", "name_en": "Influenza", "name_sk": "Chrípka"}]
    assert match_disease_id("INFLUENZA", diseases) == "influenza"
    assert match_disease_id("chrípka", diseases) == "influenza"
    assert match_disease_id("unknown disease", diseases) is None
    assert match_disease_id(None, diseases) is None


def test_simulate_patient_recovers_the_true_disease_on_an_easy_case():
    patient = {"age": 30, "sex": "F", "evidences": ["fever", "cough", "onset=sudden", "duration=short"],
               "initial_evidence": "fever", "pathology": "influenza"}
    e = simulate_patient(patient, FALLBACK)
    assert e["true_id"] == "influenza"
    assert e["ranked_ids"][0] == "influenza"
    assert e["questions_asked"] > 0


def test_patient_symptom_text_lists_only_known_evidences():
    patient = {"evidences": ["fever"], "initial_evidence": None}
    text = patient_symptom_text(patient, FALLBACK)
    assert "fever" in text.lower()
    assert "cough" not in text.lower()


def test_majority_class_predict_picks_highest_prior():
    assert majority_class_predict(FALLBACK.diseases) == "influenza"


def test_llm_baseline_returns_none_when_mock():
    assert llm_baseline_predict("fever and cough", FALLBACK.diseases, _MockLLM()) is None


def test_run_on_synthetic_sample_produces_a_complete_report():
    pinned_patients = (_SYNTHETIC_SAMPLE, "fallback-synthetic (data/test_patients.jsonl not created yet)")
    report = run(n=len(_SYNTHETIC_SAMPLE), lang="en", llm=_MockLLM(), model=FALLBACK, patients=pinned_patients)
    assert report["n_patients"] == len(_SYNTHETIC_SAMPLE)
    assert report["patients_source"].startswith("fallback-synthetic")
    assert 0.0 <= report["engine"]["top1_accuracy"] <= 1.0
    assert report["baseline"]["mock"] is True
    assert report["baseline"]["accuracy"] is not None
