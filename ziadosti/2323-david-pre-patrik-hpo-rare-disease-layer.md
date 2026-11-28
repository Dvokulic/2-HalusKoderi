# HPO layer (thousands of diseases beyond the 49) - stretch, after your current list is solid

- From: David · To: Patrik · Time: 23:23
- Status: 🆕 new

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
