"""ziadosti/0547: free text is read by the LLM FIRST (whole-sentence understanding), keyword/alias hits are
merged in afterwards, and the keyword path alone covers mock mode (no LLM_API_KEY) - including slang,
typos and broken grammar like "mám bolí ľavé vajco"."""

import json
from pathlib import Path

import pytest

from engine import core as engine
from engine.model_data import load_model

ROOT = Path(__file__).resolve().parent.parent


class _Mock:
    mock = True


class _CannedLLM:
    """Not mock: returns canned JSON (or raises), records every call."""
    mock = False

    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.calls = reply, error, []

    def json(self, rola, system, user, temperature=0.3):
        self.calls.append((rola, system, user))
        if self.error is not None:
            raise self.error
        return self.reply


@pytest.fixture(autouse=True)
def _pin_mock(monkeypatch):  # never depend on whether this machine has a key
    monkeypatch.setattr(engine, "_get_llm", lambda: _Mock())


@pytest.fixture(scope="module")
def model():
    m = load_model()
    if m.source != "data":
        pytest.skip("needs the real DDXPlus model in data/model/")
    return m


def _opening(text, lang="sk"):
    return engine.free_text(engine.new_session({}, lang), text)["answers"]


def _session_at(question_id):
    """A session whose next question is `question_id` (via the pending mechanism)."""
    s = engine.new_session({}, "sk")
    s["free_text"].append("x")
    s["pending"] = question_id
    if question_id != "E_53":
        s["answers"]["E_53"] = True
    return s


# --- LLM path (mocked model) -------------------------------------------------------------------

def test_llm_result_is_used_first_and_merged_with_keywords(monkeypatch, model):
    llm = _CannedLLM({"updates": [{"evidence_id": "E_53", "value": True},
                                  {"evidence_id": "E_55", "value": ["V_169"]}]})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    answers = _opening("mám bolí ľavé vajco a kašlem")
    assert len(llm.calls) == 1  # the LLM really ran, keywords did not short-circuit it
    assert answers["E_53"] is True and answers["E_55"] == ["V_169"]
    assert answers["E_201"] is True  # the LLM missed the cough, the keyword path added it


def test_llm_value_wins_over_a_keyword_hit(monkeypatch, model):
    llm = _CannedLLM({"updates": [{"evidence_id": "E_91", "value": False}]})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    assert _opening("horúčku som mal minulý rok, teraz nie")["E_91"] is False


def test_unknown_ids_and_values_from_the_llm_are_dropped(monkeypatch, model):
    llm = _CannedLLM({"updates": [{"evidence_id": "E_9999", "value": True},
                                  {"evidence_id": "E_55", "value": ["V_NOPE"]},
                                  {"evidence_id": "E_56", "value": 7},
                                  {"evidence_id": "E_53", "value": "maybe"}]})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    answers = _opening("niečo divné")
    assert "E_9999" not in answers and "E_55" not in answers
    assert answers.get("E_53") is True  # "maybe" dropped; implied by the valid E_56 child instead
    assert answers["E_56"] == "7"  # a JSON number on a 0-10 scale is accepted as its string option


@pytest.mark.parametrize("error", [ValueError("not json"), RuntimeError("down"), KeyError("weird client bug")])
def test_llm_failure_falls_back_to_keywords_without_an_exception(monkeypatch, model, error):
    monkeypatch.setattr(engine, "_get_llm", lambda: _CannedLLM(error=error))
    answers = _opening("mám bolí ľavé vajco")
    assert answers["E_53"] is True and answers["E_55"] == ["V_169"]


def test_llm_child_answer_implies_its_parent(monkeypatch, model):
    llm = _CannedLLM({"updates": [{"evidence_id": "E_55", "value": ["V_169"]}]})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    assert _opening("vajco vľavo")["E_53"] is True


def test_llm_prompt_carries_the_catalog_rules_and_active_question(monkeypatch, model):
    llm = _CannedLLM({"updates": [], "active": {"status": "answered", "value": True}})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    s = engine.free_text(_session_at("E_53"), "jj dosť")
    system = llm.calls[0][1]
    assert "E_55 [multi, child of E_53]" in system and "V_169=testicle(L)" in system
    assert "mám bolí ľavé vajco" in system and "never invent" in system
    assert "currently answering this question: E_53" in system
    assert s["answers"]["E_53"] is True and s["pending"] is None


def test_llm_active_answer_dont_know_moves_on(monkeypatch, model):
    llm = _CannedLLM({"updates": [], "active": {"status": "dont_know"}})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    s = engine.free_text(_session_at("E_91"), "fakt netuším čo mi je")
    assert "E_91" in s["answers"] and s["answers"]["E_91"] is None


def test_answer_active_question_text_asks_the_llm_first(monkeypatch, model):
    llm = _CannedLLM({"status": "answered", "value": ["V_169"]})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    r = engine.answer_active_question_text(_session_at("E_55"), "dole vľavo, to guľaté")
    assert len(llm.calls) == 1 and r["resolved"] is True
    assert r["state"]["answers"]["E_55"] == ["V_169"]


@pytest.mark.parametrize("reply", [{"status": "answered", "value": ["V_NOPE"]}, {"status": "not_answered"},
                                   {"values": "jaw"}, None])
def test_answer_active_question_text_invalid_llm_reply_falls_back_to_keywords(monkeypatch, model, reply):
    monkeypatch.setattr(engine, "_get_llm", lambda: _CannedLLM(reply))
    r = engine.answer_active_question_text(_session_at("E_55"), "ľavé vajco")
    assert r["resolved"] is True and r["state"]["answers"]["E_55"] == ["V_169"]


