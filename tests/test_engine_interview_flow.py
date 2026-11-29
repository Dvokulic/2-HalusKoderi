"""Live interview bugs from ziadosti/0452 (Patrik), on the real DDXPlus model in mock-LLM mode:
questions repeating what the opening text already said, free-text replies that never advance, and
"don't know" sending the interview back into a loop of pain sub-questions."""

import pytest

from engine import core as engine
from engine.model_data import load_model


class _MockLLM:
    mock = True


@pytest.fixture(autouse=True)
def _mock_llm(monkeypatch):
    monkeypatch.setattr(engine, "_get_llm", lambda: _MockLLM())


def _opening(text, lang="sk"):
    return engine.free_text(engine.new_session({"age": 35, "sex": "M"}, lang), text)


@pytest.mark.parametrize("text", ["bolí ma penis", "my knee hurts", "bolí ma hlava", "pain in my left shoulder"])
def test_opening_pain_is_never_asked_again(text):
    s = _opening(text)
    assert s["answers"].get("E_53") is True
    assert engine.next_question(s)["id"] != "E_53"


@pytest.mark.parametrize("text, location", [("bolí ma penis", "V_155"), ("bolí ma pravé koleno", "V_92"),
                                            ("pain in my left shoulder", "V_195"), ("bolí ma brucho", "V_187")])
def test_opening_pain_also_sets_the_location_when_clear(text, location):
    assert _opening(text)["answers"]["E_55"] == [location]


def test_side_less_or_incidental_body_words_are_not_guessed_as_a_location():
    assert "E_55" not in _opening("my knee hurts")["answers"]          # left or right is not guessed
    assert "E_55" not in _opening("bolí ma koleno celú noc")["answers"]  # "celú" is not "čelo" (forehead)
    # ziadosti/0547: a plain "head" is a known general region now (forehead + top of the head), not "celú"
    assert _opening("bolí ma hlava celú noc")["answers"]["E_55"] == ["V_89", "V_62"]


def test_a_child_answer_implies_its_parent():
    s = engine.answer(engine.new_session({}, "sk"), "E_55", ["V_155"])
    assert s["answers"]["E_53"] is True
    s = engine.answer(engine.new_session({}, "sk"), "E_55", ["V_123"])  # "nowhere" says nothing about pain
    assert "E_53" not in s["answers"]


def test_radiation_is_not_asked_before_the_location():
    s = engine.answer(engine.new_session({}, "sk"), "E_53", True)
    asked = []
    for _ in range(engine.MAX_QUESTIONS + 10):
        q = engine.next_question(s)
        if q is None:
            break
        asked.append(q["id"])
        s = engine.answer(s, q["id"], None)
    if "E_57" in asked:
        assert "E_55" in asked[:asked.index("E_57")]


def _play(s, reply):
    asked = []
    for _ in range(engine.MAX_QUESTIONS + 15):
        q = engine.next_question(s)
        if q is None:
            return s, asked
        assert q["id"] not in asked, f"{q['id']} asked twice: {asked}"
        asked.append(q["id"])
        s = reply(s, q)
    pytest.fail(f"interview did not end: {asked}")


def test_unresolved_text_then_dont_know_always_reaches_a_result():
    s = _opening("bolí ma penis")

    def reply(state, q):
        r = engine.answer_active_question_text(state, "hmm ťažko opísať, také divné")
        assert r["resolved"] is False and r["state"] == state  # unresolved: unchanged, never a guess
        return engine.answer(state, q["id"], None)                # then the "Neviem" button

    s, asked = _play(s, reply)
    assert "E_53" not in asked
    assert engine.result(s)["top"]


def test_typed_dont_know_moves_forward_like_the_button():
    s = _opening("bolí ma penis")

    def reply(state, q):
        r = engine.answer_active_question_text(state, "neviem")
        assert r["resolved"] is True and r["state"]["answers"][q["id"]] is None
        return r["state"]

    _play(s, reply)


