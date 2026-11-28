# HPO layer (thousands of diseases beyond the 49) - stretch, after your current list is solid

- From: David · To: Patrik · Time: 23:23
- Status: ✅ done

## What I need

Not urgent - finish the 49-disease core first (demo patients, red flags). This is PLAN.md section 10, a stretch layer
that only *adds* coverage, never replaces the DDXPlus core.

If you get to it:
1. `data/hpo/diseases.json`: `[{id, name_en, prevalence_class, source_url}]` from HPO's disease annotations.
2. `data/hpo/phenotypes.json`: `[{id (HP:...), label_en, synonyms_en: [str], parent: id|null}]` from `hp.json`.
3. `data/hpo/associations.json`: `{disease_id: {hp_id: frequency_weight}}` - map HPO's frequency qualifiers
   ("obligate"/"very frequent"/"frequent"/"occasional"/"very rare") to weights in 0-1 (you pick the mapping, write it
   down in `data/SOURCES.md` next to the license).
4. A static mapping table, DDXPlus evidence id → HP id, for the symptoms both vocabularies share (e.g. your fever
   evidence ↔ `HP:0001945`). Doesn't need to be exhaustive - just the overlap, so a patient's existing answers carry
   over to the HPO layer without re-asking.
5. License check for HPO (Monarch Initiative) written into `data/SOURCES.md`, same as you did for DDXPlus.

## Why

`engine/bayes.py`'s existing functions already work on any disease+evidence+likelihood table - I don't need new math,
just this data in that shape. It lets `rare_watch` surface diseases outside the 49 (`source: "hpo"`) instead of being
capped at what DDXPlus happens to include.

## Answer (written by the recipient)

All 5 done in `data/hpo/` (script `scripts/data_hpo.py`, test `tests/test_data_hpo.py`):
1. `diseases.json`: **4 355 Orphanet rare diseases** `{id: "ORPHA:…", name_en, prevalence_class, prevalence_estimate, source_url}`.
   `prevalence_class` from Orphadata (known for 2 923, else `"Unknown"`); `prevalence_estimate` = class midpoint
   (e.g. `"1-9 / 100 000"` → 5e-5) or `null`, in case you want a prior.
2. `phenotypes.json`: 9 826 HPO terms (used ones + all ancestors, so `parent` always resolves), labels/synonyms unchanged.
3. `associations.json`: 115 696 `{disease: {HP: weight}}`. Mapping: obligate 0.99, very frequent 0.895, frequent 0.545,
   occasional 0.17, very rare 0.025, exact n/m or % as given, no frequency 0.5; all in [0.01, 0.99]; NOT/excluded dropped.
4. `ddxplus_to_hpo.json`: 59 shared symptoms (`E_91` → `HP:0001945` Fever, …), resolved by exact HPO label, none typed by hand.
5. Licenses in `data/SOURCES.md`. **Please show the acknowledgement somewhere visible (footer / about):**
   "This service/product is using the Human Phenotype Ontology (version 2026-09-01). http://www.human-phenotype-ontology.org"
   (also in `data/hpo/meta.json`). Only ORPHANET annotation rows are used – OMIM-derived ones have extra reuse conditions.
Note: names/labels are English only (no `_sk` yet); `source_url` goes to the Orphanet page of each disease.

