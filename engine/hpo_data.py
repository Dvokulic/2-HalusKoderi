"""Loads data/hpo/*.json (PLAN.md section 10, Patrik - Orphanet/HPO rare-disease layer).

Same defensive shape as engine/model_data.py: if the files don't exist (e.g. a teammate hasn't
pulled yet), this returns an empty HpoData instead of crashing - engine/hpo.py then simply
contributes nothing to rare_watch, and the DDXPlus/fallback core is completely unaffected.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "hpo"

# A rough prior for HPO diseases, used only to weight engine/bayes.py's why_contributions
# marginal (never for ranking - ranking uses `match`, same as the DDXPlus layer, principle 3).
# Orphanet's own prevalence_estimate wins when known; otherwise a small placeholder.
_DEFAULT_PRIOR = 1e-6


@dataclass(frozen=True)
class HpoData:
    diseases: list = field(default_factory=list)
    phenotypes_by_id: dict = field(default_factory=dict)
    associations: dict = field(default_factory=dict)
    ddxplus_to_hp: dict = field(default_factory=dict)
    acknowledgement: str | None = None
    summaries_by_id: dict = field(default_factory=dict)  # layer 3 (section 10) - optional, independent of the rest


def _files():
    return {
        "diseases": DATA_DIR / "diseases.json",
        "phenotypes": DATA_DIR / "phenotypes.json",
        "associations": DATA_DIR / "associations.json",
        "mapping": DATA_DIR / "ddxplus_to_hpo.json",
        "meta": DATA_DIR / "meta.json",
    }


def _summaries_file() -> Path:
    return DATA_DIR / "summaries.json"


def _mtime_key() -> float:
    total = 0.0
    for path in [*_files().values(), _summaries_file()]:
        if path.exists():
            total += path.stat().st_mtime
    return total


@lru_cache(maxsize=4)
def _load_cached(_cache_key: float) -> HpoData:
    paths = _files()
    if not all(p.exists() for p in paths.values()):
        return HpoData()
    with open(paths["diseases"], encoding="utf-8") as f:
        raw_diseases = json.load(f)
    with open(paths["phenotypes"], encoding="utf-8") as f:
        phenotypes = json.load(f)
    with open(paths["associations"], encoding="utf-8") as f:
        associations = json.load(f)
    with open(paths["mapping"], encoding="utf-8") as f:
        mapping = json.load(f)
    with open(paths["meta"], encoding="utf-8") as f:
        meta = json.load(f)

    diseases = [{**d, "prior": d.get("prevalence_estimate") or _DEFAULT_PRIOR} for d in raw_diseases]

    summaries_path = _summaries_file()
    summaries_by_id = {}
    if summaries_path.exists():
        with open(summaries_path, encoding="utf-8") as f:
            summaries_by_id = {k: v for k, v in json.load(f).items() if k != "_meta"}

    return HpoData(
        diseases=diseases,
        phenotypes_by_id={p["id"]: p for p in phenotypes},
        associations=associations,
        ddxplus_to_hp=mapping,
        acknowledgement=meta.get("acknowledgement"),
        summaries_by_id=summaries_by_id,
    )


def load_hpo() -> HpoData:
    """Patrik's files, re-read automatically whenever they change (cached by combined mtime);
    an empty HpoData (no diseases) when they don't exist yet."""
    return _load_cached(_mtime_key())
