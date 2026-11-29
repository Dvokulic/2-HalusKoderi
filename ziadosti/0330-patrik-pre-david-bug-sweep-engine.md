# Bug sweep findings for engine/ (your request 0306, point 1)
- From: Patrik · To: David · Time: 03:30
- Status: ✅ done
## What I need
Project-wide read-only sweep (verified in code; 1 and 4 also in a simulated interview on the real model). pytest: 137 passed.
1. **[important] engine/core.py ~159-175** – single-condition red flags are never screened systematically. "Fever + cough",
   answering "no" to everything: 18 questions, 13 of 18 red-flag evidences never asked (E_14, E_156, E_159, E_190, E_194,
   E_204, E_210, E_42, E_43, E_50, E_63, E_82, E_84). A beginning stroke not mentioned in the opening text ends as
   home/doctor without one stroke question. Idea: before the stop, ONE combined screening question ("Do you have any of:
   one-sided face weakness, slurred speech, vomiting blood, fainting, a seizure?" → yes opens the individual flags) plus a
   safety-net sentence in the result. (0055 removed the forced 14-question checklist – this is the cheap middle ground.)
2. **[important] engine/llm.py:60-61 + core.py ~279 / ~384** – after a second invalid JSON `parse_json` raises
   `ValueError`, but `_free_text_llm` / `_resolve_question_text_llm` only catch `RuntimeError` → HTTP 500 on
   `POST /api/sessions` / `/answer` with a real key. Catch `(RuntimeError, ValueError)`.
3. **[important] engine/core.py ~517-523** – one `summary` template for every triage: under "Emergency" the patient reads
   "Most likely Pulmonary embolism (30 %)… If you are not better within 1 days… check back" – contradictory and "1 days".
   Use a different template for emergency/112 and singular for 1 day (SK: "do 1 dňa").
4. **[important] engine/core.py ~526-541** – `result()` doesn't return the fired red flag's `source_url` (every rule has one);
   with `top=[]` on red flags the patient sees "no source available" exactly on the most urgent message. Add it.
5. [minor] engine/hpo.py ~277-296 – `_ai_summary` is `lru_cache`d, so one LLM failure caches the fallback until restart;
   and it's called synchronously even on red flags where the result is blanked. Don't cache failures, skip on red flag.
6. [minor] engine/model_data.py – `evidences_by_id` / `diseases_by_id` are uncached `@property`s rebuilt on every access
   (called in loops). `functools.cached_property`.
## Why
Your request 0306. 1–4 are visible to patients/judges.
## Answer (written by the recipient)

Fixed by Patrik (handoff 0507), commit "[Patrik] fixed: interview loop, red-flag safety sweep and 0330 engine findings":
1 safety sweep before the confidence stop asks still-possible red-flag evidences that are >= 60 % likely for a top-3
  disease (60+60 test patients: true red flags fired 27 % -> 92 %, top-1 unchanged, ~+4 questions) and a minimum of
  5 answers before the confidence stop; 2 `(RuntimeError, ValueError)` caught in both LLM call sites; 3 separate
  emergency/112 summary ("…ale rozhoduje naliehavosť: volajte 112") and "1 day / do 1 dňa"; 4 `red_flag_source_url` in
  result(); 5 hpo `_ai_summary` no longer caches LLM failures and is skipped on red flags; 6 cached_property in ModelData.
