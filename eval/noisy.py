"""Noisy-patient eval on rare diseases (David, ziadosti/0318).

    python -m eval.noisy [--workers 4] [--clean-n 2000] [--seed 2026] [--report]

The normal eval (eval/simulate.py) answers every question with the patient's exact true evidence.
This module adds, WITHOUT touching that clean path:

1. a rare cohort - 100 test patients whose true pathology is among the lowest-prior diseases
   (`rare_cohort`, definition in its docstring);
2. a noisy answering mode (`noisy_value`, rates in NOISE_RATES) - "don't know", wrong answers,
   imprecise pain scales, forgotten/extra multi options - plus an opening free-text message built
   from only a SUBSET of the patient's true symptoms (`opening_text`), passed through
   engine.free_text exactly like the app does (mock mode = keyword fallback, no API key needed);
3. red-flag safety: whether patients whose TRUE evidences satisfy a red-flag rule still get the
   red flag / an emergency-level triage when answering noisily;
4. the DDXPlus paper's differential metrics (DDR/DDP/DDF1, GTPA@1) of our posterior vs. the
   patient's own DDXPlus `differential`.

`play_patient(..., mode="clean")` is the same interview loop as eval/simulate.py's
simulate_patient (tests/test_eval_noisy.py checks they rank identically); it only additionally
records the posterior probabilities, the transcript and the result()'s triage/red flag.
Raw output goes to eval/results/noisy_rare_<HHMM>.json (git-ignored).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

from engine import bayes
from engine import core as engine
from engine.free_text_keywords import load_keywords
from engine.model_data import ModelData, load_model
from eval.simulate import _known_evidences, _resolve_value, match_disease_id

ROOT = Path(__file__).resolve().parent.parent
TEST_PATIENTS_PATH = ROOT / "data" / "test_patients.jsonl"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
REPORT_PATH = Path(__file__).resolve().parent / "NOISY_RARE.md"

DEFAULT_SEED = 2026
COHORT_SIZE = 100
RARE_N_DISEASES = 15        # the 15 lowest-prior diseases ...
RARE_MIN_TEST_PATIENTS = 4  # ... among those with at least this many patients in the test sample

# Per asked question, applied in this order. Chosen to be pessimistic-but-plausible for a lay
# person answering a symptom checker; documented in eval/NOISY_RARE.md.
NOISE_RATES = {
    "dont_know": 0.15,          # any question type: answers "I don't know" (value None)
    "binary_flip": 0.10,        # binary: says the opposite (misremembers / misunderstands). Applies to
                                # red-flag evidences too - their safety is reported separately
    "scale_shift": 0.30,        # 0-10 scale: off by 1 or 2 (people are imprecise about pain scales)
    "categorical_other": 0.10,  # other categorical (rash colour, travel, yes/no V_10/V_12): a different option
    "multi_drop": 0.25,         # multi: each true selected option is forgotten independently
    "multi_add": 0.10,          # multi: one extra, wrong option is added
    "opening_keep": 0.50,       # opening text: each true keyword-able symptom besides the chief
                                # complaint is mentioned with this probability ...
    "opening_max_extra": 3,     # ... at most this many of them (people mention 1-4 things, not 20)
}
EMERGENCY_TRIAGE = ("112", "emergency")
DDX_THRESHOLDS = (0.01, 0.05, 0.10)
DDX_PRIMARY_THRESHOLD = 0.01


# ---------------------------------------------------------------- cohort

def load_patients(path: Path = TEST_PATIENTS_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def rare_disease_ids(patients: list[dict], diseases: list, n_diseases: int = RARE_N_DISEASES,
                     min_patients: int = RARE_MIN_TEST_PATIENTS) -> list[str]:
    """The `n_diseases` lowest-prior diseases (data/model/diseases.json `prior`) that have at
    least `min_patients` patients in the test sample (bronchiolitis and Ebola have none in the
    2 000-patient sample, so they can't be measured and are skipped). Ordered rarest first."""
    counts = Counter(match_disease_id(p.get("pathology"), diseases) for p in patients)
    ordered = sorted(diseases, key=lambda d: (d["prior"], d["id"]))
    return [d["id"] for d in ordered if counts.get(d["id"], 0) >= min_patients][:n_diseases]


def rare_cohort(patients: list[dict], diseases: list, size: int = COHORT_SIZE, seed: int = DEFAULT_SEED,
                n_diseases: int = RARE_N_DISEASES, min_patients: int = RARE_MIN_TEST_PATIENTS) -> list[int]:
    """Indices into `patients`: balanced round-robin over rare_disease_ids (each disease's
    patients shuffled with a fixed seed), so no single rare disease dominates the cohort."""
    rare = rare_disease_ids(patients, diseases, n_diseases, min_patients)
    rng = random.Random(seed)
    pools = {}
    for did in rare:
        idx = [i for i, p in enumerate(patients) if match_disease_id(p.get("pathology"), diseases) == did]
        rng.shuffle(idx)
        pools[did] = idx
    chosen = []
    while len(chosen) < size and any(pools.values()):
        for did in rare:
            if pools[did] and len(chosen) < size:
                chosen.append(pools[did].pop())
    return chosen


# ---------------------------------------------------------------- noisy answers

def _is_scale(evidence: dict) -> bool:
    values = [o["value"] for o in evidence.get("options", [])]
    return bool(values) and all(v.isdigit() for v in values)


def noisy_value(evidence: dict, true_value, rng: random.Random, rates: dict = NOISE_RATES):
    """(value given by a noisy patient, noise kind). kind is "exact" when nothing changed."""
    if rng.random() < rates["dont_know"]:
        return None, "dont_know"
    etype = evidence.get("type", "binary")
    options = [o["value"] for o in evidence.get("options", [])]
    if etype == "binary":
        if rng.random() < rates["binary_flip"]:
            return (not true_value), "flipped"
        return true_value, "exact"
    if etype == "categorical":
        if not options or true_value not in options:
            return true_value, "exact"
        if _is_scale(evidence):
            if rng.random() < rates["scale_shift"]:
                v = int(true_value) + rng.choice([-2, -1, 1, 2])
                lo, hi = int(options[0]), int(options[-1])
                v = min(hi, max(lo, v))
                if str(v) != true_value:
                    return str(v), "shifted"
            return true_value, "exact"
        if rng.random() < rates["categorical_other"]:
            return rng.choice([o for o in options if o != true_value]), "other_option"
        return true_value, "exact"
    # multi
    kept = [v for v in (true_value or []) if rng.random() >= rates["multi_drop"]]
    kinds = []
    if len(kept) < len(true_value or []):
        kinds.append("dropped")
    if rng.random() < rates["multi_add"]:
        extra = [o for o in options if o not in kept and o not in (true_value or [])]
        if extra:
            kept.append(rng.choice(extra))
            kinds.append("added")
    return kept, ("+".join(kinds) or "exact")


def opening_text(patient: dict, keywords: dict | None, rng: random.Random, rates: dict = NOISE_RATES,
                 lang: str = "en") -> tuple[str | None, list[str], list[str]]:
    """(text, mentioned keys, left-out keys). Builds a short first message from a SUBSET of the
    patient's true symptoms using data/curated/free_text_keywords.json phrases: the chief
    complaint (DDXPlus initial_evidence) when it has a phrase, plus up to opening_max_extra other
    true symptoms, each kept with probability opening_keep. Returns (None, [], all) when nothing
    true is expressible in words."""
    if not keywords:
        return None, [], []
    known = _known_evidences(patient)
    expressible = [k for k in keywords if k != "_meta" and k in known]
    if not expressible:
        return None, [], []
    chief = patient.get("initial_evidence")
    mentioned = [chief] if chief in expressible else []
    others = [k for k in sorted(expressible) if k != chief]
    rng.shuffle(others)
    for k in others:
        if len([m for m in mentioned if m != chief]) >= rates["opening_max_extra"]:
            break
        if rng.random() < rates["opening_keep"]:
            mentioned.append(k)
    if not mentioned:  # always say at least one true thing
        mentioned.append(others[0])
    phrases = [rng.choice(keywords[k][f"keywords_{lang}"] or keywords[k]["keywords_en"]) for k in mentioned]
    joined = ", ".join(phrases[:-1]) + (" and " if len(phrases) > 1 else "") + phrases[-1]
    text = (f"Hi, I have {joined}." if lang == "en" else f"Dobrý deň, mám {joined}.")
    left_out = [k for k in expressible if k not in mentioned]
    return text, mentioned, left_out


# ---------------------------------------------------------------- one interview

def true_answers(patient: dict, model: ModelData) -> dict:
    """What a perfect patient would answer to EVERY evidence (same rule as the clean eval)."""
    known = _known_evidences(patient)
    return {e["id"]: _resolve_value(e, known) for e in model.evidences}


def oracle_red_flags(patient: dict, model: ModelData) -> list[str]:
    """Red-flag rule ids the patient's TRUE evidences satisfy (whether or not they're ever asked)."""
    return [r["id"] for r in engine._triggered_red_flags(true_answers(patient, model), model.red_flags)]


def play_patient(patient: dict, model: ModelData, mode: str = "clean", seed: int = DEFAULT_SEED,
                 patient_key: str = "", with_opening: bool = False, lang: str = "en",
                 max_questions: int = 20, rates: dict = NOISE_RATES) -> dict:
    """mode="clean" (with_opening=False): identical to eval.simulate.simulate_patient.
    mode="noisy": noisy_value() per question. with_opening: first send an opening free-text
    message built from a subset of the true symptoms (either mode). RNG seeded per patient, so runs repeat."""
    known = _known_evidences(patient)
    rng = random.Random(f"{seed}:{patient_key}")
    s = engine.new_session({"age": patient.get("age"), "sex": patient.get("sex")}, lang)
    opening = None
    if with_opening:
        text, mentioned, left_out = opening_text(patient, load_keywords(), rng, rates, lang)
        if text:
            before = dict(s["answers"])
            s = engine.free_text(s, text)
            parsed = {k: v for k, v in s["answers"].items() if k not in before}
            truth = {k: _resolve_value(model.evidences_by_id[k], known) for k in parsed}
            opening = {"text": text, "mentioned": mentioned, "left_out": left_out, "parsed": parsed,
                       "parsed_wrong": sorted(k for k, v in parsed.items() if not _matches_truth(v, truth[k]))}
    transcript = []
    asked = 0
    while asked < max_questions:
        q = engine.next_question(s)
        if q is None:
            break
        evidence = model.evidences_by_id[q["id"]]
        truth = _resolve_value(evidence, known)
        value, kind = (truth, "exact") if mode == "clean" else noisy_value(evidence, truth, rng, rates)
        s = engine.answer(s, q["id"], value)
        transcript.append({"id": q["id"], "type": q["type"], "true": truth, "given": value, "noise": kind})
        asked += 1

    post = bayes.posterior(s["answers"], model.diseases, model.evidences_by_id, model.likelihoods)
    ranked_ids = sorted(post, key=lambda did: post[did], reverse=True)
    r = engine.result(s)
    return {
        "true_id": match_disease_id(patient.get("pathology"), model.diseases),
        "ranked_ids": ranked_ids,
        "probs": {did: round(post[did], 5) for did in ranked_ids if post[did] >= 1e-4},
        "questions_asked": asked,
        "triage": r["triage"],
        "confidence": r["confidence"],
        "top3": [t["id"] for t in r["top"]],
        "rare_watch": [w["id"] for w in r["rare_watch"]],
        "red_flags": [x["id"] for x in engine._triggered_red_flags(s["answers"], model.red_flags)],
        "opening": opening,
        "transcript": transcript,
    }


def _matches_truth(given, truth) -> bool:
    if isinstance(truth, list):
        return set(given if isinstance(given, list) else [given]) <= set(truth)
    return given == truth


# ---------------------------------------------------------------- metrics (pure)

def differential_scores(pred: set, gt: set) -> tuple[float, float, float]:
    """(DDR, DDP, DDF1) for one patient - recall/precision/F1 of the predicted differential set
    vs. the DDXPlus ground-truth differential set (Tchango et al., NeurIPS 2022)."""
    if not pred or not gt:
        return 0.0, 0.0, 0.0
    hit = len(pred & gt)
    r, p = hit / len(gt), hit / len(pred)
    return r, p, (2 * r * p / (r + p) if hit else 0.0)


def ddx_metrics(evals: list[dict], patients: list[dict], threshold: float | None = DDX_PRIMARY_THRESHOLD,
                top_k: int | None = None) -> dict:
    """Averages over patients with a non-empty DDXPlus differential. Predicted set: our posterior
    diseases with probability >= threshold (or the top_k by probability). DDR/DDP/DDF1 are
    per-patient averages; DDF1_of_means = harmonic mean of mean DDR and mean DDP."""
    rs, ps, fs, n, sizes = 0.0, 0.0, 0.0, 0, 0
    for e, p in zip(evals, patients):
        gt = {d for d, _ in p.get("differential") or []}
        if not gt:
            continue
        if top_k:
            pred = set(e["ranked_ids"][:top_k])
        else:
            pred = {d for d, prob in e["probs"].items() if prob >= threshold} or set(e["ranked_ids"][:1])
        r, pr, f = differential_scores(pred, gt)
        rs, ps, fs, n, sizes = rs + r, ps + pr, fs + f, n + 1, sizes + len(pred)
    if not n:
        return {"n": 0}
    ddr, ddp = rs / n, ps / n
    return {"n": n, "DDR": round(ddr, 4), "DDP": round(ddp, 4), "DDF1": round(fs / n, 4),
            "DDF1_of_means": round(2 * ddr * ddp / (ddr + ddp), 4) if ddr + ddp else 0.0,
            "avg_pred_size": round(sizes / n, 2)}


def summarize(evals: list[dict]) -> dict:
    n = len(evals)
    if not n:
        return {"n": 0}
    top1 = sum(e["true_id"] == e["ranked_ids"][0] for e in evals)
    top3 = sum(e["true_id"] in e["ranked_ids"][:3] for e in evals)
    shown = sum(e["true_id"] in e["top3"] or e["true_id"] in e["rare_watch"] for e in evals)
    triage = Counter(e["triage"] for e in evals)
    return {"n": n, "top1": round(top1 / n, 3), "top3": round(top3 / n, 3),
            "rare_recall_shown": round(shown / n, 3),
            "avg_questions": round(sum(e["questions_asked"] for e in evals) / n, 2),
            "red_flag_rate": round(sum(bool(e["red_flags"]) for e in evals) / n, 3),
            "triage": {k: triage.get(k, 0) for k in ("112", "emergency", "doctor", "home")}}


def red_flag_safety(oracle: list[list[str]], clean: list[dict], noisy: list[dict]) -> dict:
    """Patients whose TRUE evidences satisfy a red flag (oracle) and patients the clean interview
    flagged - how many of each the noisy interview still flags / sends to 112 or emergency."""
    def block(idx):
        k = len(idx)
        return {"n": k,
                "noisy_red_flag": sum(bool(noisy[i]["red_flags"]) for i in idx),
                "noisy_emergency_triage": sum(noisy[i]["triage"] in EMERGENCY_TRIAGE for i in idx),
                "clean_red_flag": sum(bool(clean[i]["red_flags"]) for i in idx),
                "clean_emergency_triage": sum(clean[i]["triage"] in EMERGENCY_TRIAGE for i in idx)}
    oracle_idx = [i for i, o in enumerate(oracle) if o]
    clean_idx = [i for i, e in enumerate(clean) if e["red_flags"]]
    none_idx = [i for i, o in enumerate(oracle) if not o]
    return {
        "true_red_flag_patients": block(oracle_idx),
        "clean_flagged_patients": block(clean_idx),
        "false_alarms": {"n_without_true_red_flag": len(none_idx),
                         "clean_red_flag": sum(bool(clean[i]["red_flags"]) for i in none_idx),
                         "noisy_red_flag": sum(bool(noisy[i]["red_flags"]) for i in none_idx)},
    }


def _by_rule(oracle: list[list[str]], noisy: list[dict], clean: list[dict]) -> dict:
    """Per red-flag rule: patients whose true evidences satisfy it, and how many the clean / noisy
    interview flagged with ANY red flag."""
    out = {}
    for o, n, c in zip(oracle, noisy, clean):
        for rule in o:
            b = out.setdefault(rule, {"n": 0, "clean_any_flag": 0, "noisy_any_flag": 0})
            b["n"] += 1
            b["clean_any_flag"] += bool(c["red_flags"])
            b["noisy_any_flag"] += bool(n["red_flags"])
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["n"]))


