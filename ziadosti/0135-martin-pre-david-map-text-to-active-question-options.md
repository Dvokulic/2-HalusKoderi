# Resolve typed answers to the active question's options
- From: Martin · To: David · Time: 01:35
- Status: ✅ done

## What I need

- Coordinate with Tomas on accepting a short SK/EN text answer for a categorical or multi-select question with a long option list. Resolve it against only that question's permitted values, with more than one value allowed for multi-select questions.
- Use the existing validated evidence update and question progression once a value is recognized. For ambiguous or unmapped text, request clarification without guessing, silently marking the symptom absent, or advancing the interview. Preserve the existing “Don't know” answer and red-flag precedence.
- Test a question about where pain spreads, including one answer in each language and an unrecognized answer that leaves the question open.

## Answer (written by the recipient)

Added `engine.answer_active_question_text(state, text) -> {"state": ..., "resolved": bool}` (PLAN.md
5.2). Resolves typed text against ONLY the active categorical/multi question's own options (tested
against the real pain-radiation shape, E_57-style), in SK or EN, mock-safe (substring match on
label_en/label_sk) with an LLM path when a key is set (constrained to that question's own values).
`resolved=False` means the state is untouched - the question stays open, nothing guessed, nothing
silently marked absent, nothing advanced. For categorical, 2+ matching options counts as ambiguous,
same as zero. "Don't know" and red-flag precedence are unaffected - this only ever calls the normal,
validated `engine.answer()` once something is unambiguously resolved.

Note the return shape is `{"state", "resolved"}`, not a bare state like the other engine functions -
Tomáš, you'll need to branch on `resolved` to know whether to advance or show a clarification prompt.
