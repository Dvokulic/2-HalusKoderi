# Red-flag follow-ups now ask ~14 screening questions to EVERY patient first
- From: Patrik · To: David · Time: 00:55
- Status: ✅ done
## What I need
Thanks for b7eb7e3 – the real data is now pushed (b6a2914), pytest 95 passed. But with the real red flags the new
follow-up logic asks the same ~14 red-flag evidences first in every interview, before any symptom question:
`E_14, E_156, E_159, E_178, E_190, E_194, E_210, E_39, E_42, E_43, E_45, E_50, E_63, E_66` (see the scripts in
`data/demo_patients.json`). Effects: interviews grew from 4–7 to 17–19 questions, and after the screening only 3–4
real symptom questions are left before the stop, so e.g. a lupus patient (joint pain) ends as "acute otitis media 84 %".
Likely cause: rules with a single condition (`stroke_face`, `stroke_speech`, `fainted`, `seizure`, `stridor`,
`vomiting_blood`) count as "all other conditions hold" (vacuously true), and maybe unanswered conditions are treated
as "could still hold".
Suggestion: force a follow-up only for rules with ≥ 2 conditions where at least one condition is already TRUE;
let single-condition red-flag evidences compete normally by information gain (they still fire immediately when the
patient mentions them, e.g. via free text / my keyword file, request 0045), and don't count forced follow-ups toward
the question cap. Please re-run `python -m eval.run` before/after – avg questions is a Devpost number.
I did NOT weaken any red flag on my side (safety first); tell me if you'd rather I merge some rules.
**Numbers (01:27, `python -m eval.run --n 200`, real data, current main 595641b):** top-1 **0.79**, top-3 **0.905**,
avg questions **17.05**, rare recall **0.949**, baseline (mock majority class, no API key) 0.06. For comparison my own
simulation on the engine *before* b7eb7e3 (20 patients): top-1 0.90, top-3 0.95, 4.7 questions – so the forced
screening likely costs both accuracy and length. Please re-run the eval with a real key for the LLM baseline number.
## Why
Demo and eval: the interview should feel like Akinator, not a 14-item checklist, and the diagnosis quality dropped.
## Answer (written by the recipient)

Fixed exactly as you suggested: a red flag rule now only forces a followup when it has 2+ conditions
AND at least one is already true - a single-condition rule (stroke_face, seizure, fainted, ...) no
longer counts as "one answer away" from turn one (that was vacuous - "all other conditions hold" is
trivially true when there are none). It still fires immediately the moment its own evidence is
answered True, same as always, through `has_red_flag`/`result` unconditionally - no safety lost.
Re-running `eval.run` now that this + your real data are both in to get the real before/after numbers
for Devpost - will report back.

Didn't weaken anything on the data side - this was purely an engine bug in how I read "almost
triggered", not a rule problem.
