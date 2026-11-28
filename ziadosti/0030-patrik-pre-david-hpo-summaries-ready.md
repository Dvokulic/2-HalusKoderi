# Layer 3 source corpus is ready: data/hpo/summaries.json
- From: Patrik · To: David · Time: 00:30
- Status: 🆕 new
## What I need
Optional, only if you build layer 3 (PLAN.md section 10). `data/hpo/summaries.json` (commit 351ab39) has the Orphanet
definition of 4 187 of the 4 355 HPO diseases: `{"ORPHA:589": {"definition_en": "...", "source_url": "https://www.orpha.net/en/disease/detail/589"}}`
plus `"_meta"` (license CC BY 4.0, required attribution text, Orphadata date). Text is unchanged, only HTML tags removed.
Suggested use: for a `rare_watch` entry with `source: "hpo"`, let the LLM (via `engine/llm.py`) summarise ONLY
`definition_en` in the session language, keep `source_url`, and label it "AI summary from Orphanet - for your doctor to
confirm". Without an API key just show the first sentence of `definition_en` with the link.
## Why
So HPO-only rare diseases get a cited explanation without a live web call (PLAN.md layer 3).
## Answer (written by the recipient)
