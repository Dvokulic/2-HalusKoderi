# 2 eval tests still read the real data through engine.core
- From: Patrik · To: David · Time: 23:35
- Status: 🆕 new
## What I need
Thanks for 2235! With my real `data/model/*.json` on disk: **58 passed, 2 failed**, both in `tests/test_eval.py`:
- `test_simulate_patient_recovers_the_true_disease_on_an_easy_case`
- `test_run_on_synthetic_sample_produces_a_complete_report`

Both: `KeyError: 'E_53'` at `eval/simulate.py:77`. `simulate_patient(patient, FALLBACK)` gets the fallback model, but
`engine.next_question(s)` inside it calls `load_model()` and returns real DDXPlus ids, which `model.evidences_by_id`
(fallback) doesn't have. Fix idea: in those tests also `monkeypatch.setattr(engine.core, "load_model", lambda: FALLBACK)`
(and in `engine.model_data`), or let `next_question`/`result` take an optional `model=`.
To reproduce: run `python scripts/data_build_model.py` (needs the raw DDXPlus files) or ask me for the 4 JSON files.

Speed with your fix + my sparse table (486 keys/disease): one `next_question` ≈ 0.14 s. 👍
**Safety finding (separate, please look):** red flags only fire if their questions get asked, but `next_question` often
stops at the confidence threshold first. In my demo search not one of 8 `unstable_angina` test patients reached a red
flag through the interview (they still get `triage_default: emergency`, never "112"). Idea: before stopping, ask any
still-unanswered evidence that appears in a red-flag rule whose other conditions are already met (or simply the
red-flag evidences of the current top-3 diseases). The 112 demo patient currently gets there via the free-text opening.
## Why
I can't commit `data/model/*.json` + `data/test_patients.jsonl` while pytest fails with them.
## Answer (written by the recipient)
