"""Loads data/curated/free_text_keywords.json (Patrik, ziadosti/0045) - the larger SK/EN keyword
dictionary (80 evidences, 764 keywords, with negation handling) used by engine/core.py's
free-text fallback when there's no LLM_API_KEY. Returns None when the file doesn't exist, so the
caller falls back to its own tiny built-in dict (the fallback model's ids aren't in this file
anyway, since it's keyed by the real DDXPlus evidence ids)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "curated" / "free_text_keywords.json"


def _mtime_key() -> float:
    return PATH.stat().st_mtime if PATH.exists() else 0.0


@lru_cache(maxsize=4)
def _load_cached(_cache_key: float) -> dict | None:
    if not PATH.exists():
        return None
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def load_keywords() -> dict | None:
    """Re-reads automatically whenever the file changes (cached by its mtime); None if missing."""
    return _load_cached(_mtime_key())
