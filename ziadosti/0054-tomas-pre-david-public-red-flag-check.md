# Expose a lightweight red-flag check for the app
- From: Tomas · To: David · Time: 00:54
- Status: 🆕 new

## What I need

Expose `engine.has_red_flag(state) -> bool` as a public check that uses the same rules as `result()` and skips the differential. Document it in `PLAN.md` section 5.2.

## Why

The patient portal preserves its immediate stop on a triggered rule while the engine can still ask a follow-up for a more urgent rule. The app now reuses the core's internal rule matcher so it can do this without calculating HPO or duplicating any rules. A public wrapper will let the app depend on the engine contract instead of the internal matcher.

## Answer (written by the recipient)
