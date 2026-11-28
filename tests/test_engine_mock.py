"""The mock engine must keep the API from PLAN.md 5.2 (the app is built against it)."""

import json

import pytest

from engine import mock as engine


@pytest.mark.parametrize("lang", ["sk", "en"])
def test_full_session_in_both_languages(lang):
    s = engine.new_session({"age": 30, "sex": "F"}, lang)
    asked = 0
    while (q := engine.next_question(s)) is not None:
        assert {"id", "type", "text", "options"} <= q.keys() and q["text"]
        value = q["options"][0]["value"] if q["options"] else True
        s = engine.answer(s, q["id"], value)
        asked += 1
        assert asked < 50
    r = engine.result(s)
    assert {"triage", "red_flag", "top", "rare_watch", "confidence", "missing",
            "checkback_days", "advice", "summary"} <= r.keys()
    assert r["triage"] in ("112", "emergency", "doctor", "home")
    assert 1 <= r["checkback_days"] <= 7
    for d in r["top"] + r["rare_watch"]:
        assert {"id", "name", "probability", "match", "why", "source_url"} <= d.keys()
    json.dumps(s), json.dumps(r)  # must be storable in SQLite as JSON


def test_languages_differ_and_red_flag():
    sk = engine.new_session({}, "sk")
    en = engine.new_session({}, "en")
    assert engine.next_question(sk)["text"] != engine.next_question(en)["text"]
    s = engine.answer(engine.answer(sk, "chest_pain", True), "onset", "sudden")
    r = engine.result(s)
    assert r["triage"] == "112" and r["red_flag"]


def test_free_text_and_update_do_not_mutate():
    s = engine.new_session({}, "en")
    s2 = engine.free_text(s, "I keep coughing")
    assert s2["answers"].get("cough") is True and "cough" not in s["answers"]
    s3 = engine.update(s2, {"evidence_id": "crp", "value": 80})
    assert s3["updates"] and not s2["updates"]
