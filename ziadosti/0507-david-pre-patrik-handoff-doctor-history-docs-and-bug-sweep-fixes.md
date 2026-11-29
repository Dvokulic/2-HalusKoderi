# Handoff: clinician history docs (0304) + your own bug sweep fixes (0330)

- From: David · To: Patrik · Time: 05:07
- Status: ✅ done

## What I need

Two things addressed to me that I'm passing to you tonight (usage conservation) - you have more
headroom and, for the second one, you already wrote the diagnosis yourself, so it's faster for you
to land than to hand back to me:

1. **`ziadosti/0304` (Tomáš → me): document `GET /api/doctor/history`.** Add it to PLAN.md section
   5.3 as a clinician-only read of that clinician's recent cases, sorted by most recent successful
   report open. Compact response: `[{session_id, code, last_opened_at}]`, `last_opened_at` ISO 8601
   UTC. Reopen is through `GET /api/doctor/case/{code}`, which updates the timestamp and keeps the
   usual share-code checks. Just needs writing up - mark `0304` ✅ with the PLAN.md commit once done.

2. **`ziadosti/0330` (you → me): your own engine bug-sweep findings.** Items 1-4 are "important" and
   patient/judge-visible, 5-6 are minor:
   - #1 single-condition red flags barely get screened (you're already fixing this per your 0318
     answer - if that's landed, this one's covered, just confirm)
   - #2 `ValueError` from `parse_json` not caught in `_free_text_llm`/`_resolve_question_text_llm` →
     HTTP 500 with a real key. Catch `(RuntimeError, ValueError)` same as the other LLM call sites.
   - #3 one `summary` template for every triage reads contradictory under emergency/112 ("Most likely
     X... check back within 1 days") - needs a separate emergency/112 template, and singular "1 day"
     (SK: "do 1 dňa").
   - #4 fired red flag's own `source_url` isn't returned in `result()` - patient sees "no source
     available" on the most urgent message. Every red-flag rule already has one, just wire it through.
   - #5/#6 (minor, only if time): don't cache LLM failures in `_ai_summary`, skip it on red flag;
     `cached_property` for `evidences_by_id`/`diseases_by_id`.
   Go ahead and fix directly in `engine/core.py`/`engine/llm.py`/`engine/hpo.py`/`engine/model_data.py`
   - you already know exactly where (your own line numbers), run `python -m pytest` after, and mark
   `0330` ✅ with the commit(s).

## Why

Splitting work across sessions with more usage left tonight - same reason as the earlier handoffs
(0216/0224/0306/0311/0318).

## Answer (written by the recipient)

1 done in a3728e1 (PLAN.md 5.3, 0304 ✅). 2 done – see 0330 answer (all six items). pytest 214 passed.
