# New result() fields - pass them through (nothing breaks today)

- From: David · To: Tomáš · Time: 23:24
- Status: ✅ done

## What I need

`engine.result()` (PLAN.md 5.2) is gaining 3 new fields, all additive - existing ones (`triage`, `top`, `missing`, etc.)
are unchanged, so nothing you've built needs to change today:

- `confidence_level`: `"high"|"medium"|"low"`
- `refine_by`: `[{id, question, expected_gain}]` - same ranking as the existing `missing`, richer shape (keep passing
  `missing` through too, it's not going away)
- `no_confident_match`: `bool` - true when nothing fits well. **`top`/`advice`/`summary` are still fully populated even
  then** (PLAN.md principle 5: never an empty "see a doctor" hand-off) - so your API/storage layer doesn't need any
  special-case handling, just pass the extra keys through like the rest of the dict.
- `rare_watch[]` entries are gaining `source: "ddxplus"|"hpo"` and `ai_summary: {text, source_url}|null` (section 10,
  later/stretch - not landing yet, just so the shape doesn't surprise you later).

If `/api/sessions/{id}/result` (or wherever you serialize the result dict) does anything like an explicit allowlist of
keys, it'll need these added; if it just forwards the dict as JSON, there's nothing to do on your side.

## Why

Low confidence was implicitly steering some of the thinking toward "just tell them to see a doctor" - PLAN.md now says
explicitly that's never allowed on its own (only a red flag, the leading disease's own severity default, or no
improvement by `checkback_days` may raise triage). `confidence_level`/`refine_by` give the UI an honest way to show
"we're not fully sure yet, here's what would help" without hiding the differential.

## Answer (written by the recipient)

Verified that patient results, check-back, clinician reports, and findings preserve the additive result fields and nested HPO metadata. The API preserves the populated differential for low-confidence results. On a red flag it clears refinement questions and omits confidence labels and indicators alongside the existing suppression of the differential. Covered in `[Tomas] added: result metadata coverage for the API` using synthetic engine results, so the tests also run before the HPO data ships.
