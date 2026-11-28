"""engine/hpo.py and engine/hpo_data.py (PLAN.md section 10, layer 2) - must work both against a
tiny synthetic HpoData (hermetic, deterministic) and against Patrik's real committed data/hpo/*
files (shape check), and must never crash or contribute anything when there's no overlap between
the patient's answers and the DDXPlus-to-HP mapping (e.g. while the engine still runs on the
fallback model, whose evidence ids aren't DDXPlus codes)."""

import pytest

from engine import hpo
from engine import hpo_data
from engine.hpo_data import HpoData


class _MockLLM:
    mock = True


def _tiny_hpo(with_summary: bool = False) -> HpoData:
    return HpoData(
        diseases=[
            {"id": "ORPHA:1", "name_en": "Rare One", "prevalence_estimate": 5e-5,
             "source_url": "https://orpha.net/1", "prior": 5e-5},
            {"id": "ORPHA:2", "name_en": "Rare Two", "prevalence_estimate": None,
             "source_url": "https://orpha.net/2", "prior": 1e-6},
        ],
        phenotypes_by_id={},
        associations={
            "ORPHA:1": {"HP:0001945": 0.9, "HP:0002090": 0.85},  # fever, pneumonia-like
            "ORPHA:2": {"HP:0001945": 0.1, "HP:0002090": 0.1},
        },
        ddxplus_to_hp={"E_91": "HP:0001945", "E_55": "HP:0002090"},
        acknowledgement="test ack",
        summaries_by_id={"ORPHA:1": {"definition_en": "Rare One is a condition. It affects few people.",
                                      "source_url": "https://orpha.net/1/def"}} if with_summary else {},
    )


def test_hpo_rare_watch_empty_when_no_mapped_evidence(monkeypatch):
    monkeypatch.setattr(hpo, "load_hpo", _tiny_hpo)
    assert hpo.hpo_rare_watch({"fever": True, "cough": True}, "en") == []  # fallback-model ids, no overlap


def test_hpo_rare_watch_empty_when_no_hpo_data(monkeypatch):
    monkeypatch.setattr(hpo, "load_hpo", HpoData)  # empty HpoData, no diseases
    assert hpo.hpo_rare_watch({"E_91": True}, "en") == []


def test_hpo_rare_watch_surfaces_a_good_match(monkeypatch):
    monkeypatch.setattr(hpo, "load_hpo", _tiny_hpo)
    result = hpo.hpo_rare_watch({"E_91": True, "E_55": True}, "en")
    assert result
    assert result[0]["id"] == "ORPHA:1"
    assert result[0]["name"] == "Rare One"  # falls back to name_en - no name_sk in this fixture
    assert result[0]["source"] == "hpo"
    assert result[0]["ai_summary"] is None
    assert result[0]["source_url"] == "https://orpha.net/1"
    assert result[0]["why"]


def test_hpo_rare_watch_ai_summary_is_none_without_a_summaries_entry(monkeypatch):
    monkeypatch.setattr(hpo, "load_hpo", lambda: _tiny_hpo(with_summary=False))
    result = hpo.hpo_rare_watch({"E_91": True, "E_55": True}, "en")
    assert result[0]["ai_summary"] is None


def test_hpo_rare_watch_ai_summary_falls_back_to_first_sentence_when_mock(monkeypatch):
    monkeypatch.setattr(hpo, "load_hpo", lambda: _tiny_hpo(with_summary=True))
    monkeypatch.setattr(hpo, "_get_llm", lambda: _MockLLM())
    hpo._ai_summary.cache_clear()
    result = hpo.hpo_rare_watch({"E_91": True, "E_55": True}, "en")
    assert result[0]["ai_summary"] == {"text": "Rare One is a condition.", "source_url": "https://orpha.net/1/def"}
    hpo._ai_summary.cache_clear()


def test_first_sentence():
    assert hpo._first_sentence("One sentence. Another one.") == "One sentence."
    assert hpo._first_sentence("No terminator here") == "No terminator here"


def test_hpo_rare_watch_prefers_name_sk_when_present(monkeypatch):
    data = _tiny_hpo()
    data.diseases[0]["name_sk"] = "Prvá zriedkavá"
    monkeypatch.setattr(hpo, "load_hpo", lambda: data)
    result = hpo.hpo_rare_watch({"E_91": True, "E_55": True}, "sk")
    assert result[0]["name"] == "Prvá zriedkavá"


def test_hpo_rare_watch_ignores_none_answers_and_unmapped_ids(monkeypatch):
    monkeypatch.setattr(hpo, "load_hpo", _tiny_hpo)
    result = hpo.hpo_rare_watch({"E_91": None, "unrelated_id": True}, "en")
    assert result == []  # E_91 is None ("don't know"), unrelated_id isn't in the mapping at all


def test_hpo_rare_watch_ignores_non_boolean_values(monkeypatch):
    # A mapped id with a categorical/multi value (str/list) must not be silently read as "False"
    # by bayes.evidence_prob's binary branch (ddxplus_to_hpo.json is for binary symptoms only).
    monkeypatch.setattr(hpo, "load_hpo", _tiny_hpo)
    assert hpo.hpo_rare_watch({"E_91": "sudden"}, "en") == []
    assert hpo.hpo_rare_watch({"E_91": ["a", "b"]}, "en") == []


def test_hpo_rare_watch_caps_at_max_entries(monkeypatch):
    # 3 diseases, all equally (strongly) matching the one mapped evidence - each lands at match
    # 1/3 (~0.33, above MATCH_THRESHOLD), so all 3 would qualify but MAX_ENTRIES caps it at 2.
    many = HpoData(
        diseases=[{"id": f"ORPHA:{i}", "name_en": f"D{i}", "prevalence_estimate": 1e-5,
                   "source_url": "https://orpha.net/x", "prior": 1e-5} for i in range(3)],
        phenotypes_by_id={},
        associations={f"ORPHA:{i}": {"HP:0001945": 0.9} for i in range(3)},
        ddxplus_to_hp={"E_91": "HP:0001945"},
        acknowledgement=None,
    )
    monkeypatch.setattr(hpo, "load_hpo", lambda: many)
    result = hpo.hpo_rare_watch({"E_91": True}, "en")
    assert len(result) == hpo.MAX_ENTRIES


def test_hpo_data_loader_returns_empty_when_files_are_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(hpo_data, "DATA_DIR", tmp_path)
    hpo_data._load_cached.cache_clear()
    data = hpo_data.load_hpo()
    assert data.diseases == [] and data.associations == {}
    hpo_data._load_cached.cache_clear()


def test_hpo_data_loader_reads_the_real_committed_files():
    hpo_data._load_cached.cache_clear()
    data = hpo_data.load_hpo()
    if not data.diseases:
        pytest.skip("data/hpo/*.json not present in this checkout")
    assert len(data.diseases) > 1000
    assert all("prior" in d and d["prior"] > 0 for d in data.diseases[:50])
    assert data.acknowledgement and "Human Phenotype Ontology" in data.acknowledgement
    sample_id = data.diseases[0]["id"]
    assert sample_id in data.associations
    hpo_data._load_cached.cache_clear()
