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
