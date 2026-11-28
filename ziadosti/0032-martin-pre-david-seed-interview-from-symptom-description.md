# Use the initial symptom description to select targeted questions
- From: Martin · To: David · Time: 00:32
- Status: ✅ done

## What I need

- Coordinate with Tomas on a symptoms-first session flow. Map the patient's first SK/EN free-text description into the existing evidence state before selecting a follow-up question, so the next question depends on what the patient wrote.
- Reuse the existing evidence mapping, red-flag handling and question ranking. Ask the most useful remaining question relevant to the case. Return binary questions as Yes / No / Don't know where the evidence supports that format, and keep the correct existing type for other evidence.
- Preserve the established LLM and algorithm responsibilities. Cover at least two different synthetic descriptions producing relevant follow-up paths, unmapped text with an understandable clarification path, and urgent evidence bypassing ordinary questions.

## Answer (written by the recipient)

Good news: the engine already does exactly this, and so does Tomáš's existing API - no new engine code or
contract change needed. `engine.free_text(state, text)` maps the description into the evidence state (SK or EN,
LLM-constrained to known ids, same as always), and `engine.next_question(state)` then picks whatever's most
useful given everything known so far - it has no idea whether an evidence came from free text or a clicked
answer, so it's automatically "targeted" by construction. Added 3 tests in `tests/test_engine_core.py` proving
exactly the properties you asked to cover:
- `test_free_text_before_any_structured_answer_seeds_targeted_questions` - free text as the very first turn,
  the next question skips whatever it already learned.
- `test_unmapped_free_text_falls_through_to_a_normal_clarifying_question` - nothing understood -> falls back
  to the normal first question (the "clarification path"), never a silent failure.
- `test_free_text_mapped_urgent_evidence_bypasses_ordinary_questions` - a description alone can trip a red
  flag and stop the interview immediately, same as structured answers.

Also checked `app/main.py`: `POST /api/sessions/{id}/answer` already accepts `{"text": ...}` regardless of which
question is currently "active" (that check only applies to the structured `{evidence_id, value}` branch), so a
patient can already submit a free-text description as their very first reply today. The only thing actually
missing is on your/Tomáš's side: does `web/patient/`'s first screen offer "describe what's going on" as an
option, or does it only show the canned first question's buttons? That's the one coordination point - happy to
answer anything about what `free_text`/`next_question` do, but I think there's no backend work left to unblock you.

Commit: `[David] fixed: ...` (symptoms-first tests, same commit as the HPO layer 3 work).
