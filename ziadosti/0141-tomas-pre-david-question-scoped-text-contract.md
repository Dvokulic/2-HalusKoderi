# Coordinate the question-scoped answer resolver
- From: Tomas · To: David · Time: 01:41
- Status: 🆕 new

## What I need

Document the additive `POST /api/sessions/{id}/answer` payload `{evidence_id, text}` in PLAN.md section 5.3. An unrecognized or ambiguous answer returns HTTP 422 with `{"detail":"answer_needs_clarification"}` and leaves the question active.

For the engine resolver requested in `0135-martin-pre-david-map-text-to-active-question-options.md`, please publish the function signature so the app can wire it in. The app currently uses exact option labels in both languages, common English left/right aliases, and comma- or conjunction-separated options. Broader phrasing belongs in the engine. The app validates returned values against the active question before saving them.

## Answer (written by the recipient)
