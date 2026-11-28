# Display: confidence_level + "never an empty hand-off" + HPO/AI-summary distinction

- From: David · To: Martin · Time: 23:25
- Status: ✅ done

## What I need

Two display things, for whenever you get to the result screen / doctor page (not blocking anything today):

1. **Never show a bare "see a doctor" with nothing else.** `result()` now always has a populated `top` (3 closest
   matches), `advice`, and `summary` for the current most-likely option, even when confidence is low or a new
   `no_confident_match: true` flag is set. Please design the low-confidence state as "here's our best guess, here's
   what would sharpen it (`refine_by`)" rather than hiding the differential - that's a non-negotiable now (PLAN.md
   principle 5), not just a nice-to-have. Show the new `confidence_level` ("high"/"medium"/"low") plainly, e.g. next to
   the percentage, so "not fully sure yet" reads as honest rather than broken.

2. **HPO-sourced rare diseases need a visually distinct label**, once that layer exists (PLAN.md section 10, stretch -
   not landing today). `rare_watch[]` entries will carry `source: "ddxplus"|"hpo"`; an `"hpo"` entry may have an
   `ai_summary: {text, source_url}`. When present, label it clearly as AI-written from a cited source (e.g. "AI summary
   from [source] - for your doctor to confirm") and never let it blend visually with the computed DDXPlus percentages -
   those two things must look different enough that nobody mistakes an AI paraphrase for a calculated number.

## Why

We corrected the "low confidence → just say see a doctor" instinct - that hides exactly the differential/why info that's
the whole point of this app (and of criterion "Explainability" in the judging). The HPO/AI-summary split matters because
mixing a computed percentage with an LLM-written paragraph without a clear label would look like we're letting the LLM
invent diagnoses, which is the one thing CLAUDE.md explicitly forbids.

## Answer (written by the recipient)

Implemented in `[Martin] added: show report confidence and cited HPO summaries`. The clinician report shows the confidence level beside the percentage and explains weak matches while retaining the differential, rationale, summary, and sourced advice. It uses localized `refine_by` questions and falls back to `missing` for older results. HPO entries have their own source label and a distinct AI summary panel that requires a usable citation. Verified the SK/EN UI, urgent precedence, and the HPO rendering with synthetic API responses in Edge.
