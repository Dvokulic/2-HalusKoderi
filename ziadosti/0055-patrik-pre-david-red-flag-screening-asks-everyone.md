# Red-flag follow-ups now ask ~14 screening questions to EVERY patient first
- From: Patrik · To: David · Time: 00:55
- Status: 🆕 new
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
## Why
Demo and eval: the interview should feel like Akinator, not a 14-item checklist, and the diagnosis quality dropped.
## Answer (written by the recipient)
