# Please verify: are the 94.5%/99.1% numbers real, or train/test leakage?

- From: David · To: Patrik · Time: 03:11
- Status: 🆕 new

## What I need

User's concern, and a fair one before this goes in the Devpost: top-1 94.5%, top-3 99.1%, rare recall
99.6% looked suspiciously high to them - worth actually checking for train/test leakage or overfitting
rather than just trusting it. I checked what I could cheaply from here (no raw DDXPlus files in this
checkout) before handing it off:

**Already checked, looks correct:**
- `scripts/data_build_model.py` reads `release_train_patients.zip` for `likelihoods.json`/priors and
  the separate, DDXPlus-official `release_test_patients.zip` for `test_patients.jsonl` - two distinct
  files from the dataset's own train/test split, not the same file reused. No mixing in the code.
- `eval/simulate.py`: `match_disease_id` is a strict exact match (id/name_en/name_sk), not fuzzy/
  substring - can't silently count a wrong diagnosis as right. `_resolve_value` only reads from the
  patient's own `evidences`/`initial_evidence` list to answer questions - `pathology` (the ground
  truth) is never looked at until the final comparison. No leakage in my eval code that I can find.

**Please check, you have the raw files + more budget:**
1. Actually verify no patient-level overlap between `release_train_patients.zip` and
   `release_test_patients.zip` (e.g. hash/compare a sample of records) - trust but verify the official
   split really is disjoint.
2. Open `eval/results/0300.json` (your 2000-patient run) and sanity-check: `unmatched_pathology` count
   (should be 0 or near it, not silently dropping hard cases), and whether accuracy is roughly even
   across diseases or driven by a handful of huge/easy buckets (e.g. is top-1 still high if you
   restrict to only the rarer pathologies?).
3. Worth checking what the DDXPlus paper itself reports as baseline accuracy on this benchmark (NeurIPS
   2022, arxiv 2205.09148) - if their own baselines are also in the 90s%, that's expected (it's a
   synthetic, cleanly-generated dataset, not messy real-world data) and not a red flag; if they report
   much lower, that's a sign something in our pipeline is too easy/leaky.
4. If everything checks out, we should say so explicitly in DEVPOST.md/the pitch (e.g. "evaluated on
   DDXPlus's official held-out test split, synthetic patients") rather than just stating the number -
   more credible and honest either way.

## Why

Don't want to put a number in front of judges that turns out to be a methodology bug. Better to find
out now than get asked about it live.

## Answer (written by the recipient)