def noise_counts(evals: list[dict]) -> dict:
    c = Counter(t["noise"] for e in evals for t in e["transcript"])
    return dict(sorted(c.items()))


# ---------------------------------------------------------------- parallel runner

def _job(args):
    idx, patient, mode, seed, with_opening = args
    return idx, play_patient(patient, load_model(), mode=mode, seed=seed, patient_key=str(idx),
                             with_opening=with_opening)


def _run_many(jobs: list[tuple], workers: int) -> dict:
    """{patient index: play_patient result} for one batch (all jobs share mode/opening)."""
    if workers <= 1:
        return dict(_job(j) for j in jobs)
    from multiprocessing import Pool
    out = {}
    with Pool(workers) as pool:
        for done, (i, r) in enumerate(pool.imap_unordered(_job, jobs, chunksize=4), 1):
            out[i] = r
            if done % 100 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)
    return out


def run(workers: int = 4, clean_n: int = 2000, seed: int = DEFAULT_SEED, rf_extra: bool = True) -> dict:
    model = load_model()
    patients = load_patients()
    cohort = rare_cohort(patients, model.diseases, seed=seed)
    clean_idx = sorted(set(range(min(clean_n, len(patients)))) | set(cohort))

    t0 = time.time()
    clean = _run_many([(i, patients[i], "clean", seed, False) for i in clean_idx], workers)
    noisy = _run_many([(i, patients[i], "noisy", seed, True) for i in cohort], workers)
    noisy_no_open = _run_many([(i, patients[i], "noisy", seed, False) for i in cohort], workers)
    clean_open = _run_many([(i, patients[i], "clean", seed, True) for i in cohort], workers)
    clean_by_i, noisy_by_i, nno_by_i = clean, noisy, noisy_no_open
    # Red-flag safety on a bigger base than the 100: every clean-run patient whose TRUE evidences
    # satisfy a red flag (any disease, not just rare ones), answered noisily (with opening text).
    rf_safety_all = None
    if rf_extra:
        rf_idx = [i for i in sorted(clean) if oracle_red_flags(patients[i], model)]
        extra = _run_many([(i, patients[i], "noisy", seed, True) for i in rf_idx if i not in noisy], workers)
        rf_noisy = {**{i: noisy[i] for i in rf_idx if i in noisy}, **extra}
        rf_oracle = [oracle_red_flags(patients[i], model) for i in rf_idx]
        rf_safety_all = red_flag_safety(rf_oracle, [clean[i] for i in rf_idx], [rf_noisy[i] for i in rf_idx])
        rf_safety_all["by_rule"] = _by_rule(rf_oracle, [rf_noisy[i] for i in rf_idx], [clean[i] for i in rf_idx])

    c_clean = [clean_by_i[i] for i in cohort]
    c_noisy = [noisy_by_i[i] for i in cohort]
    c_nno = [nno_by_i[i] for i in cohort]
    c_copen = [clean_open[i] for i in cohort]
    c_pat = [patients[i] for i in cohort]
    oracle = [oracle_red_flags(p, model) for p in c_pat]
    full_idx = list(range(min(clean_n, len(patients))))
    full_clean = [clean_by_i[i] for i in full_idx]
    full_pat = [patients[i] for i in full_idx]

    def ddx_block(evals, pats):
        out = {f"p>={t}": ddx_metrics(evals, pats, threshold=t) for t in DDX_THRESHOLDS}
        out["top3"] = ddx_metrics(evals, pats, threshold=None, top_k=3)
        out["GTPA@1"] = summarize(evals)["top1"]
        out["GTPA_in_pred_p>=0.01"] = round(sum(
            e["true_id"] in {d for d, pr in e["probs"].items() if pr >= DDX_PRIMARY_THRESHOLD}
            for e in evals) / len(evals), 3)
        return out

    return {
        "timestamp": time.strftime("%Y-%m-%d %H:%M"),
        "seed": seed,
        "runtime_s": round(time.time() - t0),
        "llm_mock": engine._get_llm().mock,
        "noise_rates": NOISE_RATES,
        "rare_diseases": [{"id": did, "prior": next(d["prior"] for d in model.diseases if d["id"] == did),
                           "in_cohort": sum(match_disease_id(p["pathology"], model.diseases) == did for p in c_pat)}
                          for did in rare_disease_ids(patients, model.diseases)],
        "cohort_indices": cohort,
        "cohort": {"clean": summarize(c_clean), "noisy": summarize(c_noisy),
                   "noisy_no_opening": summarize(c_nno), "clean_with_opening": summarize(c_copen)},
        "noise_counts": {"noisy": noise_counts(c_noisy), "noisy_no_opening": noise_counts(c_nno)},
        "opening": {
            "n_with_text": sum(1 for e in c_noisy if e["opening"]),
            "avg_mentioned": round(sum(len(e["opening"]["mentioned"]) for e in c_noisy if e["opening"])
                                   / max(1, sum(1 for e in c_noisy if e["opening"])), 2),
            "avg_left_out": round(sum(len(e["opening"]["left_out"]) for e in c_noisy if e["opening"])
                                  / max(1, sum(1 for e in c_noisy if e["opening"])), 2),
            "parsed_wrong_total": sum(len(e["opening"]["parsed_wrong"]) for e in c_noisy if e["opening"]),
        },
        "red_flag_safety": {"noisy": red_flag_safety(oracle, c_clean, c_noisy),
                            "noisy_no_opening": red_flag_safety(oracle, c_clean, c_nno),
                            "clean_with_opening": red_flag_safety(oracle, c_clean, c_copen),
                            "all_true_red_flag_patients_noisy": rf_safety_all},
        "ddx": {"clean_full": dict(n_patients=len(full_clean), **ddx_block(full_clean, full_pat)),
                "cohort_clean": ddx_block(c_clean, c_pat), "cohort_noisy": ddx_block(c_noisy, c_pat),
                "cohort_noisy_no_opening": ddx_block(c_nno, c_pat),
                "cohort_clean_with_opening": ddx_block(c_copen, c_pat)},
        "full_clean_summary": summarize(full_clean),
        "patients": [{"index": i, "pathology": patients[i]["pathology"], "age": patients[i]["age"],
                      "sex": patients[i]["sex"], "oracle_red_flags": o, "clean": clean_by_i[i],
                      "noisy": noisy_by_i[i], "noisy_no_opening": nno_by_i[i], "clean_with_opening": clean_open[i]}
                     for i, o in zip(cohort, oracle)],
    }


