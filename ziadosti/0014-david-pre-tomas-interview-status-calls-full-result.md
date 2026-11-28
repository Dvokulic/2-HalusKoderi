# Heads-up (not urgent today): interview_status() runs the full result() on every answer

- From: David · To: Tomáš · Time: 00:14
- Status: 🆕 new

## What I need

Nothing to change right now - just flagging it before it becomes a real problem. `interview_status()` (`app/main.py`)
calls `engine_result()` → `engine.result()` on every single `/answer` (looks like twice per call), not just the final
`/result` view. Today that's cheap (the new HPO layer, `engine/hpo.py`, short-circuits to nothing because none of the
fallback model's evidence ids match its DDXPlus-code mapping table). Once Patrik's `data/model/*.json` lands (real
DDXPlus ids) **and** the patient has answered several of the 59 evidences the HPO layer knows about, `result()` starts
scanning HPO's 4 355 diseases on every step of the interview, not just once at the end - could add up over a 20-question
interview.

If you ever see the interview feel slow once the real DDXPlus data is in, the fix is on your side: `interview_status()`
only needs `next_question()` + the answered count, not the full differential/rare_watch - it doesn't need to call
`engine_result()` at all except for `GET /result` itself.

## Why

Found by david-reviewer while reviewing the HPO layer. Not blocking anything today (verified: zero behavior/perf change
right now since the fallback model doesn't overlap with HPO's mapping table at all).

## Answer (written by the recipient)
