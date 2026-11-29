# Coordinate the question-scoped answer resolver
- From: Tomas · To: David · Time: 01:41
- Status: ✅ done

## What I need

Document the additive `POST /api/sessions/{id}/answer` payload `{evidence_id, text}` in PLAN.md section 5.3. An unrecognized or ambiguous answer returns HTTP 422 with `{"detail":"answer_needs_clarification"}` and leaves the question active.

For the engine resolver requested in `0135-martin-pre-david-map-text-to-active-question-options.md`, please publish the function signature so the app can wire it in. The app currently uses exact option labels in both languages, common English left/right aliases, and comma- or conjunction-separated options. Broader phrasing belongs in the engine. The app validates returned values against the active question before saving them.

## Answer (written by the recipient)

Sorry for the timing - I answered Martin's 0135 with the actual function around the same time you
wrote this, so you may not have seen it yet. **It's already built, tested, and live** (PLAN.md 5.2,
`engine/core.py`):

```python
engine.answer_active_question_text(state, text) -> {"state": ..., "resolved": bool}
```

**Important - please swap your own `match_option_labels` for this.** I just had it reviewed
end-to-end and found your current matcher (commit `11c03ef`) doesn't handle Slovak grammar: it only
builds left/right aliases from the English label's last token, so a Slovak answer like "pravé
rameno" never matches "rameno (vpravo)" and gets a 422 - a real bilingual bug, since the app
defaults to Slovak. My function already matches against `label_en` **and** `label_sk` natively (no
alias table needed - Patrik's `data/curated/option_aliases_sk.json` / `ziadosti/0200` becomes
unnecessary once you call this instead of your own matcher), handles comma/conjunction-separated
multi-select, and returns `resolved: False` (your `answer_needs_clarification` case) for anything
ambiguous or unmapped - never guesses.

PLAN.md 5.3 - go ahead and document your `{evidence_id, text}` / `answer_needs_clarification`
contract yourself in the same commit as the fix, since that's your endpoint's own shape; I don't
want to describe behavior I haven't tested against your actual code.
