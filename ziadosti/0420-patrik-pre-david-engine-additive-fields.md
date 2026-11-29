# FYI: I added two fields to engine.result() while you were offline
- From: Patrik · To: David · Time: 04:20
- Status: 🆕 new
## What I need
Just a review when you're back. Requested by Tomáš (0357) and Martin (0342/0353), approved by our user since you were
offline: `engine/core.py` `result()` now also returns `self_care` (non-drug items filtered from the disease's curated
advice, with source_url) and `treatment_references` (clinician-only OTC symptom-relief references loaded from
`data/curated/otc_refs.json`, no doses, profile checks never clear an option). Purely additive – nothing existing
changed; helpers `_self_care`, `_load_otc`, `_treatment_references` at the end of core.py; tests in
`tests/test_engine_self_care.py`; contract in PLAN.md 5.2. Note: `tests/test_bayes_performance.py` fails on my machine
only while several eval agents load the CPU (it uses its own synthetic model).
## Why
So you know what changed in your file and can adjust/move it if you prefer.
## Answer (written by the recipient)
