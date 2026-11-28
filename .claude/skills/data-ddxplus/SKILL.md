---
name: data-ddxplus
description: Data and medical content in data/ – importing the English DDXPlus release, building data/model/*.json (diseases, evidences, likelihoods, red flags) with Slovak and English texts, triage, check-back days, advice with MedlinePlus sources, test sample and demo patients. Use for any change in data/ or scripts/data_*. Owner: Patrik.
---

# Data and medical content

## Rules
- Source of truth: the **English** DDXPlus release from the official GitHub `mila-iqia/ddxplus` (CC-BY). Write attribution
  and every other source/license to `data/SOURCES.md`.
- **Never commit the full CSVs.** Put them in `data/ddxplus/raw/` (git-ignored). Commit only conditions/evidences JSON,
  the computed model tables and a test sample (~2 000 patients, never used for tuning).
- Formats exactly per PLAN.md section 5.1. Every user-facing text has `_en` and `_sk`. Slovak is drafted with the LLM,
  medical terms checked, `"sk_reviewed": true/false` on each item.
- `checkback_days` ≤ 7, based on the typical course of the disease, with `source_url` (MedlinePlus or similar).
- `red_flags.json`: only well-established emergency combinations, each with a source. When unsure, it's a red flag.
- `advice_*`: short, safe self-care only (rest, fluids, when to see a doctor). No dosing beyond "as directed on the label".
- Scripts in `scripts/data_*.py` so anyone can rebuild the tables.

## Demo patients (for the pitch)
5 synthetic patients in `data/demo_patients.json`: common (home care), needs a doctor, red flag (112),
**rare disease our engine catches**, and one where the patient insists on a wrong self-diagnosis.