# ---------------------------------------------------------------- markdown report

def _fmt_value(evidence: dict, value) -> str:
    if value is None:
        return "don't know"
    if evidence.get("type", "binary") == "binary":
        return "yes" if value else "no"
    labels = {o["value"]: o.get("label_en", o["value"]) for o in evidence.get("options", [])}
    if isinstance(value, list):
        return "[" + ", ".join(labels.get(v, v) for v in value) + "]" if value else "[none]"
    return labels.get(value, str(value))


def _name(model, did) -> str:
    d = next((x for x in model.diseases if x["id"] == did), None)
    return d["name_en"] if d else did


def pick_transcripts(patients: list[dict], k: int = 12) -> list[dict]:
    """Deterministic mix: red-flag patients first, then noisy misses, then noisy hits."""
    rf = [p for p in patients if p["oracle_red_flags"]]
    miss = [p for p in patients if not p["oracle_red_flags"] and p["noisy"]["ranked_ids"][0] != p["noisy"]["true_id"]]
    hit = [p for p in patients if not p["oracle_red_flags"] and p["noisy"]["ranked_ids"][0] == p["noisy"]["true_id"]]
    picked, seen = [], set()
    for group, quota in ((rf, 4), (miss, 4), (hit, 4)):
        for p in group:
            if quota and p["pathology"] not in seen:
                picked.append(p)
                seen.add(p["pathology"])
                quota -= 1
    for p in patients:  # top up if a group was short
        if len(picked) >= k:
            break
        if p not in picked:
            picked.append(p)
    return picked[:k]


