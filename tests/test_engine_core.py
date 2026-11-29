"""The real engine must keep the mock's API (PLAN.md 5.2) and respect the non-negotiables
from CLAUDE.md: red flags before any diagnosis guess, and it must work when llm.mock == True.
free_text/update tests force mock mode via a stub so they stay deterministic and never hit the
network, even on a machine (like this one) that does have LLM_API_KEY configured.

Every test here runs against the small hand-made fallback model, pinned explicitly - never the
real data/model/*.json - so these stay correct once Patrik's real DDXPlus data is committed
(ziadosti/2235-patrik-pre-david-real-data-tests-and-speed.md). engine/model_data.py's own tests
(tests/test_model_data.py) cover the disk-based fallback/real switch itself."""

import json

import pytest

from engine import core as engine
from engine import model_data
from engine.model_data import ModelData


class _MockLLM:
    mock = True


class _StubLLM:
    """Not mock - returns a fixed, possibly malformed reply, to test that engine/core.py never
    trusts raw LLM JSON blindly (it's untrusted input, same principle as any external API)."""
    mock = False

    def __init__(self, reply):
        self._reply = reply

    def json(self, *_args, **_kwargs):
        return self._reply


@pytest.fixture(autouse=True)
def _pin_fallback_model(monkeypatch):
    monkeypatch.setattr(engine, "load_model", lambda: model_data.FALLBACK)


@pytest.mark.parametrize("lang", ["sk", "en"])
def test_full_session_in_both_languages(lang):
    s = engine.new_session({"age": 30, "sex": "F"}, lang)
    asked = 0
    while (q := engine.next_question(s)) is not None:
        assert {"id", "type", "text", "options"} <= q.keys() and q["text"]
        value = q["options"][0]["value"] if q["options"] else True
        s = engine.answer(s, q["id"], value)
        asked += 1
        assert asked <= engine.MAX_QUESTIONS
    r = engine.result(s)
    assert {"triage", "red_flag", "top", "rare_watch", "confidence", "missing",
            "checkback_days", "advice", "summary"} <= r.keys()
    assert r["triage"] in ("112", "emergency", "doctor", "home")
    assert 1 <= r["checkback_days"] <= 7
    for d in r["top"] + r["rare_watch"]:
        assert {"id", "name", "probability", "match", "why", "source_url"} <= d.keys()
    for d in r["rare_watch"]:
        assert d["rule_out_by"]
    json.dumps(s), json.dumps(r)  # must be storable in SQLite as JSON


def test_languages_differ():
    sk = engine.new_session({}, "sk")
    en = engine.new_session({}, "en")
    assert engine.next_question(sk)["text"] != engine.next_question(en)["text"]


def test_red_flag_stops_questions_before_any_diagnosis_guess():
    s = engine.new_session({}, "en")
    s = engine.answer(s, "chest_pain", True)
    s = engine.answer(s, "shortness_of_breath", True)
    assert engine.next_question(s) is None  # red flag already fired - no more questions
    r = engine.result(s)
    assert r["triage"] == "112"
    assert r["red_flag"]


def test_red_flag_overrides_the_top_disease_default_triage():
    s = engine.new_session({}, "en")
    s = engine.answer(s, "chest_pain", True)
    s = engine.answer(s, "onset", "sudden")
    r = engine.result(s)
    assert r["triage"] == "112"  # even though no disease here defaults to "112"


def test_free_text_fallback_maps_known_keywords_without_mutating_input(monkeypatch):
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    s2 = engine.free_text(s, "I have a fever and I keep coughing")
    assert s2["answers"]["fever"] is True
    assert s2["answers"]["cough"] is True
    assert s["answers"] == {}  # original state untouched


def test_update_with_doctor_finding_sets_the_answer_directly():
    s = engine.new_session({}, "en")
    s2 = engine.update(s, {"evidence_id": "fever", "value": True})
    assert s2["answers"]["fever"] is True
    assert s["answers"] == {}


def test_update_with_checkback_text_runs_free_text_parsing(monkeypatch):
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    s2 = engine.update(s, {"text": "I still have this cough"})
    assert s2["answers"]["cough"] is True
    assert s2["updates"] and s["updates"] == []


