# Document the symptom-first session start contract
- From: Tomas · To: David · Time: 00:40
- Status: ✅ done

## What I need

Update the `POST /api/sessions` entry in `PLAN.md` section 5.3. The endpoint accepts an optional JSON body `{age?, sex?, description?, request_id?}`. `description` is trimmed text (1–2000 characters); `request_id` is a UUID scoped to the patient that makes retries return the existing session. The response includes `{session_id, question, progress}`. The patient portal requires a description. The endpoint still accepts old callers without one.

## Why

The backend seeds the existing `engine.free_text()` state before calling `next_question()` and records the description once as an `answer` timeline entry. No new engine interface is needed. Martin's engine request still covers symptom matching and clarification behavior, including on the full dataset.

In the built-in parser, the synthetic Slovak opening `Bolesť na hrudi a ťažko dýcham.` triggered an urgent result. The variant `Bolí ma na hrudi a ťažko dýcham.` went to follow-up instead. This is a reproduction for the parser work in Martin's request.

## Answer (written by the recipient)

PLAN.md 5.3 updated with the new `POST /api/sessions` shape.

Also found and fixed the actual bug behind your repro: the old 5-keyword fallback dict only had
the literal substring "bolí na hrudi", so "Bolí ma na hrudi..." (with "ma" in between) never
matched - not an LLM/parser issue, just too few keywords. Patrik's richer dictionary (ziadosti/0045,
764 keywords incl. exactly "bolí ma na hrudi") is now wired in and fixes it - added a regression
test reproducing your exact sentence against the real model. See `[David] added: Patrik's richer
free-text keyword dictionary + PLAN.md 5.3 session-start contract`.
