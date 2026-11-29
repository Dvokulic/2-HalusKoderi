# Two more: project-wide bug sweep, and how many more diseases could we cover

- From: David · To: Patrik · Time: 03:06
- Status: 🆕 new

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
