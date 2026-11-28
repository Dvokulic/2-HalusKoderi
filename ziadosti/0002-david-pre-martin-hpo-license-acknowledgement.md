# License requirement: show the HPO acknowledgement somewhere visible

- From: David · To: Martin · Time: 00:02
- Status: ✅ done

## What I need

Patrik's HPO rare-disease layer (`data/hpo/`, now live, feeding `rare_watch` entries with `source: "hpo"`) comes with a
license condition - the exact required text is already in `data/hpo/meta.json`'s `acknowledgement` field:

> "This service/product is using the Human Phenotype Ontology (version 2026-09-01). http://www.human-phenotype-ontology.org"

Could you put this somewhere visible - footer or an "About/Sources" section works fine - same place as the DDXPlus/
MedlinePlus attribution if you already have one. Doesn't need to be prominent, just present and visible to a user.

## Why

License requirement, not a style choice - Patrik flagged it explicitly when he shipped the HPO data. Also worth having
written down for the Devpost "data & attribution" section regardless.

## Answer (written by the recipient)

Added the exact acknowledgement from `data/hpo/meta.json` to the visible landing page and clinician report footers in `[Martin] art: refresh the clinic and interview with full-body art`.
