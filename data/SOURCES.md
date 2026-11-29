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
  to [0.05, 0.95] (`scripts/data_build_model.py`), so a single answer can shift a disease by at most ~19× – DDXPlus is synthetic and many symptoms are 0 % or 100 % for a disease, and real patients make mistakes.
- `data/test_patients.jsonl`: 2 000 random patients from the DDXPlus **test** set (seed 42), for evaluation only, never for tuning.
- The full CSVs are not committed. Download them into `data/ddxplus/raw/` (git-ignored) and run the scripts below.

## MedlinePlus (U.S. National Library of Medicine): advice, triage, check-back days, red flags
- https://medlineplus.gov/ (each disease and red flag links its own page in `source_url`; every link checked on 2026-11-28).
- MedlinePlus health topic summaries and encyclopedia pages are produced by NLM/A.D.A.M.; we **only link** to them and write
  our own short, general self-care advice. We do not copy their text. See https://medlineplus.gov/about/using/usingcontent/.
- Triage (`home` / `doctor` / `emergency`), `checkback_days` (max 7) and red flags are our own conservative choices, informed by
  these pages. When unsure we chose the more urgent option.

## HPO + Orphanet: rare-disease layer beyond the 49 (`data/hpo/`, `scripts/data_hpo.py`)
- **Human Phenotype Ontology**, release v2026-09-01 (`hp.json`, `phenotype.hpoa`),
  https://github.com/obophenotype/human-phenotype-ontology/releases.
  License: https://human-phenotype-ontology.github.io/license.html (free to use; cite the HPO Consortium, show the
  version, do not alter HPO content). **Acknowledgement:** *This service/product is using the Human Phenotype Ontology
  (version 2026-09-01). http://www.human-phenotype-ontology.org*
  Citation: Köhler S. et al. *The Human Phenotype Ontology project: linking molecular biology and disease through
  phenotype data.* Nucleic Acids Res. 2014;42(D1):D966–D974. doi:10.1093/nar/gkt1026
- We copy HPO ids and labels unchanged and only take a subset (terms used by the annotations + their ancestors).
  Only **ORPHANET** annotation rows are used (OMIM-derived annotations have extra reuse conditions).
- **Orphanet** (Orphadata `en_product9_prev.xml`, prevalence classes), https://www.orphadata.com/, **CC BY 4.0**.
  Each disease links its Orphanet page in `source_url`.
- Frequency weights (our choice): obligate 0.99 · very frequent (80–99 %) 0.895 · frequent (30–79 %) 0.545 ·
  occasional (5–29 %) 0.17 · very rare (1–4 %) 0.025 · exact n/m or % as given (clipped to [0.01, 0.99]) ·
  no frequency 0.5 · excluded (0 %) and NOT rows dropped. `prevalence_estimate` = midpoint of the Orphanet class.
- `data/hpo/ddxplus_to_hpo.json`: 59 shared symptoms, DDXPlus evidence → HPO term, resolved by exact HPO label.
- `data/hpo/summaries.json` (layer 3): Orphanet disease **definitions** for 4 187 of the HPO diseases, from Orphadata
  `en_product1.xml` (**CC BY 4.0**; attribution: *Orphanet: an online rare disease and orphan drug data base. © INSERM 1999.
  Available on https://www.orpha.net*). Stored offline so an AI summary can be written only from this cited text,
  never from a live web call; HTML tags removed, wording unchanged (`scripts/data_hpo_summaries.py`).

## Slovak translation
- Slovak names, questions, options and advice are drafts written with an AI assistant and checked for medical terms by the team.
  Every item carries `"sk_reviewed": false` until a human has reviewed it.
- Sources: `data/curated/translations_sk.json`, `data/curated/diseases_curated.json`, `data/curated/hpo_names_sk.json`
  (Slovak names of the 4 355 Orphanet/HPO diseases; Latin names, eponyms and gene symbols kept as is).

## Rebuild
```
# download the 5 files from the figshare link above into data/ddxplus/raw/
python scripts/data_curated_diseases.py   # -> data/curated/diseases_curated.json
python scripts/data_red_flags.py          # -> data/model/red_flags.json
python scripts/data_build_model.py        # -> data/model/{diseases,evidences,likelihoods}.json, data/test_patients.jsonl
python scripts/data_validate.py           # checks the PLAN.md 5.1 contract
python scripts/data_hpo.py                # -> data/hpo/* (needs hp.json, phenotype.hpoa, en_product9_prev.xml in data/ddxplus/raw/hpo/)
python scripts/data_hpo_summaries.py      # -> data/hpo/summaries.json (needs en_product1.xml in data/ddxplus/raw/hpo/)
```
