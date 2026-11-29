"""engine/free_text_keywords.py (loader) and engine/core.py's ported _match_keywords (Patrik,
ziadosti/0045) - the richer SK/EN keyword dictionary used by the no-LLM free-text fallback."""

import pytest

from engine import core as engine
from engine import free_text_keywords
from engine.model_data import load_model

_DATA = {
    "_meta": {"negations": {"en": ["no ", "not "], "sk": ["nemám ", "nemam "]}},
    "E_1": {"evidence_id": "E_1", "value": True, "keywords_en": ["fever"], "keywords_sk": ["horuck"]},
    "E_2": {"evidence_id": "E_2", "value": True, "keywords_en": ["cough"], "keywords_sk": ["kaslem"]},
}
_EVIDENCES_BY_ID = {"E_1": {"id": "E_1", "type": "binary"}, "E_2": {"id": "E_2", "type": "binary"}}


def test_match_keywords_basic():
    assert engine._match_keywords("I have a fever", _DATA, _EVIDENCES_BY_ID) == {"E_1": True}


def test_match_keywords_respects_negation_within_the_same_clause():
    found = engine._match_keywords("I have no fever but I have a cough", _DATA, _EVIDENCES_BY_ID)
    assert found == {"E_2": True}  # fever negated, cough still matches past the clause break


def test_match_keywords_slovak_negation():
    found = engine._match_keywords("Nemam horucku, len kaslem", _DATA, _EVIDENCES_BY_ID)
    assert found == {"E_2": True}


def test_match_keywords_filters_by_known_evidences():
    found = engine._match_keywords("I have a fever", _DATA, {"E_2": _EVIDENCES_BY_ID["E_2"]})
    assert found == {}  # E_1 matches the text but isn't in this model's evidences


def test_load_keywords_returns_none_when_file_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(free_text_keywords, "PATH", tmp_path / "missing.json")
    free_text_keywords._load_cached.cache_clear()
    assert free_text_keywords.load_keywords() is None
    free_text_keywords._load_cached.cache_clear()


def test_load_keywords_reads_the_real_committed_file():
    free_text_keywords._load_cached.cache_clear()
    data = free_text_keywords.load_keywords()
    if data is None:
        pytest.skip("data/curated/free_text_keywords.json not present in this checkout")
    assert len(data) > 50
    assert "_meta" in data
    free_text_keywords._load_cached.cache_clear()


def test_free_text_fallback_matches_tomas_reported_sentence_against_the_real_model(monkeypatch):
    # The exact bug report (ziadosti/0040): "Bolí ma na hrudi a ťažko dýcham." didn't map to
    # anything with the old 5-keyword dict (no literal "bolí na hrudi" substring) - Patrik's
    # richer dictionary (764 keywords) includes this exact Slovak phrasing.
    model = load_model()
    if model.source != "data":
        pytest.skip("data/model/*.json (real DDXPlus evidences) not present in this checkout")
    found = engine._free_text_fallback("Bolí ma na hrudi a ťažko dýcham.", model)
    assert found.get("E_14") is True or found.get("E_53") is True  # chest pain
    assert found.get("E_66") is True  # shortness of breath
