"""Rare-disease metrics and calibration in eval/. Pins the fallback model (see tests/test_eval.py)."""

import pytest

from engine import core as engine_core
from engine.model_data import FALLBACK
from eval import metrics
from eval.run import _SYNTHETIC_SAMPLE, run


class _MockLLM:
    mock = True


@pytest.fixture(autouse=True)
def _pin_fallback_model(monkeypatch):
    monkeypatch.setattr(engine_core, "load_model", lambda: FALLBACK)


def test_rare_top_k_reports_count_and_accuracy():
    evals = [{"true_id": "r", "ranked_ids": ["r", "a"]}, {"true_id": "r", "ranked_ids": ["a", "r"]},
             {"true_id": "x", "ranked_ids": ["x"]}]
    assert metrics.rare_top_k(evals, {"r"}, 1) == {"n": 2, "accuracy": 0.5}
    assert metrics.rare_top_k(evals, {"r"}, 3) == {"n": 2, "accuracy": 1.0}
    assert metrics.rare_top_k(evals, {"none"}, 1) == {"n": 0, "accuracy": None}


def test_calibration_buckets_and_ece():
    evals = [
        {"true_id": "a", "ranked_ids": ["a"], "confidence": 0.95},
        {"true_id": "b", "ranked_ids": ["a"], "confidence": 1.0},
        {"true_id": "a", "ranked_ids": ["a"], "confidence": 0.5},
        {"true_id": "a", "ranked_ids": ["a"], "confidence": 0.1},
    ]
    cal = metrics.calibration(evals)
    ns = [b["n"] for b in cal["buckets"]]
    assert ns == [1, 1, 0, 2]
    assert cal["buckets"][3]["accuracy"] == 0.5
    expected = 0.25 * abs(1 - 0.5) + 0.25 * abs(1 - 0.1) \
        + 0.5 * abs(0.5 - 0.975)
    assert cal["ece"] == pytest.approx(expected, abs=1e-3)
    assert metrics.calibration([])["ece"] is None


def test_run_report_has_new_keys():
    pinned = (_SYNTHETIC_SAMPLE, "fallback-synthetic")
    report = run(llm=_MockLLM(), model=FALLBACK, patients=pinned)
    eng = report["engine"]
    for key in ("rare_recall", "rare_top1_prior_lt_0_01", "rare_top3_prior_lt_0_01",
                "rare_bottom10_top1", "rare_bottom10_top3", "calibration"):
        assert key in eng
    assert 1 <= len(eng["rare_bottom10_ids"]) <= 10
    assert sum(b["n"] for b in eng["calibration"]["buckets"]) == report["n_patients"]