def test_answer_active_question_text_llm_yes_on_a_binary_question(monkeypatch, model):
    monkeypatch.setattr(engine, "_get_llm", lambda: _CannedLLM({"status": "answered", "value": True}))
    r = engine.answer_active_question_text(_session_at("E_53"), "mám bolí ľavé vajco")
    assert r["resolved"] is True and r["state"]["answers"]["E_53"] is True


def test_active_question_prompt_tells_the_llm_to_pick_the_closest_option(monkeypatch, model):
    # Live report: a categorical question's fixed options ("tmavá/žltá/bledá/ružová/červená" for a rash
    # color) rarely contain the patient's exact word ("biela"/"sivá"/"svetlá") - the prompt must steer
    # the LLM toward the closest listed option instead of giving up with not_answered.
    llm = _CannedLLM({"status": "answered", "value": "V_138"})
    monkeypatch.setattr(engine, "_get_llm", lambda: llm)
    engine.answer_active_question_text(_session_at("E_130"), "biela")
    system = llm.calls[0][1]
    assert "closest" in system and "not_answered when" in system


def test_binary_yes_with_extra_detail_is_never_bounced_to_clarify_even_if_the_llm_is_unsure(monkeypatch, model):
    """ziadosti/0655: "ano, mam cervene bodky okolo ucha" must resolve to yes, never "please clarify" -
    even an LLM that (wrongly) can't decide must not override a plain "ano" at the start of the reply."""
    monkeypatch.setattr(engine, "_get_llm", lambda: _CannedLLM({"status": "not_answered"}))
    r = engine.answer_active_question_text(_session_at("E_53"), "áno, mám červené bodky okolo ucha")
    assert r["resolved"] is True and r["state"]["answers"]["E_53"] is True


# --- mock mode: keywords + colloquial body parts -------------------------------------------------

SENTENCES = [
    ("mám bolí ľavé vajco", {"E_53": True, "E_55": ["V_169"]}),
    ("strasne ma boli hlava uz 3 dni", {"E_53": True, "E_55": ["V_89", "V_62"]}),
    ("brucho mi trha", {"E_53": True, "E_55": ["V_187"]}),
    ("kaslem a mam teplotu", {"E_201": True, "E_91": True}),
    ("my left ball hurts", {"E_53": True, "E_55": ["V_169"]}),
    ("cant breathe properly", {"E_66": True}),
    ("bolí ma v krku a ťažko prehĺtam", {"E_53": True, "E_65": True, "E_55": ["V_148"]}),
    ("pichá ma v pravom boku", {"E_53": True, "E_55": ["V_84"]}),
    ("mam hroznu horucku a zimnicu", {"E_91": True, "E_94": True}),
    ("my tummy hurts and i threw up", {"E_53": True, "E_211": True, "E_55": ["V_187"]}),
    ("headache since yesterday, really bad", {"E_53": True, "E_55": ["V_89", "V_62"]}),
    ("boli ma chrbat dole v krizoch", {"E_53": True, "E_55": ["V_40"]}),
    ("som strasne unaveny a toci sa mi hlava", {"E_89": True, "E_82": True}),
    ("sore throat and runny nose", {"E_97": True, "E_181": True, "E_53": True, "E_55": ["V_148"]}),
    ("zaludok ma pali po jedle", {"E_53": True, "E_215": True, "E_55": ["V_197"]}),
    ("hnacka a vracanie od rana", {"E_51": True, "E_211": True}),
    ("i feel dizzy and sick", {"E_82": True}),
    ("trhá mi v pravom kolene", {"E_53": True, "E_55": ["V_92"]}),
    ("srdce mi busi jak blazen", {"E_155": True}),
    ("hrud ma tlaci a zle sa mi dycha", {"E_53": True, "E_14": True, "E_66": True, "E_55": ["V_101"]}),
]


@pytest.mark.parametrize("text, expected", SENTENCES)
def test_mock_mode_understands_informal_sentences(model, text, expected):
    answers = _opening(text)
    for eid, value in expected.items():
        assert answers.get(eid) == value, (text, answers)


@pytest.mark.parametrize("text", ["Boli sme doma, mám sa dobre.", "I had a car crash last year, all fine now.",
                                  "nebolí ma hlava, len kašlem"])
def test_mock_mode_pain_needs_a_body_part_and_respects_negation(model, text):
    assert "E_53" not in _opening(text)


def test_mock_mode_pain_answer_moves_past_the_generic_pain_question(model):
    s = engine.free_text(_session_at("E_53"), "mám bolí ľavé vajco")
    assert s["answers"]["E_53"] is True and s["answers"]["E_55"] == ["V_169"]
    assert engine.next_question(s)["id"] not in ("E_53", "E_55")


@pytest.mark.parametrize("text, values", [("ľavé vajco", ["V_169"]), ("brucho", ["V_187"]),
                                          ("v krížoch", ["V_40"]), ("pravé plece", ["V_194"])])
def test_mock_mode_where_question_takes_colloquial_body_parts(model, text, values):
    r = engine.answer_active_question_text(_session_at("E_55"), text)
    assert r["resolved"] is True and r["state"]["answers"]["E_55"] == values


def test_body_parts_file_only_uses_real_option_values(model):
    data = json.loads((ROOT / "data" / "curated" / "body_parts.json").read_text(encoding="utf-8"))
    options = {o["value"] for o in model.evidences_by_id["E_55"]["options"]}
    for part in data["parts"]:
        for value in [part.get("right"), part.get("left"), *part.get("unsided", [])]:
            assert value is None or value in options, (part["name"], value)
        for eid in part.get("also", []):
            assert model.evidences_by_id[eid]["type"] == "binary", (part["name"], eid)
