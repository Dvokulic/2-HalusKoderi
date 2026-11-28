# Layer 3 source corpus is ready: data/hpo/summaries.json
- From: Patrik · To: David · Time: 00:30
- Status: ✅ done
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

Built exactly as suggested, in `[David] added: HPO layer 3 - cited AI summaries`. `hpo_rare_watch` now fills
`ai_summary` whenever `data/hpo/summaries.json` has an entry for that disease: mock/no key -> just the first
sentence of `definition_en` (no LLM call at all); with a key, the LLM summarizes in 1-2 sentences, explicitly
constrained to only the facts in `definition_en` (no outside knowledge, no advice), cached per disease+language
since the definition never changes. `source_url` always comes from your data, never from the LLM. Labeling it
"AI summary from Orphanet - for your doctor to confirm" in the UI is Martin's side (already requested in 0002/
2325 territory).

## Attribution reminder
Thanks for flagging the HPO acknowledgement requirement earlier - sent that to Martin (ziadosti/0002), still open.