def test_summary_never_claims_100_percent(monkeypatch):
    # An extremely discriminative model (CLAUDE.md: "Never say 100 %") - the summary must still cap at 99 %.
    extreme = ModelData(
        diseases=[{"id": "x", "name_en": "X", "name_sk": "X", "prior": 0.999, "severity": 1,
                   "triage_default": "home", "checkback_days": 3, "advice_en": [], "advice_sk": [],
                   "source_url": "https://example.com"},
                  {"id": "y", "name_en": "Y", "name_sk": "Y", "prior": 0.001, "severity": 1,
                   "triage_default": "home", "checkback_days": 3, "advice_en": [], "advice_sk": [],
                   "source_url": "https://example.com"}],
        evidences=[{"id": "e", "type": "binary", "options": []}],
        likelihoods={"x": {"e": 0.999999}, "y": {"e": 0.000001}},
        red_flags=[],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: extreme)
    s = engine.new_session({}, "en")
    s = engine.answer(s, "e", True)
    r = engine.result(s)
    assert r["confidence"] > 0.999
    assert "100%" not in r["summary"] and "100 %" not in r["summary"]
    assert "99%" in r["summary"]


@pytest.mark.parametrize(
    "etype, options, raw, expected",
    [
        ("binary", [], True, True),
        ("binary", [], "yes", True),
        ("binary", [], "nie", False),
        ("binary", [], "maybe", None),
        ("categorical", [{"value": "sudden"}, {"value": "gradual"}], "sudden", "sudden"),
        ("categorical", [{"value": "sudden"}, {"value": "gradual"}], "unknown", None),
        ("multi", [{"value": "a"}, {"value": "b"}], ["a", "z"], ["a"]),
        ("multi", [{"value": "a"}, {"value": "b"}], "a", ["a"]),
        ("multi", [{"value": "a"}, {"value": "b"}], 5, None),  # int, not str/list - must not crash
        ("multi", [{"value": "a"}, {"value": "b"}], {"a": 1}, None),  # dict - must not crash either
    ],
)
def test_coerce_value_rejects_untrustworthy_llm_output(etype, options, raw, expected):
    evidence = {"id": "ev", "type": etype, "options": options}
    assert engine._coerce_value(evidence, raw) == expected


@pytest.mark.parametrize("malformed_reply", [
    {"updates": {"fever": True}},       # dict instead of list
    {"updates": ["fever"]},             # list of strings instead of dicts
    {"updates": "fever"},               # string instead of list
    {},                                  # missing key entirely
])
def test_free_text_llm_never_crashes_on_a_malformed_reply(monkeypatch, malformed_reply):
    monkeypatch.setattr(engine, "_get_llm", lambda: _StubLLM(malformed_reply))
    s = engine.free_text(engine.new_session({}, "en"), "I have a fever")
    # nothing trustworthy in the reply - safely ignored, no crash; only the keyword hits are merged in
    # (ziadosti/0547: the LLM reads first, keywords add what it missed)
    assert s["answers"] == engine._free_text_fallback("I have a fever", engine.load_model())


@pytest.mark.parametrize("malformed_reply", [
    {"values": {"jaw": True}},
    {"values": [1, 2, 3]},
    {"values": "jaw"},
    {},
])
def test_resolve_question_text_llm_never_crashes_on_a_malformed_reply(monkeypatch, malformed_reply):
    monkeypatch.setattr(engine, "load_model", _pain_radiation_model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _StubLLM(malformed_reply))
    s = engine.new_session({}, "en")
    # (ziadosti/0452) the deterministic label match runs first even with an LLM, so use text only the
    # LLM could resolve - the malformed LLM reply must then be ignored safely.
    r = engine.answer_active_question_text(s, "it hurts in my mandible")
    assert r["resolved"] is False and r["state"] == s