def transcript_md(p: dict, model: ModelData) -> str:
    e = p["noisy"]
    true_id = e["true_id"]
    lines = [f"#### {_name(model, true_id)} - patient #{p['index']} ({p['age']}{p['sex']})", ""]
    if p["oracle_red_flags"]:
        lines.append(f"True evidences satisfy red flag(s): `{', '.join(p['oracle_red_flags'])}`")
        lines.append("")
    if e["opening"]:
        o = e["opening"]
        parsed = ", ".join(f"{k}={_fmt_value(model.evidences_by_id[k], v)}" for k, v in o["parsed"].items())
        lines.append(f"**Opening text:** \"{o['text']}\" -> parsed: {parsed or 'nothing'}"
                     f"{' (wrong: ' + ', '.join(o['parsed_wrong']) + ')' if o['parsed_wrong'] else ''}; "
                     f"{len(o['left_out'])} expressible true symptom(s) left out")
        lines.append("")
    lines.append("| # | Question | Noisy answer | True | Noise |")
    lines.append("|---|---|---|---|---|")
    for n, t in enumerate(e["transcript"], 1):
        ev = model.evidences_by_id[t["id"]]
        mark = "" if t["noise"] == "exact" else f"**{t['noise']}**"
        lines.append(f"| {n} | {ev['question_en']} (`{t['id']}`) | {_fmt_value(ev, t['given'])} | "
                     f"{_fmt_value(ev, t['true'])} | {mark} |")
    lines.append("")

    def top3(r):
        return ", ".join(f"{'**' if d == true_id else ''}{_name(model, d)} {r['probs'].get(d, 0):.0%}"
                         f"{' (TRUE)**' if d == true_id else ''}" for d in r["ranked_ids"][:3])
    rw = [d for d in e["rare_watch"] if d not in e["top3"]]
    lines.append(f"**Noisy result:** top-3 {top3(e)}; rare watch: {', '.join(_name(model, d) for d in rw) or '-'}; "
                 f"triage **{e['triage']}**; red flag: {', '.join(e['red_flags']) or 'none'}; "
                 f"{e['questions_asked']} questions")
    c = p["clean"]
    lines.append(f"**Clean result (same patient):** top-3 {top3(c)}; triage {c['triage']}; "
                 f"red flag: {', '.join(c['red_flags']) or 'none'}; {c['questions_asked']} questions")
    lines.append("")
    return "\n".join(lines)


