# Eval results

Each `python -m eval.run` run saves a JSON report to `eval/results/<HHMM>.json` (gitignored -
only a run that used Patrik's real `data/test_patients.jsonl`, not the synthetic fallback
sample, gets added to the table below, so these numbers are always real).

| Time | Patients | Model source | Top-1 | Top-3 | Avg questions | Rare recall | Baseline (plain LLM) |
|---|---|---|---|---|---|---|---|
| _(no run against real data yet - `data/test_patients.jsonl` is still pending)_ | | | | | | | |
