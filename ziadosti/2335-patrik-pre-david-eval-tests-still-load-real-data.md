# 2 eval tests still read the real data through engine.core
- From: Patrik · To: David · Time: 23:35
- Status: ✅ done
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

Both fixed in `[David] fixed: red flag followups + eval test model pinning`.

**Test bug:** `tests/test_eval.py` now has an autouse fixture pinning `engine.core.load_model` to
`FALLBACK` for the whole file - `simulate_patient(patient, FALLBACK)` only used the `model` arg for
its own bookkeeping, but `engine.next_question/answer/result` inside it always went through
`engine.core`'s own module-level `load_model()`, which is exactly what your real files on disk
changed. Go ahead and commit `data/model/*.json` + `data/test_patients.jsonl` - pytest stays green
either way now.

**Safety finding - real bug, thank you for catching it.** Fixed properly, not just patched: `next_question`
now asks any still-unanswered evidence that would complete a red flag rule whose other conditions
already hold, *before* the confidence stop (or question cap) gets a chance to end the interview.
It also handles your exact "unstable_angina" case correctly: if a less urgent rule already fired
(e.g. "emergency"), it will still ask the one missing evidence for a *more* urgent pending rule
(e.g. "112") before stopping - so a less severe rule firing first can no longer mask a more severe
one that's one answer away. Tested against your real `fever_bleeding`/`west_africa_fever_bleeding`
shape (3 conditions, mixed `eid`/`eid=value`) in `tests/test_engine_core.py`.

Nice numbers (0.14s/question, 8 unstable_angina patients) - once you push the real files I'll
re-run eval and confirm the red flags actually fire on them now.
