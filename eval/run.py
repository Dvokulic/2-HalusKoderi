"""CLI: python -m eval.run [--n N] [--lang sk|en]

Reads data/test_patients.jsonl (PLAN.md 5.1, owned by Patrik - a DDXPlus test sample).
Until that file exists, falls back to a tiny hand-made sample over engine/model_data.py's own
fallback model, clearly labelled as such in the saved report, so this command is never a hard
failure during the hackathon and the pipeline stays testable before Patrik's data lands.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from engine.llm import LLM
from engine.model_data import load_model
from eval import metrics
from eval.baseline import llm_baseline_predict, majority_class_predict
from eval.simulate import patient_symptom_text, simulate_patient

TEST_PATIENTS_PATH = Path(__file__).resolve().parent.parent / "data" / "test_patients.jsonl"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

RARE_PRIOR_THRESHOLD = 0.05
VERY_RARE_PRIOR_THRESHOLD = 0.01

# A handful of hand-made patients over the fallback model's own 4 diseases (engine/model_data.py),
# used only when data/test_patients.jsonl does not exist yet.
_SYNTHETIC_SAMPLE = [
    {"age": 30, "sex": "F", "evidences": ["fever", "cough", "onset=sudden", "duration=short"],
     "initial_evidence": "fever", "pathology": "influenza", "differential": []},
    {"age": 45, "sex": "M", "evidences": ["cough", "onset=gradual", "duration=long"],
     "initial_evidence": "cough", "pathology": "urti", "differential": []},
    {"age": 60, "sex": "M", "evidences": ["fever", "cough", "shortness_of_breath", "duration=long"],
     "initial_evidence": "shortness_of_breath", "pathology": "pneumonia", "differential": []},
    {"age": 50, "sex": "F", "evidences": ["cough", "shortness_of_breath", "onset=gradual", "duration=long"],
     "initial_evidence": "cough", "pathology": "sarcoidosis", "differential": []},
]


def _load_patients() -> tuple[list[dict], str]:
    if TEST_PATIENTS_PATH.exists():
        with open(TEST_PATIENTS_PATH, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()], "data/test_patients.jsonl"
    return _SYNTHETIC_SAMPLE, "fallback-synthetic (data/test_patients.jsonl not created yet)"


def run(n: int | None = None, lang: str = "en", llm: LLM | None = None, model=None,
        patients: tuple[list[dict], str] | None = None) -> dict:
    model = model or load_model()
    patients, patients_source = patients or _load_patients()
    if n:
        patients = patients[:n]

    llm = llm or LLM()
    evals = []
    unmatched = 0
    baseline_hits = 0
    baseline_n = 0
    for patient in patients:
        e = simulate_patient(patient, model, lang=lang)
        if e["true_id"] is None:
            unmatched += 1
            continue
        evals.append(e)

        guess = llm_baseline_predict(patient_symptom_text(patient, model, lang), model.diseases, llm)
        if guess is None:
            guess = majority_class_predict(model.diseases)
        baseline_n += 1
        baseline_hits += int(guess == e["true_id"])

    rare_ids = {d["id"] for d in model.diseases if d["prior"] < RARE_PRIOR_THRESHOLD}
    very_rare_ids = {d["id"] for d in model.diseases if d["prior"] < VERY_RARE_PRIOR_THRESHOLD}
    present = {e["true_id"] for e in evals}
    lowest = sorted((d for d in model.diseases if d["id"] in present), key=lambda d: d["prior"])[:10]
    bottom10_ids = {d["id"] for d in lowest}
    return {
        "timestamp": time.strftime("%Y-%m-%d %H:%M"),
        "model_source": model.source,
        "patients_source": patients_source,
        "n_patients": len(evals),
        "unmatched_pathology": unmatched,
        "engine": {
            "top1_accuracy": round(metrics.top_k_accuracy(evals, 1), 3),
            "top3_accuracy": round(metrics.top_k_accuracy(evals, 3), 3),
            "avg_questions": round(metrics.avg_questions(evals), 2) if evals else None,
            "rare_recall": metrics.rare_recall(evals, rare_ids),  # legacy: recall@5, prior < 0.05
            "rare_top1_prior_lt_0_01": metrics.rare_top_k(evals, very_rare_ids, 1),
            "rare_top3_prior_lt_0_01": metrics.rare_top_k(evals, very_rare_ids, 3),
            "rare_bottom10_top1": metrics.rare_top_k(evals, bottom10_ids, 1),
            "rare_bottom10_top3": metrics.rare_top_k(evals, bottom10_ids, 3),
            "rare_bottom10_ids": [d["id"] for d in lowest],
            "calibration": metrics.calibration(evals),
        },
        "baseline": {
            "note": "plain LLM given only the disease list and symptoms, no priors, no math",
            "mock": llm.mock,
            "accuracy": round(baseline_hits / baseline_n, 3) if baseline_n else None,
        },
    }


def main(argv=None) -> dict:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=None, help="limit to the first N patients")
    parser.add_argument("--lang", choices=["sk", "en"], default="en")
    args = parser.parse_args(argv)

    report = run(n=args.n, lang=args.lang)

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"{time.strftime('%H%M')}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"Patients: {report['n_patients']} (source: {report['patients_source']}, "
          f"model: {report['model_source']}, unmatched pathology: {report['unmatched_pathology']})")
    print(f"Engine  top-1: {report['engine']['top1_accuracy']}  top-3: {report['engine']['top3_accuracy']}  "
          f"avg questions: {report['engine']['avg_questions']}  "
          f"recall@5 (prior<0.05): {report['engine']['rare_recall']}")
    eng = report["engine"]
    for key, label in [("rare_top1_prior_lt_0_01", "rare (prior<0.01) top-1"),
                       ("rare_top3_prior_lt_0_01", "rare (prior<0.01) top-3"),
                       ("rare_bottom10_top1", "bottom-10 prior top-1"),
                       ("rare_bottom10_top3", "bottom-10 prior top-3")]:
        print(f"  {label}: {eng[key]['accuracy']} (n={eng[key]['n']})")
    print(f"  calibration ECE: {eng['calibration']['ece']}")
    for b in eng["calibration"]["buckets"]:
        print(f"    {b['bucket']}: n={b['n']} accuracy={b['accuracy']} mean conf={b['mean_confidence']}")
    baseline_tag = " (mock - majority class, not a real LLM)" if report["baseline"]["mock"] else ""
    print(f"Baseline accuracy{baseline_tag}: {report['baseline']['accuracy']}")
    print(f"Saved: {out_path}")
    return report


if __name__ == "__main__":
    main()
