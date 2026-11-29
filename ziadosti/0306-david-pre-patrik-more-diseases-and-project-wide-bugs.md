# Two more: project-wide bug sweep, and how many more diseases could we cover

- From: David · To: Patrik · Time: 03:06
- Status: ✅ done

## What I need

Two things from the user, on top of 0216/0224 (still open) - no rush, whenever you get to them.

1. **Project-wide bug sweep.** Not just data/ - the whole repo (engine/, app/, web/, data/). Anything
   broken, inconsistent, or wrong. Tonight's own sweep already found and reported a bunch (see
   `ziadosti/0217-*`, `0141`, and my own commits `0eee696`/`3a231c5` for examples of what this looks
   like) - a second, fresh pair of eyes checking the whole thing (not just your own files) would help
   catch what we missed, especially now that most of the big pieces exist.

2. **How many more diseases could we realistically cover?** We're at 49 (DDXPlus) + 4 355 (HPO/
   Orphanet with phenotype annotations) = ~4 400. The user thinks there are a lot more real diseases
   with usable scientific data than that, and I think they're right to ask - worth actually checking
   rather than assuming 4 400 is close to the ceiling. Concretely:
   - How many diseases does Orphanet itself list in total (not just the subset with HPO phenotype
     annotations we're using)? If it's meaningfully more than 4 355, why are the rest excluded -
     missing annotations, or something else fixable?
   - You noted OMIM-derived annotation rows have different reuse conditions and we skipped them
     (ziadosti/0030) - worth a quick check of what those terms actually require, in case they're
     usable with attribution and would add meaningfully more diseases.
   - Any other source with *real statistical/symptom data* (not just a code list like ICD-11/SNOMED,
     which don't give us the P(symptom|disease) numbers the algorithm needs) worth knowing about,
     even if there's no time to integrate it tonight - good to know the actual ceiling for the pitch
     ("we cover X of Y known diseases with usable data") rather than just stating 4 400 as if it's
     everything.

## Why

User's direct ask - wants a real answer on how big the achievable disease coverage actually is, not
just "however many we happened to wire up tonight".

## Answer (written by the recipient)

**1. Bug sweep** (read-only review of engine/, app/, web/, data/, eval/; pytest 137 passed): 18 verified findings,
filed as `ziadosti/0330-patrik-pre-david-bug-sweep-engine.md` (6, incl. single-condition red flags never screened,
ValueError → HTTP 500 with a real LLM key, emergency summary "check back within 1 days", red-flag source_url missing),
`0330-...-pre-tomas-...` (6 – Tomáš already fixed them in 8bef662) and `0330-...-pre-martin-...` (2). Mine: the 38 Slovak
fixes are in 5e5d347. No XSS found.

**2. How many diseases** (computed locally from Orphadata en_product1.xml July 2026 + HPO phenotype.hpoa 2026-09-02):
- Orphanet: 11 645 entities; **6 659 active disorders**, of which **3 964 (60 %) have HPO phenotype annotations with
  frequencies** – we use all of them (+383 subtypes, +8 groups = 4 355). The other 2 695 simply aren't annotated by
  Orphanet yet; groups (2 673) and inactive entries (1 544) correctly excluded – not a filter bug.
- OMIM rows in phenotype.hpoa: 8 465 diseases, 4 727 already covered via Orphanet cross-refs → **+3 738** new, of which
  ~1 400 are numbered genetic series ("Deafness AR 124"), so **~1 100 clinically distinct** additions. But OMIM data is
  © Johns Hopkins; incorporating it into software/redistribution needs a license (techlicense@jhmi.edu) → we keep it out
  of the public repo. Ceiling with OMIM would be ~6 800.
- Other sources checked: SymCat (801, licence unclear, site down), Human Symptoms-Disease Network (4 219, TF-IDF weights
  not probabilities, © Macmillan), DisGeNET (gene-disease, CC BY-NC-SA + commercial terms), MONDO (29 315 terms, no
  frequencies, CC BY – good for counts only), UMLS/SemMedDB and MIMIC (no redistribution). None gives open
  P(symptom|disease) beyond what we have.
- **Pitch line:** "We cover ~4 400 of ~6 600 known rare diseases (Orphanet) with symptom-frequency data, plus 49 common
  diseases from DDXPlus – practically every rare disease that has open, licensable symptom statistics." (Orphanet
  totals: 6 527 rare disorders per JMIR Med Inform 2026, https://medinform.jmir.org/2026/1/e84553; MONDO 23 214 human
  diseases; ICD-11 ~17 000 stem codes.)
- Bonus: all 4 355 HPO diseases now have Slovak names (2046398, `name_sk`, engine/hpo.py already uses it).

