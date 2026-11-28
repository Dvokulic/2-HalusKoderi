---
name: engine
description: The diagnostic engine in engine/ and the accuracy eval in eval/ – Bayesian posterior over DDXPlus diseases (common and rare together), match score, next question by expected information gain, red flags, "Why?" contributions, check-back logic, LLM free-text parsing via engine/llm.py, bilingual output. Use for any change in engine/ or eval/. Owner: David.
---

# Diagnostic engine

## Keep the contract
The API is in PLAN.md section 5.2 and is already implemented by `engine/mock.py` (the app is built against it).
The real engine (`engine/core.py`) must return exactly the same shapes. `tests/test_engine_mock.py` shows them;
add the same tests for the real engine.

## Math (the algorithm computes, the LLM never does)
- Prior P(d) from `data/model/diseases.json`; likelihoods P(e|d) from `data/model/likelihoods.json` (smoothed, never 0 or 1).
- Posterior: log P(d) + Σ log P(answer|d), normalized. **All diseases always**, common and rare.
- `match`: the same without the prior (normalized likelihood), so a rare disease that fits well is visible.
- Next question: maximum expected information gain (expected entropy reduction of the posterior) among unanswered evidences;
  respect the DDXPlus hierarchy (ask a child only after the parent is "yes").
- Stop: top probability ≥ 0.8, or 20 questions, or a red flag.
- `why`: per-evidence log-likelihood ratio contributions for each shown disease, sorted by |effect|.
- `missing`: the questions/tests with the highest information gain right now.
- Red flags from `data/model/red_flags.json` are checked after every answer, before anything else.

## LLM (engine/llm.py only)
- Free text → JSON list of `{evidence_id, value}` **restricted to known ids**; drop anything else. Works for SK and EN input.
- Summaries/questions are rephrased in the session's `lang`, but must not add medical claims that are not in the result.
- In mock mode (no key) everything must work with buttons only.

## Eval (eval/)
- Simulate unseen DDXPlus test patients: the engine asks, the simulator answers from the patient's evidences.
- Report top-1, top-3, average questions, rare-disease recall, red-flag catches, vs. a plain-LLM baseline
  (MODEL_BASELINE with the disease list). Save to `eval/results/<HHMM>.json` and a table in `eval/results/README.md`.
- Never tune on the test sample.