def test_resolve_question_text_fallback_respects_negation(monkeypatch):
    # negation only looks 3 words back within the same clause (documented in _is_negated,
    # shared with _match_keywords/Patrik's reference matcher) - "no" must be within that window.
    monkeypatch.setattr(engine, "load_model", _pain_radiation_model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    r = engine.answer_active_question_text(s, "no back pain, but jaw pain")
    assert r["resolved"] is True
    assert r["state"]["answers"]["pain_radiates"] == ["jaw"]  # "back" was negated, must not be ticked


def test_child_evidence_is_not_askable_before_its_parent_is_yes(monkeypatch):
    disease = {"name_en": "X", "name_sk": "X", "severity": 1, "triage_default": "home",
               "checkback_days": 3, "advice_en": [], "advice_sk": [], "source_url": "https://example.com"}
    model = ModelData(
        diseases=[{**disease, "id": "x", "prior": 0.5}, {**disease, "id": "y", "prior": 0.5}],
        evidences=[{"id": "parent", "type": "binary", "options": []},
                   {"id": "child", "type": "binary", "options": [], "parent": "parent"}],
        likelihoods={"x": {"parent": 0.7, "child": 0.5}, "y": {"parent": 0.3, "child": 0.5}},
        red_flags=[],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    s = engine.new_session({}, "en")
    q = engine.next_question(s)
    assert q["id"] == "parent"  # the only askable evidence until "parent" is answered

    no_branch = engine.answer(s, "parent", False)
    assert engine.next_question(no_branch) is None  # "child" stays unaskable - its parent was "no"

    yes_branch = engine.answer(s, "parent", True)
    assert engine.next_question(yes_branch)["id"] == "child"


def test_dont_know_answer_does_not_bias_the_posterior():
    # app/main.py's answer endpoint allows value=None ("I don't know"); the engine must not
    # treat that as a disguised "no".
    s = engine.new_session({}, "en")
    before = engine.result(s)
    s2 = engine.answer(s, "fever", None)
    after = engine.result(s2)
    assert after["confidence"] == before["confidence"]
    assert engine.next_question(s2)["id"] != "fever"  # still counts as "asked", just uninformative


def test_red_flag_condition_matches_a_selected_option_in_a_multi_evidence(monkeypatch):
    # Patrik's data note: "E_55=V_101" should mean "V_101 is among the selected options" when
    # the evidence is a multi-select (e.g. pain location), not just an exact string match.
    disease = {"name_en": "X", "name_sk": "X", "prior": 1.0, "severity": 1, "triage_default": "home",
               "checkback_days": 3, "advice_en": [], "advice_sk": [], "source_url": "https://example.com"}
    model = ModelData(
        diseases=[{**disease, "id": "x"}],
        evidences=[{"id": "pain_location", "type": "multi",
                    "options": [{"value": "chest"}, {"value": "arm"}]}],
        likelihoods={"x": {"pain_location=chest": 0.5, "pain_location=arm": 0.5}},
        red_flags=[{"if_all": ["pain_location=chest"], "then": "112",
                     "message_en": "msg", "message_sk": "sprava", "source_url": "https://example.com"}],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    s = engine.new_session({}, "en")
    s = engine.answer(s, "pain_location", ["arm"])
    assert engine.result(s)["triage"] == "home"  # "chest" not selected - rule doesn't fire
    s2 = engine.answer(s, "pain_location", ["chest", "arm"])
    assert engine.result(s2)["triage"] == "112"  # "chest" is among the selected options


def test_confidence_level_and_refine_by_match_missing(monkeypatch):
    s = engine.new_session({}, "en")
    r = engine.result(s)
    assert r["confidence_level"] in ("high", "medium", "low")
    assert [item["id"] for item in r["refine_by"]] == r["missing"]
    for item in r["refine_by"]:
        assert item["question"] and isinstance(item["expected_gain"], float)


def test_confidence_level_thresholds(monkeypatch):
    # 3 diseases (not 2!) so the top disease's probability can actually land below 0.5 - with
    # only 2, the winner is mathematically always >= 0.5 and "low" would be unreachable.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "triage_default": "home",
               "checkback_days": 3, "advice_en": ["a"], "advice_sk": ["a"], "source_url": "https://example.com"}

    def model_with_priors(priors: list[float]) -> ModelData:
        diseases = [{**disease, "id": f"d{i}", "prior": p} for i, p in enumerate(priors)]
        return ModelData(diseases=diseases, evidences=[], likelihoods={d["id"]: {} for d in diseases},
                          red_flags=[], source="fallback")

    monkeypatch.setattr(engine, "load_model", lambda: model_with_priors([0.9, 0.05, 0.05]))
    assert engine.result(engine.new_session({}, "en"))["confidence_level"] == "high"
    monkeypatch.setattr(engine, "load_model", lambda: model_with_priors([0.6, 0.2, 0.2]))
    assert engine.result(engine.new_session({}, "en"))["confidence_level"] == "medium"
    monkeypatch.setattr(engine, "load_model", lambda: model_with_priors([0.34, 0.33, 0.33]))
    assert engine.result(engine.new_session({}, "en"))["confidence_level"] == "low"


def test_no_confident_match_never_hides_the_result(monkeypatch):
    # 5 diseases, all equally (un)informative for the evidence - the best match is capped at
    # 1/5 = 0.2, well below the "nothing fits well" threshold - but the differential, advice and
    # summary must still be fully populated (PLAN.md principle 5).
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "triage_default": "home",
               "checkback_days": 3, "advice_en": ["rest"], "advice_sk": ["odpocinok"],
               "source_url": "https://example.com"}
    diseases = [{**disease, "id": f"d{i}", "prior": 0.2} for i in range(5)]
    model = ModelData(
        diseases=diseases,
        evidences=[{"id": "e", "type": "binary", "options": []}],
        likelihoods={d["id"]: {"e": 0.5} for d in diseases},
        red_flags=[],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    s = engine.answer(engine.new_session({}, "en"), "e", True)
    r = engine.result(s)
    assert r["no_confident_match"] is True
    assert r["top"] and r["advice"] and r["summary"]
    assert r["triage"] == "home"  # low match alone never raises triage (principle 6)


def test_likely_nothing_serious_only_when_every_shown_disease_is_mild(monkeypatch):
    mild = {"name_en": "Mild", "name_sk": "Mierna", "severity": 1, "triage_default": "home",
            "checkback_days": 5, "advice_en": ["rest"], "advice_sk": ["odpocinok"], "source_url": "https://example.com"}
    serious = {**mild, "severity": 4, "triage_default": "doctor"}
    model = ModelData(
        diseases=[{**mild, "id": "a", "prior": 0.5}, {**mild, "id": "b", "prior": 0.3},
                  {**mild, "id": "c", "prior": 0.19}, {**serious, "id": "rare_serious", "prior": 0.01}],
        evidences=[{"id": "e", "type": "binary", "options": []}],
        likelihoods={"a": {"e": 0.5}, "b": {"e": 0.5}, "c": {"e": 0.5}, "rare_serious": {"e": 0.9}},
        red_flags=[],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    s = engine.answer(engine.new_session({}, "en"), "e", True)
    r = engine.result(s)
    # "rare_serious" fits the evidence well enough to land in rare_watch (it's the only mismatch with mild)
    assert any(d["id"] == "rare_serious" for d in r["rare_watch"])
    assert r["likely_nothing_serious"] is False  # a serious contender is present -> no reassurance
    assert r["top"] and r["advice"]  # still a full, honest result (principle 5)

    # remove the serious contender entirely - now everything shown is mild
    mild_only = ModelData(
        diseases=[{**mild, "id": "a", "prior": 0.5}, {**mild, "id": "b", "prior": 0.3}, {**mild, "id": "c", "prior": 0.2}],
        evidences=[{"id": "e", "type": "binary", "options": []}],
        likelihoods={"a": {"e": 0.5}, "b": {"e": 0.5}, "c": {"e": 0.5}},
        red_flags=[], source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: mild_only)
    r2 = engine.result(engine.new_session({}, "en"))
    assert r2["likely_nothing_serious"] is True
    assert "looks mild" in r2["summary"]
    assert r2["top"][0]["name"] in r2["summary"]  # the specific disease name is still named, never hidden


def test_rare_watch_entries_are_tagged_ddxplus_source():
    s = engine.answer(engine.new_session({}, "en"), "cough", True)
    r = engine.result(s)
    for entry in r["rare_watch"]:
        assert entry["source"] == "ddxplus"
        assert entry["ai_summary"] is None


def test_hpo_entries_merge_into_rare_watch_and_block_likely_nothing_serious(monkeypatch):
    from engine import hpo as hpo_module

    def fake_hpo_rare_watch(answers, lang, **_kwargs):
        return [{"id": "ORPHA:1", "name": "Rare One", "probability": 1e-5, "match": 0.9, "why": [],
                 "source_url": "https://orpha.net/1", "rule_out_by": "see a specialist",
                 "source": "hpo", "ai_summary": None}]

    monkeypatch.setattr(hpo_module, "hpo_rare_watch", fake_hpo_rare_watch)
    s = engine.new_session({}, "en")
    r = engine.result(s)
    assert any(w["source"] == "hpo" and w["id"] == "ORPHA:1" for w in r["rare_watch"])
    assert r["likely_nothing_serious"] is False  # an HPO entry showing up at all blocks it
    assert r["triage"] == "home"  # HPO layer never touches triage (section 10)


def test_red_flag_followup_is_asked_even_after_confidence_would_normally_stop(monkeypatch):
    # Patrik's finding (ziadosti/2335): chest_pain alone can already push confidence past 0.8,
    # so next_question would stop before ever asking "sweating" - the red flag (needs both) would
    # then never get the chance to fire. The followup must jump the queue ahead of the stop rule.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com"}
    model = ModelData(
        diseases=[{**disease, "id": "common", "prior": 0.9, "triage_default": "home", "checkback_days": 3},
                  {**disease, "id": "mi", "prior": 0.1, "triage_default": "emergency", "checkback_days": 1}],
        evidences=[{"id": "chest_pain", "type": "binary", "options": []},
                   {"id": "sweating", "type": "binary", "options": []}],
        likelihoods={"common": {"chest_pain": 0.01, "sweating": 0.1}, "mi": {"chest_pain": 0.99, "sweating": 0.8}},
        red_flags=[{"if_all": ["chest_pain", "sweating"], "then": "112",
                     "message_en": "Chest pain with sweating: call 112.", "message_sk": "msg",
                     "source_url": "https://example.com"}],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    s = engine.answer(engine.new_session({}, "en"), "chest_pain", True)
    assert engine.result(s)["confidence"] >= engine.CONFIDENCE_STOP  # would normally stop right here

    q = engine.next_question(s)
    assert q is not None and q["id"] == "sweating"  # red flag followup overrides the stop rule

    s2 = engine.answer(s, "sweating", True)
    assert engine.next_question(s2) is None  # red flag now fires - stop for real
    assert engine.result(s2)["triage"] == "112"


def test_red_flag_followup_with_three_mixed_conditions(monkeypatch):
    # Mirrors scripts/data_red_flags.py's real "west_africa_fever_bleeding" shape: 3 conditions,
    # mixing a plain binary id with an "eid=value" categorical one.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "prior": 1.0, "id": "x", "triage_default": "home",
               "checkback_days": 3}
    model = ModelData(
        diseases=[disease],
        evidences=[{"id": "chest_pain", "type": "binary", "options": []},
                   {"id": "onset", "type": "categorical", "options": [{"value": "sudden"}, {"value": "gradual"}]},
                   {"id": "shortness_of_breath", "type": "binary", "options": []}],
        likelihoods={"x": {"chest_pain": 0.5, "onset=sudden": 0.5, "onset=gradual": 0.5, "shortness_of_breath": 0.5}},
        red_flags=[{"if_all": ["chest_pain", "onset=sudden", "shortness_of_breath"], "then": "112",
                     "message_en": "msg", "message_sk": "msg", "source_url": "https://example.com"}],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)

    # chest_pain=True and onset=sudden both already hold -> shortness_of_breath is a followup
    s = engine.answer(engine.answer(engine.new_session({}, "en"), "chest_pain", True), "onset", "sudden")
    q = engine.next_question(s)
    assert q is not None and q["id"] == "shortness_of_breath"

    # but if onset was "gradual" instead, the rule is contradicted - no followup for it
    s2 = engine.answer(engine.answer(engine.new_session({}, "en"), "chest_pain", True), "onset", "gradual")
    assert engine._red_flag_followups(s2["answers"], model.red_flags) == set()


def test_more_severe_pending_red_flag_is_not_masked_by_a_less_severe_triggered_one(monkeypatch):
    # The exact real-world shape that worried the reviewer: "fever_bleeding" (emergency, 2
    # conditions) vs. "west_africa_fever_bleeding" (112, same 2 conditions + travel history). If
    # fever+bleeding fire the emergency rule first, the interview must still ask about travel
    # before stopping - otherwise the more urgent 112 rule could never get checked.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "prior": 1.0, "id": "x", "triage_default": "home",
               "checkback_days": 3}
    model = ModelData(
        diseases=[disease],
        evidences=[{"id": "fever", "type": "binary", "options": []},
                   {"id": "bleeding", "type": "binary", "options": []},
                   {"id": "travel_west_africa", "type": "binary", "options": []}],
        likelihoods={"x": {"fever": 0.5, "bleeding": 0.5, "travel_west_africa": 0.5}},
        red_flags=[
            {"if_all": ["fever", "bleeding"], "then": "emergency",
             "message_en": "msg", "message_sk": "msg", "source_url": "https://example.com"},
            {"if_all": ["fever", "bleeding", "travel_west_africa"], "then": "112",
             "message_en": "msg", "message_sk": "msg", "source_url": "https://example.com"},
        ],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)

    s = engine.answer(engine.answer(engine.new_session({}, "en"), "fever", True), "bleeding", True)
    assert engine.result(s)["triage"] == "emergency"  # the first rule already fires

    q = engine.next_question(s)
    assert q is not None and q["id"] == "travel_west_africa"  # but 112 is still worth checking

    s2 = engine.answer(s, "travel_west_africa", True)
    assert engine.next_question(s2) is None
    assert engine.result(s2)["triage"] == "112"  # now correctly escalated to the more urgent one


def test_single_condition_red_flags_do_not_force_a_screening_checklist(monkeypatch):
    # Patrik's finding (ziadosti/0055): ~14 single-condition red flags (stroke_face, seizure,
    # fainted, ...) were each "one answer away" from the very first question (vacuously - a rule
    # with only one condition has no *other* condition to require), forcing every patient through
    # a fixed checklist before any real symptom question. A single-condition rule must compete
    # normally via info gain instead, and still fire immediately once its own evidence is True.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "prior": 1.0, "id": "x", "triage_default": "home",
               "checkback_days": 3}
    model = ModelData(
        diseases=[disease],
        evidences=[{"id": f"e{i}", "type": "binary", "options": []} for i in range(5)],
        likelihoods={"x": {f"e{i}": 0.5 for i in range(5)}},
        red_flags=[{"if_all": [f"e{i}"], "then": "emergency", "message_en": "m", "message_sk": "m",
                     "source_url": "https://example.com"} for i in range(5)],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    assert engine._red_flag_followups({}, model.red_flags) == set()  # nothing forced before any answer

    # but a single-condition rule still fires immediately once it's actually answered True
    s = engine.answer(engine.new_session({}, "en"), "e0", True)
    assert engine.result(s)["triage"] == "emergency"


def test_two_condition_red_flag_needs_at_least_one_met_before_forcing_a_followup(monkeypatch):
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "prior": 1.0, "id": "x", "triage_default": "home",
               "checkback_days": 3}
    model = ModelData(
        diseases=[disease],
        evidences=[{"id": "a", "type": "binary", "options": []}, {"id": "b", "type": "binary", "options": []}],
        likelihoods={"x": {"a": 0.5, "b": 0.5}},
        red_flags=[{"if_all": ["a", "b"], "then": "emergency", "message_en": "m", "message_sk": "m",
                     "source_url": "https://example.com"}],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    assert engine._red_flag_followups({}, model.red_flags) == set()  # neither condition met yet
    assert engine._red_flag_followups({"a": True}, model.red_flags) == {"b"}  # now genuinely close


def test_red_flag_followup_does_not_fire_when_the_other_condition_is_contradicted(monkeypatch):
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com"}
    model = ModelData(
        diseases=[{**disease, "id": "common", "prior": 0.9, "triage_default": "home", "checkback_days": 3},
                  {**disease, "id": "mi", "prior": 0.1, "triage_default": "emergency", "checkback_days": 1}],
        evidences=[{"id": "chest_pain", "type": "binary", "options": []},
                   {"id": "sweating", "type": "binary", "options": []}],
        likelihoods={"common": {"chest_pain": 0.01, "sweating": 0.1}, "mi": {"chest_pain": 0.99, "sweating": 0.8}},
        red_flags=[{"if_all": ["chest_pain", "sweating"], "then": "112",
                     "message_en": "msg", "message_sk": "msg", "source_url": "https://example.com"}],
        source="fallback",
    )
    monkeypatch.setattr(engine, "load_model", lambda: model)
    monkeypatch.setattr(engine, "MIN_ANSWERS_BEFORE_STOP", 0)  # this test is about red-flag followups, not length
    s = engine.answer(engine.new_session({}, "en"), "chest_pain", False)  # contradicts the rule outright
    assert engine.next_question(s) is None  # confidence stop applies normally - no followup to chase


def test_free_text_before_any_structured_answer_seeds_targeted_questions(monkeypatch):
    # Martin's "symptoms-first" request (ziadosti/0032): free_text works as the very first turn,
    # before the patient has answered any structured question at all.
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.free_text(engine.new_session({}, "en"), "I have a fever and I keep coughing")
    assert s["answers"]["fever"] is True and s["answers"]["cough"] is True
    q = engine.next_question(s)
    assert q is not None and q["id"] not in ("fever", "cough")  # already known - don't re-ask


def test_unmapped_free_text_falls_through_to_a_normal_clarifying_question(monkeypatch):
    # Nothing understood from the text -> no silent failure, just ask the usual first question,
    # same as if the patient had typed nothing at all (the "clarification path").
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    baseline = engine.next_question(engine.new_session({}, "en"))
    s = engine.free_text(engine.new_session({}, "en"), "xyz not a real symptom description")
    assert s["answers"] == {}
    assert engine.next_question(s) == baseline


def test_free_text_mapped_urgent_evidence_bypasses_ordinary_questions(monkeypatch):
    # The initial description alone can be enough to trip a red flag - next_question must stop
    # immediately, exactly like it would from structured answers (ziadosti/0032).
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.free_text(engine.new_session({}, "en"), "sudden chest pain and I'm short of breath")
    assert s["answers"].get("chest_pain") is True and s["answers"].get("shortness_of_breath") is True
    assert engine.next_question(s) is None
    assert engine.result(s)["triage"] == "112"


def test_more_answers_increase_confidence_towards_stopping():
    s = engine.new_session({}, "en")
    r0 = engine.result(s)
    s = engine.answer(s, "fever", True)
    s = engine.answer(s, "cough", True)
    s = engine.answer(s, "onset", "sudden")
    s = engine.answer(s, "duration", "short")
    r1 = engine.result(s)
    assert r1["confidence"] >= r0["confidence"]


def test_has_red_flag_matches_result_without_computing_the_differential():
    s = engine.new_session({}, "en")
    assert engine.has_red_flag(s) is False
    s = engine.answer(s, "chest_pain", True)
    s = engine.answer(s, "shortness_of_breath", True)
    assert engine.has_red_flag(s) is True
    assert engine.result(s)["triage"] == "112"


def _pain_radiation_model() -> ModelData:
    # Mirrors the real DDXPlus E_57 ("Does the pain radiate to another location?") that prompted
    # this request (ziadosti/0135): a multi question with a long option list.
    # 2 diseases (not 1!) - with only one, the posterior is trivially 100% confident before any
    # question is even asked, so next_question would stop immediately (same pitfall as earlier).
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "triage_default": "home", "checkback_days": 3}
    pain_radiates = {
        "id": "pain_radiates", "type": "multi",
        "question_en": "Does the pain radiate to another location?", "question_sk": "Vyžaruje bolesť inde?",
        "options": [
            {"value": "nowhere", "label_en": "nowhere", "label_sk": "nikde"},
            {"value": "jaw", "label_en": "jaw", "label_sk": "čeľusť"},
            {"value": "left_arm", "label_en": "left arm", "label_sk": "ľavá ruka"},
            {"value": "back", "label_en": "back", "label_sk": "chrbát"},
        ],
    }
    likelihoods = {f"pain_radiates={o['value']}": 0.5 for o in pain_radiates["options"]}
    return ModelData(diseases=[{**disease, "id": "x", "prior": 0.5}, {**disease, "id": "y", "prior": 0.5}],
                      evidences=[pain_radiates], likelihoods={"x": likelihoods, "y": likelihoods},
                      red_flags=[], source="fallback")


def test_answer_active_question_text_resolves_multi_select_in_english(monkeypatch):
    monkeypatch.setattr(engine, "load_model", _pain_radiation_model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    r = engine.answer_active_question_text(s, "it radiates to my jaw and left arm")
    assert r["resolved"] is True
    assert sorted(r["state"]["answers"]["pain_radiates"]) == ["jaw", "left_arm"]


def test_answer_active_question_text_resolves_multi_select_in_slovak(monkeypatch):
    monkeypatch.setattr(engine, "load_model", _pain_radiation_model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "sk")
    r = engine.answer_active_question_text(s, "bolesť mi ide do čeľuste")
    assert r["resolved"] is True
    assert r["state"]["answers"]["pain_radiates"] == ["jaw"]


def test_answer_active_question_text_asks_for_clarification_when_unrecognized(monkeypatch):
    monkeypatch.setattr(engine, "load_model", _pain_radiation_model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    r = engine.answer_active_question_text(s, "I had a sandwich for lunch")
    assert r["resolved"] is False
    assert r["state"] == s  # unchanged - question stays active, nothing guessed or advanced


def test_answer_active_question_text_categorical_ambiguity_is_not_a_guess(monkeypatch):
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "triage_default": "home", "checkback_days": 3}
    color = {"id": "rash_color", "type": "categorical", "question_en": "What color is the rash?",
              "question_sk": "Aká je farba vyrážky?",
              "options": [{"value": "red", "label_en": "red", "label_sk": "červená"},
                          {"value": "pink", "label_en": "pink", "label_sk": "ružová"}]}
    likelihoods = {"rash_color=red": 0.5, "rash_color=pink": 0.5}
    model = ModelData(diseases=[{**disease, "id": "x", "prior": 0.5}, {**disease, "id": "y", "prior": 0.5}],
                       evidences=[color], likelihoods={"x": likelihoods, "y": likelihoods},
                       red_flags=[], source="fallback")
    monkeypatch.setattr(engine, "load_model", lambda: model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    r = engine.answer_active_question_text(s, "a reddish pink rash")  # matches both options
    assert r["resolved"] is False and r["state"] == s


def test_answer_active_question_text_resolves_short_yes_no_replies_to_binary_questions(monkeypatch):
    # ziadosti/0452: typed "yes definitely" must answer a yes/no question, not dead-end in "clarify".
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")  # fallback model's first question ("fever") is binary
    r = engine.answer_active_question_text(s, "yes definitely")
    assert r["resolved"] is True and r["state"]["answers"]["fever"] is True
    r = engine.answer_active_question_text(s, "I had a sandwich for lunch")
    assert r["resolved"] is False and r["state"] == s


def test_answer_active_question_text_prefers_the_more_specific_label(monkeypatch):
    # Real DDXPlus shape (david-reviewer, ziadosti/0135): "ankle(R)" is a substring of "posterior
    # aspect of the ankle(R)" - a sentence mentioning the longer one must not silently also tick
    # the shorter one.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "triage_default": "home", "checkback_days": 3}
    location = {
        "id": "pain_location", "type": "multi",
        "question_en": "Where is the pain?", "question_sk": "Kde je bolest?",
        "options": [
            {"value": "ankle_r", "label_en": "ankle(R)", "label_sk": "členok (vpravo)"},
            {"value": "posterior_ankle_r", "label_en": "posterior aspect of the ankle(R)",
             "label_sk": "zadná časť členka (vpravo)"},
        ],
    }
    likelihoods = {f"pain_location={o['value']}": 0.5 for o in location["options"]}
    model = ModelData(diseases=[{**disease, "id": "x", "prior": 0.5}, {**disease, "id": "y", "prior": 0.5}],
                       evidences=[location], likelihoods={"x": likelihoods, "y": likelihoods},
                       red_flags=[], source="fallback")
    monkeypatch.setattr(engine, "load_model", lambda: model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    r = engine.answer_active_question_text(s, "pain in the posterior aspect of the ankle(R)")
    assert r["resolved"] is True
    assert r["state"]["answers"]["pain_location"] == ["posterior_ankle_r"]  # not also "ankle_r"


def test_answer_active_question_text_matches_natural_left_right_word_order(monkeypatch):
    # Live verification tonight (real E_57/E_204 data) found two gaps: (1) clinical notation
    # "shoulder(L)" never matches natural phrasing "left shoulder" (reversed word order - this is
    # the same underlying issue Patrik flagged for Slovak, ziadosti/0141, but it also affects
    # English); (2) a short label like "N" (for "no travel") false-matches almost any text as a
    # bare substring, making that option effectively unresolvable via free text either way.
    disease = {"name_en": "D", "name_sk": "D", "severity": 1, "advice_en": [], "advice_sk": [],
               "source_url": "https://example.com", "triage_default": "home", "checkback_days": 3}
    location = {
        "id": "pain_location", "type": "multi", "question_en": "Where is the pain?", "question_sk": "Kde?",
        "options": [{"value": "shoulder_l", "label_en": "shoulder(L)", "label_sk": "rameno (vľavo)"},
                    {"value": "jaw", "label_en": "jaw", "label_sk": "čeľusť"}],
    }
    likelihoods = {f"pain_location={o['value']}": 0.5 for o in location["options"]}
    model = ModelData(diseases=[{**disease, "id": "x", "prior": 0.5}, {**disease, "id": "y", "prior": 0.5}],
                       evidences=[location], likelihoods={"x": likelihoods, "y": likelihoods},
                       red_flags=[], source="fallback")
    monkeypatch.setattr(engine, "load_model", lambda: model)
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())
    s = engine.new_session({}, "en")
    r = engine.answer_active_question_text(s, "it radiates to my left shoulder and my jaw")
    assert r["resolved"] is True
    assert sorted(r["state"]["answers"]["pain_location"]) == ["jaw", "shoulder_l"]


def test_short_labels_are_not_matched_as_bare_substrings():
    question = {"id": "travel", "type": "categorical",
                "options": [{"value": "no_travel", "label_en": "N"},
                            {"value": "west_africa", "label_en": "West Africa"}]}
    # "N" would otherwise match almost any English sentence containing the letter n
    assert engine._resolve_question_text_fallback("I traveled to West Africa", question) == ["west_africa"]
    assert engine._resolve_question_text_fallback("I have not been anywhere", question) == []
