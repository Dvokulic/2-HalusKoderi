"""Live check of the LLM free-text path (ziadosti/0547) - NOT a test, it calls the real model.

Runs informal SK/EN sentences through engine.free_text (as an opening description, LLM first + keyword
merge) and through answer_active_question_text for a few active questions, and prints what got mapped
next to what the keyword-only (mock) path would give. Never prints the key.

Run:  .venv/Scripts/python -X utf8 scripts/check_free_text_live.py
Without LLM_API_KEY in .env it prints a message and exits 0.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import core  # noqa: E402
from engine.model_data import load_model  # noqa: E402

SENTENCES = [
    "mám bolí ľavé vajco", "strasne ma boli hlava uz 3 dni", "brucho mi trha", "kaslem a mam teplotu",
    "my left ball hurts", "cant breathe properly", "bolí ma v krku a ťažko prehĺtam", "pichá ma v pravom boku",
    "mam hroznu horucku a zimnicu", "my tummy hurts and i threw up", "headache since yesterday, really bad",
    "boli ma chrbat dole v krizoch", "som strasne unaveny a toci sa mi hlava", "sore throat and runny nose",
    "zaludok ma pali po jedle", "hnacka a vracanie od rana", "i feel dizzy and sick", "trhá mi v pravom kolene",
    "srdce mi busi jak blazen", "hrud ma tlaci a zle sa mi dycha",
]

# (active question, replies typed into the answer box)
ACTIVE = [
    ("E_53", ["mám bolí ľavé vajco", "jj dosť", "ani nie", "neviem"]),
    ("E_55", ["ľavé vajco", "dole na bruchu", "v krížoch", "na pravej strane hlavy"]),
    ("E_91", ["mal som 38,5 vcera", "teplotu nemam", "netusim, nemeral som"]),
]


def _session_at(question_id: str) -> dict:
    s = core.new_session({}, "sk")
    s["free_text"].append("(opening)")
    s["pending"] = question_id
    if question_id != "E_53":
        s["answers"]["E_53"] = True
    return s


def _label(model, eid, value) -> str:
    e = model.evidences_by_id.get(eid, {})
    labels = {o["value"]: o.get("label_en", o["value"]) for o in e.get("options", [])}
    if isinstance(value, list):
        value = [labels.get(v, v) for v in value]
    elif isinstance(value, str):
        value = labels.get(value, value)
    return f"{eid}={value}"


def _fmt(model, answers: dict) -> str:
    return ", ".join(_label(model, k, v) for k, v in answers.items()) or "(nothing)"


def main() -> int:
    llm = core._get_llm()
    if llm.mock:
        print("No LLM_API_KEY configured (.env) - nothing to check live. Add the key and run again.")
        return 0
    model = load_model()
    print(f"Live LLM check, parser model: {llm.model_for('parser') or '(default)'}\n")
    real_get = core._get_llm

    def keywords_only(text):
        return core._free_text_fallback(text, model)

    empty = 0
    print("=== opening description (engine.free_text) ===")
    for text in SENTENCES:
        t0 = time.perf_counter()
        llm_only = core._free_text_llm(text, model)
        answers = core.free_text(core.new_session({}, "sk"), text)["answers"]
        dt = time.perf_counter() - t0
        empty += not answers
        print(f"- {text!r}  ({dt:.1f}s)\n    LLM alone : {_fmt(model, llm_only)}\n"
              f"    keywords  : {_fmt(model, keywords_only(text))}\n    final     : {_fmt(model, answers)}")
    print(f"\n{len(SENTENCES) - empty}/{len(SENTENCES)} sentences mapped to at least one evidence.\n")

    print("=== typed reply to the active question ===")
    for qid, replies in ACTIVE:
        question = model.evidences_by_id[qid]
        print(f"[{qid}] {question.get('question_sk')}")
        for text in replies:
            r = core.answer_active_question_text(_session_at(qid), text)
            value = r["state"]["answers"].get(qid, "-") if r["resolved"] else "NOT RESOLVED (clarify)"
            box = core.free_text(_session_at(qid), text)
            print(f"  - {text!r}: answer box -> {value if not r['resolved'] else _label(model, qid, value)}"
                  f" | free-text box -> {_fmt(model, {k: v for k, v in box['answers'].items()})}"
                  f"{' (still pending)' if box.get('pending') else ''}")
    core._get_llm = real_get
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
