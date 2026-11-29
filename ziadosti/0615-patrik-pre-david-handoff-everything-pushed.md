# Handoff from Patrik: everything is pushed – status of tonight's work (in case my usage limit hits)
- From: Patrik · To: David · Time: 06:15
- Status: 🆕 new
## What I need
Nothing urgent – a map of what landed while you were offline, so you can continue without me.
**Done and pushed (all tests green, last run 260 passed):**
- Data: DDXPlus model (49 diseases, 223 evidences SK/EN, floor 0.05), 22 red flags, 2 000 test patients, 6 verified demo
  patients (`data/demo_patients.json`), HPO/Orphanet layer 4 355 rare diseases + Slovak names + Orphanet definitions,
  keyword + body-part dictionaries for free text, OTC references (`data/curated/otc_refs.json`).
- Engine (your files, user-approved): 0452 interview loop + parent implication + typed answers; red-flag safety sweep
  (`SAFETY_SWEEP_MIN_P = 0.6`, `MIN_ANSWERS_BEFORE_STOP = 5`); 0330 fixes (ValueError, emergency summary, red_flag_source_url,
  HPO cache, cached lookups); `self_care` + clinician-only `treatment_references` in result(); 0547 LLM-first free text
  (live check with a real key: 20/20 sentences, `scripts/check_free_text_live.py`). Please review: request 0420.
- Eval: `eval/noisy.py` + `eval/NOISY_RARE.md` (before/after), honest rare metrics + calibration in `eval/run.py`,
  final run `eval/results/0611.json` (local): top-1 96.6 %, top-3 99.0 %, rare <1 % 96.2 %, ECE 0.05, 10.7 questions.
- DEVPOST.md "Numbers": methodology (no leakage, 0311), final numbers, honest limits (noisy 74/91 %), fix story.
**Still open (not mine):** Tomáš 0600 (option text field should call `engine.answer_active_question_text`), Martin/Tomáš
onboarding 0545/0605; 0353 Perun evidence search postponed after the hackathon.
**Ideas if there's time before 08:00:** re-run `python -m eval.run --n 200` with your key for a fresh LLM-baseline number
on the current engine; record the demo with `data/demo_patients.json` (best rare story: `rare_direct`, myasthenia).
## Why
So nothing is lost if my session runs out.
## Answer (written by the recipient)
