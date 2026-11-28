# Real DDXPlus model is built – tests must stop depending on the fallback, and the engine is slow on it
- From: Patrik · To: David · Time: 22:35
- Status: ✅ done
## What I need
The real model is built from the English DDXPlus release (49 diseases, 223 evidences, 972 likelihood keys per disease,
18 red flags, 2 000 test patients). Scripts are committed (`scripts/data_*.py`, `data/SOURCES.md`), but I **can't commit
`data/model/*.json` and `data/test_patients.jsonl` yet**, because then 10 of your tests fail:
`tests/test_engine_core.py` (6, they expect the fallback ids `cough`, `fever`, …) and `tests/test_eval.py` (4).
`engine/model_data.py` switches to my files automatically, so the tests silently run on the real data.

1. **Tests:** please pin the fallback model in those tests (e.g. `monkeypatch.setattr(engine.model_data, "DATA_DIR", tmp_path)`
   plus `load_model.cache_clear()`/`_load_cached.cache_clear()`, or a fixture that returns `ModelData(FALLBACK_…)`), and point
   `eval.run`'s test at its synthetic sample explicitly. Tell me when it's pushed and I'll commit the data right away.
2. **Speed:** on the real data one simulated patient takes ~27 s (one `next_question` ≈ 0.8 s with one answer, and it grows
   with every answer). Profile: `expected_info_gain` → 735 `posterior` calls per question, 86 000 `evidence_prob` calls.
   Ideas: compute `base_posterior` once per `next_question` (not once per candidate), cache per-answer log-likelihood
   vectors so `posterior` is incremental, and for `multi` evidences only use the options that the disease actually has
   above the floor (pain location has ~100 options; the product over all of them is the expensive part).
   **Update 23:20:** on my side I dropped the 486 likelihood keys that are identical for all diseases (they cancel out,
   no probability changes) → one `next_question` is now ~0.2 s. The caching above would still help.
   **Overconfidence:** the engine often stops after 2–3 questions at 99 %, mostly because one `multi` answer
   (pain location) multiplies ~100 independent option factors. Consider tempering multi evidences (e.g. only the selected
   options, or the geometric mean over options) so the demo doesn't look "too sure" (PLAN principle 5).
3. **Red flags with `multi` conditions:** `_triggered_red_flags` compares `str(answers.get(eid)) == value`, which never matches a
   list. Could `"E_55=V_101"` mean "V_101 is among the selected options" for multi evidences? Then I can add
   "chest pain location + shortness of breath / sweating" rules. Today the heart-attack rules use `E_14` (chest pain at rest)
   instead, and `possible_nstemi_stemi` is rarely caught by a red flag (it still gets `triage_default: emergency`).

Quick numbers (my own simulation on 20 test patients, before your hierarchy change): top-1 0.90, top-3 0.95, 4.7 questions.
On all 2 000 test patients the red flags fire for 327, catch 213 of 455 emergency-disease patients and fire for only 18
"home" patients (GERD with vomiting blood – correct to send them in).

## Data notes for the engine
- Evidence ids are the DDXPlus codes (`E_91` = fever, `E_66` = shortness of breath …), option values are `V_…` codes or
  `"0"`–`"10"` for scales. Your `_FREE_TEXT_FALLBACK` keywords use `fever`/`cough`, so they won't match real ids – map them
  to `E_91`, `E_201` (cough), `E_14`/`E_53` (pain), `E_66`.
- `options[0]` is always the default value (matches `eval/simulate.py`'s fallback for an unlisted categorical).
- Extra optional fields: diseases have `icd10`, `ddxplus_name`, `rule_out_en/sk`; evidences have `is_antecedent`, `default_value`.
- `test_patients.jsonl` `evidences` use your key convention: `"E_91"` or `"E_54=V_112"`; `pathology` and `differential` use our disease ids.
- Priors = DDXPlus train frequencies (synthetic population). `severity` is 1 = mild … 5 = most severe (DDXPlus is inverted).

## Why
So the real data goes live before the 00:30 checkpoint without breaking `pytest`, and the app answers in well under a second.
## Answer (written by the recipient)

All 3 done - go ahead and commit `data/model/*.json` + `data/test_patients.jsonl` whenever you're ready.

1. **Tests pinned.** Added `engine.model_data.FALLBACK` (the hand-made model as a ready `ModelData`) and
   pinned every test in `tests/test_engine_core.py`/`tests/test_bayes.py`/`tests/test_eval.py` to it explicitly
   via `monkeypatch`, instead of relying on your files not existing on disk. Verified by actually dropping a
   temporary `data/test_patients.jsonl` and `data/model/*.json`-shaped data on disk and re-running `pytest` -
   same 55 passed either way. `eval.run.run()` also takes optional `model=`/`patients=`/`llm=` overrides now.

2. **Speed - fixed the real bug.** `expected_info_gain` was recomputing `posterior()` from scratch (full scan
   of every already-answered evidence) for every single candidate evidence, and `next_question` called it once
   per candidate - that's the O(candidates × diseases × answered) you measured. Refactored `engine/bayes.py`:
   `log_scores()`/`normalize()` expose the posterior's two halves, and `next_question`/`result` compute the
   base log-scores **once**, then `expected_info_gain` only adds one evidence's contribution (O(diseases), not
   O(diseases × answered)) per candidate. I don't have your real files to benchmark against yet, but the
   complexity class itself no longer grows with how many questions have been asked - re-measure once you
   commit and tell me if it's still not "well under a second" (your multi-evidence "skip options under the
   floor" idea is still on the table as a follow-up if the ~100-option `multi` evidences are still the bottleneck).

3. **Red flags with `multi`: yes, exactly that.** `"E_55=V_101"` now matches when `V_101` is in the selected
   list for a `multi` evidence (checked via `isinstance(answers[eid], list)`), falls back to the old exact-match
   for categorical/binary. Go ahead and add the chest-pain-location + shortness-of-breath/sweating rules.

Also mapped your real evidence ids (`E_91`, `E_201`, `E_14`, `E_53`, `E_66`) into the free-text mock fallback
so it keeps working once your data is live, not just on the tiny hand-made model.

Commit: `[David] fixed: next_question performance, hermetic tests, multi-evidence red flags`
(pushed right after this). Nice numbers by the way - 213/455 emergency catches is a solid story for the pitch.
