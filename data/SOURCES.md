# Data sources and licenses

Educational prototype, not a medical device. A doctor decides.
All patients are synthetic. No real health data is stored in this repository.

## DDXPlus (English release): diseases, questions, likelihoods, test patients
- Fansi Tchango, A., Goel, R., Wen, Z., Martel, J., Ghosn, J. (2022). *DDXPlus: A New Dataset For Automatic Medical Diagnosis.*
  NeurIPS 2022 Datasets and Benchmarks. https://arxiv.org/abs/2205.09148
- Dataset (English, 2023): https://figshare.com/articles/dataset/DDXPlus_Dataset_English_/22687585
- Code and documentation: https://github.com/mila-iqia/ddxplus
- **License: CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/).

What we derived (changes made, as required by CC BY):
- `data/model/diseases.json`: the 49 pathologies with ICD-10 codes and DDXPlus names. `prior` is the pathology frequency in the
  DDXPlus **train** set (synthetic population, not real-world prevalence). `severity` is inverted to 1 = mild … 5 = most severe
  (DDXPlus uses 1 = most severe).
- `data/model/evidences.json`: the 223 evidences (questions) with options and hierarchy (`parent` = DDXPlus `code_question`).
- `data/model/likelihoods.json`: P(evidence | disease) counted over 1 025 602 train patients, Laplace-smoothed and clipped
  to [0.01, 0.99] (`scripts/data_build_model.py`).
- `data/test_patients.jsonl`: 2 000 random patients from the DDXPlus **test** set (seed 42), for evaluation only, never for tuning.
- The full CSVs are not committed. Download them into `data/ddxplus/raw/` (git-ignored) and run the scripts below.

## MedlinePlus (U.S. National Library of Medicine): advice, triage, check-back days, red flags
- https://medlineplus.gov/ (each disease and red flag links its own page in `source_url`; every link checked on 2026-11-28).
- MedlinePlus health topic summaries and encyclopedia pages are produced by NLM/A.D.A.M.; we **only link** to them and write
  our own short, general self-care advice. We do not copy their text. See https://medlineplus.gov/about/using/usingcontent/.
- Triage (`home` / `doctor` / `emergency`), `checkback_days` (max 7) and red flags are our own conservative choices, informed by
  these pages. When unsure we chose the more urgent option.

## Slovak translation
- Slovak names, questions, options and advice are drafts written with an AI assistant and checked for medical terms by the team.
  Every item carries `"sk_reviewed": false` until a human has reviewed it.
- Sources: `data/curated/translations_sk.json`, `data/curated/diseases_curated.json`.

## Rebuild
```
# download the 5 files from the figshare link above into data/ddxplus/raw/
python scripts/data_curated_diseases.py   # -> data/curated/diseases_curated.json
python scripts/data_red_flags.py          # -> data/model/red_flags.json
python scripts/data_build_model.py        # -> data/model/{diseases,evidences,likelihoods}.json, data/test_patients.jsonl
python scripts/data_validate.py           # checks the PLAN.md 5.1 contract
```
