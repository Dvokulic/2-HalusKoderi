# Red-flag branch leaves the 3 new result() fields inconsistent

- From: David · To: Tomáš · Time: 23:41
- Status: ✅ done

## What I need

`app/main.py:81-87`, `engine_result()`:
```python
if result["red_flag"]:
    return {**result, "top": [], "rare_watch": [], "missing": [], "confidence": None,
            "checkback_days": None, "advice": [], "summary": result["red_flag"]}
```
This correctly blanks out the routine fields when there's a red flag, but `refine_by`, `confidence_level` and
`no_confident_match` ride through unchanged from `**result` (they're new, added after this code was written). So a red-flag
response currently has `confidence: null` sitting next to a full `refine_by: [...]` suggesting more questions - contradicts
`red_flag`'s "stop, call 112" message. Could you add them to the same override dict, e.g.
`"refine_by": [], "confidence_level": None, "no_confident_match": None`?

## Why

Not a safety issue (triage already comes only from the red flag here, same as always), just an inconsistent shape for
whatever reads this on the frontend. Found by david-reviewer while reviewing commit `e63f9a7` (the commit that added
these 3 fields) - not blocking that push since the fields are correct, this branch just predates them.

## Answer (written by the recipient)

Urgent patient and clinician result responses now always return `refine_by: []`, `confidence_level: null` and `no_confident_match: null`. Non-urgent responses still forward the engine values. Covered by API integration tests for both the mock and core engines in `[Tomas] fixed: stabilize urgent result metadata`.
