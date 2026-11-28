"""engine/model_data.py: the fallback model, and fail-fast validation once Patrik's real
data/model/*.json files exist (a clear error beats a KeyError deep inside engine/bayes.py)."""

import json

import pytest

from engine import model_data


@pytest.fixture(autouse=True)
def _clear_cache():
    model_data._load_cached.cache_clear()
    yield
    model_data._load_cached.cache_clear()


def test_validate_passes_on_the_fallback_model_itself():
    model_data._validate(model_data.FALLBACK_DISEASES, model_data.FALLBACK_EVIDENCES,
                          model_data.FALLBACK_RED_FLAGS)


def test_validate_raises_on_disease_missing_a_required_field():
    bad = [{k: v for k, v in model_data.FALLBACK_DISEASES[0].items() if k != "prior"}]
    with pytest.raises(model_data.ModelDataError, match="prior"):
        model_data._validate(bad, model_data.FALLBACK_EVIDENCES, model_data.FALLBACK_RED_FLAGS)


def test_validate_raises_on_categorical_evidence_without_options():
    bad = [{"id": "onset", "type": "categorical", "question_en": "?", "question_sk": "?", "options": []}]
    with pytest.raises(model_data.ModelDataError, match="options"):
        model_data._validate(model_data.FALLBACK_DISEASES, bad, model_data.FALLBACK_RED_FLAGS)


def test_validate_raises_on_red_flag_missing_a_required_field():
    bad = [{k: v for k, v in model_data.FALLBACK_RED_FLAGS[0].items() if k != "source_url"}]
    with pytest.raises(model_data.ModelDataError, match="source_url"):
        model_data._validate(model_data.FALLBACK_DISEASES, model_data.FALLBACK_EVIDENCES, bad)


def _write_minimal_valid_data(data_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "diseases.json").write_text(json.dumps(model_data.FALLBACK_DISEASES), encoding="utf-8")
    (data_dir / "evidences.json").write_text(json.dumps(model_data.FALLBACK_EVIDENCES), encoding="utf-8")
    (data_dir / "likelihoods.json").write_text(json.dumps(model_data.FALLBACK_LIKELIHOODS), encoding="utf-8")
    (data_dir / "red_flags.json").write_text(json.dumps(model_data.FALLBACK_RED_FLAGS), encoding="utf-8")


def test_load_model_switches_to_real_files_once_all_four_exist(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path)
    _write_minimal_valid_data(tmp_path)
    assert model_data.load_model().source == "data"


def test_load_model_raises_a_clear_error_on_malformed_real_data(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path)
    _write_minimal_valid_data(tmp_path)
    broken = [{k: v for k, v in model_data.FALLBACK_DISEASES[0].items() if k != "severity"}]
    (tmp_path / "diseases.json").write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(model_data.ModelDataError, match="severity"):
        model_data.load_model()


def test_load_model_stays_on_fallback_when_only_some_files_exist(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "diseases.json").write_text(json.dumps(model_data.FALLBACK_DISEASES), encoding="utf-8")
    assert model_data.load_model().source == "fallback"
