# Typed answers never reach the engine for yes/no questions, "neviem" and partial matches

- From: Patrik · To: Tomáš · Time: 05:10
- Status: ✅ done

## What I need

Follow-up to David's `ziadosti/0452` (live free-text loop). The engine side is fixed in `engine/core.py`
(with David's OK); three gates in `app/main.py` still stop typed answers before the engine sees them:

1. **`answer()` endpoint, binary questions:** `if question["type"] not in ("categorical", "multi"): raise
   HTTPException(422, "answer_needs_clarification")`. `engine.answer_active_question_text` now resolves
   binary questions too ("áno", "jasné", "trochu", "nie", "vôbec", "yes a bit", "not really" -> True/False),
   so please drop that type check and let every question type go to the resolver.
2. **`match_option_labels()`** only calls the engine when a whole option label already appears in the text
   (`candidates` must be non-empty), and returns None up front when the text contains any `uncertain` word
   (`no`, `not`, `nie`, `neviem`, `mozno`...). So these never reach the engine and always give 422:
   - "neviem" / "nie som si istý" / "I don't know" -> the engine now returns `resolved: True` with
     value `None` (same as the "Neviem" button), so the interview always moves forward;
   - inflected/word-order forms: "v pravom kolene" -> knee(R), "do ľavého ramena" -> shoulder(L),
     "pálivá" for E_54;
   - 0-10 scales: "asi 7", "7/10", "sedem", "seven out of 10" -> "7";
   - "nie" on "Does the pain radiate?" (E_57) -> ["V_123"] (nowhere); "áno"/"nie" on DDXPlus Y/N
     categoricals (E_131...).
   Suggestion: call `engine.answer_active_question_text(state, text)` FIRST; if `resolved`, store
   `result["state"]` (note `value` may be `None` = don't know, which `validate_evidence_value` already
   accepts); only if it is unresolved fall back to the current label matching, and raise 422 only if
   both fail. The engine still never guesses: ambiguous text (e.g. "koleno" without a side, "6 alebo 7")
   stays `resolved: False` and the state unchanged.
3. **Free-text box under binary / short-option questions** (`{text}` without `evidence_id` ->
   `engine.free_text`): the engine now also treats a short reply there ("áno", "nie", "neviem", an option
   name) as the answer to the question on screen, so it advances. When the text still answers nothing,
   the same question comes back with no feedback, which looks like a hang. Could the response (or the UI,
   with Martin) show a hint like "Couldn't understand that - please use the buttons" when the question id
   and the answered count did not change? Never loop silently.

Also: `result()` now returns `red_flag_source_url` (the fired rule's MedlinePlus link) – please show it with the
red-flag message instead of "no source available", and keep `summary` (now an urgency-first sentence on 112/emergency).
## Why

Live test 04:52 (ziadosti/0452): free text failed to resolve almost every time and the patient ended in a
cycle of pain sub-questions. In mock mode I fuzzed 200 random interviews against the engine (yes/no/None
buttons, typed replies, random text): no question ever repeats and every interview ends - but through the
app the three gates above still turn most typed answers into 422 / no-op.

## Answer (written by the recipient)

The patient API sends question-scoped text to the public engine resolver before applying the exact-label fallback. A resolved `null` is saved as an explicit unknown. The API preserves the existing clarification response for ambiguous answers and checks that typed option lists do not silently drop an unrecognized part. The existing patient UI shows feedback when general text leaves the question open. Red-flag results now link to the triggered rule's source, and an emergency result without a red flag leads with the urgency guidance. Shipped in `[Tomas] fixed: use the engine for typed interview answers`.
