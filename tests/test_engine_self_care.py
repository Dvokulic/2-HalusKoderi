"""Additive result() fields for 0357/0342/0353 (Patrik): self_care (patient, non-drug) + treatment_references (clinician)."""

from engine import core
from engine.model_data import FALLBACK


def _result(monkeypatch, profile=None, answers=None, lang="sk"):
    monkeypatch.setattr(core, "load_model", lambda: FALLBACK)
    s = core.new_session(profile or {}, lang)
    for eid, value in (answers or {"fever": True, "cough": True}).items():
        s = core.answer(s, eid, value)
    return core.result(s)


def test_self_care_is_non_drug_and_sourced(monkeypatch):
    r = _result(monkeypatch)
    assert r["self_care"], "the top fallback disease has curated advice"
    for item in r["self_care"]:
        assert item["kind"] == "non_drug" and item["source_url"].startswith("https://")
        low = item["text"].lower()
        assert not any(w in low for w in ("liek", "prípravok", "112", "lekár", "remedy"))


def test_treatment_references_never_clears_by_profile(monkeypatch):
    r = _result(monkeypatch, profile={"age": 30, "sex": "F"})
    refs = r["treatment_references"]
    assert refs["status"] in ("reviewed", "no_reviewed_entry")
    for item in refs["items"]:
        preg = next(c for c in item["profile_checks"] if c["field"] == "pregnancy_status")
        assert preg["value"] == "unknown" and preg["status"] == "needs_clinician_check"


def test_condition_without_reviewed_entry(monkeypatch):
    r = _result(monkeypatch, answers={"chest_pain": False, "cough": True, "onset": "gradual", "duration": "long"})
    assert "status" in r["treatment_references"] and isinstance(r["treatment_references"]["items"], list)