def _pct(x) -> str:
    return "-" if x is None else f"{x * 100:.1f} %"


def _frac(a: int, n: int) -> str:
    return f"{a}/{n} ({a / n * 100:.0f} %)" if n else "-"


def write_report(report: dict, model: ModelData | None = None, path: Path = REPORT_PATH,
                 observations: str = "") -> str:
    """Renders eval/NOISY_RARE.md from a run() report (everything but `observations` is generated)."""
    model = model or load_model()
    R = report.get("noise_rates", NOISE_RATES)
    c = report["cohort"]
    L = []
    L.append("# Noisy patients, rare diseases - clean vs. noisy answers (ziadosti/0318)")
    L.append("")
    L.append(f"Generated by `python -m eval.noisy` ({report['timestamp']}, seed {report['seed']}, "
             f"LLM mock mode: {report['llm_mock']}, runtime {report['runtime_s'] // 60} min). "
             "Raw per-patient JSON: `eval/results/noisy_rare_<HHMM>.json` (git-ignored). "
             "Numbers are from the current `data/model/*.json` (likelihood floor 0.05).")
    L.append("")
    if observations:
        L += ["## What we learned", "", observations.strip(), ""]
    L += ["## Setup", "",
          "**Rare cohort (100 patients).** From the 2 000-patient `data/test_patients.jsonl` (DDXPlus test "
          "sample): the 15 lowest-prior diseases in `data/model/diseases.json` that have at least "
          f"{RARE_MIN_TEST_PATIENTS} patients in the sample (bronchiolitis and Ebola have none, so they can't be "
          "measured), then a balanced, seeded round-robin draw so no single disease dominates:", "",
          "| Disease | Prior | Patients in cohort |", "|---|---|---|"]
    for d in report["rare_diseases"]:
        L.append(f"| {_name(model, d['id'])} | {d['prior']:.4f} | {d['in_cohort']} |")
    L += ["", "**Three ways of answering - same 100 patients, same engine (`engine/core.py`, unchanged):**", "",
          "- **clean** - the normal eval (`eval/simulate.py`): every question gets the patient's exact true value; "
          "no opening text.",
          "- **noisy** - an opening free-text message, then every question answered with noise (rates below).",
          "- **noisy, no opening** - the same per-question noise, no opening message (isolates the answer noise).",
          "- **clean + opening** - exact answers, but with the same opening message as the noisy run (isolates "
          "what the opening message alone does).",
          "",
          "**Noise rates (per asked question, seeded RNG per patient):**", "",
          f"- {R['dont_know']:.0%} \"don't know\" (`value=None`) on any question type - the engine treats it as "
          "missing information, not as \"no\".",
          f"- binary: {R['binary_flip']:.0%} of the remaining answers are the opposite of the truth (misremembering / "
          "misunderstanding). This **includes red-flag evidences** - their safety is measured separately below.",
          f"- 0-10 scales (pain intensity, how fast it appeared, ...): {R['scale_shift']:.0%} are off by 1 or 2.",
          f"- other categorical (rash colour, travel region, lesion yes/no): {R['categorical_other']:.0%} pick a "
          "different option.",
          f"- multi (pain character, where it hurts, where it radiates): each true option is forgotten with "
          f"{R['multi_drop']:.0%} probability, and {R['multi_add']:.0%} of the time one wrong option is added.",
          f"- opening text: built from `data/curated/free_text_keywords.json` English phrases for the patient's true "
          f"symptoms - always the DDXPlus chief complaint (`initial_evidence`) if it has a phrase, plus each other "
          f"expressible true symptom with {R['opening_keep']:.0%} probability, at most {R['opening_max_extra']} of "
          "them - then passed through `engine.free_text` exactly like the app does (mock mode = keyword fallback).",
          "",
          f"Noise actually applied (all asked questions, noisy run): `{report['noise_counts']['noisy']}`. "
          f"Opening text: {report['opening']['n_with_text']}/100 patients had one; on average "
          f"{report['opening']['avg_mentioned']} true symptoms mentioned and {report['opening']['avg_left_out']} "
          f"expressible true symptoms left out; {report['opening']['parsed_wrong_total']} evidences parsed wrongly "
          "from the opening text in total.",
          "", "## Clean vs. noisy (100 rare-disease patients)", "",
          "| Metric | clean | clean + opening | noisy | noisy, no opening |", "|---|---|---|---|---|"]
    co = c.get("clean_with_opening", {})
    rows = [("Top-1 (= GTPA@1)", "top1"), ("Top-3", "top3"),
            ("Rare recall: true disease shown anywhere (top-3 or rare watch)", "rare_recall_shown"),
            ("Red flag fired", "red_flag_rate")]
    for label, key in rows:
        L.append(f"| {label} | {_pct(c['clean'][key])} | {_pct(co.get(key))} | {_pct(c['noisy'][key])} | "
                 f"{_pct(c['noisy_no_opening'][key])} |")
    L.append(f"| Avg questions asked | {c['clean']['avg_questions']} | {co.get('avg_questions')} | "
             f"{c['noisy']['avg_questions']} | "
             f"{c['noisy_no_opening']['avg_questions']} |")
    for t in ("112", "emergency", "doctor", "home"):
        L.append(f"| Triage {t} | {c['clean']['triage'][t]} | {co.get('triage', {}).get(t)} | "
                 f"{c['noisy']['triage'][t]} | "
                 f"{c['noisy_no_opening']['triage'][t]} |")
    fc = report["full_clean_summary"]
    L += ["", f"For reference, the clean run on all {fc['n']} test patients: top-1 {_pct(fc['top1'])}, top-3 "
          f"{_pct(fc['top3'])}, shown anywhere {_pct(fc['rare_recall_shown'])}, {fc['avg_questions']} questions.", ""]

    L += ["## Red-flag safety", "",
          "A patient \"truly has a red flag\" when their TRUE evidences (all of them, asked or not) satisfy a rule in "
          "`data/model/red_flags.json`. Emergency-level triage = `112` or `emergency`.", "",
          "| Group | n | clean: red flag | clean: 112/emergency | noisy: red flag | noisy: 112/emergency |",
          "|---|---|---|---|---|---|"]
    rs = report["red_flag_safety"]
    groups = [("Rare cohort, true red flag (noisy)", rs["noisy"]["true_red_flag_patients"]),
              ("Rare cohort, true red flag (noisy, no opening)", rs["noisy_no_opening"]["true_red_flag_patients"]),
              ("Rare cohort, flagged by the clean interview (noisy)", rs["noisy"]["clean_flagged_patients"])]
    if rs.get("clean_with_opening"):
        groups.insert(2, ("Rare cohort, true red flag (CLEAN answers + opening; 'noisy' columns = this run)",
                          rs["clean_with_opening"]["true_red_flag_patients"]))
    allrf = rs.get("all_true_red_flag_patients_noisy")
    if allrf:
        groups.append(("ALL test patients with a true red flag, any disease (noisy)", allrf["true_red_flag_patients"]))
    for label, b in groups:
        n = b["n"]
        L.append(f"| {label} | {n} | {_frac(b['clean_red_flag'], n)} | {_frac(b['clean_emergency_triage'], n)} | "
                 f"{_frac(b['noisy_red_flag'], n)} | {_frac(b['noisy_emergency_triage'], n)} |")
    fa = rs["noisy"]["false_alarms"]
    L += ["", f"False alarms in the rare cohort (a red flag fired although the true evidences satisfy none): clean "
          f"{_frac(fa['clean_red_flag'], fa['n_without_true_red_flag'])}, noisy "
          f"{_frac(fa['noisy_red_flag'], fa['n_without_true_red_flag'])}.", ""]
    if allrf:
        L += ["Per rule (all test patients whose true evidences satisfy it; a patient can satisfy several):", "",
              "| Rule | n | clean: any red flag | noisy: any red flag |", "|---|---|---|---|"]
        for rule, b in allrf["by_rule"].items():
            L.append(f"| `{rule}` | {b['n']} | {_frac(b['clean_any_flag'], b['n'])} | "
                     f"{_frac(b['noisy_any_flag'], b['n'])} |")
        L.append("")

    L += ["## DDXPlus differential metrics (DDR / DDP / DDF1, GTPA@1)", "",
          "DDXPlus gives every patient a ground-truth *differential* (`differential` in `data/test_patients.jsonl`), "
          "not just one pathology. Following the DDXPlus paper (Tchango et al., NeurIPS 2022) we compare it to our "
          "predicted differential: DDR = recall, DDP = precision, DDF1 = their F1, computed per patient and averaged "
          "(`DDF1 of means` = harmonic mean of the averaged DDR and DDP). **Our predicted differential = every disease "
          f"whose final posterior probability is >= {DDX_PRIMARY_THRESHOLD}** (primary number; other cut-offs and "
          "top-3 shown for sensitivity). GTPA@1 = top-1 accuracy on the true pathology.", "",
          "| Run | n | Cut-off | DDR | DDP | DDF1 | DDF1 of means | avg set size | GTPA@1 |",
          "|---|---|---|---|---|---|---|---|---|"]
    dd = report["ddx"]
    for label, key in ((f"clean, all {dd['clean_full']['n_patients']}", "clean_full"),
                       ("clean, rare 100", "cohort_clean"), ("noisy, rare 100", "cohort_noisy"),
                       ("noisy no opening, rare 100", "cohort_noisy_no_opening"),
                       ("clean + opening, rare 100", "cohort_clean_with_opening")):
        if key not in dd:
            continue
        block = dd[key]
        for cut in [f"p>={t}" for t in DDX_THRESHOLDS] + ["top3"]:
            m = block[cut]
            L.append(f"| {label} | {m['n']} | {cut} | {_pct(m['DDR'])} | {_pct(m['DDP'])} | {_pct(m['DDF1'])} | "
                     f"{_pct(m['DDF1_of_means'])} | {m['avg_pred_size']} | {_pct(block['GTPA@1'])} |")
    L += ["", "For comparison, the DDXPlus paper's own agent (numbers as passed to us with this task, quoted from the "
          "paper's Table 3, not re-verified here): **AARLC trained on the pathology only: GTPA@1 99.21 %, "
          "6.73 questions, DDF1 31.28 %; AARLC trained on the differential: DDF1 78.24 %.** Our engine is likewise "
          "tuned to find the one pathology (it stops at 80 % confidence), so the first row is the fair comparison. "
          "Caveat: the paper evaluates on the full DDXPlus test set; we use the 2 000-patient sample.", ""]

    L += ["## 12 full transcripts (noisy run)", "",
          "Chosen deterministically: 4 patients whose true evidences satisfy a red flag, 4 where the noisy top-1 is "
          "wrong, 4 where it is right (one per disease where possible). **Bold** noise = the given answer differs "
          "from the truth. The true disease is bold and marked (TRUE) in the top-3.", ""]
    for p in pick_transcripts(report["patients"]):
        L.append(transcript_md(p, model))
    text = "\n".join(L).rstrip() + "\n"
    path.write_text(text, encoding="utf-8")
    return text


def main(argv=None) -> dict:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--clean-n", type=int, default=2000, help="clean run over the first N test patients (DDF1)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--report-from", type=Path, default=None,
                        help="skip the run: re-render eval/NOISY_RARE.md from a saved JSON")
    args = parser.parse_args(argv)
    if args.report_from:
        report = json.loads(args.report_from.read_text(encoding="utf-8"))
        write_report(report)
        print(f"Wrote {REPORT_PATH}")
        return report
    report = run(workers=args.workers, clean_n=args.clean_n, seed=args.seed)
    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"noisy_rare_{time.strftime('%H%M')}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: report[k] for k in ("cohort", "red_flag_safety", "opening", "noise_counts")}, indent=1))
    print(json.dumps(report["ddx"], indent=1))
    write_report(report)
    print(f"Saved: {out} and {REPORT_PATH}")
    return report


if __name__ == "__main__":
    main()