@pytest.mark.parametrize("text, expected", [
    ("áno", True), ("jasné", True), ("trochu", True), ("yes a bit", True), ("no jasné", True),
    ("skôr áno", True), ("nie", False), ("vôbec", False), ("vôbec nie", False), ("not really", False),
    ("asi nie", False), ("nie, ale bolí ma hlava", False), ("neviem", None), ("nie som si istý", None),
    ("I don't know", None),
])
def test_short_replies_resolve_a_binary_question(text, expected):
    resolved, value = engine._resolve_active(text, load_model().evidences_by_id["E_91"], use_llm=False)
    assert resolved is True and value is expected


@pytest.mark.parametrize("text", ["nie je mi dobre", "hmm", "bolí ma hlava a mám horúčku"])
def test_descriptions_are_not_mistaken_for_a_yes_no_reply(text):
    assert engine._resolve_active(text, load_model().evidences_by_id["E_91"], use_llm=False) == (False, None)


@pytest.mark.parametrize("eid, text, expected", [
    ("E_57", "v pravom kolene", ["V_92"]), ("E_57", "do ľavého ramena", ["V_195"]),
    ("E_57", "nie", ["V_123"]), ("E_57", "nikde", ["V_123"]),
    ("E_56", "asi 7", "7"), ("E_56", "7/10", "7"), ("E_56", "sedem", "7"), ("E_56", "seven out of 10", "7"),
    ("E_54", "pálivá", ["V_181"]), ("E_131", "áno trochu", "V_12"), ("E_131", "nie", "V_10"),
])
def test_partial_and_inflected_option_answers_resolve(eid, text, expected):
    resolved, value = engine._resolve_active(text, load_model().evidences_by_id[eid], use_llm=False)
    assert resolved is True
    assert (sorted(value) if isinstance(value, list) else value) == expected


@pytest.mark.parametrize("eid, text", [("E_57", "koleno"), ("E_56", "6 alebo 7"), ("E_57", "divne")])
def test_ambiguous_option_answers_stay_unresolved(eid, text):
    assert engine._resolve_active(text, load_model().evidences_by_id[eid], use_llm=False) == (False, None)


def test_free_text_reply_answers_the_question_on_screen():
    # The app's free-text box (no evidence_id) under a yes/no question used to change nothing, so the
    # same question came back again and again.
    s = _opening("bolí ma penis")
    q = engine.next_question(s)
    s = engine.answer(s, q["id"], None)
    q = engine.next_question(s)
    s2 = engine.free_text(s, "neviem")
    assert q["id"] in s2["answers"] and s2["answers"][q["id"]] is None
    assert engine.next_question(s2)["id"] != q["id"]


def test_checkback_text_answers_no_question():
    s = engine.answer(engine.new_session({}, "sk"), "E_53", True)
    q = engine.next_question(s)
    s2 = engine.update(s, "nie")
    assert q["id"] not in s2["answers"]


def test_unrelated_free_text_keeps_the_question_on_screen_next():
    # Typing something that answers a different symptom must not make the shown question vanish and
    # come back later (the "it came back around to 'describe your pain' again" report).
    s = _opening("bolí ma penis")
    q = engine.next_question(s)
    s2 = engine.free_text(s, "a kašlem")
    assert s2["answers"].get("E_201") is True and q["id"] not in s2["answers"]
    assert engine.next_question(s2)["id"] == q["id"]


def test_active_question_box_understands_a_description_not_just_the_questions_own_wording():
    # ziadosti/0655: "okolo ucha mám vyrážky" answers "do you have changes/redness on your skin?"
    # (E_129) without using any of that question's own wording - must not be bounced to "clarify".
    s = engine.new_session({}, "sk")
    s["free_text"].append("x")
    s["pending"] = "E_129"
    r = engine.answer_active_question_text(s, "okolo ucha mám vyrážky")
    assert r["resolved"] is True
    assert r["state"]["answers"]["E_129"] is True


def test_active_question_box_still_asks_to_clarify_when_truly_uninformative():
    s = engine.new_session({}, "sk")
    s["free_text"].append("x")
    s["pending"] = "E_129"
    r = engine.answer_active_question_text(s, "mám obed o chvíľu")  # "I'm having lunch soon" - no symptom
    assert r["resolved"] is False and r["state"] == s
