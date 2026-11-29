"""Pure accuracy metrics over simulated sessions (PLAN.md section 6 point 4). No I/O, no engine
calls here - each item is already a plain dict, so this is trivial to unit-test."""

from __future__ import annotations


def top_k_accuracy(evals: list[dict], k: int) -> float:
    """Fraction of patients whose true disease is among the engine's top k by probability."""
    if not evals:
        return 0.0
    hits = sum(1 for e in evals if e["true_id"] in e["ranked_ids"][:k])
    return hits / len(evals)


def avg_questions(evals: list[dict]) -> float:
    if not evals:
        return 0.0
    return sum(e["questions_asked"] for e in evals) / len(evals)


def rare_recall(evals: list[dict], rare_ids: set, k: int = 5) -> float | None:
    """Of patients whose true disease is rare (id in rare_ids), the fraction the engine still
    surfaces within its top k - this is the number that justifies "always compute rare diseases too"."""
    subset = [e for e in evals if e["true_id"] in rare_ids]
    if not subset:
        return None
    hits = sum(1 for e in subset if e["true_id"] in e["ranked_ids"][:k])
    return round(hits / len(subset), 3)


def rare_top_k(evals: list[dict], rare_ids: set, k: int) -> dict:
    """Top-k accuracy restricted to patients whose true disease is in rare_ids, with the count."""
    subset = [e for e in evals if e["true_id"] in rare_ids]
    if not subset:
        return {"n": 0, "accuracy": None}
    hits = sum(1 for e in subset if e["true_id"] in e["ranked_ids"][:k])
    return {"n": len(subset), "accuracy": round(hits / len(subset), 3)}


CALIBRATION_BUCKETS = [(0.0, 0.5), (0.5, 0.8), (0.8, 0.9), (0.9, 1.0)]


def calibration(evals: list[dict]) -> dict:
    """Bucket the final top-1 confidence; report count, mean confidence and actual top-1 accuracy
    per bucket plus expected calibration error (count-weighted |accuracy - mean confidence|).
    The last bucket is closed: [0.9-1.0]."""
    evals = [e for e in evals if e.get("confidence") is not None]
    buckets = []
    ece = 0.0
    for i, (lo, hi) in enumerate(CALIBRATION_BUCKETS):
        last = i == len(CALIBRATION_BUCKETS) - 1
        items = [e for e in evals if e["confidence"] >= lo and (e["confidence"] <= hi if last else e["confidence"] < hi)]
        label = f"[{lo:.1f}-{hi:.1f}]" if last else f"[{lo:.1f}-{hi:.1f})"
        if not items:
            buckets.append({"bucket": label, "n": 0, "accuracy": None, "mean_confidence": None})
            continue
        acc = sum(1 for e in items if e["ranked_ids"][0] == e["true_id"]) / len(items)
        conf = sum(e["confidence"] for e in items) / len(items)
        ece += len(items) / len(evals) * abs(acc - conf)
        buckets.append({"bucket": label, "n": len(items), "accuracy": round(acc, 3),
                        "mean_confidence": round(conf, 3)})
    return {"buckets": buckets, "ece": round(ece, 4) if evals else None}
