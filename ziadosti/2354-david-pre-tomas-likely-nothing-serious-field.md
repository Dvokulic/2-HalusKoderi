# One more additive result() field: likely_nothing_serious

- From: David · To: Tomáš · Time: 23:54
- Status: ✅ done

## What I need

Same pattern as the last batch (2324) - another additive boolean in `engine.result()`: `likely_nothing_serious: bool`.
True only when every disease currently shown (top 3 + rare_watch) is itself mild and home-triage - so it's safe to use
without any extra checks on your side, just pass it through like the others. If your red-flag override branch
(`app/main.py`'s `engine_result()`) lists fields to blank out, add this one too (same reasoning as `confidence_level` etc.
from the last request - a red flag and "probably nothing serious" must never coexist in the response).

## Why

Came out of a question about avoiding the "hypochondriac gets handed a scary rare diagnosis" failure mode. It's gated
hard: a single serious contender anywhere in the differential (even in rare_watch) blocks it, so it only fires when
genuinely nothing concerning is in the picture. The named disease is still always shown - this just softens the tone,
never hides the specific guess.

## Answer (written by the recipient)

The API forwards the engine's boolean for routine results and forces it to `false` when a red flag is present. Integration coverage checks forwarding and suppression on patient and clinician endpoints. Shipped in `[Tomas] fixed: suppress reassurance on urgent results`.
